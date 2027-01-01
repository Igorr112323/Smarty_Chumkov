"""Волна 71: обучаемый слой решений на уровне предложения (план work/w71/plan.md).

Для каждой схемы фолдов и каждого k: обучение на A (3 фолда), выбор порога на C, применение к T.
Признаки считаются только из ответа, документа и вопроса (плюс idf по документам фолдов A).
Никаких обращений к закрытой части, val используется только как контроль (см. отчёт).
"""
import json
import math
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c

OUT = c.ROOT / "research/rule53-452/outputs/wave71"
OUT.mkdir(parents=True, exist_ok=True)

SENT_END = ".!?;:"
TOKEN = re.compile(r"\S+")
NUMBERS = re.compile(r"\d+")
THRESHOLDS = [round(0.20 + 0.05 * i, 2) for i in range(13)]   # 0,20 … 0,80
STEPS, LR, L2 = 400, 0.5, 1e-3


# ----------------------------------------------------------------- предложения
def sentences(text):
    cuts = [i for i, ch in enumerate(text) if ch in SENT_END]
    spans, start = [], 0
    for i in cuts:
        spans.append((start, i))
        start = i + 1
    if start <= len(text) - 1:
        spans.append((start, len(text) - 1))
    out = []
    for s, e in spans:
        while s <= e and text[s].isspace():
            s += 1
        while e >= s and text[e].isspace():
            e -= 1
        if s <= e:
            out.append((s, e))
    return out


class Row:
    """Разметка одной пары: предложения ответа, токены, документ, вопрос."""

    def __init__(self, row, base_spans, stem):
        self.row = row
        self.answer = row["model_output"]
        self.document = row["document_text"]
        self.question = row.get("query_text") or ""
        self.base = base_spans
        self.stem = stem
        self.sents = sentences(self.answer)
        self.tokens = [(m.start(), m.end() - 1, stem(m.group())) for m in TOKEN.finditer(self.answer)]
        sent_of = []
        for token in self.tokens:
            idx = 0
            for j, (s, e) in enumerate(self.sents):
                if token[1] >= s and token[0] <= e:
                    idx = j
                    break
            sent_of.append(idx)
        self.token_sent = sent_of
        self.doc_stem = {stem(t) for t in TOKEN.findall(self.document)}
        self.doc_sents = [{stem(t) for t in TOKEN.findall(self.document[s:e + 1])}
                          for s, e in sentences(self.document)]
        self.doc_nums = set(NUMBERS.findall(self.document))
        self.q_stem = {stem(t) for t in TOKEN.findall(self.question)}
        self.sent_tokens = [[] for _ in self.sents]
        for i, token in enumerate(self.tokens):
            self.sent_tokens[self.token_sent[i]].append(token)
        self.sent_stems = [sorted({t[2] for t in toks}) for toks in self.sent_tokens]

    def gold_union(self):
        mask = set()
        for pair in self.row.get("spans") or []:
            if isinstance(pair, dict):
                pair = (pair["start"], pair["end"])
            for i, token in enumerate(self.tokens):
                if token[1] >= pair[0] and token[0] <= pair[1]:
                    mask.add(i)
        return mask


def document_frequencies(rows, stem):
    df = {}
    n = 0
    for row in rows:
        n += 1
        for s in {stem(t) for t in TOKEN.findall(row["document_text"])}:
            df[s] = df.get(s, 0) + 1
    return df, n


def idf_of(stem_, df, n):
    return math.log((1 + n) / (1 + df.get(stem_, 0))) + 1.0


