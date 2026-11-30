"""V28: обучение CE по эпохам с выбором эпохи на val, декод, blend с v26 GBDT, test 301, OOF.

Правила честности:
  * эпоха, вес смеси и пороги выбираются только на нашем val 150 (FPR <= 0.40);
  * test 301 — один замер для выбранной конфигурации;
  * OOF — 3 фолда по документам, CE и GBDT переобучаются внутри фолда (held-документы не видны).

Выход: artifacts/ce_train_v28.json, artifacts/span_oof_v28.json, artifacts/auc_v28.json.
"""
import argparse
import gc
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import torch
from sklearn.metrics import roc_auc_score

import cand_train_v25 as T
import fpr_sweep_v23 as V
import question_aware_v26 as Q
import sweep_v16 as S
import train_rank_v27 as R
import train_rank_v27b as B
import ce_train_v28 as C
from spanver.evaluate import iou

CACHE = ROOT / "artifacts/cache_v28"
TABLES = ROOT / "artifacts/cache_v27b/train_tables_16643.json"
MAX_EPOCHS = 6
SAMPLE_PATH = [CACHE / "sample.json"]


def rows_for(pairs, tables_by_id, only_positives=False):
    rows = []
    for pair in pairs:
        table = tables_by_id.get(pair["pair_id"])
        gold = pair.get("spans") or []
        if not table:
            continue
        for row in table["rows"]:
            best = max((iou(row["start"], row["end"], s["start"], s["end"]) for s in gold), default=0.0)
            label = 1 if best >= 0.5 else 0
            if only_positives and not label:
                continue
            rows.append({"pair_id": pair["pair_id"], "start": row["start"], "end": row["end"],
                         "label": label, "text": row["text"], "question": pair.get("query_text") or "",
                         "window": C.window_for(pair, row)})
    return rows


def apply_scores(tables, scores, risk_key):
    cursor = 0
    for table in tables:
        for row in table["rows"]:
            row[risk_key] = float(scores[cursor])
            cursor += 1


def vector(tables, key):
    return np.asarray([row[key] for table in tables for row in table["rows"]], dtype=np.float64)


