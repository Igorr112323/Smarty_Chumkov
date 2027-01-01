"""Волна 72: проверка сигнала ai_share (доля не скопированного) как решающего правила.

Варианты: S1 (вето при ai_share < t), S2 (расширение до всего ответа при risk >= t1 и ai_share >= t2),
S3 (S1 + S2). Порог выбирается только на фолде C, применяется к T. Диагностика: AUC по паре
«есть ли эталон» для ai_share и для максимума risk.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c

OUT = c.ROOT / "research/rule53-452/outputs/wave72"
OUT.mkdir(parents=True, exist_ok=True)

GRID = [round(0.05 + 0.05 * i, 2) for i in range(10)]     # 0,05 … 0,50
RISK_GRID = [0.60, 0.70, 0.80, 0.90]


def auc(scores, labels):
    pairs = sorted(zip(scores, labels))
    n_pos = sum(labels)
    n_neg = len(labels) - n_pos
    if not n_pos or not n_neg:
        return None
    rank_sum, i = 0.0, 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + j) / 2 + 1
        rank_sum += avg_rank * sum(1 for k in range(i, j + 1) if pairs[k][1])
        i = j + 1
    return (rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def s1(spans, share, t):
    return [] if share < t else spans


def s2(spans, share, t1, t2, answer):
    if not spans or share < t2 or max(s.get("risk", 0.0) for s in spans) < t1:
        return spans
    ref = max(spans, key=lambda s: s.get("risk", 0.0))
    return [dict(start=0, end=len(answer) - 1, risk=ref.get("risk", 0.6),
                 type=ref.get("type", "unsupported_addition"),
                 confidence=ref.get("confidence", 0.6))]


def variant_predictions(name, base, share, answer, params):
    if name == "base":
        return base
    if name == "S1":
        return s1(base, share, params[0])
    if name == "S2":
        return s2(base, share, params[0], params[1], answer)
    if name == "S3":
        kept = s1(base, share, params[0])
        return s2(kept, share, params[1], params[2], answer)
    raise ValueError(name)


def grid_for(name):
    if name == "S1":
        return [(t,) for t in GRID]
    if name == "S2":
        return [(r, t) for r in RISK_GRID for t in GRID]
    return [(t, r, t2) for t in GRID for r in RISK_GRID for t2 in GRID]


def evaluate(rows, predictions):
    counter = c.collections.Counter()
    c.add_counts(counter, c.r39.metrics(rows, lambda pair: predictions[pair["pair_id"]]))
    return c.finish(counter)


def main():
    core = c.load_core()
    verify, tmp = c.product_verify()
    answers = []
    t0 = time.perf_counter()
    for row in core:
        res = verify(row["model_output"], row["document_text"])
        answers.append(dict(spans=res["spans"], share=float(res.get("ai_share") or 0.0),
                            risk=float(res.get("answer_risk") or 0.0)))
    print("product.verify", len(answers), "пар за", round(time.perf_counter() - t0, 1), "с", flush=True)
    base = [c.r53.transform(answers[i]["spans"], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    schemes = c.schemes(core)

    labels = [1 if (row.get("spans") or []) else 0 for row in core]
    diag = dict(
        pairs=len(core), positive_pairs=sum(labels),
        auc_ai_share=auc([a["share"] for a in answers], labels),
        auc_answer_risk=auc([a["risk"] for a in answers], labels),
        auc_max_span_risk=auc([max([s.get("risk", 0.0) for s in b] or [0.0]) for b in base], labels),
    )

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="72",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w72/plan.md"),
                  frozen=dict(grid=GRID, risk_grid=RISK_GRID,
                              selection="max token-F1 on C при token-FPR <= 0.40"),
                  diagnostics=diag, schemes={}, chosen=[])
    for scheme, folds in schemes.items():
        names = ("base", "S1", "S2", "S3")
        result["schemes"][scheme] = {name: dict(folds=[], sum=None) for name in names}
        acc = {name: {} for name in names}
        for k in range(5):
            _, c_idx, t_idx = c.roles(folds, k)
            chosen = {}
            for name in ("S1", "S2", "S3"):
                best = None
                for params in grid_for(name):
                    preds = {}
                    for i in c_idx:
                        preds[core[i]["pair_id"]] = variant_predictions(
                            name, base[i], answers[i]["share"], core[i]["model_output"], params)
                    got = evaluate([core[i] for i in c_idx], preds)
                    key = (float(got["token_level"]["fpr"] or 0.0) <= 0.40,
                           float(got["token_level"]["f1"]))
                    if best is None or key > best[0]:
                        best = (key, params)
                chosen[name] = best[1]
            result["chosen"].append(dict(scheme=scheme, fold=k, **{n: chosen[n] for n in chosen}))
            for name in names:
                preds = {}
                for i in t_idx:
                    preds[core[i]["pair_id"]] = variant_predictions(
                        name, base[i], answers[i]["share"], core[i]["model_output"],
                        chosen.get(name))
                got = evaluate([core[i] for i in t_idx], preds)
                result["schemes"][scheme][name]["folds"].append(
                    {lvl: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for lvl, v in got.items()})
                for lvl, v in got.items():
                    slot = acc[name].setdefault(lvl, dict(tp=0, fp=0, fn=0, tn=0))
                    for f in ("tp", "fp", "fn", "tn"):
                        slot[f] += v[f]
            print(scheme, "фолд", k, "пороги:", chosen, flush=True)
        for name in names:
            result["schemes"][scheme][name]["sum"] = acc[name]
    tmp.cleanup()
    (OUT / "result72.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
    print("диагностика:", json.dumps(diag, ensure_ascii=False))
    print("записано", OUT / "result72.json")


if __name__ == "__main__":
    main()
