"""V29-б: попытка поднять Span подбором ёмкости модели и bagging по сидам.

Что делает: случайный поиск гиперпараметров HistGradientBoosting на 52 признаках v26 (выбор по AUC
на val — это разрешено: val служит для выбора модели и порогов), затем bagging лучшего конфига
по сидам и проверка смеси с риском v11. Итог всегда подтверждается честным OOF по документам:
если выигрыш на val не подтверждается OOF, он не считается выигрышем.

Test не используется, метрики не правятся, пороги — перебор конфигов в бюджете FPR ≤ 0.40.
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

import fpr_sweep_v23 as V
import question_aware_v26 as Q
import train_rank_v27 as R
import v11_lab as L

CACHE = ROOT / "artifacts/cache_v28"
BASE_PARAMS = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12}
GRID = {"max_iter": [150, 250, 400], "learning_rate": [0.03, 0.06, 0.1],
        "max_depth": [3, 4, 5], "min_samples_leaf": [8, 12, 20]}


def fit(matrix, labels, params, seed):
    from sklearn.ensemble import HistGradientBoostingClassifier
    model = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=seed, **params)
    model.fit(matrix, labels)
    return model


def sweep_gold(pairs, tables, risk_key):
    best = None
    orders = V.build_orders(tables, risk_key)
    for config in V.configs():
        stats = V.fast_stats(pairs, orders, config)
        if stats["fpr"] <= 0.40 and (best is None or (stats["span"], stats["pair"]) > (best["span"], best["pair"])):
            best = {**stats, "config": config}
    return best


def evaluate(pairs, tables, risk_key, prob, keys, labels=None):
    Q.apply_scores(tables, keys, prob, risk_key)
    auc = float(roc_auc_score(labels, prob)) if labels is not None else None
    picked = sweep_gold(pairs, tables, risk_key)
    cell = R.cell_of(pairs, tables, picked["config"], risk_key)["independent"]
    return {"auc": round(auc, 4) if auc is not None else None, "cell": cell, "config": picked["config"]}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/boost2_v29.json")
    parser.add_argument("--configs", type=int, default=24)
    parser.add_argument("--bags", type=int, default=10)
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args(argv)
    started = time.perf_counter()

    gold_train, val_gold = R.load_gold()
    val_ids = {pair["pair_id"] for pair in val_gold}
    tables_train = json.loads((CACHE / "gold_train_tables.json").read_text())
    tables_val = [table for table in json.loads((CACHE / "val_tables.json").read_text())
                  if table["pair_id"] in val_ids]
    matrix_train, _, labels_train, keys_train = Q.build(gold_train, tables_train)
    matrix_val, _, labels_val, keys_val = Q.build(val_gold, tables_val)
    print(f"train {matrix_train.shape}, val {matrix_val.shape}", flush=True)

    control = evaluate(val_gold, tables_val, "risk_ctrl", fit(matrix_train, labels_train, BASE_PARAMS, 21)
                       .predict_proba(matrix_val)[:, 1], keys_val, labels_val)
    print(f"  контроль: AUC {control['auc']} Span {control['cell']['span']}", flush=True)

    rng = np.random.RandomState(29)
    search, seen = [], set()
    keys_sorted = sorted(GRID)
    while len(search) < args.configs:
        params = {key: GRID[key][int(rng.randint(len(GRID[key])))] for key in keys_sorted}
        signature = tuple(sorted(params.items()))
        if signature in seen:
            continue
        seen.add(signature)
        model = fit(matrix_train, labels_train, params, 21)
        prob = model.predict_proba(matrix_val)[:, 1]
        auc = float(roc_auc_score(labels_val, prob))
        search.append({"params": params, "val_auc": round(auc, 4)})
    search.sort(key=lambda item: -item["val_auc"])
    print(f"  поиск: лучший {search[0]['params']} AUC {search[0]['val_auc']} "
          f"(из {len(search)} конфигов, {time.perf_counter() - started:.0f} c)", flush=True)

    bag_params = search[0]["params"]
    probs = np.mean([fit(matrix_train, labels_train, bag_params, seed).predict_proba(matrix_val)[:, 1]
                     for seed in range(args.bags)], axis=0)
    bagged = evaluate(val_gold, tables_val, "risk_bag", probs, keys_val, labels_val)
    print(f"  bagging {args.bags}: AUC {bagged['auc']} Span {bagged['cell']['span']} "
          f"/ Token {bagged['cell']['token']} / Pair {bagged['cell']['pair']} / FPR {bagged['cell']['fpr']}",
          flush=True)

    # смесь с риском v11 (вес выбирается на val, OOF потом проверяет)
    v11 = np.asarray([next(row["risk_cand"] for row in table["rows"]
                           if (table["pair_id"], row["start"], row["end"]) == key)
                      for key in keys_val for table in [next(t for t in tables_val
                                                             if t["pair_id"] == key[0])]])
    blends = {}
    for weight in (0.0, 0.2, 0.35, 0.5):
        mixed = weight * v11 + (1 - weight) * probs
        blends[weight] = evaluate(val_gold, tables_val, f"risk_bag_{weight}", mixed, keys_val, labels_val)
    best_weight = max(blends, key=lambda key: blends[key]["cell"]["span"])
    print(f"  смесь с v11: лучший вес {best_weight} → Span {blends[best_weight]['cell']['span']}", flush=True)

    # честный OOF по документам для выбранного варианта (bagging + лучший вес)
    doc_of = {pair["pair_id"]: L.doc_key(pair) for pair in gold_train}
    docs = sorted(set(doc_of.values()))
    shuffle = np.random.RandomState(17)
    shuffle.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
    table_of = {table["pair_id"]: table for table in tables_train}
    index_of_key = {key: index for index, key in enumerate(keys_train)}
    fold_cells, fold_aucs = [], []
    for fold in range(args.folds):
        train_index = [index for index, key in enumerate(keys_train) if fold_of[doc_of[key[0]]] != fold]
        held_index = [index_of_key[key] for key in keys_train if fold_of[doc_of[key[0]]] == fold]
        held_pairs = [pair for pair in gold_train if fold_of[doc_of[pair["pair_id"]]] == fold]
        held_tables = [table_of[pair["pair_id"]] for pair in held_pairs]
        fold_probs = np.mean([fit(matrix_train[train_index], labels_train[train_index], bag_params, seed)
                              .predict_proba(matrix_train[held_index])[:, 1] for seed in range(5)], axis=0)
        held_keys = [keys_train[index] for index in held_index]
        held_v11 = np.asarray([next(row["risk_cand"] for row in table["rows"]
                                    if (table["pair_id"], row["start"], row["end"]) == key)
                               for key in held_keys for table in [table_of[key[0]]]])
        mixed = best_weight * held_v11 + (1 - best_weight) * fold_probs
        Q.apply_scores(held_tables, held_keys, mixed, "risk_oof")
        cell = R.cell_of(held_pairs, held_tables, blends[best_weight]["config"], "risk_oof")["independent"]
        auc = float(roc_auc_score(labels_train[held_index], fold_probs))
        fold_cells.append(cell)
        fold_aucs.append(round(auc, 4))
        print(f"  OOF фолд {fold}: {len(held_pairs)} пар, Span {cell['span']}, AUC {auc:.4f}", flush=True)

    oof = {key: round(float(np.mean([cell[key] for cell in fold_cells])), 4)
           for key in ("span", "token", "pair", "fpr")}
    oof.update({"folds": args.folds, "fold_span": [cell["span"] for cell in fold_cells],
                "fold_auc": fold_aucs})

    best = blends[best_weight]
    report = {
        "rule": ("v29-б: подбор ёмкости HistGradientBoosting на 52 признаках v26 (24 случайных конфига, "
                 "выбор по AUC на val), затем bagging по 10 сидам и смесь с риском v11 (вес по val). "
                 "Пороги — перебор конфигов на val в бюджете FPR ≤ 0.40. Итог подтверждается честным "
                 "OOF по документам; test не использовался"),
        "control": control,
        "search_top5": search[:5],
        "bagging": {"params": bag_params, "seeds": args.bags, **bagged},
        "blends": {str(weight): item for weight, item in blends.items()},
        "best_weight": best_weight,
        "best_cell": best["cell"],
        "best_auc": best["auc"],
        "oof": oof,
        "delta_vs_control": {"span": round(best["cell"]["span"] - control["cell"]["span"], 4),
                             "auc": round((best["auc"] or 0) - (control["auc"] or 0), 4),
                             "oof_span": round(oof["span"] - 0.3179, 4)},
        "guard": {
            "span_pass": best["cell"]["span"] >= 0.50,
            "oof_pass": oof["span"] >= 0.3379,
            "fpr_pass": best["cell"]["fpr"] <= 0.40,
            "verdict": ("KEEP" if best["cell"]["span"] >= 0.50 and oof["span"] >= 0.3379
                        and best["cell"]["fpr"] <= 0.40 else "reject_by_guard"),
        },
        "runtime_seconds": round(time.perf_counter() - started, 1),
    }
    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("best_cell", "best_auc", "best_weight",
                                                   "delta_vs_control", "oof", "guard")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