def features(r, j, df, n):
    sentence_stems = r.sent_stems[j]
    tokens = r.sent_tokens[j]
    total_tokens = max(1, len(r.tokens))
    if not sentence_stems:
        return None
    weight = sum(idf_of(s, df, n) for s in sentence_stems)
    novel = [s for s in sentence_stems if s not in r.doc_stem]
    novel_share = len(novel) / len(sentence_stems)
    best_single = 0.0
    for doc_sent in r.doc_sents:
        common = sum(idf_of(s, df, n) for s in sentence_stems if s in doc_sent)
        best_single = max(best_single, common / weight)
    best_window = best_single
    for i in range(len(r.doc_sents) - 1):
        window = r.doc_sents[i] | r.doc_sents[i + 1]
        common = sum(idf_of(s, df, n) for s in sentence_stems if s in window)
        best_window = max(best_window, common / weight)
    mean_idf = weight / len(sentence_stems)
    numbers = NUMBERS.findall(r.answer[r.sents[j][0]:r.sents[j][1] + 1])
    num_novel = (sum(1 for x in numbers if x not in r.doc_nums) / len(numbers)) if numbers else 0.0
    q_share = len({s for s in sentence_stems if s in r.q_stem}) / len(sentence_stems)
    position = j / max(1, len(r.sents) - 1)
    quotes = 1.0 if any(q in r.answer[r.sents[j][0]:r.sents[j][1] + 1] for q in ('"', "«")) else 0.0
    best_run = run = 0
    for s in [t[2] for t in tokens]:
        run = run + 1 if s in r.doc_stem else 0
        best_run = max(best_run, run)
    copy_run = best_run / len(tokens)
    return [len(tokens) / total_tokens, novel_share, best_single, best_window, mean_idf,
            num_novel, q_share, position, quotes, copy_run]


# ------------------------------------------------------------------ логистика
def train_model(xs, ys):
    if not xs:
        return dict(mean=[0.0] * 10, std=[1.0] * 10, w=[0.0] * 10, b=0.0)
    dim = len(xs[0])
    mean = [sum(x[d] for x in xs) / len(xs) for d in range(dim)]
    std = []
    for d in range(dim):
        var = sum((x[d] - mean[d]) ** 2 for x in xs) / len(xs)
        std.append(math.sqrt(var) or 1.0)
    zs = [[(x[d] - mean[d]) / std[d] for d in range(dim)] for x in xs]
    w, b = [0.0] * dim, 0.0
    for _ in range(STEPS):
        gw, gb = [0.0] * dim, 0.0
        for z, y in zip(zs, ys):
            p = sigmoid(sum(w[d] * z[d] for d in range(dim)) + b)
            err = p - y
            for d in range(dim):
                gw[d] += err * z[d]
            gb += err
        k = len(zs)
        for d in range(dim):
            w[d] -= LR * (gw[d] / k + L2 * w[d])
        b -= LR * gb / k
    return dict(mean=mean, std=std, w=w, b=b)


def sigmoid(x):
    if x < -35:
        return 0.0
    if x > 35:
        return 1.0
    return 1.0 / (1.0 + math.exp(-x))


def predict_proba(model, x):
    z = [(x[d] - model["mean"][d]) / model["std"][d] for d in range(len(x))]
    return sigmoid(sum(model["w"][d] * z[d] for d in range(len(z))) + model["b"])


# -------------------------------------------------------------------- политики
def sentence_probs(model, r, df, n):
    probs = []
    for j in range(len(r.sents)):
        x = features(r, j, df, n)
        probs.append(None if x is None else predict_proba(model, x))
    return probs


def apply_policy(r, probs, policy, t):
    spans = [(s["start"], s["end"]) for s in r.base]
    if probs:
        def low_share(span):
            inside = [i for i, tok in enumerate(r.tokens) if tok[1] >= span[0] and tok[0] <= span[1]]
            if not inside:
                return 0.0
            low = sum(1 for i in inside if probs[r.token_sent[i]] is not None
                      and probs[r.token_sent[i]] < t)
            return low / len(inside)
        justified = {j for j, p in enumerate(probs) if p is not None and p >= t}
        if policy in ("P1", "P3"):
            spans = [s for s in spans if low_share(s) < 0.5]
        if policy in ("P2", "P3") and justified:
            expanded = []
            for s, e in spans:
                hit = [j for j in justified if r.sents[j][1] >= s and r.sents[j][0] <= e]
                if hit:
                    expanded.append((min(r.sents[j][0] for j in hit),
                                     max(r.sents[j][1] for j in hit)))
                else:
                    expanded.append((s, e))
            spans = expanded
    spans = sorted(spans)
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [dict(start=s, end=e, risk=0.6, type="unsupported_addition", confidence=0.6)
            for s, e in merged]


