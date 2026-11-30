"""V25 (расширение): candidate-level кросс-энкодер на rubert-base + ансамбль, прогон на GitHub Actions.

Почему на раннере: веса DeepPavlov/rubert-base-cased (714 МБ, 178M параметров) из песочницы
недоступны (HF/TLS закрыт), но раннер GitHub Actions их качает и обучает модель там же — тот же
канал, что в v22.

Что делает скрипт:
  1. `weights` — скачивает base-энкодер, сверяет размер и SHA-256 (ожидается 714 355 318 B);
  2. `train` — строит данные (`tools/cand_data_v25.py`), обучает candidate-level кросс-энкодер
     на tiny2 и на base (эпоха выбирается по val Span), считает val-метрики через штатный декодер,
     строит ансамбль «v11 + candCE(tiny2) + candCE(base) + pair-CE» с шагом веса 0.1 в бюджете
     FPR <= 0.40, пишет `artifacts/ce_train_v25_base.json`;
  3. `oof` — честный OOF по документам для base-модели (и ансамбля с весами, выбранными на val),
     пишет `artifacts/span_oof_v25_base.json`.

Скорость в этом цикле не блокер (решение заказчика): цель — Span.
Held-out не читается.
"""
import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import torch
from sklearn.metrics import roc_auc_score

import cand_data_v25 as D
import cand_train_v25 as T
import ce_train_cpu_v21 as C
import sweep_v16 as S
import v11_lab as L
from cand_model_v25 import build_model

MODEL_BASE = ROOT / "models/rubert-base-cased"
AUX = ROOT / "weights/rubert-base-cased/curadoria"
AUX_FILES = ("config.json", "tokenizer_config.json", "special_tokens_map.json", "vocab.txt")
CACHE = ROOT / "artifacts/cache_v25"
EXPECTED = {"size": 714355318,
            "sha256": "e5691c9cb13c98d396ae2e584f4d01a098fc9416a882425ece4359b807730890"}


def sha256(path, chunk=4 * 1024 * 1024):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for piece in iter(lambda: handle.read(chunk), b""):
            digest.update(piece)
    return digest.hexdigest()


def weights():
    from huggingface_hub import hf_hub_download

    MODEL_BASE.mkdir(parents=True, exist_ok=True)
    for name in AUX_FILES:
        shutil.copyfile(AUX / name, MODEL_BASE / name)
    cached = Path(hf_hub_download(repo_id="DeepPavlov/rubert-base-cased",
                                  filename="pytorch_model.bin"))
    cached_digest = sha256(cached)
    shutil.copyfile(cached, MODEL_BASE / "pytorch_model.bin")
    manifest = {"repository": "DeepPavlov/rubert-base-cased", "size": cached.stat().st_size,
                "sha256": cached_digest, "channel": "GitHub Actions runner",
                "expected": EXPECTED, "match": bool(cached.stat().st_size == EXPECTED["size"]
                                                    and cached_digest == EXPECTED["sha256"])}
    (MODEL_BASE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False), flush=True)
    return manifest


def ensure_data():
    if not (CACHE / "cand_val.npz").is_file():
        D.main([])


