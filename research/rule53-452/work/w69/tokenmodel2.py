"""Wave 69d: 20-column answer-token features (label-blind) for the expected-F1 decoder."""
import math
import re

from spanver.module import TOKEN_RE, stem, normalize, NEGATION_WORDS, UNCERTAINTY_WORDS, marker_offsets

NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
CAP_RE = re.compile(r"^[A-ZА-ЯЁ]")
STOP = None  # filled from candmodel to keep one frozen stop-word list


def trigrams(w):
    return {w[i:i + 3] for i in range(max(1, len(w) - 2))}


class Doc:
    def __init__(self, text):
        raw = text or ""
        toks = [(normalize(m.group(0)).lower(), m.start()) for m in TOKEN_RE.finditer(raw)]
        self.low = [t for t, _ in toks]
        self.stems = [stem(t) for t in self.low]
        self.stem_set = set(self.stems)
        self.low_set = set(self.low)
        self.positions = {}
        for i, s in enumerate(self.stems):
            self.positions.setdefault(s, []).append(i)
        self.prefix = {}
        for w in set(self.low):
            self.prefix.setdefault(w[:4], set()).add(w)
        self.grams = {w: trigrams(w) for w in set(self.low)}
        self.numbers = set()
        for t in self.low:
            for m in NUMBER_RE.finditer(t):
                self.numbers.add(m.group(0).replace(",", "."))
        self.bigrams = {(self.stems[i], self.stems[i + 1]) for i in range(len(self.stems) - 1)}

    def fuzzy(self, w):
        g = trigrams(w)
        best = 0.0
        for other in self.prefix.get(w[:4], ()):
            og = self.grams[other]
            if not og:
                continue
            inter = len(g & og)
            if inter:
                best = max(best, inter / len(g | og))
        return best


def align(answer_toks, doc):
    votes = {}
    for i, t in enumerate(answer_toks):
        if t["low"] in STOP or len(t["low"]) < 3:
            continue
        for p in doc.positions.get(t["stem"], ())[:80]:
            votes[p - i] = votes.get(p - i, 0) + 1
    return max(votes.items(), key=lambda kv: (kv[1], -abs(kv[0])))[0] if votes else 0


def block(pair):
    """Return answer, token spans, 20-column features, token strings."""
    answer = pair["model_output"] or ""
    doc = Doc(pair["document_text"])
    toks = []
    for m in TOKEN_RE.finditer(answer):
        raw = m.group(0)
        low = normalize(raw).lower()
        toks.append({"raw": raw, "low": low, "stem": stem(low), "start": m.start(),
                     "end": m.end() - 1, "numbers": [n.replace(",", ".") for n in NUMBER_RE.findall(raw)]})
    offset = align(toks, doc)
    neg = marker_offsets(answer, NEGATION_WORDS)
    unc = marker_offsets(answer, UNCERTAINTY_WORDS)
    feats, spans = [], []
    n = len(toks) or 1
    prev_stem = next_stem = None
    stems = [t["stem"] for t in toks]
    for i, t in enumerate(toks):
        low, st = t["low"], t["stem"]
        exact = 1.0 if low in doc.low_set else 0.0
        in_stem = 1.0 if st in doc.stem_set else 0.0
        fuzzy = 0.0 if in_stem else doc.fuzzy(low)
        numbers = t["numbers"]
        num_any = 1.0 if numbers else 0.0
        num_match = 1.0 if numbers and all(x in doc.numbers for x in numbers) else 0.0
        num_missing = 1.0 if numbers and not all(x in doc.numbers for x in numbers) else 0.0
        cap = bool(CAP_RE.match(t["raw"])) and t["start"] > 0
        ent_missing = 1.0 if (cap and not in_stem) else 0.0
        j = i + offset
        win_exact = 1.0 if (0 <= j < len(doc.stems) and doc.stems[j] == st) else 0.0
        win_near = 0.0
        if not win_exact and 0 <= j < len(doc.stems):
            win_near = 1.0 if st in doc.stems[max(0, j - 2):j + 3] else 0.0
        doc_neg = 0.0
        if 0 <= j < len(doc.stems):
            doc_neg = 1.0 if any(w in doc.low[max(0, j - 3):j + 4] for w in ("не", "нет", "никогда")) else 0.0
        prev_bg = 1.0 if (i > 0 and (stems[i - 1], st) in doc.bigrams) else 0.0
        next_bg = 1.0 if (i + 1 < len(stems) and (st, stems[i + 1]) in doc.bigrams) else 0.0
        feats.append([
            1.0, exact, in_stem, fuzzy, num_match, num_any, num_missing,
            1.0 if cap else 0.0, ent_missing,
            1.0 if any(l - 12 <= t["start"] <= r + 12 for l, r in neg) else 0.0, doc_neg,
            1.0 if any(l - 25 <= t["start"] <= r + 25 for l, r in unc) else 0.0,
            prev_bg, next_bg, win_exact, win_near, i / n, math.log1p(t["end"] - t["start"] + 1),
            math.log1p(len(doc.stems)), 0.0 if low in STOP else 1.0,
        ])
        spans.append((t["start"], t["end"]))
    return answer, spans, feats, toks


COLUMNS = ("bias", "exact", "stem", "fuzzy", "number_match", "number_any", "number_missing",
           "entity", "entity_missing", "negation", "doc_negation", "uncertainty",
           "prev_bigram", "next_bigram", "win_exact", "win_near", "rel_position", "log_len",
           "log_doc_tokens", "content")
