"""V27: подбор гиперпараметров и смеси на val, один замер на test 301, честный OOF выбранного.

Правило прежнее: всё, что выбирается, выбирается на val (150 пар, бюджет FPR <= 0.40); test 301
трогается один раз — для уже выбранного варианта; OOF — 3 фолда по документам, модель фолда не
видит ни одной пары документа, на котором её оценивают.

Выход: artifacts/sweep_v27.json, artifacts/span_oof_v27.json, artifacts/auc_v27.json.
"""
import argparse
import itertools
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.metrics import roc_auc_score

import question_aware_v26 as Q
import cand_train_v25 as T
import sweep_v16 as S
import v11_lab as L
import train_rank_v27 as R
import variants_v27 as VA

CACHE = ROOT / "artifacts/cache_v27"
GRID = [{"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12},
        {"max_iter": 250, "learning_rate": 0.06, "max_depth": 6, "min_samples_leaf": 12},
        {"max_iter": 400, "learning_rate": 0.03, "max_depth": 6, "min_samples_leaf": 8},
        {"max_iter": 160, "learning_rate": 0.10, "max_depth": 3, "min_samples_leaf": 20}]
WEIGHTS = (1, 3, 10)


def load_everything():
    gold_train, val_pairs = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, rag_stats = R.load_ragtruth()
    foreign = {R.doc_key(p) for p in gold_train + val_pairs + test_pairs}
    foreign |= {R.doc_key(p) for p in R.read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    train_pairs = gold_train + rag_train
    tables = {"train": S.build_tables(train_pairs, L.weights(), CACHE / f"train_tables_{len(train_pairs)}.json"),
              "val": S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json"),
              "test": S.build_tables(test_pairs, L.weights(), CACHE / "test_tables.json"),
              "gold": S.build_tables(gold_train, L.weights(), CACHE / "gold_train_tables.json")}
    data = {"train": Q.build(train_pairs, tables["train"]), "val": Q.build(val_pairs, tables["val"]),
            "test": Q.build(test_pairs, tables["test"]), "gold": Q.build(gold_train, tables["gold"])}
    return {"gold_train": gold_train, "val": val_pairs, "test": test_pairs, "rag_train": rag_train,
            "train": train_pairs, "tables": tables, "data": data, "rag_stats": rag_stats}


def sw(keys, gold_ids, factor):
    if factor == 1:
        return None
    return np.asarray([float(factor) if key[0] in gold_ids else 1.0 for key in keys])


def fit(matrix, labels, params, sample_weight=None):
    model = Q.fit(matrix, labels, params)
    if sample_weight is not None:
        model.fit(matrix, labels, sample_weight=sample_weight)
    return model


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/sweep_v27.json")
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    ctx = load_everything()
    m_train, _, y_train, k_train = ctx["data"]["train"]
    m_val, _, y_val, k_val = ctx["data"]["val"]
    m_test, _, y_test, k_test = ctx["data"]["test"]
    m_gold, _, y_gold, k_gold = ctx["data"]["gold"]
    gold_ids = {p["pair_id"] for p in ctx["gold_train"]}
    tables_val = ctx["tables"]["val"]
    v11_val = R.v11_vector(tables_val, R.keys_of(tables_val))
    print(f"данные: train {len(ctx['train'])} (ragtruth {len(ctx['rag_train'])}), "
          f"val {len(ctx['val'])}, test {len(ctx['test'])}", flush=True)

    # контроль v26 = модель только на золоте (параметры v26)
    control = fit(m_gold, y_gold, GRID[0])
    p_ctrl_val = control.predict_proba(m_val)[:, 1]
    p_ctrl_test = control.predict_proba(m_test)[:, 1]
    auc_ctrl = float(roc_auc_score(y_val, p_ctrl_val))

    rows = []
    for params, factor in itertools.product(GRID, WEIGHTS):
        t0 = time.perf_counter()
        model = fit(m_train, y_train, params, sw(k_train, gold_ids, factor))
        p_val = model.predict_proba(m_val)[:, 1]
        auc_val = float(roc_auc_score(y_val, p_val))
        alphas = np.round(np.arange(0.0, 1.0001, 0.05), 2)
        aucs = {float(a): float(roc_auc_score(y_val, (1 - a) * p_ctrl_val + a * p_val)) for a in alphas}
        alpha = max(aucs, key=aucs.get)
        prob = (1 - alpha) * p_ctrl_val + alpha * p_val
        Q.apply_scores(tables_val, R.keys_of(tables_val), prob, "risk_qa")
        sweep = T.sweep_best(ctx["val"], tables_val, "risk_qa")
        single = {k: sweep[k] for k in ("span", "token", "pair", "fpr")}
        row = {"params": params, "gold_weight": factor, "auc_val": round(auc_val, 4),
               "best": {"alpha": float(alpha), "kind": "single", **single,
                        "config": sweep["config"], "blend_weight": 0.0},
               "auc_mix": round(aucs[alpha], 4),
               "seconds": round(time.perf_counter() - t0, 1)}
        rows.append(row)
        print(f"  {params['max_iter']}/{params['learning_rate']}/{params['max_depth']} w{factor}: "
              f"AUC {row['auc_val']} mix {row['auc_mix']} -> span {single['span']} pair {single['pair']} "
              f"fpr {single['fpr']} (alpha {alpha}, {row['seconds']} c)", flush=True)

    rows.sort(key=lambda row: (row["best"]["span"], row["best"]["pair"]), reverse=True)
    chosen = rows[0]
    print("  выбран:", json.dumps({"params": chosen["params"], "gold_weight": chosen["gold_weight"],
                                   "best": chosen["best"]}, ensure_ascii=False), flush=True)

    # единственный замер на test 301
    model = fit(m_train, y_train, chosen["params"], sw(k_train, gold_ids, chosen["gold_weight"]))
    p_val = model.predict_proba(m_val)[:, 1]
    p_test = model.predict_proba(m_test)[:, 1]
    alpha = chosen["best"]["alpha"]
    mix_val = (1 - alpha) * p_ctrl_val + alpha * p_val
    mix_test = (1 - alpha) * p_ctrl_test + alpha * p_test
    kind = chosen["best"]["kind"]
    config = chosen["best"]["config"]
    test_cell = R.evaluate_split("test", ctx["test"], ctx["tables"]["test"], m_test, mix_test,
                                 config, 0.0,
                                 R.v11_vector(ctx["tables"]["test"], R.keys_of(ctx["tables"]["test"])),
                                 float(roc_auc_score(y_test, mix_test)))
    control_test = R.evaluate_split("test", ctx["test"], ctx["tables"]["test"], m_test, p_ctrl_test,
                                    config, 0.0,
                                    R.v11_vector(ctx["tables"]["test"], R.keys_of(ctx["tables"]["test"])),
                                    float(roc_auc_score(y_test, p_ctrl_test)))

    # OOF выбранного варианта: 3 фолда по документам
    doc_of = {key[0]: R.doc_key(next(p for p in ctx["train"] if p["pair_id"] == key[0]))
              for key in k_train}
    docs = sorted(set(doc_of.values()))
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
    docs_row = np.asarray([doc_of[key[0]] for key in k_train])
    doc_gold = {pair["pair_id"]: R.doc_key(pair) for pair in ctx["gold_train"]}
    oof_merged, oof_gold, aucs, sizes, leak_free = [], [], [], [], True
    for fold in range(args.folds):
        held_docs = {doc for doc, index in fold_of.items() if index == fold}
        held = np.isin(docs_row, list(held_docs))
        train_pos, test_pos = np.where(~held)[0], np.where(held)[0]
        leak_free &= not (set(docs_row[train_pos]) & held_docs)
        # фолдовая модель: объединение без документов фолда, золотые пары с весом
        w_fold = sw([k_train[index] for index in train_pos], gold_ids, chosen["gold_weight"])
        model_fold = fit(m_train[train_pos], y_train[train_pos], chosen["params"], w_fold)
        p_held = model_fold.predict_proba(m_train[test_pos])[:, 1]
        # контрольная часть смеси: модель только на золоте, тоже без документов фолда
        held_gold = np.asarray([doc_gold[key[0]] in held_docs for key in k_gold])
        model_gold_fold = fit(m_gold[~held_gold], y_gold[~held_gold], GRID[0])
        p_ctrl_held = model_gold_fold.predict_proba(m_train[test_pos])[:, 1]
        mix_held = (1 - alpha) * p_ctrl_held + alpha * p_held
        keys_held = [k_train[index] for index in test_pos]
        ids = {key[0] for key in keys_held}
        held_pairs = [pair for pair in ctx["train"] if pair["pair_id"] in ids]
        held_tables = S.build_tables(held_pairs, L.weights(),
                                     CACHE / f"oof_tables_{len(ctx['train'])}_fold{fold}.json")
        Q.apply_scores(held_tables, keys_held, mix_held, "risk_qa")
        merged_cell = R.cell_of(held_pairs, held_tables, config, "risk_qa")["independent"]
        gold_pairs = [pair for pair in held_pairs if pair["pair_id"] in gold_ids]
        gold_tables = [table for table in held_tables if table["pair_id"] in gold_ids]
        gold_cell = R.cell_of(gold_pairs, gold_tables, config, "risk_qa")["independent"]
        oof_merged.append(merged_cell)
        oof_gold.append(gold_cell)
        aucs.append(float(roc_auc_score(y_train[test_pos], mix_held)))
        sizes.append(len(held_pairs))
        print(f"  oof {fold}: merged {merged_cell['span']}, gold {gold_cell['span']}, "
              f"AUC {aucs[-1]:.4f}, пар {len(held_pairs)}", flush=True)

    def mean(cells):
        return {key: round(float(np.mean([c[key] for c in cells])), 4)
                for key in ("span", "token", "pair", "fpr")}

    chosen_val = chosen["best"]
    contract_val = {k: chosen_val[k] for k in ("span", "token", "pair", "fpr")}
    contract_test = test_cell["single"]["independent"]
    guard = {
        "val": contract_val, "test": {k: contract_test[k] for k in ("span", "token", "pair", "fpr")},
        "oof_gold": mean(oof_gold), "oof_merged": mean(oof_merged),
        "pass_span": bool(contract_val["span"] >= 0.5),
        "pass_token": bool(contract_val["token"] >= 0.5),
        "pass_pair": bool(contract_val["pair"] >= 0.5),
        "pass_fpr": bool(contract_val["fpr"] <= 0.40),
        "pass_oof": bool(mean(oof_gold)["span"] >= 0.3179 + 0.02),
        "pass": bool(all(contract_val[k] >= 0.5 for k in ("span", "token", "pair"))
                     and contract_val["fpr"] <= 0.40 and mean(oof_gold)["span"] >= 0.3379),
    }
    report = {
        "rule": ("выбор гиперпараметров и веса золотых пар — по val (FPR <= 0.40), test 301 — один раз "
                 "для выбранного варианта, OOF — 3 фолда по документам"),
        "control_v26": {"val_auc": round(auc_ctrl, 4), "test": control_test},
        "grid": rows,
        "chosen": {"params": chosen["params"], "gold_weight": chosen["gold_weight"],
                   "alpha": alpha, "kind": kind, "config": config,
                   "blend_weight": chosen["best"]["blend_weight"]},
        "chosen_val": contract_val,
        "chosen_test": test_cell,
        "oof": {"fold_sizes": sizes, "fold_auc": [round(a, 4) for a in aucs],
                "merged": mean(oof_merged), "gold": mean(oof_gold),
                "folds_all_docs_excluded_from_train": bool(leak_free)},
        "guard": guard,
        "seconds": round(time.perf_counter() - started, 1),
    }
    L.write_json(args.report, report)

    auc_report = {
        "rule": "AUC и договор: пороги/вес/гиперпараметры выбраны на val, test 301 — один замер",
        "baseline_v26": {"val_auc": 0.7748, "val": {"span": 0.4248, "token": 0.6338, "pair": 0.5581,
                                                    "fpr": 0.1538}, "oof_gold_span": 0.3179},
        "control_v26": {"val_auc": round(auc_ctrl, 4),
                        "test": {k: control_test["single"]["independent"][k]
                                 for k in ("span", "token", "pair", "fpr")},
                        "test_auc": control_test["auc"]},
        "v27": {"val_auc": round(float(roc_auc_score(y_val, mix_val)), 4), "val": contract_val,
                "test": {k: contract_test[k] for k in ("span", "token", "pair", "fpr")},
                "test_auc": test_cell["auc"]},
        "delta": {"val_auc": round(float(roc_auc_score(y_val, mix_val)) - auc_ctrl, 4),
                  "val_span": round(contract_val["span"] - 0.4248, 4),
                  "val_token": round(contract_val["token"] - 0.6338, 4),
                  "val_pair": round(contract_val["pair"] - 0.5581, 4),
                  "val_fpr": round(contract_val["fpr"] - 0.1538, 4),
                  "oof_gold_span": round(mean(oof_gold)["span"] - 0.3179, 4)},
    }
    L.write_json("artifacts/auc_v27.json", auc_report)
    oof_report = {
        "rule": ("v27: gold train + RAGTruth_ru (verified, score >= 0.75, split=train) — GBDT 52 признака; "
                 "выбранный вариант — смесь модели v26 и объединённой; честный 3-fold OOF по документам; "
                 "test 301 не использован ни при обучении, ни при выборе"),
        "chosen": report["chosen"],
        "val": contract_val,
        "test": report["chosen_test"],
        "oof": report["oof"],
        "guard": guard,
        "runtime_seconds": report["seconds"],
        "note_new_data_v20": "ресурса нет в рабочем дереве — обучение без него (см. train_v27_data.json)",
    }
    L.write_json("artifacts/span_oof_v27.json", oof_report)
    print("guard:", json.dumps(guard, ensure_ascii=False), flush=True)
    return report


def T_aligned(tables, keys):
    import cand_train_v25 as T
    return T.aligned_risk(tables, [{"pair_id": key[0], "start": key[1], "end": key[2]}
                                   for key in keys], "risk_cand")


if __name__ == "__main__":
    main()