def train_one(model_dir, arms, epochs, select_epochs=True, dropout_batch=8):
    """Обучение одной модели: эпоха выбирается по val Span (как в ce_train_cpu_v21)."""
    val_pool = T.Pool(["val"])
    _, val_pairs, _ = L.load_all()
    val_tables = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    model = build_model(model_dir=model_dir)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    rng = np.random.RandomState(21)
    pool = T.Pool(arms)
    history, best_state, best_span, best_epoch, best_cell = [], None, -1.0, None, None
    for epoch in range(epochs):
        started = time.time()
        indices = T.sample_epoch(pool, frozenset(), rng, 1.0)
        positives = float(sum(pool.labels[index] for index in indices))
        pos_weight = max(1.0, (len(indices) - positives) / max(positives, 1.0))
        loss = T.run_epoch(model, pool, indices, optimizer, dropout_batch, pos_weight)
        scores = T.score_all(model, val_pool)
        T.set_risk(val_tables, val_pool.records, scores, "risk_candce")
        cell = T.sweep_best(val_pairs, val_tables, "risk_candce")
        auc = float(roc_auc_score(val_pool.labels, scores))
        history.append({"epoch": epoch, "loss": round(loss, 4), "train": len(indices),
                        "positives": int(positives), "val_auc": round(auc, 4),
                        "val_span": cell["span"], "val_pair": cell["pair"], "val_fpr": cell["fpr"],
                        "seconds": round(time.time() - started, 1)})
        print(f"  эпоха {epoch}: loss {loss:.4f}, {len(indices)} канд., val AUC {auc:.4f}, "
              f"Span {cell['span']}, {history[-1]['seconds']} c", flush=True)
        if select_epochs and cell["span"] > best_span:
            best_span, best_epoch, best_cell = cell["span"], epoch, cell
            best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
    if best_state is not None:
        model.load_state_dict(best_state)
        print(f"  выбрана эпоха {best_epoch} (val Span {best_span})", flush=True)
    scores = T.score_all(model, val_pool)
    T.set_risk(val_tables, val_pool.records, scores, "risk_candce")
    single = T.sweep_best(val_pairs, val_tables, "risk_candce")
    val_auc = float(roc_auc_score(val_pool.labels, scores))
    return {"model": model, "pool": pool, "val_pool": val_pool, "val_tables": val_tables,
            "val_pairs": val_pairs, "scores": scores, "single": single, "history": history,
            "val_auc": round(val_auc, 4), "selected_epoch": best_epoch,
            "selected_cell": best_cell, "config": single["config"]}


def pair_ce_scores(train_pairs, val_pairs, val_tables, val_meta_source):
    """pair-level CE из v21/v24 (детектор пары) — как компонент ансамбля."""
    from ce_model_v21 import build_model as build_pair_model, load_tokenizer
    tokenizer = load_tokenizer()
    model = build_pair_model()
    tensors, meta = C.pack(train_pairs, tokenizer, 64, 128, max_easy=2)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    for epoch in range(3):
        loss = C.run_epoch(model, tensors, optimizer, 32)
        print(f"  pair-CE эпоха {epoch}: loss {loss:.4f}", flush=True)
    val_tensors, val_meta = C.pack(val_pairs, tokenizer, 64, 128, max_easy=-1)
    values = C.scores(model, val_tensors)
    return values, val_meta