def sweep_gold(gold_pairs, gold_tables):
    from fpr_sweep_v23 import build_orders, configs, fast_stats
    orders = build_orders(gold_tables, "risk_ce")
    best = None
    for config in configs():
        stats = fast_stats(gold_pairs, orders, config)
        if stats["fpr"] <= 0.40 and (best is None or (stats["span"], stats["pair"]) > (best["span"], best["pair"])):
            best = {**stats, "config": config}
    return best


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=MAX_EPOCHS)
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--skip-oof", action="store_true")
    parser.add_argument("--oof-pairs", type=int, default=1200)
    parser.add_argument("--oof-epochs", type=int, default=2)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--patience", type=int, default=2, help="ранний стоп по AUC на золотом val")
    parser.add_argument("--resume", action="store_true", help="брать готовые эпохи из чекпойнтов")
    parser.add_argument("--assemble", action="store_true",
                        help="собрать артефакты из main_phase.json и кэшей фолдов, без пересчёта")
    parser.add_argument("--oof-only", action="store_true",
                        help="посчитать один фолд OOF отдельным процессом (память 3 ГБ)")
    parser.add_argument("--fold", type=int, default=0)
    parser.add_argument("--sample", default=str(CACHE / "sample.json"))
    args = parser.parse_args(argv)
    started = time.perf_counter()
    CACHE.mkdir(parents=True, exist_ok=True)
    if args.assemble:
        return assemble()
    if args.oof_only:
        return oof_only(args)

    gold_train, val_gold = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, _ = R.load_ragtruth()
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

    # полный файл таблиц (303 МБ JSON) в память не тянем: строим только золотые пары и подвыборку
    tables_gold = S.build_tables(gold_train, L_weights(), CACHE / "gold_train_tables.json")
    subset_ids = sorted({r["pair_id"] for r in json.loads(Path(args.sample).read_text())})
    subset_pairs = [p for p in train_pairs if p["pair_id"] in subset_ids and p["pair_id"] not in gold_ids][:1400]
    tables_subset = S.build_tables(subset_pairs, L_weights(), CACHE / "tables_subset.json")
    by_id_train = {t["pair_id"]: t for t in tables_gold + tables_subset}
    tables_val = S.build_tables(val_pairs, L_weights(), CACHE / "val_tables.json")
    tables_test = S.build_tables(test_pairs, L_weights(), CACHE / "test_tables.json")
    gold_val_tables = [t for t in tables_val if t["pair_id"] in gold_val_ids]
    gold_val_pairs = [p for p in val_pairs if p["pair_id"] in gold_val_ids]

    # GBDT v26 (только золото) — второй канал каскада
    m_gold, _, y_gold, k_gold = Q.build(gold_train, tables_gold)
    m_val, _, y_val, k_val = Q.build(val_pairs, tables_val)
    m_test, _, y_test, k_test = Q.build(test_pairs, tables_test)
    gbdt = B.fit(m_gold, y_gold, B.PARAMS)
    p_gbdt_val = gbdt.predict_proba(m_val)[:, 1]
    p_gbdt_test = gbdt.predict_proba(m_test)[:, 1]
    mask_gold_val = np.asarray([key[0] in gold_val_ids for key in k_val])
    print(f"GBDT v26: AUC(gold val) {roc_auc_score(y_val[mask_gold_val], p_gbdt_val[mask_gold_val]):.4f}", flush=True)

    # держим в памяти только нужные поля: 27k полных словарей заметно давят на 3 ГБ памяти
    sample = [{key: row.get(key) for key in ("pair_id", "label", "text", "question", "window", "doc")}
              for row in json.loads(Path(args.sample).read_text())]
    SAMPLE_PATH[0] = Path(args.sample)
    sample_path = Path(args.sample)
    rows_val = rows_for(val_pairs, {t["pair_id"]: t for t in tables_val})
    rows_test = rows_for(test_pairs, {t["pair_id"]: t for t in tables_test})
    val_keys = [(row["pair_id"], row["start"], row["end"]) for row in rows_val]

    history, best = [], None
    # обучение идёт ОДНОЙ моделью по эпохам (раньше каждая «эпоха» пересобирала модель с нуля —
    # это и держало AUC на 0.65); чекпойнт каждой эпохи пишется на диск, чтобы пережить обрыв
    model, optimizer, loader, _ = C.build_trainer(sample, batch_size=args.batch_size, lr=args.lr, seed=28)
    pos_weight = C.pos_weight_of(sample)
    print(f"CE: {len(sample)} кандидатов, pos_weight {pos_weight:.2f}, lr {args.lr}", flush=True)
    for epoch in range(1, args.epochs + 1):
        ckpt_path = CACHE / f"ce_epoch{epoch}.pt"
        if args.resume and ckpt_path.exists():
            ckpt = torch.load(ckpt_path, map_location="cpu")
            model.load_state_dict(ckpt["state"])
            stats = ckpt["stats"]
            print(f"  эпоха {epoch}: из чекпойнта {ckpt_path}", flush=True)
        else:
            stats = C.run_epoch(model, optimizer, loader, epoch=epoch, pos_weight=pos_weight)
            torch.save({"state": model.state_dict(), "stats": stats, "pos_weight": pos_weight,
                        "sample": str(sample_path)}, ckpt_path)
            print(f"  чекпойнт: {ckpt_path}", flush=True)
        scores_val = C.score_rows(model, rows_val)
        apply_scores(tables_val, scores_val, "risk_ce")
        auc_gold = float(roc_auc_score(y_val[mask_gold_val],
                                       mix(np.asarray(scores_val)[mask_gold_val], p_gbdt_val[mask_gold_val], 1.0)))
        auc_all = float(roc_auc_score(y_val, mix(np.asarray(scores_val), p_gbdt_val, 1.0)))
        row = {"epoch": epoch, "loss": stats["loss"], "accuracy": stats["accuracy"],
               "seconds": stats["seconds"], "auc_gold_val": round(auc_gold, 4),
               "auc_combined": round(auc_all, 4)}
        history.append(row)
        print(f"  эпоха {epoch}: {row}", flush=True)
        if best is None or row["auc_gold_val"] > best["row"]["auc_gold_val"]:
            # лучшую эпоху держим на диске: клон state_dict на 117 МБ в 3 ГБ не влезает
            best = {"row": row, "scores_val": scores_val, "ckpt": ckpt_path}
        elif args.patience and epoch - best["row"]["epoch"] >= args.patience:
            print(f"  ранний стоп: AUC не растёт {args.patience} эпохи", flush=True)
            break
    model.load_state_dict(torch.load(best["ckpt"], map_location="cpu")["state"])
    del loader, optimizer
    scores_val = np.asarray(best["scores_val"])
    scores_test = np.asarray(C.score_rows(model, rows_test))
    del val_keys

    # смесь CE + GBDT: вес по AUC на золотом val, потом пороги по Span
    weights = np.round(np.arange(0.0, 1.0001, 0.1), 2)
    auc_by_weight = {float(w): float(roc_auc_score(y_val[mask_gold_val],
                                                   mix(scores_val[mask_gold_val],
                                                       p_gbdt_val[mask_gold_val], w)))
                     for w in weights}
    best_weight = max(auc_by_weight, key=auc_by_weight.get)
    apply_scores(tables_val, mix(scores_val, p_gbdt_val, best_weight), "risk_ce")
    sweep = sweep_gold(gold_val_pairs, gold_val_tables)
    config = sweep["config"]
    val_cells = {}
    for name, weight in (("ce_only", 1.0), ("blend_best", best_weight), ("gbdt_only", 0.0)):
        apply_scores(tables_val, mix(scores_val, p_gbdt_val, weight), "risk_ce")
        val_cells[name] = {"gold_val": R.cell_of(gold_val_pairs, gold_val_tables, config, "risk_ce")["independent"],
                           "combined": R.cell_of(val_pairs, tables_val, config, "risk_ce")["independent"],
                           "weight": weight}
    # пороги под каждую ветку отдельно (только val)
    for name, weight in (("ce_only", 1.0), ("gbdt_only", 0.0)):
        apply_scores(tables_val, mix(scores_val, p_gbdt_val, weight), "risk_ce")
        branch = sweep_gold(gold_val_pairs, gold_val_tables)
        val_cells[name + "_own_config"] = {
            "gold_val": R.cell_of(gold_val_pairs, gold_val_tables, branch["config"], "risk_ce")["independent"],
            "combined": R.cell_of(val_pairs, tables_val, branch["config"], "risk_ce")["independent"],
            "config": branch["config"], "weight": weight}
    print("  val:", json.dumps({k: v.get("gold_val") for k, v in val_cells.items()}, ensure_ascii=False), flush=True)

    order = max(("ce_only_own_config", "gbdt_only_own_config", "ce_only", "blend_best"),
                key=lambda name: (val_cells[name]["gold_val"]["span"], val_cells[name]["gold_val"]["pair"]))
    chosen_weight = {"ce_only_own_config": 1.0, "gbdt_only_own_config": 0.0,
                     "ce_only": 1.0, "blend_best": best_weight}[order]
    chosen_config = val_cells.get(order, {}).get("config", config)
    if order == "blend_best":
        chosen_config = config
    apply_scores(tables_test, mix(scores_test, p_gbdt_test, chosen_weight), "risk_ce")
    test_cell = R.cell_of(test_pairs, tables_test, chosen_config, "risk_ce")["independent"]
    test_auc = float(roc_auc_score(y_test, mix(scores_test, p_gbdt_test, chosen_weight)))
    test_auc_ce = float(roc_auc_score(y_test, scores_test))
    print(f"  выбран {order}: val {val_cells[order]['gold_val']} | test {test_cell} AUC {test_auc:.4f}",
          flush=True)

    main_phase = {
        "rule": None, "history": history, "chosen_epoch": best["row"]["epoch"],
        "auc_by_weight_gold_val": auc_by_weight, "chosen_weight": chosen_weight,
        "sample": {"rows": len(sample), "positives": sum(r["label"] for r in sample),
                   "pairs": len({r["pair_id"] for r in sample})},
        "val": val_cells, "chosen": order, "chosen_config": chosen_config,
        "test": test_cell, "test_auc": round(test_auc, 4), "test_auc_ce_only": round(test_auc_ce, 4),
        "best_ckpt": str(best["ckpt"]), "folds": args.folds, "oof_pairs": args.oof_pairs,
        "oof_epochs": args.oof_epochs}
    L_write("artifacts/cache_v28/main_phase.json", main_phase)
    print("  основная фаза закэширована: artifacts/cache_v28/main_phase.json", flush=True)

    oof = None
    if not args.skip_oof:
        # всё для val/test уже посчитано: освобождаем память перед OOF (в 3 ГБ иначе OOM)
        del tables_val, tables_test, rows_val, rows_test, m_val, m_test, p_gbdt_val, p_gbdt_test
        gc.collect()
        run_oof(train_pairs, tables_gold, by_id_train, gold_ids, chosen_weight, chosen_config,
                args.folds, args.oof_pairs, args.oof_epochs, sample)
        oof = oof_from_cache(args.folds, args.oof_epochs)
    if oof is None:
        print("  OOF не досчитан — артефакты не пишем (честный отказ от половины замера)", flush=True)
        return None
    return write_reports(main_phase, oof, started)


