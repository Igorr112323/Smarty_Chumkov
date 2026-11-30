"""V27b: скорость выбранного варианта (золото + RAGTruth_ru + new_data_v20) — 1k / 50k / 2M.

Меряется полный путь пары: кандидаты, 52 признака (37 v11 + 15 question-aware), две GBDT
(модель v26 и объединённая), смесь и декодирование по порогам, выбранным на val.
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
import v11_lab as L
import train_rank_v27 as R
import train_rank_v27b as B

CACHE = ROOT / "artifacts/cache_v27b"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", type=int, default=100)
    parser.add_argument("--report", default="artifacts/speed_v27b.json")
    args = parser.parse_args(argv)

    gold_train, val_gold = R.load_gold()
    rag_train, _, _ = R.load_ragtruth()
    nd_train, nd_val = B.load_new("train"), B.load_new("val")
    test_pairs = R.load_test()
    foreign = {R.doc_key(p) for p in gold_train + val_gold + test_pairs}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    nd_train = [p for p in nd_train if R.doc_key(p) not in foreign]
    nd_val = [p for p in nd_val if R.doc_key(p) not in foreign]
    train_pairs = gold_train + rag_train + nd_train
    val_pairs = val_gold + nd_val
    gold_ids = {p["pair_id"] for p in gold_train}

    tables_train = S.build_tables(train_pairs, L.weights(), CACHE / f"train_tables_{len(train_pairs)}.json")
    tables_gold = S.build_tables(gold_train, L.weights(), CACHE / "gold_train_tables.json")
    m_train, _, y_train, k_train = Q.build(train_pairs, tables_train)
    m_gold, _, y_gold, k_gold = Q.build(gold_train, tables_gold)
    params = dict(B.PARAMS, max_depth=6)
    merged = B.fit(m_train, y_train, params, B.sw(k_train, gold_ids, 10))
    control = B.fit(m_gold, y_gold, B.PARAMS)
    config = {"mode_cut": 0.7, "gate": 0.4, "threshold": 0.3, "max_spans": 1,
              "local_threshold": 0.3, "local_max_spans": 1, "nms_iou": 0.1}

    sample = val_pairs[:args.pairs]
    started = time.perf_counter()
    predicted = 0
    for pair in sample:
        table = S.pair_table(pair, L.weights())
        matrix, _, _, keys = Q.build([pair], [table])
        prob = 0.75 * control.predict_proba(matrix)[:, 1] + 0.25 * merged.predict_proba(matrix)[:, 1]
        Q.apply_scores([table], keys, prob, "risk_qa")
        predicted += len(V.decode(table, config, "risk_qa", None))
    elapsed = time.perf_counter() - started
    per_pair = elapsed / max(len(sample), 1)
    report = {
        "rule": ("замер на реальных парах val: кандидаты + 52 признака + две GBDT + смесь 0.75/0.25 + "
                 "декодирование; экстраполяция линейная"),
        "variant": {"depth": 6, "gold_weight": 10, "alpha_merged": 0.25},
        "pairs_measured": len(sample), "seconds": round(elapsed, 3),
        "ms_per_pair": round(per_pair * 1000, 2),
        "document_chars_per_pair": round(sum(len(p.get("document_text") or "") for p in sample)
                                         / max(len(sample), 1), 1),
        "candidates_per_pair": round(float(np.mean([len(S.pair_table(p, L.weights())["rows"])
                                                    for p in sample[:20]])), 2),
        "estimate_seconds": {"1k": round(per_pair * 1000, 1), "50k": round(per_pair * 50_000, 1),
                             "2M": round(per_pair * 2_000_000, 1)},
        "estimate_hours": {"1k": round(per_pair * 1000 / 3600, 3), "50k": round(per_pair * 50_000 / 3600, 2),
                           "2M": round(per_pair * 2_000_000 / 3600, 2)},
        "spans_predicted": predicted,
        "note": "CPU, один поток; обучение GBDT на 500k кандидатов — минуты, признаки всего объединения — ~30 мин",
    }
    L.write_json(args.report, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main()
