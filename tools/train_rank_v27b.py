"""V27b: объединить золото + RAGTruth_ru + new_data_v20 и попробовать закрыть договор.

Отличия от v27 (где второго ресурса не было):
  * new_data_v20 (12 188 пар / 16 653 спана) теперь в repo и в обучении — split=train (10 193 / 13 897);
  * у new_data_v20 есть query_text, поэтому 15 question-aware признаков получают настоящий сигнал
    (в v27 на RAGTruth_ru они были вырождены);
  * val для выбора порогов — наш val (150) + val нового ресурса (811), потому что пороги на 150 парах
    шумные; метрики показываются раздельно и вместе, контроль v26 считается на тех же популяциях;
  * test 301 — один замер для выбранного варианта, test нового ресурса (1 184 пары) не используется.

Выход: artifacts/span_oof_v27b.json, artifacts/train_v27b_data.json, artifacts/auc_v27b.json.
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

import cand_train_v25 as T
import question_aware_v26 as Q
import sweep_v16 as S
import v11_lab as L
import train_rank_v27 as R

CACHE = ROOT / "artifacts/cache_v27b"
NEW = ROOT / "artifacts/new_data_v20/data.jsonl"
PARAMS = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 6, "min_samples_leaf": 12}


def load_new(split):
    pairs = []
    for line in NEW.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if (row.get("split") or "") != split:
            continue
        spans = [{"start": int(s["start"]), "end": int(s["end"]), "type": s.get("type") or "risk",
                  "risk": float(s.get("risk") or 1.0)}
                 for s in row.get("spans") or [] if s.get("start") is not None]
        pairs.append({"pair_id": row["pair_id"], "query_text": row.get("query_text") or "",
                      "document_text": row.get("document_text") or "",
                      "model_output": row.get("model_output") or "", "spans": spans,
                      "clean": not spans, "source": f"new_data_v20:{row.get('source')}",
                      "domain": row.get("domain"), "split": split})
    return pairs


def sw(keys, gold_ids, factor):
    if factor == 1:
        return None
    return np.asarray([float(factor) if key[0] in gold_ids else 1.0 for key in keys])


def fit(matrix, labels, params, weight=None):
    model = Q.fit(matrix, labels, params)
    if weight is not None:
        model.fit(matrix, labels, sample_weight=weight)
    return model


def eval_cell(pairs, tables, prob, config, risk_key="risk_qa"):
    Q.apply_scores(tables, R.keys_of(tables), prob, risk_key)
    return R.cell_of(pairs, tables, config, risk_key)["independent"]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--skip-oof", action="store_true")
    parser.add_argument("--limit-new", type=int, default=0, help="дымовой прогон: ограничить new_data_v20")
    args = parser.parse_args(argv)
    started = time.perf_counter()
    CACHE.mkdir(parents=True, exist_ok=True)

    gold_train, val_gold = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, rag_stats = R.load_ragtruth()
    nd_train, nd_val = load_new("train"), load_new("val")
    if args.limit_new:
        nd_train, nd_val = nd_train[:args.limit_new], nd_val[:max(args.limit_new // 10, 20)]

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
    print(f"train {len(train_pairs)} (gold {len(gold_train)}, ragtruth {len(rag_train)}, "
          f"new_v20 {len(nd_train)}); val {len(val_pairs)} (gold {len(val_gold)}, new {len(nd_val)}); "
          f"test {len(test_pairs)}", flush=True)

    t0 = time.perf_counter()
    tables = {
        "train": S.build_tables(train_pairs, L.weights(), CACHE / f"train_tables_{len(train_pairs)}.json"),
        "val": S.build_tables(val_pairs, L.weights(), CACHE / f"val_tables_{len(val_pairs)}.json"),
        "test": S.build_tables(test_pairs, L.weights(), CACHE / "test_tables.json"),
        "gold": S.build_tables(gold_train, L.weights(), CACHE / "gold_train_tables.json"),
    }
    features_seconds = round(time.perf_counter() - t0, 1)
    print(f"признаки: {features_seconds} c", flush=True)

    m_train, _, y_train, k_train = Q.build(train_pairs, tables["train"])
    m_val, _, y_val, k_val = Q.build(val_pairs, tables["val"])
    m_test, _, y_test, k_test = Q.build(test_pairs, tables["test"])
    m_gold, _, y_gold, k_gold = Q.build(gold_train, tables["gold"])
    print(f"кандидатов: train {m_train.shape[0]} (+{int(y_train.sum())}), val {m_val.shape[0]} "
          f"(+{int(y_val.sum())}), test {m_test.shape[0]} (+{int(y_test.sum())})", flush=True)

    data_report = {
        "rule": ("train = золото + RAGTruth_ru (verified, score >= 0.75, split=train) + new_data_v20 "
                 "(split=train); пороги и веса выбираются на val = наш val + val new_data_v20; "
                 "test 301 и test new_data_v20 в обучении и выборе не участвуют"),
        "components": {
            "gold_train": {"pairs": len(gold_train),
                           "spans": sum(len(p.get("spans") or []) for p in gold_train)},
            "ragtruth_ru_train": {"pairs": len(rag_train), "spans": sum(len(p["spans"]) for p in rag_train),
                                  "filter": rag_stats},
            "new_data_v20_train": {"pairs": len(nd_train), "spans": sum(len(p["spans"]) for p in nd_train)},
        },
        "train_total": {"pairs": len(train_pairs),
                        "spans": sum(len(p.get("spans") or []) for p in train_pairs),
                        "candidates": int(m_train.shape[0]), "positives": int(y_train.sum())},
        "val": {"pairs": len(val_pairs), "gold_part": len(val_gold), "new_part": len(nd_val),
                "spans": sum(len(p.get("spans") or []) for p in val_pairs),
                "candidates": int(m_val.shape[0])},
        "test": {"pairs": len(test_pairs), "spans": sum(len(p.get("spans") or []) for p in test_pairs),
                 "candidates": int(m_test.shape[0]), "used_for_training": False},
        "checksums": {"new_data_v20": hashlib.sha256(NEW.read_bytes()).hexdigest(),
                      "ragtruth_ru": hashlib.sha256(R.RAGT.read_bytes()).hexdigest(),
                      "gold_v3": hashlib.sha256(R.GOLD.read_bytes()).hexdigest()},
        "features_seconds": features_seconds,
    }
    L.write_json("artifacts/train_v27b_data.json", data_report)

    control = fit(m_gold, y_gold, PARAMS)
    p_ctrl_val = control.predict_proba(m_val)[:, 1]
    p_ctrl_test = control.predict_proba(m_test)[:, 1]
    auc_ctrl_val = float(roc_auc_score(y_val, p_ctrl_val))
    print(f"контроль v26 на объединённом val: AUC {auc_ctrl_val:.4f}", flush=True)

    rows = []
    for factor in (1, 3, 10):
        t1 = time.perf_counter()
        model = fit(m_train, y_train, PARAMS, sw(k_train, gold_ids, factor))
        p_val = model.predict_proba(m_val)[:, 1]
        alphas = np.round(np.arange(0.0, 1.0001, 0.05), 2)
        aucs = {float(a): float(roc_auc_score(y_val, (1 - a) * p_ctrl_val + a * p_val)) for a in alphas}
        alpha = max(aucs, key=aucs.get)
        prob = (1 - alpha) * p_ctrl_val + alpha * p_val
        Q.apply_scores(tables["val"], R.keys_of(tables["val"]), prob, "risk_qa")
        sweep = T.sweep_best(val_pairs, tables["val"], "risk_qa")
        row = {"gold_weight": factor, "alpha": float(alpha), "auc_model": round(float(roc_auc_score(y_val, p_val)), 4),
               "auc_mix": round(aucs[alpha], 4),
               "span": sweep["span"], "token": sweep["token"], "pair": sweep["pair"], "fpr": sweep["fpr"],
               "config": sweep["config"], "seconds": round(time.perf_counter() - t1, 1)}
        rows.append(row)
        print(f"  w{factor}: AUC {row['auc_model']} mix {row['auc_mix']} -> span {row['span']} "
              f"token {row['token']} pair {row['pair']} fpr {row['fpr']} (alpha {alpha})", flush=True)

    rows.sort(key=lambda row: (row["span"], row["pair"]), reverse=True)
    chosen = rows[0]
    print("  выбран:", json.dumps({k: chosen[k] for k in ("gold_weight", "alpha", "span", "pair", "fpr")},
                                  ensure_ascii=False), flush=True)

    model = fit(m_train, y_train, PARAMS, sw(k_train, gold_ids, chosen["gold_weight"]))
    p_val = model.predict_proba(m_val)[:, 1]
    p_test = model.predict_proba(m_test)[:, 1]
    mix_val = (1 - chosen["alpha"]) * p_ctrl_val + chosen["alpha"] * p_val
    mix_test = (1 - chosen["alpha"]) * p_ctrl_test + chosen["alpha"] * p_test
    config = chosen["config"]

    val_tables = tables["val"]
    Q.apply_scores(val_tables, R.keys_of(val_tables), mix_val, "risk_qa")
    Q.apply_scores(val_tables, R.keys_of(val_tables), p_ctrl_val, "risk_ctrl")
    gold_val_pairs = [p for p in val_pairs if p["pair_id"] in gold_val_ids]
    gold_val_tables = [t for t in val_tables if t["pair_id"] in gold_val_ids]
    nd_val_pairs = [p for p in val_pairs if p["pair_id"] in nd_val_ids]
    nd_val_tables = [t for t in val_tables if t["pair_id"] in nd_val_ids]

    def cells(pairs, tabs, risk):
        return R.cell_of(pairs, tabs, config, risk)["independent"]

    val_faces = {
        "v27b": {"gold_val": cells(gold_val_pairs, gold_val_tables, "risk_qa"),
                 "new_val": cells(nd_val_pairs, nd_val_tables, "risk_qa"),
                 "combined": cells(val_pairs, val_tables, "risk_qa")},
        "control_v26": {"gold_val": cells(gold_val_pairs, gold_val_tables, "risk_ctrl"),
                        "new_val": cells(nd_val_pairs, nd_val_tables, "risk_ctrl"),
                        "combined": cells(val_pairs, val_tables, "risk_ctrl")},
    }
    auc_faces = {"v27b": {"combined": round(float(roc_auc_score(y_val, mix_val)), 4)},
                 "control_v26": {"combined": round(auc_ctrl_val, 4)}}
    for name, pairs, tabs, prob in (("gold_val", gold_val_pairs, gold_val_tables, mix_val),
                                    ("new_val", nd_val_pairs, nd_val_tables, mix_val)):
        ids = {p["pair_id"] for p in pairs}
        mask = np.asarray([key[0] in ids for key in k_val])
        if mask.any() and len(set(y_val[mask])) > 1:
            auc_faces["v27b"][name] = round(float(roc_auc_score(y_val[mask], mix_val[mask])), 4)
            auc_faces["control_v26"][name] = round(float(roc_auc_score(y_val[mask], p_ctrl_val[mask])), 4)

    test_tables = tables["test"]
    test_cell = R.evaluate_split("test", test_pairs, test_tables, m_test, mix_test, config, 0.0,
                                 R.v11_vector(test_tables, R.keys_of(test_tables)),
                                 float(roc_auc_score(y_test, mix_test)))
    ctrl_test_cell = R.evaluate_split("test", test_pairs, test_tables, m_test, p_ctrl_test, config, 0.0,
                                      R.v11_vector(test_tables, R.keys_of(test_tables)),
                                      float(roc_auc_score(y_test, p_ctrl_test)))

    oof = None
    if not args.skip_oof:
        oof = run_oof(train_pairs, tables["train"], m_train, y_train, k_train, m_gold, y_gold, k_gold,
                      gold_ids, config, chosen, args.folds)

    contract = val_faces["v27b"]["gold_val"]
    contract_combined = val_faces["v27b"]["combined"]
    test_contract = {k: test_cell["single"]["independent"][k] for k in ("span", "token", "pair", "fpr")}
    oof_gold = oof["gold_span"] if oof else None
    guard = {
        "val_gold": contract, "val_combined": contract_combined, "test": test_contract,
        "oof_gold_span": oof_gold, "oof_required": 0.3379,
        "span_pass_val": bool(contract["span"] >= 0.5),
        "token_pass_val": bool(contract["token"] >= 0.5),
        "pair_pass_val": bool(contract["pair"] >= 0.5),
        "fpr_pass_val": bool(contract["fpr"] <= 0.4),
        "span_pass_combined": bool(contract_combined["span"] >= 0.5),
        "span_pass_test": bool(test_contract["span"] >= 0.5),
        "oof_pass": bool(oof_gold is not None and oof_gold >= 0.3379),
        "pass": bool(all(contract[k] >= 0.5 for k in ("span", "token", "pair")) and contract["fpr"] <= 0.4
                     and oof_gold is not None and oof_gold >= 0.3379),
    }

    auc_report = {
        "rule": "AUC и договор: пороги/веса — на val (наш val + val new_data_v20), test 301 — один замер",
        "baseline_v26_pinned": {"val_gold": {"auc": 0.7748, "span": 0.4248, "token": 0.6338, "pair": 0.5581,
                                             "fpr": 0.1538}, "oof_gold_span": 0.3179},
        "control_v26_recomputed": {"val": val_faces["control_v26"], "auc": auc_faces["control_v26"],
                                   "test": {k: ctrl_test_cell["single"]["independent"][k]
                                            for k in ("span", "token", "pair", "fpr")},
                                   "test_auc": ctrl_test_cell["auc"]},
        "v27b": {"val": val_faces["v27b"], "auc": auc_faces["v27b"],
                 "test": test_contract, "test_auc": test_cell["auc"]},
        "delta_vs_v26": {
            "val_gold_span": round(contract["span"] - 0.4248, 4),
            "val_gold_token": round(contract["token"] - 0.6338, 4),
            "val_gold_pair": round(contract["pair"] - 0.5581, 4),
            "val_gold_fpr": round(contract["fpr"] - 0.1538, 4),
            "val_gold_auc": round(auc_faces["v27b"].get("gold_val", 0.0) - 0.7748, 4),
            "oof_gold_span": round((oof_gold or 0.0) - 0.3179, 4),
        },
        "grid": rows,
    }
    L.write_json("artifacts/auc_v27b.json", auc_report)

    oof_report = {
        "rule": ("v27b: золото + RAGTruth_ru (verified >= 0.75, split=train) + new_data_v20 (split=train) — "
                 "GBDT 52 признака (37 v11 + 15 question-aware), выбранный вариант — смесь с моделью v26; "
                 "пороги на val, test 301 один замер, OOF — 3 фолда по документам"),
        "chosen": {k: chosen[k] for k in ("gold_weight", "alpha", "span", "token", "pair", "fpr", "config")},
        "val": val_faces, "auc": auc_faces, "test": test_contract, "test_auc": test_cell["auc"],
        "control_test": {k: ctrl_test_cell["single"]["independent"][k] for k in ("span", "token", "pair", "fpr")},
        "oof": oof, "guard": guard, "data": data_report,
        "runtime_seconds": round(time.perf_counter() - started, 1), "features_seconds": features_seconds,
    }
    L.write_json("artifacts/span_oof_v27b.json", oof_report)
    print("итог:", json.dumps({"val_gold": contract, "val_combined": contract_combined,
                               "test": test_contract, "oof": oof_gold,
                               "guard": guard["pass"]}, ensure_ascii=False), flush=True)
    return oof_report


def run_oof(train_pairs, tables_train, m_train, y_train, k_train, m_gold, y_gold, k_gold, gold_ids,
            config, chosen, folds):
    by_id = {p["pair_id"]: p for p in train_pairs}
    doc_of = {key[0]: R.doc_key(by_id[key[0]]) for key in k_train}
    rag_doc = {key[0]: R.doc_key(by_id[key[0]]) for key in k_train}
    docs = sorted(set(doc_of.values()))
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % folds for index, doc in enumerate(docs)}
    docs_row = np.asarray([doc_of[key[0]] for key in k_train])
    cells_gold, cells_all, aucs, sizes, leak_free = [], [], [], [], True
    for fold in range(folds):
        held_docs = {doc for doc, index in fold_of.items() if index == fold}
        held = np.isin(docs_row, list(held_docs))
        train_pos, test_pos = np.where(~held)[0], np.where(held)[0]
        leak_free &= not (set(docs_row[train_pos]) & held_docs)
        weight = sw([k_train[i] for i in train_pos], gold_ids, chosen["gold_weight"])
        model = fit(m_train[train_pos], y_train[train_pos], PARAMS, weight)
        p_held = model.predict_proba(m_train[test_pos])[:, 1]
        gold_held = np.asarray([rag_doc[key[0]] in held_docs for key in k_gold])
        model_gold = fit(m_gold[~gold_held], y_gold[~gold_held], PARAMS)
        p_ctrl = model_gold.predict_proba(m_train[test_pos])[:, 1]
        mix = (1 - chosen["alpha"]) * p_ctrl + chosen["alpha"] * p_held
        keys_held = [k_train[i] for i in test_pos]
        ids = {key[0] for key in keys_held}
        held_pairs = [p for p in train_pairs if p["pair_id"] in ids]
        # таблицы кандидатов уже посчитаны для всего train — берём подмножество, без пересчёта
        held_tables = [table for table in tables_train if table["pair_id"] in ids]
        Q.apply_scores(held_tables, keys_held, mix, "risk_qa")
        all_cell = R.cell_of(held_pairs, held_tables, config, "risk_qa")["independent"]
        gold_pairs = [p for p in held_pairs if p["pair_id"] in gold_ids]
        gold_tables = [t for t in held_tables if t["pair_id"] in gold_ids]
        gold_cell = R.cell_of(gold_pairs, gold_tables, config, "risk_qa")["independent"]
        cells_all.append(all_cell)
        cells_gold.append(gold_cell)
        aucs.append(float(roc_auc_score(y_train[test_pos], mix)))
        sizes.append(len(held_pairs))
        print(f"  oof {fold}: gold {gold_cell['span']}, all {all_cell['span']}, AUC {aucs[-1]:.4f}, "
              f"пар {len(held_pairs)}", flush=True)

    def mean(cells):
        return {key: round(float(np.mean([c[key] for c in cells])), 4) for key in ("span", "token", "pair", "fpr")}

    return {"fold_sizes": sizes, "fold_auc": [round(a, 4) for a in aucs],
            "gold": mean(cells_gold), "all": mean(cells_all),
            "gold_span": mean(cells_gold)["span"],
            "folds_all_docs_excluded_from_train": bool(leak_free),
            "control_reference_oof_gold_span": 0.3179}


if __name__ == "__main__":
    main()