def write_reports(main_phase, oof, started):
    """Пишет три артефакта v28 из закэшированной основной фазы и посчитанных фолдов OOF."""
    history = main_phase["history"]
    val_cells = main_phase["val"]
    order = main_phase["chosen"]
    chosen_weight = main_phase["chosen_weight"]
    chosen_config = main_phase["chosen_config"]
    test_cell = main_phase["test"]
    ce_report = {
        "rule": (".candidate-level кросс-энкодер rubert-tiny2: [CLS] вопрос [SEP] кандидат [SEP] окно "
                 "[SEP] -> вероятность «кандидат — галлюцинация»; подвыборка 2 позитива + 2 трудных "
                 "(IoU 0.3-0.5) + 2 лёгких на пару; обучение идёт ОДНОЙ моделью по эпохам (раньше "
                 "каждая «эпоха» пересобирала модель с нуля — исправлено); эпоха и вес смеси с v26 "
                 "GBDT — по val; пороги — по val (FPR <= 0.40); test 301 — один замер").replace(".candidate", "candidate"),
        "sample": main_phase["sample"],
        "epochs": history, "chosen_epoch": main_phase["chosen_epoch"],
        "auc_by_weight_gold_val": main_phase["auc_by_weight_gold_val"], "chosen_weight": chosen_weight,
        "val": val_cells, "chosen": order, "chosen_config": chosen_config,
        "test": test_cell, "test_auc": main_phase["test_auc"],
        "test_auc_ce_only": main_phase["test_auc_ce_only"],
        "ce_auc_gold_val": history[main_phase["chosen_epoch"] - 1]["auc_gold_val"],
        "checkpoints": "artifacts/cache_v28/ce_epoch{1..4}.pt (по эпохе; в git не кладём)",
    }
    L_write("artifacts/ce_train_v28.json", ce_report)
    guard = {
        "val_gold": val_cells[order]["gold_val"],
        "val_combined": val_cells[order]["combined"],
        "test": test_cell,
        "oof_gold_span": oof["gold"]["span"],
        "oof_required": 0.3379,
        "span_pass": val_cells[order]["gold_val"]["span"] >= 0.5,
        "token_pass": val_cells[order]["gold_val"]["token"] >= 0.5,
        "pair_pass": val_cells[order]["gold_val"]["pair"] >= 0.5,
        "fpr_pass": val_cells[order]["gold_val"]["fpr"] <= 0.4,
        "oof_pass": bool(oof["gold"]["span"] >= 0.3379),
        "pass": bool(all(val_cells[order]["gold_val"][k] >= 0.5 for k in ("span", "token", "pair"))
                     and val_cells[order]["gold_val"]["fpr"] <= 0.4
                     and oof["gold"]["span"] >= 0.3379),
    }
    guard["verdict"] = "KEEP" if guard["pass"] else "reject_by_guard"
    auc_report = {
        "rule": "AUC и договор: эпоха/вес/пороги — на val, test 301 — один замер, OOF по документам",
        "baseline_v26": {"val_auc": 0.7748, "val": {"span": 0.4248, "token": 0.6338, "pair": 0.5581,
                                                    "fpr": 0.1538}, "oof_gold_span": 0.3179},
        "v27b_reference": {"val": {"span": 0.4274, "token": 0.613, "pair": 0.5263, "fpr": 0.2308},
                           "test_span": 0.3333, "oof_gold_span": 0.3079},
        "v28": {"chosen": order, "val": val_cells[order]["gold_val"],
                "val_combined": val_cells[order]["combined"],
                "test": test_cell, "test_auc": main_phase["test_auc"],
                "auc_gold_val": history[main_phase["chosen_epoch"] - 1]["auc_gold_val"],
                "auc_by_weight": main_phase["auc_by_weight_gold_val"]},
        "delta_vs_v26": {key: round(val_cells[order]["gold_val"][key] - v, 4) for key, v in
                         (("span", 0.4248), ("token", 0.6338), ("pair", 0.5581), ("fpr", 0.1538))},
    }
    L_write("artifacts/auc_v28.json", auc_report)
    oof_report = {"rule": ce_report["rule"], "chosen": order, "weight": chosen_weight,
                  "config": chosen_config, "val": val_cells[order]["gold_val"],
                  "val_combined": val_cells[order]["combined"], "test": test_cell,
                  "ce": ce_report, "oof": oof, "guard": guard,
                  "runtime_seconds": round(time.perf_counter() - started, 1)}
    L_write("artifacts/span_oof_v28.json", oof_report)
    print("итог:", json.dumps({"chosen": order, "val": val_cells[order]["gold_val"], "test": test_cell,
                               "oof": oof["gold"], "verdict": guard["verdict"]},
                              ensure_ascii=False), flush=True)
    return oof_report


