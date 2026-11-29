"""V27b шаг 2: выбор на нашем val (протокол v26) при объединённом обучении.

Полный прогон v27b выбирал пороги на объединённом val (наш val + val new_data_v20) и получил
Span 0.383 на объединении и 0.32 на нашем val — пороги, удобные новым данным, бьют по нашей популяции.
Здесь перебираются честные варианты с выбором на **нашем** val 150 (как в v26), с тем же контролем:
  * вес золотых пар 1/3/10 и глубина 4/6;
  * alpha смеси с моделью v26 (0, 0.25, 0.5, 0.75, 1.0);
  * пороги — sweep_best на нашем val (FPR <= 0.40).
Дополнительно те же варианты смотрятся на объединённом val (961 пара) — как перенос на новые данные.
test 301 — один замер для выбранного варианта; OOF — 3 фолда по документам.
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
import train_rank_v27b as B

CACHE = ROOT / "artifacts/cache_v27b"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--report", default="artifacts/sweep_v27b.json")
    args = parser.parse_args(argv)
    started = time.perf_counter()

    gold_train, val_gold = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, rag_stats = R.load_ragtruth()
    nd_train, nd_val = B.load_new("train"), B.load_new("val")
    foreign = {R.doc_key(p) for p in gold_train + val_gold + test_pairs}
    foreign |= {R.doc_key(p) for p in R.read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    nd_train = [p for p in nd_train if R.doc_key(p) not in foreign]
    nd_val = [p for p in nd_val if R.doc_key(p) not in foreign]
    train_pairs = gold_train + rag_train + nd_train
    val_pairs = val_gold + nd_val
    gold_ids = {p["pair_id"] for p in gold_train}
    gold_val_ids = {p["pair_id"] for p in val_gold}
    nd_val_ids = {p["pair_id"] for p in nd_val}

    tables = {
        "train": S.build_tables(train_pairs, L.weights(), CACHE / f"train_tables_{len(train_pairs)}.json"),
        "val": S.build_tables(val_pairs, L.weights(), CACHE / f"val_tables_{len(val_pairs)}.json"),
        "test": S.build_tables(test_pairs, L.weights(), CACHE / "test_tables.json"),
        "gold": S.build_tables(gold_train, L.weights(), CACHE / "gold_train_tables.json"),
    }
    m_train, _, y_train, k_train = Q.build(train_pairs, tables["train"])
    m_val, _, y_val, k_val = Q.build(val_pairs, tables["val"])
    m_test, _, y_test, k_test = Q.build(test_pairs, tables["test"])
    m_gold, _, y_gold, k_gold = Q.build(gold_train, tables["gold"])
    print(f"train {len(train_pairs)}, val {len(val_pairs)}, test {len(test_pairs)}; "
          f"кандидатов {m_train.shape[0]}", flush=True)

    val_mask_gold = np.asarray([key[0] in gold_val_ids for key in k_val])
    tables_val = tables["val"]
    keys_val = R.keys_of(tables_val)
    gold_val_pairs = [p for p in val_pairs if p["pair_id"] in gold_val_ids]
    gold_val_tables = [t for t in tables_val if t["pair_id"] in gold_val_ids]
    nd_val_pairs = [p for p in val_pairs if p["pair_id"] in nd_val_ids]
    nd_val_tables = [t for t in tables_val if t["pair_id"] in nd_val_ids]

    control = B.fit(m_gold, y_gold, B.PARAMS)
    p_ctrl_val = control.predict_proba(m_val)[:, 1]
    p_ctrl_test = control.predict_proba(m_test)[:, 1]
    print(f"контроль: AUC(gold val) {roc_auc_score(y_val[val_mask_gold], p_ctrl_val[val_mask_gold]):.4f}, "
          f"AUC(combined) {roc_auc_score(y_val, p_ctrl_val):.4f}", flush=True)

    results = []
    for depth in (4, 6):
        params = dict(B.PARAMS, max_depth=depth)
        for factor in (1, 3, 10):
            model = B.fit(m_train, y_train, params, B.sw(k_train, gold_ids, factor))
            p_val = model.predict_proba(m_val)[:, 1]
            for alpha in (0.0, 0.25, 0.5, 0.75, 1.0):
                prob = (1 - alpha) * p_ctrl_val + alpha * p_val
                Q.apply_scores(tables_val, keys_val, prob, "risk_qa")
                sweep = sweep_on(gold_val_pairs, gold_val_tables, keys_val, prob)
                config = sweep["config"]
                cells = {name: R.cell_of(pairs, tabs, config, "risk_qa")["independent"]
                         for name, pairs, tabs in (("gold_val", gold_val_pairs, gold_val_tables),
                                                   ("new_val", nd_val_pairs, nd_val_tables),
                                                   ("combined", val_pairs, tables_val))}
                auc_gold = float(roc_auc_score(y_val[val_mask_gold], prob[val_mask_gold]))
                auc_all = float(roc_auc_score(y_val, prob))
                results.append({"depth": depth, "gold_weight": factor, "alpha": alpha,
                                "auc_gold_val": round(auc_gold, 4), "auc_combined": round(auc_all, 4),
                                "cells": cells, "config": config})
                print(f"  d{depth} w{factor} a{alpha}: AUC gold {auc_gold:.4f} | gold {cells['gold_val']}",
                      flush=True)
    results.sort(key=lambda row: (row["cells"]["gold_val"]["span"], row["cells"]["gold_val"]["pair"]),
                 reverse=True)
    chosen = results[0]
    print("выбран:", json.dumps({k: chosen[k] for k in ("depth", "gold_weight", "alpha", "auc_gold_val")},
                                ensure_ascii=False), flush=True)

    model = B.fit(m_train, y_train, dict(B.PARAMS, max_depth=chosen["depth"]),
                  B.sw(k_train, gold_ids, chosen["gold_weight"]))
    mix_val = (1 - chosen["alpha"]) * p_ctrl_val + chosen["alpha"] * model.predict_proba(m_val)[:, 1]
    mix_test = (1 - chosen["alpha"]) * p_ctrl_test + chosen["alpha"] * model.predict_proba(m_test)[:, 1]
    test_tables = tables["test"]
    test_cell = R.evaluate_split("test", test_pairs, test_tables, m_test, mix_test, chosen["config"], 0.0,
                                 R.v11_vector(test_tables, R.keys_of(test_tables)),
                                 float(roc_auc_score(y_test, mix_test)))
    ctrl_test = R.evaluate_split("test", test_pairs, test_tables, m_test, p_ctrl_test, chosen["config"], 0.0,
                                 R.v11_vector(test_tables, R.keys_of(test_tables)),
                                 float(roc_auc_score(y_test, p_ctrl_test)))

    oof = B.run_oof(train_pairs, tables["train"], m_train, y_train, k_train, m_gold, y_gold, k_gold,
                    gold_ids, chosen["config"], {"gold_weight": chosen["gold_weight"],
                                                 "alpha": chosen["alpha"]}, args.folds)

    guard = {
        "val_gold": chosen["cells"]["gold_val"],
        "val_combined": chosen["cells"]["combined"],
        "test": {k: test_cell["single"]["independent"][k] for k in ("span", "token", "pair", "fpr")},
        "oof_gold_span": oof["gold_span"], "oof_required": 0.3379,
        "span_pass": chosen["cells"]["gold_val"]["span"] >= 0.5,
        "token_pass": chosen["cells"]["gold_val"]["token"] >= 0.5,
        "pair_pass": chosen["cells"]["gold_val"]["pair"] >= 0.5,
        "fpr_pass": chosen["cells"]["gold_val"]["fpr"] <= 0.4,
        "oof_pass": oof["gold_span"] >= 0.3379,
        "pass": bool(all(chosen["cells"]["gold_val"][k] >= 0.5 for k in ("span", "token", "pair"))
                     and chosen["cells"]["gold_val"]["fpr"] <= 0.4 and oof["gold_span"] >= 0.3379),
    }
    report = {
        "rule": ("v27b: обучение на золоте + RAGTruth_ru + new_data_v20 (split=train); выбор (вес золота, "
                 "глубина, alpha смеси с v26, пороги) — на нашем val 150 по протоколу v26 (FPR <= 0.40); "
                 "test 301 — один замер; OOF — 3 фолда по документам"),
        "chosen": {k: chosen[k] for k in ("depth", "gold_weight", "alpha", "auc_gold_val", "auc_combined",
                                          "cells", "config")},
        "test": {k: test_cell["single"]["independent"][k] for k in ("span", "token", "pair", "fpr")},
        "test_auc": test_cell["auc"],
        "control_test": {k: ctrl_test["single"]["independent"][k] for k in ("span", "token", "pair", "fpr")},
        "control_test_auc": ctrl_test["auc"],
        "oof": oof, "guard": guard, "grid": results,
        "seconds": round(time.perf_counter() - started, 1),
    }
    L.write_json(args.report, report)
    print("итог:", json.dumps({"guard": guard, "test": report["test"], "oof": oof["gold"]},
                              ensure_ascii=False), flush=True)
    return report


def sweep_on(gold_val_pairs, gold_val_tables, keys_all, prob):
    """sweep_best по нашему val: пороги подбираются только на золотых парах."""
    from fpr_sweep_v23 import build_orders, configs, fast_stats
    keys_gold = {(t["pair_id"], row["start"], row["end"]) for t in gold_val_tables for row in t["rows"]}
    orders = build_orders(gold_val_tables, "risk_qa")
    best = None
    for config in configs():
        stats = fast_stats(gold_val_pairs, orders, config)
        if stats["fpr"] <= 0.40 and (best is None or (stats["span"], stats["pair"])
                                     > (best["span"], best["pair"])):
            best = {**stats, "config": config}
    del keys_gold, keys_all, prob
    return best


if __name__ == "__main__":
    main()
