"""V27: объединить RAGTruth_ru с нашими данными, перетренировать ранжировщик, измерить договор.

Что делает:
  1. данные: gold_v3 (train 549 / val 150), официальный test 301 (artifacts/gold.jsonl) и RAGTruth_ru
     (только verified-спаны со score >= 0.75, только split=train исходного RAGTruth, без пересечения
     документов с нашими наборами);
  2. признаки: 37 признаков v11 + 15 question-aware (как v26), кандидаты — `candidate_spans`;
  3. обучение: GBDT (HistGradientBoosting) на объединении, контроль — тот же GBDT только на gold train
     (воспроизведение v26: val AUC 0.7748, Span 0.4248);
  4. измерение: val (пороги выбираются ТОЛЬКО здесь), test 301 (один прогон с зафиксированным
     конфигом, без подбора), честный 3-fold OOF по документам — и на объединении, и на gold-части
     (чтобы сравнивать с v26 OOF 0.3179 на той же популяции);
  5. guard: Span/Token/Pair >= 0.50, FPR <= 0.40, OOF Span >= baseline + 0.02.

Выход: artifacts/span_oof_v27.json, artifacts/train_v27_data.json, artifacts/auc_v27.json,
artifacts/final_report_117812_v27.md (отчёт собирается отдельным шагом).
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

import cand_train_v25 as T
import fpr_sweep_v23 as V
import question_aware_v26 as Q
import sweep_v16 as S
import v11_lab as L
from spanver.evaluate import metrics as product_metrics, read_jsonl
from verify_pin_v26 import my_metrics

CACHE = ROOT / "artifacts/cache_v27"
RAGT = ROOT / "artifacts/ragtruth_ru/data_ru.jsonl"
GOLD = ROOT / "artifacts/gold_v3.jsonl"
GOLD_ALL = ROOT / "artifacts/gold.jsonl"
NEW_DATA = ROOT / "artifacts/new_data_v20/data.jsonl"
PARAMS = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12}
SCORE_MIN = 0.75


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def doc_key(pair):
    return hashlib.sha256((pair.get("document_text") or "").encode()).hexdigest()


def load_gold():
    gold = read_jsonl(str(GOLD))
    train = [p for p in gold if p.get("split") == "train"]
    val = [p for p in gold if p.get("split") == "val"]
    return train, val


def load_test():
    return [p for p in read_jsonl(str(GOLD_ALL)) if p.get("split") == "test"]


def load_ragtruth():
    """RAGTruth_ru -> пары в нашем формате. Только verified-спаны со score >= 0.75."""
    keep_stats = {"pairs_total": 0, "pairs_split": {}, "spans_total": 0, "spans_kept": 0,
                  "spans_dropped_unverified": 0, "spans_dropped_soft": 0, "pairs_kept": 0,
                  "pairs_dropped_no_span": 0, "pairs_dropped_overlap": 0}
    if not RAGT.is_file():
        return [], [], keep_stats
    rows = [json.loads(line) for line in RAGT.read_text(encoding="utf-8").splitlines() if line.strip()]
    train, held = [], []
    for row in rows:
        keep_stats["pairs_total"] += 1
        split = row.get("split") or "train"
        keep_stats["pairs_split"][split] = keep_stats["pairs_split"].get(split, 0) + 1
        spans = []
        for span in row.get("spans") or []:
            keep_stats["spans_total"] += 1
            if not span.get("verified") or span.get("start") is None:
                keep_stats["spans_dropped_unverified"] += 1
                continue
            if float(span.get("score") or 0.0) < SCORE_MIN:
                keep_stats["spans_dropped_soft"] += 1
                continue
            keep_stats["spans_kept"] += 1
            spans.append({"start": int(span["start"]), "end": int(span["end"]),
                          "type": span.get("label_type") or "risk",
                          "risk": float(span.get("score") or 1.0),
                          "meta": span.get("meta")})
        if not spans:
            keep_stats["pairs_dropped_no_span"] += 1
            continue
        keep_stats["pairs_kept"] += 1
        pair = {"pair_id": row["pair_id"], "query_text": "", "document_text": row["document_text"],
                "model_output": row["model_output"], "spans": spans, "clean": False,
                "source": f"ragtruth_ru:{row.get('task_type')}", "domain": row.get("source"),
                "split": "train" if split == "train" else "other"}
        (train if split == "train" else held).append(pair)
    return train, held, keep_stats


def load_new_data_v20():
    """Необязательный второй ресурс. В этом рабочем дереве его нет — возвращаем статус."""
    status = {"path": str(NEW_DATA.relative_to(ROOT)), "present": NEW_DATA.is_file()}
    if not status["present"]:
        status["note"] = ("файла нет ни в рабочем дереве, ни в истории git, ни одного упоминания "
                          "в коде/документах; ресурс не использован")
        return [], status
    rows = [json.loads(line) for line in NEW_DATA.read_text(encoding="utf-8").splitlines() if line.strip()]
    pairs = []
    for row in rows:
        spans = []
        for span in row.get("spans") or []:
            if span.get("start") is None or span.get("end") is None:
                continue
            spans.append({"start": int(span["start"]), "end": int(span["end"]),
                          "type": span.get("type") or "risk", "risk": float(span.get("risk") or 1.0)})
        pairs.append({"pair_id": f"v20-{row.get('pair_id')}", "query_text": row.get("query_text") or "",
                      "document_text": row.get("document_text") or "",
                      "model_output": row.get("model_output") or "", "spans": spans,
                      "clean": not spans, "source": "new_data_v20", "split": "train"})
    status.update({"pairs": len(pairs), "spans": sum(len(p["spans"]) for p in pairs)})
    return pairs, status


def drop_overlap(pairs, foreign_docs, name, stats):
    kept = [p for p in pairs if doc_key(p) not in foreign_docs]
    removed = len(pairs) - len(kept)
    stats[name] = {"pairs": len(pairs), "removed_doc_overlap": removed, "kept": len(kept)}
    return kept


def matrix_of(pairs, tables, name):
    """52 признака (37 + 15) и метки IoU >= 0.5 с gold-спанами."""
    matrix, _base37, labels, keys = Q.build(pairs, tables)
    labels = np.asarray(labels, dtype=np.int64)
    print(f"  {name}: пар {len(pairs)}, кандидатов {matrix.shape[0]}, положительных {int(labels.sum())}",
          flush=True)
    return matrix, labels, keys


def fit(matrix, labels):
    return Q.fit(matrix, labels, PARAMS)


def cell_of(pairs, tables, config, risk_key):
    picked = {t["pair_id"]: V.decode(t, config, risk_key, None) for t in tables}
    mine = my_metrics(pairs, picked)
    product = L.cell(product_metrics(pairs, lambda pair: picked[pair["pair_id"]]))
    agree = all(mine[k] == product[k] for k in ("span", "token", "pair", "fpr"))
    return {"independent": mine, "product": product, "metrics_agree": agree, "config": config}


def val_sweep(val_pairs, tables_val, prob, v11):
    """Пороги и вес смеси выбираются только на val."""
    Q.apply_scores(tables_val, keys_of(tables_val), prob, "risk_qa")
    single = T.sweep_best(val_pairs, tables_val, "risk_qa")
    blends = {}
    for weight in np.round(np.arange(0.0, 1.0001, 0.05), 2):
        Q.apply_scores(tables_val, keys_of(tables_val), (1 - weight) * v11 + weight * prob, "risk_mix")
        blends[float(weight)] = T.sweep_best(val_pairs, tables_val, "risk_mix")
    best_weight = max(blends, key=lambda w: (blends[w]["span"], -blends[w]["fpr"]))
    return single, best_weight, blends[best_weight]


def keys_of(tables):
    return [(t["pair_id"], row["start"], row["end"]) for t in tables for row in t["rows"]]


def v11_vector(tables, keys):
    lookup = {(t["pair_id"], row["start"], row["end"]): float(row["risk_cand"])
              for t in tables for row in t["rows"]}
    return np.asarray([lookup.get(key, 0.0) for key in keys], dtype=np.float64)


def evaluate_split(name, pairs, tables, matrix, prob, config, weight, v11, auc):
    Q.apply_scores(tables, keys_of(tables), prob, "risk_qa")
    out = {"pairs": len(pairs), "candidates": int(matrix.shape[0]), "auc": round(float(auc), 4),
           "single": cell_of(pairs, tables, config, "risk_qa")}
    Q.apply_scores(tables, keys_of(tables), (1 - weight) * v11 + weight * prob, "risk_mix")
    out["blend"] = cell_of(pairs, tables, config, "risk_mix")
    out["blend_weight"] = float(weight)
    print(f"  {name}: AUC {out['auc']}, single {out['single']['independent']}, "
          f"blend {out['blend']['independent']}", flush=True)
    return out


def oof(train_pairs, tables, matrix, labels, keys, doc_of, gold_ids, config, weight, folds=3):
    """Честный OOF: фолды по документам, модель не видит документ, на котором её оценивают."""
    docs = sorted({doc_of[key[0]] for key in keys})
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % folds for index, doc in enumerate(docs)}
    docs_row = np.asarray([doc_of[key[0]] for key in keys])
    cells_single, cells_blend, cells_gold_single, cells_gold_blend = [], [], [], []
    aucs, sizes, leak_free = [], [], True
    for fold in range(folds):
        held_docs = {doc for doc, index in fold_of.items() if index == fold}
        held = np.isin(docs_row, list(held_docs))
        train_pos, test_pos = np.where(~held)[0], np.where(held)[0]
        leak_free &= not (set(docs_row[train_pos]) & held_docs)
        model = fit(matrix[train_pos], labels[train_pos])
        prob = model.predict_proba(matrix[test_pos])[:, 1]
        keys_held = [keys[index] for index in test_pos]
        ids = {key[0] for key in keys_held}
        held_pairs = [pair for pair in train_pairs if pair["pair_id"] in ids]
        held_tables = S.build_tables(held_pairs, L.weights(),
                                     CACHE / f"oof_tables_{len(train_pairs)}_fold{fold}.json")
        Q.apply_scores(held_tables, keys_held, prob, "risk_qa")
        v11 = T.aligned_risk(held_tables,
                             [{"pair_id": key[0], "start": key[1], "end": key[2]} for key in keys_held],
                             "risk_cand")
        single = cell_of(held_pairs, held_tables, config, "risk_qa")["independent"]
        Q.apply_scores(held_tables, keys_held, (1 - weight) * v11 + weight * prob, "risk_mix")
        blend = cell_of(held_pairs, held_tables, config, "risk_mix")["independent"]
        cells_single.append(single)
        cells_blend.append(blend)
        gold_pairs = [pair for pair in held_pairs if pair["pair_id"] in gold_ids]
        gold_tables = [t for t in held_tables if t["pair_id"] in gold_ids]
        cells_gold_single.append(cell_of(gold_pairs, gold_tables, config, "risk_qa")["independent"])
        cells_gold_blend.append(cell_of(gold_pairs, gold_tables, config, "risk_mix")["independent"])
        aucs.append(float(roc_auc_score(labels[test_pos], prob)))
        sizes.append(len(held_pairs))
        print(f"  oof {fold}: merged {blend}, gold-часть {cells_gold_blend[-1]}, "
              f"AUC {aucs[-1]:.4f}, пар {len(held_pairs)}", flush=True)

    def mean(cells):
        return {key: round(float(np.mean([c[key] for c in cells])), 4)
                for key in ("span", "token", "pair", "fpr")}

    return {"fold_sizes": sizes, "fold_auc": [round(v, 4) for v in aucs],
            "merged_single": mean(cells_single), "merged_blend": mean(cells_blend),
            "gold_single": mean(cells_gold_single), "gold_blend": mean(cells_gold_blend),
            "folds_all_docs_excluded_from_train": bool(leak_free)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report-oof", default="artifacts/span_oof_v27.json")
    parser.add_argument("--report-data", default="artifacts/train_v27_data.json")
    parser.add_argument("--report-auc", default="artifacts/auc_v27.json")
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--skip-oof", action="store_true")
    parser.add_argument("--rag-limit", type=int, default=0,
                        help="ограничить число пар RAGTruth (дымовой прогон)")
    args = parser.parse_args(argv)
    started = time.perf_counter()
    CACHE.mkdir(parents=True, exist_ok=True)

    gold_train, val_pairs = load_gold()
    test_pairs = load_test()
    rag_train, rag_other, rag_stats = load_ragtruth()
    if args.rag_limit:
        rag_train, rag_other = rag_train[:args.rag_limit], rag_other[:args.rag_limit]
    new_pairs, new_status = load_new_data_v20()
    print(f"gold train {len(gold_train)}, val {len(val_pairs)}, test {len(test_pairs)}; "
          f"RAGTruth train {len(rag_train)} (спанов {sum(len(p['spans']) for p in rag_train)})",
          flush=True)

    foreign = {doc_key(p) for p in gold_train + val_pairs + test_pairs}
    foreign |= {doc_key(p) for p in read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))}
    overlap = {}
    rag_train = drop_overlap(rag_train, foreign, "ragtruth_train", overlap)
    rag_other = drop_overlap(rag_other, foreign, "ragtruth_other", overlap)
    new_pairs = drop_overlap(new_pairs, foreign, "new_data_v20", overlap)
    rag_stats["pairs_dropped_overlap"] = overlap["ragtruth_train"]["removed_doc_overlap"]

    train_pairs = gold_train + rag_train + new_pairs
    data_report = {
        "rule": "RAGTruth_ru: verified-спаны со score >= 0.75 и split=train; unverified и soft в обучение "
                "по координатам не идут; документы, пересекающиеся с gold/mFAVA/test, удалены",
        "ragtruth_ru": rag_stats,
        "ragtruth_ru_other_splits": {"pairs": len(rag_other),
                                     "note": "не использованы для обучения (нужны только для честности)"},
        "new_data_v20": new_status,
        "components": {
            "gold_train": {"pairs": len(gold_train),
                           "spans": sum(len(p.get("spans") or []) for p in gold_train),
                           "clean_pairs": sum(1 for p in gold_train if not p.get("spans"))},
            "ragtruth_train": {"pairs": len(rag_train),
                               "spans": sum(len(p["spans"]) for p in rag_train),
                               "clean_pairs": 0},
            "new_data_v20": {"pairs": len(new_pairs),
                             "spans": sum(len(p["spans"]) for p in new_pairs)},
        },
        "doc_overlap": overlap,
        "train_total": {"pairs": len(train_pairs),
                        "spans": sum(len(p.get("spans") or []) for p in train_pairs)},
        "val": {"pairs": len(val_pairs), "spans": sum(len(p.get("spans") or []) for p in val_pairs)},
        "test": {"pairs": len(test_pairs), "spans": sum(len(p.get("spans") or []) for p in test_pairs),
                 "used_for_training": False},
        "checksums": {"ragtruth_ru": sha(RAGT), "gold_v3": sha(GOLD), "gold": sha(GOLD_ALL)},
    }
    L.write_json(args.report_data, data_report)
    print("данные:", json.dumps(data_report["train_total"], ensure_ascii=False), flush=True)

    weights = L.weights()
    L.set_weights(weights)
    t0 = time.perf_counter()
    tables_train = S.build_tables(train_pairs, weights,
                                  CACHE / f"train_tables_{len(train_pairs)}.json")
    tables_val = S.build_tables(val_pairs, weights, CACHE / "val_tables.json")
    tables_test = S.build_tables(test_pairs, weights, CACHE / "test_tables.json")
    tables_gold = S.build_tables(gold_train, weights, CACHE / "gold_train_tables.json")
    features_seconds = round(time.perf_counter() - t0, 1)
    print(f"признаки: {features_seconds} c", flush=True)

    matrix_train, labels_train, keys_train = matrix_of(train_pairs, tables_train, "merged")
    matrix_val, labels_val, keys_val = matrix_of(val_pairs, tables_val, "val")
    matrix_test, labels_test, keys_test = matrix_of(test_pairs, tables_test, "test")
    matrix_gold, labels_gold, keys_gold = matrix_of(gold_train, tables_gold, "gold")

    by_id = {p["pair_id"]: p for p in train_pairs}
    doc_of = {key[0]: doc_key(by_id[key[0]]) for key in keys_train}
    docs_train = np.asarray([doc_of[key[0]] for key in keys_train])
    v11_val = v11_vector(tables_val, keys_val)
    v11_test = v11_vector(tables_test, keys_test)
    v11_gold = v11_vector(tables_gold, keys_gold)

    results = {}
    models = {}
    for name, matrix_fit, labels_fit in (("v27_merged", matrix_train, labels_train),
                                         ("control_v26", matrix_gold, labels_gold)):
        t_fit = time.perf_counter()
        model = fit(matrix_fit, labels_fit)
        fit_seconds = round(time.perf_counter() - t_fit, 1)
        models[name] = model
        prob_val = model.predict_proba(matrix_val)[:, 1]
        prob_test = model.predict_proba(matrix_test)[:, 1]
        auc_val = float(roc_auc_score(labels_val, prob_val))
        auc_test = float(roc_auc_score(labels_test, prob_test)) if len(set(labels_test)) > 1 else float("nan")
        single, weight, blend = val_sweep(val_pairs, tables_val, prob_val, v11_val)
        results[name] = {
            "fit_seconds": fit_seconds,
            "val": {"auc": round(auc_val, 4), "single": single, "blend": blend,
                    "blend_weight": float(weight)},
            "test": {"auc": round(auc_test, 4)},
        }
        results[name]["test"].update(
            evaluate_split("test", test_pairs, tables_test, matrix_test, prob_test,
                           single["config"], weight, v11_test, auc_test))
        print(f"  {name}: val AUC {auc_val:.4f} Span {single['span']} (blend {blend['span']}), "
              f"fit {fit_seconds} c", flush=True)

    oof_out = None
    if not args.skip_oof:
        t_oof = time.perf_counter()
        gold_ids = {p["pair_id"] for p in gold_train}
        oof_out = oof(train_pairs, tables_train, matrix_train, labels_train, keys_train, doc_of,
                      gold_ids, results["v27_merged"]["val"]["single"]["config"],
                      results["v27_merged"]["val"]["blend_weight"], folds=args.folds)
        oof_out["control_v26_reference"] = {"gold_blend_span": 0.3179,
                                           "note": "v26 OOF Span 0.3179 на gold-train, посчитан тем же "
                                                   "порядком фолдов на 549 парах"}
        oof_out["seconds"] = round(time.perf_counter() - t_oof, 1)
        print(f"  OOF: merged {oof_out['merged_blend']}, gold-часть {oof_out['gold_blend']}", flush=True)

    v27 = results["v27_merged"]
    contract = {key: v27["val"]["single"][key] for key in ("span", "token", "pair", "fpr")}
    contract_blend = {key: v27["val"]["blend"][key] for key in ("span", "token", "pair", "fpr")}
    test_cell = {key: v27["test"]["single"]["independent"][key] for key in ("span", "token", "pair", "fpr")}
    test_cell_blend = {key: v27["test"]["blend"]["independent"][key]
                       for key in ("span", "token", "pair", "fpr")}
    best_val = max((contract, contract_blend), key=lambda c: (c["span"], c["pair"]))
    guard_contract = all(best_val[k] >= 0.5 for k in ("span", "token", "pair")) and best_val["fpr"] <= 0.4
    oof_gold = max(oof_out["gold_single"]["span"], oof_out["gold_blend"]["span"]) if oof_out else None
    guard_oof = bool(oof_gold is not None and oof_gold >= 0.3179 + 0.02)

    auc_report = {
        "rule": "AUC и договорные метрики: пороги и вес смеси выбраны на val (FPR <= 0.40), test 301 "
                "прогнан один раз с зафиксированным конфигом, без подбора",
        "baseline_v26": {"val": {"auc": 0.7748, "span": 0.4248, "token": 0.6338, "pair": 0.5581,
                                 "fpr": 0.1538}, "oof_span_gold": 0.3179},
        "variants": {name: {"val": {"auc": row["val"]["auc"],
                                    "single": {k: row["val"]["single"][k]
                                               for k in ("span", "token", "pair", "fpr")},
                                    "blend": {k: row["val"]["blend"][k]
                                              for k in ("span", "token", "pair", "fpr")}},
                            "test": {"auc": row["test"]["auc"],
                                     "single": {k: row["test"]["single"]["independent"][k]
                                                for k in ("span", "token", "pair", "fpr")},
                                     "blend": {k: row["test"]["blend"]["independent"][k]
                                               for k in ("span", "token", "pair", "fpr")}}}
                    for name, row in results.items()},
        "delta_val_auc": round(v27["val"]["auc"] - results["control_v26"]["val"]["auc"], 4),
        "delta_val_span": round(v27["val"]["single"]["span"]
                                - results["control_v26"]["val"]["single"]["span"], 4),
        "control_reproduces_v26": {
            "span": results["control_v26"]["val"]["single"]["span"],
            "auc": results["control_v26"]["val"]["auc"],
            "matches_pinned": bool(abs(results["control_v26"]["val"]["single"]["span"] - 0.4248) < 1e-9
                                   and abs(results["control_v26"]["val"]["auc"] - 0.7748) < 1e-9),
        },
        "contract_metrics": {"val_single": contract, "val_blend": contract_blend,
                             "test_single": test_cell, "test_blend": test_cell_blend},
    }
    L.write_json(args.report_auc, auc_report)

    guard = {
        "span_val": best_val["span"], "token_val": best_val["token"], "pair_val": best_val["pair"],
        "fpr_val": best_val["fpr"],
        "span_test": test_cell["span"], "token_test": test_cell["token"],
        "pair_test": test_cell["pair"], "fpr_test": test_cell["fpr"],
        "oof_span_gold": oof_gold, "oof_span_gold_required": 0.3379,
        "contract_pass_val": guard_contract,
        "contract_pass_test": all(test_cell[k] >= 0.5 for k in ("span", "token", "pair"))
        and test_cell["fpr"] <= 0.4,
        "oof_pass": guard_oof,
        "pass": bool(guard_contract and guard_oof),
        "rule": "KEEP только если Span/Token/Pair >= 0.50 и FPR <= 0.40 на val и OOF Span >= 0.3379",
    }
    oof_report = {
        "rule": "v27: объединённые данные (gold train + RAGTruth_ru filtered), GBDT 52 признака; "
                "честный 3-fold OOF по документам; test 301 не использован ни при обучении, ни при выборе",
        "variants": results,
        "model_compare": {
            "v27_merged": {"val": auc_report["variants"]["v27_merged"]["val"],
                           "fit_seconds": results["v27_merged"]["fit_seconds"]},
            "control_v26": {"val": auc_report["variants"]["control_v26"]["val"],
                            "fit_seconds": results["control_v26"]["fit_seconds"]},
        },
        "oof": oof_out,
        "guard": guard,
        "runtime_seconds": round(time.perf_counter() - started, 1),
        "features_seconds": features_seconds,
    }
    L.write_json(args.report_oof, oof_report)
    print("итог:", json.dumps({"val_span": best_val["span"], "val_auc": v27["val"]["auc"],
                               "test_span": test_cell["span"], "oof_gold": oof_gold,
                               "guard_pass": guard["pass"]}, ensure_ascii=False), flush=True)
    return oof_report


if __name__ == "__main__":
    main()