def tables_val_for(ids, tables):
    return [t for t in tables if t["pair_id"] in ids]


def mix(ce, gbdt, weight):
    return weight * np.asarray(ce) + (1 - weight) * np.asarray(gbdt)


def L_weights():
    import v11_lab as L
    return L.weights()


def L_write(path, payload):
    from pathlib import Path as P
    target = ROOT / path
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def setup_cache(sample_path):
    """Один раз собирает данные, нужные OOF: train-пары, таблицы золота/подвыборки, by_id_train."""
    gold_train, val_gold = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, _ = R.load_ragtruth()
    nd_train, nd_val = B.load_new("train"), B.load_new("val")
    foreign = {R.doc_key(p) for p in gold_train + val_gold + test_pairs}
    foreign |= {R.doc_key(p) for p in R.read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    nd_train = [p for p in nd_train if R.doc_key(p) not in foreign]
    train_pairs = gold_train + rag_train + nd_train
    gold_ids = {p["pair_id"] for p in gold_train}
    tables_gold = S.build_tables(gold_train, L_weights(), CACHE / "gold_train_tables.json")
    subset_ids = sorted({r["pair_id"] for r in json.loads(Path(sample_path).read_text())})
    subset_pairs = [p for p in train_pairs if p["pair_id"] in subset_ids and p["pair_id"] not in gold_ids][:1400]
    tables_subset = S.build_tables(subset_pairs, L_weights(), CACHE / "tables_subset.json")
    by_id_train = {t["pair_id"]: t for t in tables_gold + tables_subset}
    sample = [{key: row.get(key) for key in ("pair_id", "label", "text", "question", "window", "doc")}
              for row in json.loads(Path(sample_path).read_text())]
    return train_pairs, tables_gold, by_id_train, gold_ids, sample


def fold_cache_path(fold, folds, oof_epochs):
    return CACHE / f"oof_fold{fold}_of{folds}_ep{oof_epochs}.json"


def run_oof(train_pairs, tables_gold, by_id_train, gold_ids, weight, config, folds, oof_pairs,
            oof_epochs=2, sample=None, only_folds=None):
    """Честный OOF: CE и GBDT переобучаются на документах без фолда; каждый фолд кэшируется на диск.

    `only_folds` позволяет считать один фолд отдельным процессом: в 3 ГБ памяти три фолда подряд
    вместе с моделью, оптимизатором и таблицами не укладываются.
    """
    import random
    if sample is None:
        sample = json.loads(SAMPLE_PATH[0].read_text())
    by_id = {p["pair_id"]: p for p in train_pairs}
    docs = sorted({R.doc_key(p) for p in train_pairs})
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % folds for index, doc in enumerate(docs)}
    gold_pairs_all = [p for p in train_pairs if p["pair_id"] in gold_ids]
    m_gold, _, y_gold, k_gold = Q.build(gold_pairs_all, tables_gold)
    random.seed(17)
    for fold in (only_folds if only_folds is not None else range(folds)):
        cache_file = fold_cache_path(fold, folds, oof_epochs)
        if cache_file.exists():
            print(f"  oof {fold}: уже посчитан ({cache_file.name})", flush=True)
            continue
        held_docs = {doc for doc, index in fold_of.items() if index == fold}
        train_rows = [r for r in sample if r["doc"] not in held_docs] if sample and "doc" in sample[0] \
            else [r for r in sample if fold_of.get(R.doc_key(by_id[r["pair_id"]]), -1) != fold]
        model, _ = C.train_ce(train_rows, epochs=oof_epochs, seed=100 + fold)
        del train_rows
        gc.collect()

        held_gold = [p for p in train_pairs if p["pair_id"] in gold_ids and R.doc_key(p) in held_docs]
        held_subset = [p for p in train_pairs if p["pair_id"] not in gold_ids
                       and R.doc_key(p) in held_docs and p["pair_id"] in by_id_train]
        held_pairs = held_gold + held_subset[:oof_pairs]
        rows_held = rows_for(held_pairs, by_id_train)
        scores = np.asarray(C.score_rows(model, rows_held))
        del model, rows_held
        gc.collect()
        held_tables = [by_id_train[p["pair_id"]] for p in held_pairs if p["pair_id"] in by_id_train]
        m_held, _, y_held, k_held = Q.build(held_pairs, held_tables)
        keep = [i for i, key in enumerate(k_gold) if R.doc_key(by_id[key[0]]) not in held_docs]
        m_gold_fold = B.fit(m_gold[keep], y_gold[keep], B.PARAMS)
        p_gbdt = m_gold_fold.predict_proba(m_held)[:, 1]
        apply_scores(held_tables, mix(scores, p_gbdt, weight), "risk_ce")
        gold_pairs = [p for p in held_pairs if p["pair_id"] in gold_ids]
        gold_tables = [t for t in held_tables if t["pair_id"] in gold_ids]
        cell_gold = R.cell_of(gold_pairs, gold_tables, config, "risk_ce")["independent"]
        cell_all = R.cell_of(held_pairs, held_tables, config, "risk_ce")["independent"]
        auc = float(roc_auc_score(y_held, mix(scores, p_gbdt, weight)))
        cache_file.write_text(json.dumps({"fold": fold, "gold": cell_gold, "all": cell_all,
                                          "auc": auc, "pairs": len(held_pairs)},
                                         ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  oof {fold}: gold {cell_gold['span']}, all {cell_all['span']}, AUC {auc:.4f}, "
              f"пар {len(held_pairs)} (кэш {cache_file.name})", flush=True)
        del scores, held_tables, m_held, m_gold_fold, p_gbdt, k_held, y_held
        gc.collect()
    return oof_from_cache(folds, oof_epochs, oof_pairs=oof_pairs)


def oof_from_cache(folds, oof_epochs, oof_pairs=None):
    """Собирает средние по фолдам из кэшей; None, если посчитаны не все фолды."""
    files = [fold_cache_path(fold, folds, oof_epochs) for fold in range(folds)]
    if not all(path.exists() for path in files):
        return None
    saved = [json.loads(path.read_text()) for path in files]

    def mean(cells):
        return {k: round(float(np.mean([c[k] for c in cells])), 4) for k in ("span", "token", "pair", "fpr")}

    return {"folds": folds, "fold_sizes": [item["pairs"] for item in saved],
            "fold_auc": [round(item["auc"], 4) for item in saved],
            "gold": mean([item["gold"] for item in saved]),
            "all": mean([item["all"] for item in saved]),
            "note": "CE и GBDT обучены внутри фолда; голд-часть — все gold-пары фолда, "
                    "all-часть — голд + до %s пар объединения на фолд" % oof_pairs}


def assemble():
    """Собирает артефакты v28 из main_phase.json и кэшей фолдов (без пересчёта)."""
    main_file = CACHE / "main_phase.json"
    if not main_file.exists():
        raise SystemExit("нет artifacts/cache_v28/main_phase.json — сначала основная фаза")
    main_phase = json.loads(main_file.read_text())
    oof = oof_from_cache(main_phase["folds"], main_phase["oof_epochs"], main_phase["oof_pairs"])
    if oof is None:
        missing = [fold for fold in range(main_phase["folds"])
                   if not fold_cache_path(fold, main_phase["folds"], main_phase["oof_epochs"]).exists()]
        raise SystemExit(f"не посчитаны фолды OOF: {missing}")
    return write_reports(main_phase, oof, time.perf_counter())


def oof_only(args):
    """Один фолд OOF отдельным процессом: память 3 ГБ не держит три фолда подряд."""
    main_file = CACHE / "main_phase.json"
    if not main_file.exists():
        raise SystemExit("нет artifacts/cache_v28/main_phase.json — сначала основная фаза")
    main_phase = json.loads(main_file.read_text())
    train_pairs, tables_gold, by_id_train, gold_ids, sample = setup_cache(args.sample)
    run_oof(train_pairs, tables_gold, by_id_train, gold_ids, main_phase["chosen_weight"],
            main_phase["chosen_config"], args.folds, args.oof_pairs, args.oof_epochs, sample,
            only_folds=[args.fold])
    return None


if __name__ == "__main__":
    main()
