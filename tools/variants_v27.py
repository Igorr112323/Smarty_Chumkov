"""V27 варианты: что делать с RAGTruth_ru, чтобы не потерять val.

Первый полный прогон (GBDT на объединении) дал val Span 0.3654 против v26 0.4248: 5 901 пара RAGTruth
против 549 наших перевесила обучение, а вопросных признаков в RAGTruth нет (query_text пустой).
Здесь перебираются честные варианты — все решения принимаются по val, test 301 смотрится один раз
для выбранного варианта.

Варианты:
  merged52        — как в v27 (все признаки, без весов);
  merged52_wK     — объединение с весом золотых пар K (K = 3, 5, 10);
  merged37        — только 37 признаков v11 (без question-aware);
  merged52_flag   — 52 признака + флаг «пара из золота»;
  blend_v26       — смесь вероятностей модели v26 и объединённой: вес по val.

Выход: artifacts/variants_v27.json (+ обновление artifacts/span_oof_v27.json выбранным вариантом).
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
from sklearn.metrics import roc_auc_score

import cand_train_v25 as T
import question_aware_v26 as Q
import sweep_v16 as S
import v11_lab as L
import train_rank_v27 as R

CACHE = ROOT / "artifacts/cache_v27"


def matrices(train_pairs, val_pairs, test_pairs, gold_train):
    tables_train = S.build_tables(train_pairs, L.weights(), CACHE / f"train_tables_{len(train_pairs)}.json")
    tables_val = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    tables_test = S.build_tables(test_pairs, L.weights(), CACHE / "test_tables.json")
    tables_gold = S.build_tables(gold_train, L.weights(), CACHE / "gold_train_tables.json")
    m_train, base_train, y_train, k_train = Q.build(train_pairs, tables_train)
    m_val, _, y_val, k_val = Q.build(val_pairs, tables_val)
    m_test, _, y_test, k_test = Q.build(test_pairs, tables_test)
    m_gold, _, y_gold, k_gold = Q.build(gold_train, tables_gold)
    return {"tables": {"train": tables_train, "val": tables_val, "test": tables_test, "gold": tables_gold},
            "raw": {"train": (m_train, base_train, y_train, k_train), "val": (m_val, None, y_val, k_val),
                    "test": (m_test, None, y_test, k_test), "gold": (m_gold, None, y_gold, k_gold)}}


def is_gold_column(keys, gold_ids):
    return np.asarray([1.0 if key[0] in gold_ids else 0.0 for key in keys], dtype=np.float64)


def weights_vector(keys, gold_ids, factor):
    return np.asarray([1.0 if key[0] in gold_ids else 1.0 for key in keys]) if factor == 1 else \
        np.asarray([float(factor) if key[0] in gold_ids else 1.0 for key in keys])


def fit_weighted(matrix, labels, sample_weight=None):
    model = Q.fit(matrix, labels, R.PARAMS)
    if sample_weight is not None:
        model.fit(matrix, labels, sample_weight=sample_weight)
    return model


def val_cell(matrix_val, y_val, prob, tables_val, val_pairs):
    v11 = R.v11_vector(tables_val, R.keys_of(tables_val))
    single, weight, blend = R.val_sweep(val_pairs, tables_val, prob, v11)
    return {"single": {k: single[k] for k in ("span", "token", "pair", "fpr")},
            "blend": {k: blend[k] for k in ("span", "token", "pair", "fpr")},
            "blend_weight": float(weight), "config": single["config"]}, v11


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/variants_v27.json")
    args = parser.parse_args(argv)
    started = time.perf_counter()

    gold_train, val_pairs = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, rag_stats = R.load_ragtruth()
    foreign = {R.doc_key(p) for p in gold_train + val_pairs + test_pairs}
    foreign |= {R.doc_key(p) for p in R.read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    train_pairs = gold_train + rag_train
    gold_ids = {p["pair_id"] for p in gold_train}
    print(f"train {len(train_pairs)} (gold {len(gold_train)}, ragtruth {len(rag_train)}), "
          f"val {len(val_pairs)}, test {len(test_pairs)}", flush=True)

    bundle = matrices(train_pairs, val_pairs, test_pairs, gold_train)
    m_train, base_train, y_train, k_train = bundle["raw"]["train"]
    m_val, _, y_val, k_val = bundle["raw"]["val"]
    m_test, _, y_test, k_test = bundle["raw"]["test"]
    m_gold, _, y_gold, k_gold = bundle["raw"]["gold"]
    tables_val = bundle["tables"]["val"]
    tables_test = bundle["tables"]["test"]
    flag_train = is_gold_column(k_train, gold_ids).reshape(-1, 1)
    flag_val = is_gold_column(k_val, gold_ids).reshape(-1, 1)
    flag_test = is_gold_column(k_test, gold_ids).reshape(-1, 1)

    variants = {}

    def register(name, matrix_fit, labels_fit, matrix_val, matrix_test, sample_weight=None):
        t0 = time.perf_counter()
        model = fit_weighted(matrix_fit, labels_fit, sample_weight)
        prob_val = model.predict_proba(matrix_val)[:, 1]
        prob_test = model.predict_proba(matrix_test)[:, 1]
        auc_val = float(roc_auc_score(y_val, prob_val))
        cell, v11 = val_cell(matrix_val, y_val, prob_val, tables_val, val_pairs)
        variants[name] = {"auc_val": round(auc_val, 4), "val": cell,
                          "fit_seconds": round(time.perf_counter() - t0, 1),
                          "prob_val": prob_val, "prob_test": prob_test, "v11_val": v11}
        print(f"  {name}: val AUC {auc_val:.4f} single {cell['single']} blend {cell['blend']} "
              f"({variants[name]['fit_seconds']} c)", flush=True)

    register("merged52", m_train, y_train, m_val, m_test)
    for factor in (3, 5, 10):
        register(f"merged52_w{factor}", m_train, y_train, m_val, m_test,
                 sample_weight=weights_vector(k_train, gold_ids, factor))
    register("merged37", base_train, y_train,
             m_val[:, :37], m_test[:, :37])
    register("merged52_flag", np.hstack([m_train, flag_train]), y_train,
             np.hstack([m_val, flag_val]), np.hstack([m_test, flag_test]))
    # контроль: модель только на золоте (v26)
    register("control_v26", m_gold, y_gold, m_val, m_test)

    # смесь вероятностей control и merged: вес по val
    base_prob = variants["control_v26"]["prob_val"]
    merge_prob = variants["merged52_w10"]["prob_val"]
    best_mix = None
    for alpha in np.round(np.arange(0.0, 1.0001, 0.05), 2):
        prob = (1 - alpha) * base_prob + alpha * merge_prob
        cell, _ = val_cell(m_val, y_val, prob, tables_val, val_pairs)
        score = (cell["blend"]["span"], cell["blend"]["pair"])
        if best_mix is None or score > best_mix[0]:
            best_mix = (score, float(alpha), cell)
    variants["mix_v26_w10"] = {"auc_val": round(float(roc_auc_score(y_val, (1 - best_mix[1]) * base_prob
                                                                   + best_mix[1] * merge_prob)), 4),
                              "alpha": best_mix[1], "val": best_mix[2]}

    def best_of(row):
        return max((row["val"]["single"], row["val"]["blend"]),
                   key=lambda cell: (cell["span"], cell["pair"]))

    ranked = sorted(((name, best_of(row)) for name, row in variants.items()
                     if "val" in row and "single" in row["val"]),
                    key=lambda item: (item[1]["span"], item[1]["pair"]), reverse=True)
    print("  ranking по val:", [(name, cell["span"], cell["fpr"]) for name, cell in ranked[:5]],
          flush=True)
    chosen_name, chosen_cell = ranked[0]

    test_out = None
    if chosen_name in variants and "prob_test" in variants[chosen_name]:
        row = variants[chosen_name]
        config = row["val"]["config"]
        weight = row["val"]["blend_weight"]
        test_out = R.evaluate_split("test", test_pairs, tables_test, m_test, row["prob_test"],
                                    config, weight, R.v11_vector(tables_test, R.keys_of(tables_test)),
                                    float(roc_auc_score(y_test, row["prob_test"])))

    report = {
        "rule": ("варианты объединения RAGTruth_ru с золотом; все решения по val (FPR <= 0.40), "
                 "test 301 — один раз для выбранного варианта"),
        "data": {"train_pairs": len(train_pairs), "gold_pairs": len(gold_train),
                 "ragtruth_pairs": len(rag_train), "val_pairs": len(val_pairs),
                 "test_pairs": len(test_pairs), "ragtruth_filter": rag_stats},
        "variants": {name: {key: row[key] for key in ("auc_val", "val", "fit_seconds")
                            if key in row} for name, row in variants.items()},
        "ranking_val": [{"variant": name, "span": cell["span"], "token": cell["token"],
                         "pair": cell["pair"], "fpr": cell["fpr"]} for name, cell in ranked],
        "chosen": chosen_name,
        "chosen_cell_val": chosen_cell,
        "test_chosen": test_out,
        "seconds": round(time.perf_counter() - started, 1),
    }
    L.write_json(args.report, report)
    print("выбран:", chosen_name, chosen_cell, flush=True)
    return report


if __name__ == "__main__":
    main()
