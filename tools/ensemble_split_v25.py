"""V25: честная проверка ансамбля — выбор весов на одной половине val, оценка на другой.

Проблема: в прогоне на раннере лучший ансамбль из 286 комбинаций весов дал val Span 0.4348, но веса
выбирались на тех же 150 парах, на которых измерялись. На 54 gold-спанах это может быть удачей выбора,
а не эффектом. Здесь процедура проверяется вложенно: val делится по документам на две половины,
веса и пороги выбираются на одной половине и измеряются на другой (и наоборот).

Компоненты (доступные в песочнице): риск v11, скор candCE(tiny2), pair-CE (переобучается здесь же).

Выход: `artifacts/ensemble_split_v25.json`.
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
import torch

import cand_train_v25 as T
import ce_train_cpu_v21 as C
import sweep_v16 as S
import v11_lab as L
from cand_model_v25 import build_model
from ce_model_v21 import build_model as build_pair_model, load_tokenizer

CACHE = ROOT / "artifacts/cache_v25"
STEPS = [round(index * 0.1, 2) for index in range(11)]


def candce_scores(checkpoint):
    state = torch.load(ROOT / checkpoint, map_location="cpu")
    model = build_model()
    model.load_state_dict(state["state_dict"])
    model.eval()
    pool = T.Pool(["val"])
    return pool, T.score_all(model, pool)


def pair_ce(train_pairs, val_pairs, tables, epochs=3):
    tokenizer = load_tokenizer()
    model = build_pair_model()
    tensors, _ = C.pack(train_pairs, tokenizer, 64, 128, max_easy=2)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    for epoch in range(epochs):
        loss = C.run_epoch(model, tensors, optimizer, 32)
        print(f"  pair-CE эпоха {epoch}: loss {loss:.4f}", flush=True)
    val_tensors, val_meta = C.pack(val_pairs, tokenizer, 64, 128, max_easy=-1)
    values = C.scores(model, val_tensors)
    base = T.aligned_risk(tables, val_meta, "risk_cand")
    order = np.argsort(values, kind="mergesort")
    mapped = np.empty(len(order), dtype=np.float64)
    mapped[order] = np.sort(base)
    C.apply_to_tables(tables, val_meta, mapped, "risk_pairce")
    return T.aligned_risk(tables, val_meta, "risk_pairce"), val_meta


def subset(pairs, tables, doc_hashes, keep):
    kept_pairs = [pair for pair in pairs if doc_hashes[pair["pair_id"]] in keep]
    kept_tables = [table for table in tables if table["pair_id"] in {p["pair_id"] for p in kept_pairs}]
    return kept_pairs, kept_tables


def grid(components, names, pairs, tables, records, steps=STEPS):
    def compositions(parts, remaining, prefix):
        if parts == 1:
            yield prefix + [round(remaining, 2)]
            return
        for value in steps:
            if value <= remaining + 1e-9:
                yield from compositions(parts - 1, remaining - value, prefix + [value])

    results = []
    for weights in compositions(len(names), 1.0, []):
        mixed = np.zeros(len(records), dtype=np.float64)
        for name, weight in zip(names, weights):
            mixed += weight * components[name]
        T.set_risk(tables, records, mixed, "risk_mix")
        cell = T.sweep_best(pairs, tables, "risk_mix")
        results.append({"weights": dict(zip(names, weights)), "span": cell["span"],
                        "token": cell["token"], "pair": cell["pair"], "fpr": cell["fpr"],
                        "config": cell["config"]})
    results.sort(key=lambda row: (-row["span"], row["fpr"]))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/ensemble_split_v25.json")
    parser.add_argument("--checkpoint", default="artifacts/cand_model_v25.pt")
    parser.add_argument("--pair-epochs", type=int, default=3)
    args = parser.parse_args(argv)

    torch.set_num_threads(4)
    train_pairs, val_pairs, _ = L.load_all()
    tables = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    pool, cand_scores = candce_scores(args.checkpoint)
    records = pool.records
    v11 = T.aligned_risk(tables, records, "risk_cand")
    started = time.time()
    pair_scores, _ = pair_ce(train_pairs, val_pairs, tables, args.pair_epochs)
    print(f"pair-CE готов за {round(time.time() - started)} c", flush=True)

    components = {"v11": v11, "candce": cand_scores, "pair_ce": pair_scores}
    # квартильная нормировка к шкале v11 — иначе смесь сравнивает разные масштабы
    for name in ("candce", "pair_ce"):
        order = np.argsort(components[name], kind="mergesort")
        mapped = np.empty(len(order), dtype=np.float64)
        mapped[order] = np.sort(v11)
        components[name] = mapped

    doc_hashes = {pair["pair_id"]: L.doc_key(pair) for pair in val_pairs}
    docs = sorted(set(doc_hashes.values()))
    rng = np.random.RandomState(11)
    rng.shuffle(docs)
    half_a, half_b = set(docs[: len(docs) // 2]), set(docs[len(docs) // 2:])

    full = grid(components, list(components), val_pairs, tables, records)
    folds = []
    for name, select_set, test_set in (("a→b", half_a, half_b), ("b→a", half_b, half_a)):
        pairs_sel, tables_sel = subset(val_pairs, tables, doc_hashes, select_set)
        pairs_test, tables_test = subset(val_pairs, tables, doc_hashes, test_set)
        best = grid(components, list(components), pairs_sel, tables_sel, records)[0]
        mixed = np.zeros(len(records))
        for component, weight in best["weights"].items():
            mixed += weight * components[component]
        T.set_risk(tables_test, records, mixed, "risk_mix")
        cell = T.sweep_best(pairs_test, tables_test, "risk_mix")
        folds.append({"direction": name, "selected_on_pairs": len(pairs_sel),
                      "test_pairs": len(pairs_test), "selected_span": best["span"],
                      "selected_weights": best["weights"], "test": cell})
        print(f"  {name}: выбрано {best['weights']} (Span {best['span']}) → на тесте Span "
              f"{cell['span']}, Token {cell['token']}, Pair {cell['pair']}", flush=True)

    honest = round(float(np.mean([row["test"]["span"] for row in folds])), 4)
    report = {
        "rule": ("вложенная проверка выбора весов: веса и пороги выбираются на одной половине val "
                 "и измеряются на другой; компоненты — v11, candCE(tiny2), pair-CE"),
        "full_val_selection": {"best": full[0], "top": full[:5], "grid": len(full)},
        "split": folds,
        "honest_span_mean": honest,
        "optimism": round(float(full[0]["span"] - honest), 4),
        "note": ("разница между Span, выбранным на всём val, и Span на отложенной половине — оценка "
                 "переобучения на процедуре выбора; именно она объясняет, почему ансамбль на раннере "
                 "показывал 0.4348"),
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("честный Span ансамбля:", honest, "оптимизм выбора:", report["optimism"], flush=True)
    return report


if __name__ == "__main__":
    main()
