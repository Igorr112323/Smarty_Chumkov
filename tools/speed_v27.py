"""V27: скорость лучшего варианта — замер на реальных парах, экстраполяция на 1k / 50k / 2M.

Меряется полный путь одной пары: генерация кандидатов, 37 признаков v11 + 15 question-aware,
предсказание GBDT (v27-смесь: модель v26 + объединённая, среднее по вероятностям), порог/выбор спанов.
Документ при этом не пересчитывается дважды — как и в проде.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np

import fpr_sweep_v23 as V
import question_aware_v26 as Q
import sweep_v16 as S
import train_rank_v27 as R
import v11_lab as L


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", type=int, default=100)
    parser.add_argument("--report", default="artifacts/speed_v27.json")
    args = parser.parse_args(argv)

    gold_train, val_pairs = R.load_gold()
    rag_train, _, _ = R.load_ragtruth()
    test_pairs = R.load_test()
    foreign = {R.doc_key(p) for p in gold_train + val_pairs + test_pairs}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    train_pairs = gold_train + rag_train
    gold_ids = {p["pair_id"] for p in gold_train}

    tables_train = S.build_tables(train_pairs, L.weights(),
                                  ROOT / "artifacts/cache_v27" / f"train_tables_{len(train_pairs)}.json")
    tables_gold = S.build_tables(gold_train, L.weights(), ROOT / "artifacts/cache_v27/gold_train_tables.json")
    m_train, _, y_train, k_train = Q.build(train_pairs, tables_train)
    m_gold, _, y_gold, k_gold = Q.build(gold_train, tables_gold)
    weight = np.asarray([1.0 if key[0] in gold_ids else 1.0 for key in k_train])
    merged = Q.fit(m_train, y_train, {"max_iter": 250, "learning_rate": 0.06, "max_depth": 6,
                                      "min_samples_leaf": 12})
    merged.fit(m_train, y_train, sample_weight=weight)
    control = Q.fit(m_gold, y_gold, R.PARAMS)

    sample = val_pairs[:args.pairs]
    started = time.perf_counter()
    picked = {}
    for pair in sample:
        table = S.pair_table(pair, L.weights())
        matrix, _, _, keys = Q.build([pair], [table])
        prob = 0.4 * control.predict_proba(matrix)[:, 1] + 0.6 * merged.predict_proba(matrix)[:, 1]
        Q.apply_scores([table], keys, prob, "risk_qa")
        picked[pair["pair_id"]] = V.decode(table, {"mode_cut": 0.7, "gate": 0.4, "threshold": 0.3,
                                                   "max_spans": 1, "local_threshold": 0.3,
                                                   "local_max_spans": 1, "nms_iou": 0.1},
                                           "risk_qa", None)
    elapsed = time.perf_counter() - started
    per_pair = elapsed / max(len(sample), 1)
    document_chars = sum(len(p.get("document_text") or "") for p in sample)
    report = {
        "rule": ("замер на реальных парах val: кандидаты + 52 признака + предсказание двух GBDT + "
                 "декодирование; экстраполяция линейная по числу пар"),
        "pairs_measured": len(sample),
        "seconds": round(elapsed, 3),
        "ms_per_pair": round(per_pair * 1000, 2),
        "document_chars_per_pair": round(document_chars / max(len(sample), 1), 1),
        "estimate_seconds": {"1k": round(per_pair * 1000, 1), "50k": round(per_pair * 50_000, 1),
                             "2M": round(per_pair * 2_000_000, 1)},
        "estimate_hours": {"1k": round(per_pair * 1000 / 3600, 3),
                           "50k": round(per_pair * 50_000 / 3600, 2),
                           "2M": round(per_pair * 2_000_000 / 3600, 2)},
        "candidates_per_pair": round(float(np.mean([len(t["rows"]) for t in
                                                    [S.pair_table(p, L.weights()) for p in sample[:20]]])), 2),
        "spans_predicted": int(sum(len(v) for v in picked.values())),
        "note": "CPU, один поток; модель v26 + v27-объединённая, смесь 0.4/0.6 выбрана на val по AUC",
    }
    L.write_json(args.report, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main()