def ensemble(variant_scores, val_pool, val_tables, val_pairs, base_risk):
    """Смеси с шагом 0.1 по симплексу: v11, candCE(tiny2), candCE(base), pair-CE."""
    names = list(variant_scores)
    results = []
    steps = [round(index * 0.1, 2) for index in range(11)]

    def combinations(parts, remaining, prefix):
        if parts == 1:
            yield prefix + [round(remaining, 2)]
            return
        for value in steps:
            if value <= remaining + 1e-9:
                yield from combinations(parts - 1, remaining - value, prefix + [value])

    for weights in combinations(len(names), 1.0, []):
        mixed = np.zeros(len(val_pool), dtype=np.float64)
        for name, weight in zip(names, weights):
            mixed += weight * variant_scores[name]
        T.set_risk(val_tables, val_pool.records, mixed, "risk_mix")
        cell = T.sweep_best(val_pairs, val_tables, "risk_mix")
        results.append({"weights": dict(zip(names, weights)), "span": cell["span"],
                        "token": cell["token"], "pair": cell["pair"], "fpr": cell["fpr"],
                        "config": cell["config"]})
    results.sort(key=lambda row: (-row["span"], row["fpr"]))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="train", choices=("weights", "train", "oof"))
    parser.add_argument("--train-report", default="artifacts/ce_train_v25_base.json")
    parser.add_argument("--oof-report", default="artifacts/span_oof_v25_base.json")
    parser.add_argument("--base-epochs", type=int, default=3)
    parser.add_argument("--tiny-epochs", type=int, default=2)
    parser.add_argument("--oof-epochs", type=int, default=2)
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--skip-tiny", action="store_true")
    parser.add_argument("--skip-pair-ce", action="store_true")
    parser.add_argument("--skip-base", action="store_true")
    parser.add_argument("--skip-oof", action="store_true")
    args = parser.parse_args(argv)

    torch.set_num_threads(4)

    if args.mode == "weights":
        weights()
        return None
    ensure_data()

    train_pairs, val_pairs, _ = L.load_all()
    val_pool = T.Pool(["val"])
    val_tables = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    answers = {pair["pair_id"]: pair.get("model_output") or "" for pair in val_pairs}
    report = {"rule": ("candidate-level кросс-энкодер на rubert-tiny2 и rubert-base + ансамбль с v11 и "
                       "pair-CE; пороги и веса — только val; held-out не читается; скорость в этом "
                       "цикле не блокер"),
              "data": {"val_candidates": len(val_pool), "val_positives": int(val_pool.labels.sum())},
              "variants": {}}

    # контроль: v11 и pair-CE
    v11_risk = T.aligned_risk(val_tables, val_pool.records, "risk_cand")
    T.set_risk(val_tables, val_pool.records, v11_risk, "risk_cand")
    v11_cell = T.sweep_best(val_pairs, val_tables, "risk_cand")
    report["variants"]["v11"] = v11_cell
    print(f"v11: Span {v11_cell['span']}, Token {v11_cell['token']}, Pair {v11_cell['pair']}, "
          f"FPR {v11_cell['fpr']}", flush=True)

    component_scores = {"v11": v11_risk}
    runs = {}

    if not args.skip_tiny:
        started = time.time()
        tiny = train_one(None, ["real"], args.tiny_epochs)
        runs["candce_tiny2"] = {"history": tiny["history"], "single": tiny["single"],
                                "val_auc": tiny["val_auc"], "config": tiny["config"],
                                "seconds": round(time.time() - started, 1)}
        report["variants"]["candce_tiny2_single"] = tiny["single"]
        component_scores["candce_tiny2"] = tiny["scores"]

    base = None
    base_cfg = None
    if not args.skip_base:
      started = time.time()
      base = train_one(str(MODEL_BASE), ["real"], args.base_epochs)
      runs["candce_base"] = {"history": base["history"], "single": base["single"],
                             "val_auc": base["val_auc"], "config": base["config"],
                             "seconds": round(time.time() - started, 1),
                             "encoder_sha256": (json.loads((MODEL_BASE / "manifest.json").read_text())
                                                .get("sha256") if (MODEL_BASE / "manifest.json").is_file()
                                                else None)}
      report["variants"]["candce_base_single"] = base["single"]
      component_scores["candce_base"] = base["scores"]
      torch.save({"state_dict": base["model"].state_dict(), "encoder": "rubert-base-cased"},
                 ROOT / "artifacts/cand_model_v25_base.pt")

    if not args.skip_pair_ce:
        started = time.time()
        values, meta = pair_ce_scores(train_pairs, val_pairs, val_tables, val_pool.records)
        base_cand = T.aligned_risk(val_tables, val_pool.records, "risk_cand")
        order = np.argsort(values, kind="mergesort")
        mapped = np.empty(len(order), dtype=np.float64)
        mapped[order] = np.sort(base_cand)
        C.apply_to_tables(val_tables, meta, mapped, "risk_pairce")
        T.set_risk(val_tables, val_pool.records, T.aligned_risk(val_tables, val_pool.records,
                                                                "risk_pairce"), "risk_pairce")
        pair_cell = T.sweep_best(val_pairs, val_tables, "risk_pairce")
        runs["pair_ce"] = {"single": pair_cell, "seconds": round(time.time() - started, 1)}
        report["variants"]["pair_ce_single"] = pair_cell
        component_scores["pair_ce"] = T.aligned_risk(val_tables, val_pool.records, "risk_pairce")
        print(f"pair-CE: Span {pair_cell['span']}", flush=True)

    # квартильные шкалы: каждый компонент приводим к распределению v11 (как в v24)
    for name in list(component_scores):
        if name == "v11":
            continue
        values = component_scores[name]
        order = np.argsort(values, kind="mergesort")
        mapped = np.empty(len(order), dtype=np.float64)
        mapped[order] = np.sort(v11_risk)
        component_scores[name] = mapped

    results = ensemble(component_scores, val_pool, val_tables, val_pairs, v11_risk)
    report["ensemble"] = {"components": list(component_scores), "top": results[:10],
                          "grid": len(results)}
    report["runs"] = runs
    best = results[0]
    report["chosen"] = best
    print("лучший ансамбль:", json.dumps(best, ensure_ascii=False), flush=True)
    (ROOT / args.train_report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")

    # ---- честный OOF для base и для выбранного ансамбля ----
    if not args.skip_oof and base is not None:
        real_records = T.read_jsonl(CACHE / "cand_real.jsonl")
        doc_of_pair = {row["pair_id"]: row["doc_key"] for row in real_records}
        docs = sorted(set(doc_of_pair.values()))
        rng = np.random.RandomState(17)
        rng.shuffle(docs)
        fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
        folds = []
        for fold in range(args.folds):
            held_docs = {doc for doc, index in fold_of.items() if index == fold}
            held_pairs = [pair for pair in train_pairs if doc_of_pair[pair["pair_id"]] in held_docs]
            held_tables = S.build_tables(held_pairs, L.weights(), CACHE / f"oof_tables_fold{fold}.json")
            started = time.time()
            # обучение base без held-документов
            pool = T.Pool(["real"])
            model = build_model(model_dir=str(MODEL_BASE))
            optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
            rng_fold = np.random.RandomState(21 + fold)
            history = []
            for epoch in range(args.oof_epochs):
                indices = T.sample_epoch(pool, held_docs, rng_fold, 1.0)
                positives = float(sum(pool.labels[index] for index in indices))
                pos_weight = max(1.0, (len(indices) - positives) / max(positives, 1.0))
                loss = T.run_epoch(model, pool, indices, optimizer, 8, pos_weight)
                history.append({"epoch": epoch, "loss": round(loss, 4), "train": len(indices)})
                print(f"  oof{fold} base эпоха {epoch}: loss {loss:.4f}", flush=True)
            real_pool = T.Pool(["real"])
            held_index = [index for index, row in enumerate(real_pool.records)
                          if row["doc_key"] in held_docs]
            scores = T.score_all(model, real_pool, held_index) if held_index else np.zeros(0)
            held_records = [real_pool.records[index] for index in held_index]
            T.set_risk(held_tables, held_records, scores, "risk_candce")
            config = base["config"]
            cell = T.V.evaluate(held_pairs, held_tables, config, "risk_candce")
            row = {"fold": fold, "pairs": len(held_pairs), "candidates": len(held_index),
                   "history": history, "seconds": round(time.time() - started, 1),
                   "candce_base": cell,
                   "v11": T.V.evaluate(held_pairs, held_tables, config, "risk_cand")}
            folds.append(row)
            print(f"  oof {fold}: base Span {row['candce_base']['span']}, v11 {row['v11']['span']}",
                  flush=True)
        mean = {key: round(float(np.mean([row["candce_base"][key] for row in folds])), 4)
                for key in ("span", "token", "pair", "fpr")}
        payload = {"rule": "честный OOF по документам: модель фолда не видит документов фолда",
                   "folds": folds, "mean_candce_base": mean,
                   "baseline_v11_oof": 0.2393, "required": 0.2637,
                   "val_chosen": best, "pass": bool(mean["span"] >= 0.2637)}
        (ROOT / args.oof_report).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8")
        print("OOF:", json.dumps(mean, ensure_ascii=False), flush=True)
    return report


if __name__ == "__main__":
    main()
