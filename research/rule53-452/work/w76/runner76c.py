"""Волна 76c: гейт на уровне пары + hull-локализация по клаузам (план work/w76/plan3.md)."""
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
TAU_A = [round(0.20 + 0.05 * i, 2) for i in range(11)]
TAU_C = [0.30, 0.40, 0.50, 0.60]
VARIANTS = ("base", "A1", "A2")


def answer_features(r, clause_scores, df, n):
    toks = r.tokens
    cover = 0
    for tok in toks:
        for span in r.base:
            if span["start"] <= tok[0] and tok[1] <= span["end"]:
                cover += 1
                break
    known = [p for p in clause_scores if p is not None]
    mx = max(known) if known else 0.0
    mean = sum(known) / len(known) if known else 0.0
    share = sum(1 for p in known if p >= 0.5) / len(known) if known else 0.0
    best_overlaps = []
    for j in range(len(r.clauses)):
        x = r76.features(r, j, df, n, ([], [])[1]) if False else None
    # «лучшее пересечение с предложением документа» берём из признака 3 модели клаузы
    best = []
    for j in range(len(r.clauses)):
        x = r76.features(r, j, df, n, r._cands)  # noqa: SLF001 — кэш кандидатов заполняется ниже
        if x is not None:
            best.append(x[2])
    return [len(r.sents), len(r.clauses), cover / max(1, len(toks)), len(r.base),
            len(toks) / 100.0, mx, mean, share, min(best) if best else 0.0]


def hull(r, scores, tau_c, mode):
    picked = [r.clauses[j] for j, p in enumerate(scores) if p is not None and p >= tau_c]
    if not picked:
        return [(0, len(r.answer) - 1)]
    picked.sort()
    if mode == "A1":
        return [(picked[0][0], max(e for _, e in picked))]
    runs = []
    for s, e in picked:
        if runs and s <= runs[-1][1] + 1:
            runs[-1][1] = max(runs[-1][1], e)
        else:
            runs.append([s, e])
    return [(s, e) for s, e in runs]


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
    for r, (_, cands) in zip(marked, indexes):
        r._cands = cands
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="76c",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w76/plan3.md",
                                  prior=["research/rule53-452/outputs/wave76/result76.json",
                                         "research/rule53-452/outputs/wave76/result76b.json"]),
                  frozen=dict(tau_a=TAU_A, tau_c=TAU_C, steps=r76.STEPS, lr=r76.LR, l2=r76.L2,
                              variants=list(VARIANTS)),
                  schemes={}, chosen=[])
    for scheme, folds in schemes.items():
        result["schemes"][scheme] = {name: dict(folds=[], sum=None) for name in VARIANTS}
        acc = {name: {} for name in VARIANTS}
        for k in range(5):
            a_idx, c_idx, t_idx = c.roles(folds, k)
            df, n_docs = r71.document_frequencies([core[i] for i in a_idx], stem)

            xs, ys = [], []
            for i in a_idx:
                r = marked[i]
                for j in range(len(r.clauses)):
                    x = r76.features(r, j, df, n_docs, indexes[i][1])
                    if x is not None:
                        xs.append(x)
                        ys.append(r.cl_label[j])
            clause_model = r71.train_model(xs, ys)

            def clause_scores(idxs):
                out = {}
                for i in idxs:
                    r = marked[i]
                    out[r.row["pair_id"]] = [
                        None if (x := r76.features(r, j, df, n_docs, indexes[i][1])) is None
                        else r71.predict_proba(clause_model, x) for j in range(len(r.clauses))]
                return out

            scores_a = clause_scores(a_idx)
            xs, ys = [], []
            for i in a_idx:
                r = marked[i]
                x = answer_features(r, scores_a[r.row["pair_id"]], df, n_docs)
                xs.append(x)
                ys.append(1.0 if (r.row["spans"] or []) else 0.0)
            pair_model = r71.train_model(xs, ys)

            scores_c = clause_scores(c_idx)
            feats_c = {marked[i].row["pair_id"]: answer_features(marked[i], scores_c[marked[i].row["pair_id"]],
                                                                 df, n_docs) for i in c_idx}
            grid = []
            for tau_a in TAU_A:
                for tau_c in TAU_C:
                    preds = {}
                    for i in c_idx:
                        r = marked[i]
                        pid = r.row["pair_id"]
                        p = r71.predict_proba(pair_model, feats_c[pid])
                        if p < tau_a:
                            preds[pid] = []
                        else:
                            preds[pid] = [dict(start=s, end=e, risk=0.6,
                                               type="unsupported_addition", confidence=0.6)
                                          for s, e in hull(r, scores_c[pid], tau_c, "A1")]
                    got = evaluate([core[i] for i in c_idx], preds)
                    grid.append((tau_a, tau_c, float(got["span_coverage"]["f1"]),
                                 float(got["token_level"]["f1"]),
                                 float(got["token_level"]["fpr"] or 0.0),
                                 float(got["pair_existence"]["fpr"] or 0.0)))
            strict = [x for x in grid if x[4] <= 0.35 and x[5] <= 0.30]
            loose = [x for x in grid if x[4] <= 0.40]
            if strict:
                best, rule = max(strict, key=lambda x: (x[2], x[3], -x[4])), "strict"
            elif loose:
                best, rule = max(loose, key=lambda x: (x[2], x[3], -x[4])), "loose"
            else:
                best, rule = max(grid, key=lambda x: (x[2], x[3], -x[4])), "fallback"
            tau_a, tau_c = best[0], best[1]
            result["chosen"].append(dict(scheme=scheme, fold=k, tau_a=tau_a, tau_c=tau_c,
                                         rule=rule, grid=grid))
            print(scheme, "фолд", k, "tau_a", tau_a, "tau_c", tau_c, rule,
                  "cov(C) %.4f tok %.4f/%.4f" % (best[2], best[3], best[4]), flush=True)

            scores_t = clause_scores(t_idx)
            feats_t = {marked[i].row["pair_id"]: answer_features(marked[i], scores_t[marked[i].row["pair_id"]],
                                                                 df, n_docs) for i in t_idx}
            for name in VARIANTS:
                preds = {}
                for i in t_idx:
                    r = marked[i]
                    pid = r.row["pair_id"]
                    if name == "base":
                        preds[pid] = base[i]
                    elif r71.predict_proba(pair_model, feats_t[pid]) < tau_a:
                        preds[pid] = []
                    else:
                        preds[pid] = [dict(start=s, end=e, risk=0.6, type="unsupported_addition",
                                           confidence=0.6)
                                      for s, e in hull(r, scores_t[pid], tau_c, name)]
                got = evaluate([core[i] for i in t_idx], preds)
                result["schemes"][scheme][name]["folds"].append(
                    {lvl: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for lvl, v in got.items()})
                for lvl, v in got.items():
                    slot = acc[name].setdefault(lvl, dict(tp=0, fp=0, fn=0, tn=0))
                    for f in ("tp", "fp", "fn", "tn"):
                        slot[f] += v[f]
        for name in VARIANTS:
            result["schemes"][scheme][name]["sum"] = acc[name]
    (OUT / "result76c.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                        encoding="utf-8")
    print("записано", OUT / "result76c.json")


if __name__ == "__main__":
    main()