# --------------------------------------------------------------------- прогон
def evaluate(rows, predictions):
    counter = c.collections.Counter()
    c.add_counts(counter, c.r39.metrics(rows, lambda pair: predictions[pair["pair_id"]]))
    return c.finish(counter)


def main():
    stem = __import__("spanver.russian_stem", fromlist=["russian_stem"]).russian_stem
    core = c.load_core()
    raw_cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert raw_cache["train_sha"] == c.TRAIN_SHA and raw_cache["package_sha"] == c.PACKAGE_SHA
    raws = raw_cache["raws"]
    base = [c.r53.transform(raws[i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    marked = [Row(core[i], base[i], stem) for i in range(len(core))]
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="71",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w71/plan.md"),
                  frozen=dict(thresholds=THRESHOLDS, steps=STEPS, lr=LR, l2=L2,
                              policies=["P1", "P2", "P3"]),
                  schemes={}, chosen=[])

    for scheme, folds in schemes.items():
        result["schemes"][scheme] = dict(base=dict(folds=[], sum=None),
                                         P1=dict(folds=[], sum=None),
                                         P2=dict(folds=[], sum=None),
                                         P3=dict(folds=[], sum=None))
        acc = {name: {} for name in ("base", "P1", "P2", "P3")}
        for k in range(5):
            a_idx, c_idx, t_idx = c.roles(folds, k)
            df, n_docs = document_frequencies([core[i] for i in a_idx], stem)
            xs, ys = [], []
            for i in a_idx:
                mask = marked[i].gold_union()
                for j in range(len(marked[i].sents)):
                    x = features(marked[i], j, df, n_docs)
                    if x is None:
                        continue
                    tokens = marked[i].sent_tokens[j]
                    hit = sum(1 for tok in tokens
                              if any(tok[1] >= marked[i].tokens[t][1] and tok[0] <= marked[i].tokens[t][1]
                                     for t in mask if marked[i].token_sent[t] == j)) if tokens else 0
                    xs.append(x)
                    ys.append(1.0 if tokens and hit / len(tokens) >= 0.5 else 0.0)
            model = train_model(xs, ys)
            for name in ("base", "P1", "P2", "P3"):
                preds_c = {}
                if name == "base":
                    for i in c_idx:
                        preds_c[core[i]["pair_id"]] = base[i]
                else:
                    best_t, best = None, None
                    for t in THRESHOLDS:
                        preds = {}
                        for i in c_idx:
                            probs = sentence_probs(model, marked[i], df, n_docs)
                            preds[core[i]["pair_id"]] = apply_policy(marked[i], probs, name, t)
                        got = evaluate([core[i] for i in c_idx], preds)
                        tok_f1 = float(got["token_level"]["f1"])
                        tok_fpr = float(got["token_level"]["fpr"] or 0.0)
                        key = (tok_fpr <= 0.40, tok_f1)
                        if best is None or key > best[0]:
                            best = (key, t, preds)
                    best_t, preds_c = best[1], best[2]
                    result["chosen"].append(dict(scheme=scheme, fold=k, policy=name, t=best_t))
                preds_t = {}
                if name == "base":
                    for i in t_idx:
                        preds_t[core[i]["pair_id"]] = base[i]
                else:
                    probs_t = {i: sentence_probs(model, marked[i], df, n_docs) for i in t_idx}
                    for i in t_idx:
                        preds_t[core[i]["pair_id"]] = apply_policy(marked[i], probs_t[i], name, best_t)
                got = evaluate([core[i] for i in t_idx], preds_t)
                result["schemes"][scheme][name]["folds"].append(
                    {level: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for level, v in got.items()})
                for level, v in got.items():
                    slot = acc[name].setdefault(level, dict(tp=0, fp=0, fn=0, tn=0))
                    for key in ("tp", "fp", "fn", "tn"):
                        slot[key] += v[key]
            print(scheme, "фолд", k, "готов", flush=True)
        for name in ("base", "P1", "P2", "P3"):
            result["schemes"][scheme][name]["sum"] = acc[name]

    (OUT / "result71.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
    print("записано", OUT / "result71.json")


if __name__ == "__main__":
    main()
