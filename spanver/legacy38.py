"""Portable lexical ensemble. Inference requires two texts and a data-only model.

Whole-answer and partial-claim hypotheses compete as complete natural units.
Output offsets are zero-based, inclusive Unicode code-point indices.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import zlib

import numpy as np

from . import discourse38, slots38
from .evidence34 import _HEADER, _WORD, NOTICE, META, TURN, DIGIT, NEG, shape, forest
from .fact38 import segments, stem, _STOP
from .protocol_candidates import candidate_spans


SCHEMA = "legacy-lexical-38.1"
_MARKS = (NOTICE, META, TURN, NEG, DIGIT,
          re.compile(r"\b(?:например|кроме того|также|таким образом|поэтому|это позволя\w*)\b", re.I),
          re.compile(r"\b(?:количеств\w*|составля\w*|приблизительн\w*|около|более|менее|несколько)\b", re.I),
          re.compile(r"\b(?:тако\w*|друг\w*|различн\w*|мног\w*|возможн\w*|некотор\w*)\b", re.I),
          re.compile(r"(?m)^\s*(?:\d+[.)]|[*—•-])\s+"))


def _norm(s):
    return s.casefold().replace("ё", "е")


def _grams(words, n):
    return list(zip(*(words[k:] for k in range(n))))


def _ratio(n, d):
    return n / max(1, d)


def _run(bits):
    count = best = 0
    for v in bits:
        count = count + 1 if v else 0
        best = max(count, best)
    return best


def _signature(answer):
    # Numeric literals are anonymous. Only hashes shared by multiple
    # fitting documents may carry nonzero weight in a trained head.
    parts = [w[:6] if w[0].isalpha() else "#" for w in _WORD.findall(_norm(answer))]
    style = set(parts) | {a + " " + b for a,b in zip(parts, parts[1:])}
    return sorted({zlib.crc32(key.encode("utf8")) % 16384 for key in style})


class _Source:
    def __init__(self, document):
        self.raw = _norm(_HEADER.sub("\n", document))
        self.cache = {}
        self.words = set(_WORD.findall(self.raw))
        self.freq = Counter()
        self.grams = [set(), set(), set()]
        self.near = defaultdict(set)
        self.inv = defaultdict(set)
        for i, (l, h) in enumerate(segments(self.raw)):
            words = self.terms(self.raw[l:h])
            self.freq.update(words)
            for j, word in enumerate(words):
                self.inv[word].add(i)
                self.near[word].update(words[max(0, j-4):j])
                self.near[word].update(words[j+1:j+5])
            for k, group in enumerate(self.grams, 2):
                group.update(_grams(words, k))

    def terms(self, raw):
        out = []
        for w in _WORD.findall(raw):
            if not w[0].isdigit() and (w in _STOP or len(w) < 3):
                continue
            if w not in self.cache:
                self.cache[w] = stem(w)
            out.append(self.cache[w])
        return out

    def describe(self, text):
        raw = _norm(text)
        words = _WORD.findall(raw)
        terms = self.terms(raw)
        n = len(terms)
        content = set(terms)
        missing = [w not in self.freq for w in terms]
        hit = [w in self.words for w in words]
        common = Counter(i for w in sorted(content) for i in self.inv.get(w, ()))
        top = sorted(common.values(), reverse=True) + [0, 0]
        # Co-occurrence with the same neighbouring concepts distinguishes a
        # new claim about a familiar entity from a paraphrase of its context.
        near = []
        for j,w in enumerate(terms):
            frame = set(terms[max(0,j-4):j] + terms[j+1:j+5])
            near.append(_ratio(len(frame.intersection(self.near.get(w, ()))), len(frame)))
        result = [
            len(words), n, len(content), _ratio(len(content), n), len(set(terms)-self.freq.keys()),
            sum(missing), _ratio(sum(missing), n), _run(missing), _run(not b for b in missing),
            _ratio(sum(hit), len(words)), _run(hit), _run(not v for v in hit),
            _ratio(top[0], len(content)), _ratio(top[1], len(content)),
            _ratio(sum(near), n), sum(v == 0 for v in near), len(common),
            _ratio(sum(self.freq[w] == 1 for w in terms), n), int(raw in self.raw),
            _ratio(sum(w not in self.words for w in words if len(w)>5), sum(len(w)>5 for w in words)),
        ]
        for k, group in enumerate(self.grams, 2):
            bits = [seq in group for seq in _grams(terms, k)]
            result.extend([_ratio(sum(bits),len(bits)), _run(bits)])
        result.extend(len(m.findall(text)) for m in _MARKS)
        result.extend(text.count(ch) for ch in (":", "?", "«", "(", "—", '"', ",", "\n", ".", "%"))
        result.extend((sum(c.isupper() for c in text), sum(c.isdigit() for c in text)))
        return result


def encode(answer, document):
    """Generate the pair and proper-subregion matrices from text alone."""
    if not answer.strip():
        raise ValueError("empty answer")
    start = len(answer) - len(answer.lstrip())
    end = len(answer.rstrip()) - 1
    full = (start, end)
    boxes = [full] + [(l,h) for l,h,_ in candidate_spans(answer) if (l,h) != full]
    src = _Source(document)
    fields = [src.describe(answer[l:h+1]) for l,h in boxes]
    disc = discourse38.signals(answer, document, boxes)
    facts = slots38.signals(answer, document, boxes)
    for row, d, s in zip(fields, disc, facts, strict=True):
        row.extend(d[k] for k in sorted(d))
        row.extend(s[k] for k in sorted(s))
    global_x, _ = shape(answer, document)
    local = []
    n = end - start + 1
    focus = [5, 6, 7, 9, 12, 14, 20, 22]
    # Preserve exact natural boundaries. No neighbourhood expansion,
    # fractional-width proposals or synthetic context.
    for (l,h), x in zip(boxes[1:], fields[1:], strict=True):
        s = answer[l:h+1]
        prefix = answer[:l].rstrip()
        sentence_start = not prefix or prefix[-1] in ".!?" or "\n" in answer[len(prefix):l]
        position = [(l-start)/n, (end-h)/n, len(s)/n, len(s), n, l==start, h==end,
                    s[-1] in ".!?", s[-1] in ",:;", sentence_start, s[0].isupper(),
                    len(boxes), int(bool(NOTICE.search(prefix))), int(bool(TURN.match(s)))]
        local.append(x + position + [x[k]-fields[0][k] for k in focus] + fields[0])
    columns = list(zip(*fields[1:])) or [(v,) for v in fields[0]]
    summaries = []
    for k in focus:
        values = columns[k]
        summaries += [min(values), max(values), values[0], values[-1], sum(values)/len(values)]
    pair = global_x + fields[0] + summaries
    return (np.asarray(pair, np.float32), np.asarray(local, np.float32).reshape(len(local), 2*len(fields[0])+22),
            boxes, _signature(answer))


def load(path, digest=None):
    """Load only compressed JSON. Pickles and dynamic imports are unnecessary."""
    raw = Path(path).read_bytes()
    if digest is not None and sha256(raw).hexdigest() != digest:
        raise ValueError("legacy model checksum mismatch")
    model = json.loads(zlib.decompress(raw))
    if model["schema"] != SCHEMA:
        raise ValueError("unsupported lexical model")
    return model


def region_matrix(x, u, boxes):
    """Describe whole and partial regions in the same feature space.

    The comparison uses real clauses or sentences and their support inside
    the document. No interval endpoint is moved by the ranking algorithm.
    """
    width = (u.shape[1] - 22)//2
    full = x[-40-width:-40]
    own = np.vstack([full, u[:,:width]])
    context = np.broadcast_to(full, own.shape)
    pos = np.vstack([[0.,0.,1., boxes[0][1]-boxes[0][0]+1, boxes[0][1]-boxes[0][0]+1,1.,1.],
                     u[:,width:width+7]]).astype(np.float32)
    idx = [5,6,7,9,12,14,20,22]
    return np.column_stack([own, pos, context, own[:,idx]-context[:,idx]])


def scores(encoded, model):
    x, u, boxes, keys = encoded
    if (len(x), u.shape[1]) != tuple(model["dimensions"]):
        raise ValueError("legacy feature layout mismatch")
    dense = x.astype(float).tolist()
    trees = forest(model["extra"], dense)
    bags = forest(model["bags"], dense)
    linear = model["linear"]
    z = [min(3., max(-3., (a-m)/d)) for a,m,d in zip(dense,linear["mean"],linear["sd"],strict=True)]
    style = []
    for bias, coef, terms in linear["heads"]:
        logit = bias + math.fsum(a*b for a,b in zip(coef,z,strict=True))
        logit += math.fsum(terms.get(str(k), 0.) for k in keys)
        style.append(1./(1.+math.exp(-min(36.,max(-36.,logit)))))
    local = [forest(model["local"], row) for row in u.astype(float).tolist()]
    result = np.array([trees,bags,style]), np.asarray(local).reshape(len(local), 4), boxes
    if "regions" in model:
        inputs = region_matrix(x,u,boxes)
        support = np.array([forest(model["regions"], row) for row in inputs.astype(float).tolist()])
        return *result, support
    return result


def region_choice(result, policy):
    """Joint answer/region scoring with a per-character false-alarm cost."""
    heads, local, boxes, support = result
    any_claim, whole, partial, coverage = np.asarray(policy["blend"]) @ heads
    candidate = support @ policy["region"]
    conditional = np.r_[whole, local @ policy["conditional"]]
    strength = policy["mix"] * candidate + (1.-policy["mix"]) * conditional
    if len(local):
        strength[1:] += policy["prior"] * partial
    n = boxes[0][1]-boxes[0][0]+1
    relative = np.array([(r-l+1)/n for l,r in boxes])
    expected_cost = policy["cost"] * (1.-any_claim) * relative
    j = int(np.argmax(strength - expected_cost))
    value = float(np.dot(policy["risk"], [any_claim, whole, coverage, candidate[j], strength[j]]))
    return value, boxes[j]


def choose(result, policy):
    """Arbitrate between a whole answer and the best natural subregion."""
    if "region" in policy:
        return region_choice(result, policy)
    heads, regions, boxes = result[:3]
    any_claim, whole, partial, coverage = np.asarray(policy["blend"]) @ heads
    local = 0.
    selected = boxes[0]
    if len(regions):
        ranking = regions @ np.asarray(policy["local"])
        idx = int(np.argmax(ranking))
        local = float(ranking[idx])
        if local + policy["prior"] * partial > policy["ratio"] * whole + policy["offset"]:
            selected = boxes[idx+1]
    risk = float(np.dot(policy["risk"], [any_claim, whole, partial, coverage, local]))
    return risk, selected


def predict(answer, document, model, threshold=None):
    if not answer.strip():
        return 0., []
    value, box = choose(scores(encode(answer, document), model), model["policy"])
    cut = model["threshold"] if threshold is None else threshold
    return value, [box] if value >= cut else []
