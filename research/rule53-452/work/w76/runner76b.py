"""Волна 76b: гранулярность предсказания — предложение (план work/w76/plan2.md).

S — обучаемая модель предложения; M1/M2 — модель клаузы (волна 76), поднятая до предложения;
HS — объединение базы rule53 и S. Обучение только на A, порог только на C, применение к T.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w69"))
sys.path.insert(0, str(HERE.parent / "w71"))
sys.path.insert(0, str(HERE))
import common69 as c
import runner71 as r71
import runner76 as r76

OUT = c.ROOT / "research/rule53-452/outputs/wave76"
TAU = r76.TAU
VARIANTS = ("base", "S", "M1", "M2", "HS")


def sentence_feature(r, j, df, n):
    """10 признаков предложения (волна 71) + доля токенов предложения внутри спанов rule53."""
    x = r71.features(r, j, df, n)
    if x is None:
        return None
    toks = r.sent_tokens[j]
    cover = 0
    for tok in toks:
        for span in r.base:
            if span["start"] <= tok[0] and tok[1] <= span["end"]:
                cover += 1
                break
    return x + [cover / len(toks)]


def sentence_label(r, j):
    toks = r.sent_tokens[j]
    if not toks:
        return None
    mask = r.gold_mask()
    hit = 0
    for k, tok in enumerate(r.tokens):
        if k in mask and any(tok[0] == t[0] for t in toks):
            hit += 1
    return 1.0 if hit / len(toks) >= 0.5 else 0.0


def by_sentence(r, probs_clause, tau, rule):
    """M1/M2: предложения, выбранные по клаузам."""
    chosen = []
    for j, (s, e) in enumerate(r.sents):
        toks = r.sent_tokens[j]
        if not toks:
            continue
        inside = hit = 0
        any_hit = False
        for ci, (cs, ce) in enumerate(r.clauses):
            p = probs_clause[ci]
            if p is None or p < tau:
                continue
            overlap = [t for t in toks if t[1] >= cs and t[0] <= ce]
            if not overlap:
                continue
            any_hit = True
            hit += len(overlap)
        if rule == "M1" and any_hit:
            chosen.append((s, e))
        elif rule == "M2" and any_hit and hit / len(toks) >= 0.5:
            chosen.append((s, e))
    return chosen


def merge(spans):
    spans = sorted(spans)
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [dict(start=s, end=e, risk=0.6, type="unsupported_addition", confidence=0.6)
            for s, e in merged]


def evaluate(rows, predictions):
    counter = c.collections.Counter()
    c.add_counts(counter, c.r39.metrics(rows, lambda pair: predictions[pair["pair_id"]]))
    return c.finish(counter)


def main():
    stem = __import__("spanver.russian_stem", fromlist=["russian_stem"]).russian_stem
    r76.MIN_LEAD = stem
    r71.STEPS, r71.LR, r71.L2 = r76.STEPS, r76.LR, r76.L2
    core = c.load_core()
    cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert cache["train_sha"] == c.TRAIN_SHA and cache["package_sha"] == c.PACKAGE_SHA
    base = [c.r53.transform(cache["raws"][i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    marked = [r76.Marked(core[i], base[i], stem) for i in range(len(core))]
    indexes = [r76.build_index(r) for r in marked]
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="76b",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w76/plan2.md",
                                  prior_result="research/rule53-452/outputs/wave76/result76.json"),
                  frozen=dict(tau_grid=TAU, steps=r76.STEPS, lr=r76.LR, l2=r76.L2,
                              variants=list(VARIANTS)),
                  schemes={}, chosen=[])
    for scheme, folds in schemes.items():
        result["schemes"][scheme] = {name: dict(folds=[], sum=None) for name in VARIANTS}
        acc = {name: {} for name in VARIANTS}
        for k in range(5):
            a_idx, c_idx, t_idx = c.roles(folds, k)
            df, n_docs = r71.document_frequencies([core[i] for i in a_idx], stem)

            # модель клаузы (волна 76)
            xs, ys = [], []
            for i in a_idx:
                r = marked[i]
                for j in range(len(r.clauses)):
                    x = r76.features(r, j, df, n_docs, indexes[i][1])
                    if x is not None:
                        xs.append(x)
                        ys.append(r.cl_label[j])
            clause_model = r71.train_model(xs, ys)

            # модель предложения
            xs, ys = [], []
            for i in a_idx:
                r = marked[i]
                for j in range(len(r.sents)):
                    x = sentence_feature(r, j, df, n_docs)
                    y = sentence_label(r, j)
                    if x is not None and y is not None:
                        xs.append(x)
                        ys.append(y)
            sent_model = r71.train_model(xs, ys)

            def clause_probs(idxs):
                out = {}
                for i in idxs:
                    r = marked[i]
                    out[r.row["pair_id"]] = [
                        None if (x := r76.features(r, j, df, n_docs, indexes[i][1])) is None
                        else r71.predict_proba(clause_model, x) for j in range(len(r.clauses))]
                return out

            def sent_probs(idxs):
                out = {}
                for i in idxs:
                    r = marked[i]
                    out[r.row["pair_id"]] = [
                        None if (x := sentence_feature(r, j, df, n_docs)) is None
                        else r71.predict_proba(sent_model, x) for j in range(len(r.sents))]
                return out

            def build(name, i, probs_c, probs_s, tau):
                r = marked[i]
                pid = r.row["pair_id"]
                if name == "base":
                    return base[i]
                if name == "S":
                    return merge([r.sents[j] for j, p in enumerate(probs_s[pid])
                                  if p is not None and p >= tau])
                if name in ("M1", "M2"):
                    return merge(by_sentence(r, probs_c[pid], tau, name))
                return merge([(s["start"], s["end"]) for s in base[i]]
                             + [r.sents[j] for j, p in enumerate(probs_s[pid])
                                if p is not None and p >= tau])

            def score(name, idxs, probs_c, probs_s, tau):
                preds = {marked[i].row["pair_id"]: build(name, i, probs_c, probs_s, tau)
                         for i in idxs}
                return evaluate([core[i] for i in idxs], preds)

            probs_c = clause_probs(c_idx)
            probs_s = sent_probs(c_idx)
            scored = []
            for t in TAU:
                got = score("S", c_idx, probs_c, probs_s, t)
                scored.append((t, float(got["token_level"]["f1"]),
                               float(got["token_level"]["fpr"] or 0.0),
                               float(got["span_coverage"]["f1"])))
            strict = [x for x in scored if x[2] <= 0.35 and x[3] >= 0.50]
            if strict:
                tau, rule = max(strict, key=lambda x: (x[1], -x[2], x[0]))[0], "strict"
            else:
                loose = [x for x in scored if x[2] <= 0.40]
                tau, rule = (max(loose, key=lambda x: (x[1], -x[2], x[0]))[0], "loose") if loose \
                    else (max(scored, key=lambda x: (x[1], -x[2], x[0]))[0], "fallback")
            result["chosen"].append(dict(scheme=scheme, fold=k, tau=tau, rule=rule, grid=scored))
            print(scheme, "фолд", k, "tau", tau, rule, flush=True)

            probs_c_t = clause_probs(t_idx)
            probs_s_t = sent_probs(t_idx)
            for name in VARIANTS:
                got = score(name, t_idx, probs_c_t, probs_s_t, tau)
                result["schemes"][scheme][name]["folds"].append(
                    {lvl: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for lvl, v in got.items()})
                for lvl, v in got.items():
                    slot = acc[name].setdefault(lvl, dict(tp=0, fp=0, fn=0, tn=0))
                    for f in ("tp", "fp", "fn", "tn"):
                        slot[f] += v[f]
        for name in VARIANTS:
            result["schemes"][scheme][name]["sum"] = acc[name]
    (OUT / "result76b.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                        encoding="utf-8")
    print("записано", OUT / "result76b.json")


if __name__ == "__main__":
    main()
