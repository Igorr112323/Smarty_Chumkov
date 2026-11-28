"""V25: эмпирическая кривая «кандидатный AUC → Span» на реальном пуле val.

Зачем: в отчётах повторялась оценка «для Span 0.50 нужен AUC ≈ 0.85», но она была взята из общей
интуиции, а не измерена на этом пуле. Здесь она измеряется: берём oracle-разметку кандидатов
(1.0 у кандидатов с IoU >= 0.5 к gold, 0.0 у остальных), добавляем гауссов шум с σ, подобранным так,
чтобы AUC принял целевое значение, и прогоняем штатный декодер с полным перебором порогов
(FPR <= 0.40). Несколько сидов на точку → среднее и разброс.

Это не подгонка результата и не тюнинг на held-out: held-out не читается, а val используется по
назначению — как измерительная линейка для планирования следующего шага.

Выход: `artifacts/auc_curve_v25.json`.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.metrics import roc_auc_score

import cand_train_v25 as T
import sweep_v16 as S
import v11_lab as L
from spanver.evaluate import iou

CACHE = ROOT / "artifacts/cache_v25"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/auc_curve_v25.json")
    parser.add_argument("--targets", default="0.72,0.75,0.78,0.80,0.82,0.85,0.88,0.90,0.95")
    parser.add_argument("--seeds", type=int, default=4)
    args = parser.parse_args(argv)

    _, val_pairs, _ = L.load_all()
    tables = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    pool = T.Pool(["val"])
    truth = {pair["pair_id"]: pair.get("spans") or [] for pair in val_pairs}

    labels, keys = [], []
    for record in pool.records:
        gold = truth[record["pair_id"]]
        labels.append(1 if any(iou(record["start"], record["end"], span["start"], span["end"]) >= 0.5
                               for span in gold) else 0)
        keys.append((record["pair_id"], int(record["start"]), int(record["end"])))
    labels = np.asarray(labels, dtype=np.int64)
    perfect = labels.astype(np.float64)

    def apply(scores):
        mapping = {}
        for key, value in zip(keys, scores):
            mapping.setdefault(key[0], {})[(key[1], key[2])] = float(value)
        for table in tables:
            rows = mapping.get(table["pair_id"], {})
            for row in table["rows"]:
                row["risk_curve"] = rows.get((row["start"], row["end"]), 0.0)

    def auc_for(sigma, rng):
        scores = perfect + rng.normal(0.0, sigma, size=len(perfect))
        return scores, float(roc_auc_score(labels, scores))

    rows = []
    for target in [float(value) for value in args.targets.split(",")]:
        spans, tokens, pairs, fprs, aucs = [], [], [], [], []
        for seed in range(args.seeds):
            rng = np.random.RandomState(100 + seed)
            low, high = 1e-4, 3.0
            for _ in range(28):
                sigma = (low + high) / 2
                scores, auc = auc_for(sigma, np.random.RandomState(100 + seed))
                if auc > target:
                    low = sigma
                else:
                    high = sigma
            scores, auc = auc_for(sigma, rng)
            apply(scores)
            cell = T.sweep_best(val_pairs, tables, "risk_curve")
            spans.append(cell["span"])
            tokens.append(cell["token"])
            pairs.append(cell["pair"])
            fprs.append(cell["fpr"])
            aucs.append(auc)
        rows.append({"target_auc": target, "auc_mean": round(float(np.mean(aucs)), 4),
                     "span_mean": round(float(np.mean(spans)), 4),
                     "span_min": round(float(np.min(spans)), 4),
                     "span_max": round(float(np.max(spans)), 4),
                     "token_mean": round(float(np.mean(tokens)), 4),
                     "pair_mean": round(float(np.mean(pairs)), 4),
                     "fpr_mean": round(float(np.mean(fprs)), 4),
                     "seeds": args.seeds})
        print(f"AUC {target}: Span {rows[-1]['span_mean']} "
              f"[{rows[-1]['span_min']}, {rows[-1]['span_max']}], "
              f"Token {rows[-1]['token_mean']}, Pair {rows[-1]['pair_mean']}", flush=True)

    needed = None
    for row in rows:
        if row["span_mean"] >= 0.50:
            needed = row["target_auc"]
            break
    report = {"rule": ("oracle-разметка кандидатов + гауссов шум, σ подбирается под целевой AUC; "
                       "декодер с полным перебором порогов и бюджетом FPR <= 0.40; val используется "
                       "как измерительная линейка, held-out не читается"),
              "curve": rows,
              "auc_needed_for_span_050": needed,
              "known_points": {"v11_auc": 0.7425, "v11_span": 0.3621,
                               "blend_v24_auc": 0.742, "blend_v24_span": 0.3958,
                               "oracle_auc": 1.0, "oracle_span": 0.6729},
              "note": ("кривая показывает, какой AUC кандидатного ранжирования реально нужен на этом "
                       "пуле: это заменяет прежнюю оценку «AUC ≈ 0.85» измерением")}
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("AUC для Span 0.50:", needed, flush=True)
    return report


if __name__ == "__main__":
    main()
