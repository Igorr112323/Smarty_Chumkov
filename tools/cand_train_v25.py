"""V25 шаги 2–3: обучение candidate-level кросс-энкодера, ablation армов, val и честный OOF.

Модель: `cand_model_v25.CandidateRanker` (rubert-tiny2 + линейный скор), вход
`[CLS] вопрос [SEP] кандидат [SEP] окно документа [SEP]`, выход — логит «спорный кандидат».

Методика:
  * обучение только на армах train/v19/synth, val не участвует в обучении;
  * арм-аблюция: real / real+v19 / real+v19+synth (по val AUC и Span после декодера);
  * скор подставляется в штатный декодер (`sweep_v16.decode`) как `risk_candce`, пороги выбираются
    только на val в бюджете FPR <= 0.40;
  * смесь со риском v11 (`risk_cand`) тонким шагом 0.05;
  * OOF: 3 фолда по sha256 документа; модель фолда не видит документов фолда (ни в одном арме),
    пороги берутся с val — это и есть честный per-fold OOF;
  * held-out не читается.

Артефакты: `artifacts/ce_train_v25.json` (обучение, AUC, ablation) и
`artifacts/span_oof_v25.json` (val + OOF + guard).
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
import torch.nn as nn
from sklearn.metrics import roc_auc_score

import fpr_sweep_v23 as V
import sweep_v16 as S
import v11_lab as L
from cand_model_v25 import build_model
from spanver.evaluate import metrics as contract_metrics

CACHE = ROOT / "artifacts/cache_v25"
CAPS = {"real": {"pos": 10 ** 6, "hard": 10 ** 6, "easy": 600},
        "v19": {"pos": 700, "hard": 500, "easy": 1500},
        "synth": {"pos": 700, "hard": 500, "easy": 1500}}
MAX_WIDTH = 192


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


class Pool:
    """Конкатенация армов: тензоры + записи + принадлежность арму."""

    def __init__(self, arms):
        ids, types, mask, labels, records = [], [], [], [], []
        for arm in arms:
            npz = np.load(CACHE / f"cand_{arm}.npz")
            rows = read_jsonl(CACHE / f"cand_{arm}.jsonl")
            assert len(rows) == len(npz["input_ids"]), (arm, len(rows))
            ids.append(npz["input_ids"])
            types.append(npz["token_type_ids"])
            mask.append(npz["attention_mask"])
            labels.append(npz["labels"])
            for row in rows:
                row["arm"] = arm
            records.extend(rows)
        self.ids = np.concatenate(ids)
        self.types = np.concatenate(types)
        self.mask = np.concatenate(mask)
        self.labels = np.concatenate(labels).astype(np.float32)
        self.records = records

    def __len__(self):
        return len(self.records)

    def batch(self, indices):
        rows = self.mask[indices]
        width = int(rows.sum(axis=1).max())
        width = min(max(width, 8), MAX_WIDTH)
        return (torch.from_numpy(self.ids[indices, :width].astype(np.int64)),
                torch.from_numpy(rows[:, :width].astype(np.int64)),
                torch.from_numpy(self.types[indices, :width].astype(np.int64)))


def sample_epoch(pool, exclude_docs, rng, scale=1.0):
    """Баланс по классам и армам: позитивы из всех армов, но синтетика урезана."""
    picked = []
    by_arm = {}
    for index, row in enumerate(pool.records):
        by_arm.setdefault(row["arm"], {"pos": [], "hard": [], "easy": []})[row["kind"]].append(index)
    for arm, kinds in by_arm.items():
        caps = CAPS.get(arm, CAPS["real"])
        for kind, indices in kinds.items():
            indices = [index for index in indices
                       if int(pool.records[index]["trainable"])
                       and pool.records[index]["doc_key"] not in exclude_docs]
            cap = int(caps.get(kind, 10 ** 6) * scale)
            if len(indices) > cap:
                indices = list(rng.choice(np.asarray(indices), cap, replace=False))
            picked.extend(indices)
    rng.shuffle(picked)
    return picked


def run_epoch(model, pool, indices, optimizer, batch=16, pos_weight=4.0, seed=21):
    model.train()
    criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(pos_weight))
    total, steps = 0.0, 0
    for start in range(0, len(indices), batch):
        chunk = indices[start:start + batch]
        if len(chunk) < 2:
            continue
        ids, mask, types = pool.batch(np.asarray(chunk))
        labels = torch.from_numpy(pool.labels[chunk])
        optimizer.zero_grad()
        logits = model(ids, mask, types)
        loss = criterion(logits, labels)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        total += float(loss)
        steps += 1
    return total / max(steps, 1)


@torch.no_grad()
def score_all(model, pool, indices=None, batch=32):
    model.eval()
    indices = np.arange(len(pool)) if indices is None else np.asarray(indices)
    values = np.zeros(len(indices), dtype=np.float64)
    for start in range(0, len(indices), batch):
        chunk = indices[start:start + batch]
        ids, mask, types = pool.batch(chunk)
        values[start:start + len(chunk)] = model(ids, mask, types).numpy()
    return values


def train_model(arms, epochs, exclude_docs=frozenset(), scale=1.0, lr=5e-5, batch=16,
                log_prefix=""):
    pool = Pool(arms)
    model = build_model()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    rng = np.random.RandomState(21)
    history = []
    for epoch in range(epochs):
        started = time.time()
        indices = sample_epoch(pool, exclude_docs, rng, scale)
        positives = float(sum(pool.labels[index] for index in indices))
        pos_weight = max(1.0, (len(indices) - positives) / max(positives, 1.0))
        loss = run_epoch(model, pool, indices, optimizer, batch, pos_weight)
        history.append({"epoch": epoch, "loss": round(loss, 4), "train": len(indices),
                        "positives": int(positives), "pos_weight": round(pos_weight, 2),
                        "seconds": round(time.time() - started, 1)})
        print(f"  {log_prefix}эпоха {epoch}: loss {loss:.4f}, {len(indices)} кандидатов "
              f"({int(positives)} поз.), {history[-1]['seconds']} c", flush=True)
    return model, pool, history


def pair_sample(pool, exclude_docs, rng, max_per_pair=6, max_pairs=0, min_positives=1):
    """Пары с позитивами: для listwise-лосса нужен хотя бы один позитив в группе."""
    by_pair = {}
    for index, row in enumerate(pool.records):
        if not int(row["trainable"]) or row["doc_key"] in exclude_docs:
            continue
        by_pair.setdefault(row["pair_id"], {"pos": [], "neg": []})
        by_pair[row["pair_id"]]["pos" if row["label"] == 1 else "neg"].append(index)
    groups = []
    for pair_id, kinds in by_pair.items():
        if len(kinds["pos"]) < min_positives:
            continue
        negatives = kinds["neg"]
        take = max(min_per_pair := 1, max_per_pair - len(kinds["pos"]))
        if len(negatives) > take:
            negatives = list(rng.choice(np.asarray(negatives), take, replace=False))
        groups.append(kinds["pos"] + negatives)
    rng.shuffle(groups)
    if max_pairs:
        groups = groups[:max_pairs]
    return groups


def run_listwise_epoch(model, pool, groups, optimizer):
    """Listwise: softmax по кандидатам внутри пары, цель — доля позитивов (детерминированная)."""
    model.train()
    total, steps = 0.0, 0
    for group in groups:
        if len(group) < 2:
            continue
        ids, mask, types = pool.batch(np.asarray(group))
        labels = torch.from_numpy(pool.labels[group])
        target = labels / labels.sum().clamp(min=1.0)
        optimizer.zero_grad()
        logits = model(ids, mask, types)
        loss = -(target * torch.log_softmax(logits, dim=0)).sum()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        total += float(loss)
        steps += 1
    return total / max(steps, 1)


def set_risk(tables, records, scores, key):
    by_pair = {}
    for row, value in zip(records, scores):
        by_pair.setdefault(row["pair_id"], {})[(int(row["start"]), int(row["end"]))] = float(value)
    for table in tables:
        mapping = by_pair.get(table["pair_id"], {})
        for row in table["rows"]:
            value = mapping.get((row["start"], row["end"]))
            if value is not None:
                row[key] = value
        if not mapping:
            for row in table["rows"]:
                row[key] = row.get("risk_cand", 0.0)


def aligned_risk(tables, records, key):
    """Риск `key` в порядке записей пула (нужно для смесей и OOF)."""
    lookup = {}
    for table in tables:
        for row in table["rows"]:
            if key in row:
                lookup[(table["pair_id"], row["start"], row["end"])] = float(row[key])
    return np.asarray([lookup.get((row["pair_id"], int(row["start"]), int(row["end"])), 0.0)
                       for row in records], dtype=np.float64)


def sweep_best(pairs, tables, risk_key, budget=0.40):
    orders = V.build_orders(tables, risk_key)
    best = None
    for config in V.configs():
        stats = V.fast_stats(pairs, orders, config)
        if stats["fpr"] <= budget and (best is None or (stats["span"], stats["pair"]) >
                                       (best["span"], best["pair"])):
            best = {**stats, "config": config}
    exact = V.evaluate(pairs, tables, best["config"], risk_key)
    return {**exact, "config": best["config"]}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs-ablation", type=int, default=2)
    parser.add_argument("--epochs-final", type=int, default=3)
    parser.add_argument("--epochs-oof", type=int, default=2)
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--train-report", default="artifacts/ce_train_v25.json")
    parser.add_argument("--report", default="artifacts/span_oof_v25.json")
    parser.add_argument("--checkpoint", default="artifacts/cand_model_v25.pt")
    parser.add_argument("--skip-oof", action="store_true")
    parser.add_argument("--objective", default="bce", choices=("bce", "listwise"))
    parser.add_argument("--select-epochs", action="store_true",
                        help="выбирать эпоху по val Span (как ce_train_cpu_v21.train_arm_epochs)")
    parser.add_argument("--skip-ablation", action="store_true")
    parser.add_argument("--arm", default="real")
    parser.add_argument("--cap-scale", type=float, default=1.0,
                        help="множитель квот на эпоху (для дымового прогона)")
    args = parser.parse_args(argv)

    torch.set_num_threads(2)
    train_pairs, val_pairs, _ = L.load_all()
    val_pool = Pool(["val"])
    val_tables = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")
    answers = {pair["pair_id"]: pair.get("model_output") or "" for pair in val_pairs}
    val_labels = val_pool.labels

    report = {"rule": ("candidate-level кросс-энкодер rubert-tiny2: [CLS] вопрос [SEP] кандидат "
                       "[SEP] окно документа [SEP] -> логит; обучение на train/v19/synth, пороги "
                       "только на val, OOF по документам, held-out не читался"),
              "data": {"val_candidates": len(val_pool), "val_positives": int(val_labels.sum())},
              "ablations": {}}
    arms_variants = {"real": ["real"], "real_plus_v19": ["real", "v19"],
                     "real_plus_v19_plus_synth": ["real", "v19", "synth"]}
    best_arm, best_span = None, -1.0
    if args.skip_ablation:
        best_arm = args.arm
        print(f"аблюция пропущена, арм: {best_arm}", flush=True)
    for name, arms in ({} if args.skip_ablation else arms_variants).items():
        started = time.time()
        model, pool, history = train_model(arms, args.epochs_ablation,
                                           scale=args.cap_scale, log_prefix=f"{name}: ")
        scores = score_all(model, val_pool)
        auc = float(roc_auc_score(val_labels, scores))
        set_risk(val_tables, val_pool.records, scores, "risk_candce")
        cell = sweep_best(val_pairs, val_tables, "risk_candce")
        report["ablations"][name] = {"arms": arms, "history": history,
                                     "val_auc": round(auc, 4), "val": cell,
                                     "seconds": round(time.time() - started, 1)}
        print(f"  {name}: val AUC {auc:.4f}, Span {cell['span']}, Pair {cell['pair']}, "
              f"FPR {cell['fpr']}", flush=True)
        if cell["span"] > best_span:
            best_arm, best_span = name, cell["span"]
    print(f"лучший арм: {best_arm} (val Span {best_span})", flush=True)
    report["best_arm"] = best_arm

    # ---- финальное обучение на лучшем арме ----
    arms = arms_variants[best_arm]
    history, best_state, best_span, best_epoch = [], None, -1.0, None
    model = build_model()
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
    rng_final = np.random.RandomState(21)
    final_pool = Pool(arms)
    for epoch in range(args.epochs_final):
        started = time.time()
        if args.objective == "listwise":
            groups = pair_sample(final_pool, frozenset(), rng_final, max_per_pair=6)
            loss = run_listwise_epoch(model, final_pool, groups, optimizer)
            size, positives = len(groups), None
        else:
            indices = sample_epoch(final_pool, frozenset(), rng_final, args.cap_scale)
            positives = float(sum(final_pool.labels[index] for index in indices))
            pos_weight = max(1.0, (len(indices) - positives) / max(positives, 1.0))
            loss = run_epoch(model, final_pool, indices, optimizer, 16, pos_weight)
            size = len(indices)
        row = {"epoch": epoch, "loss": round(loss, 4), "groups_or_candidates": size,
               "positives": None if positives is None else int(positives),
               "seconds": round(time.time() - started, 1)}
        if args.select_epochs:
            probe = score_all(model, val_pool)
            set_risk(val_tables, val_pool.records, probe, "risk_candce")
            cell = sweep_best(val_pairs, val_tables, "risk_candce")
            row["val_span"], row["val_pair"], row["val_fpr"] = cell["span"], cell["pair"], cell["fpr"]
            if cell["span"] > best_span:
                best_span, best_epoch = cell["span"], epoch
                best_state = {key: value.detach().clone()
                              for key, value in model.state_dict().items()}
        history.append(row)
        print(f"  final эпоха {epoch}: loss {loss:.4f}, {size} групп/кандидатов, "
              f"{row['seconds']} c" + (f", val Span {row.get('val_span')}" if args.select_epochs
                                       else ""), flush=True)
    if best_state is not None:
        model.load_state_dict(best_state)
        print(f"  выбрана эпоха {best_epoch} (val Span {best_span})", flush=True)
    torch.save({"state_dict": model.state_dict(), "arms": arms, "epochs": args.epochs_final,
                "objective": args.objective, "selected_epoch": best_epoch},
               ROOT / args.checkpoint)
    scores = score_all(model, val_pool)
    val_auc = float(roc_auc_score(val_labels, scores))
    set_risk(val_tables, val_pool.records, scores, "risk_candce")
    single = sweep_best(val_pairs, val_tables, "risk_candce")
    print(f"  final: val AUC {val_auc:.4f}, single Span {single['span']}", flush=True)

    base_scores = aligned_risk(val_tables, val_pool.records, "risk_cand")
    blends = {}
    for weight in np.round(np.arange(0.0, 1.0001, 0.05), 2):
        mixed = (1 - weight) * base_scores + weight * scores
        set_risk(val_tables, val_pool.records, mixed, "risk_mix")
        cell = sweep_best(val_pairs, val_tables, "risk_mix")
        blends[float(weight)] = cell
    best_weight = max(blends, key=lambda weight: (blends[weight]["span"], -blends[weight]["fpr"]))
    print(f"лучшая смесь v11+candCE: вес {best_weight} -> Span {blends[best_weight]['span']}",
          flush=True)

    report["final"] = {"arms": arms, "objective": args.objective, "selected_epoch": best_epoch,
                       "history": history, "val_auc": round(val_auc, 4),
                       "single": single, "blend_best_weight": best_weight,
                       "blend_best": blends[best_weight],
                       "blend_curve": [{"weight": weight, **{key: blends[weight][key] for key in
                                                             ("span", "token", "pair", "fpr",
                                                              "config")}}
                                       for weight in sorted(blends)]}
    (ROOT / args.train_report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")

    chosen = (report["final"]["blend_best"] if report["final"]["blend_best"]["span"] >=
              single["span"] else single)
    chosen_name = ("blend_v11_candce" if chosen is report["final"]["blend_best"] else "candce")
    risk_key = "risk_mix" if chosen_name.startswith("blend") else "risk_candce"
    config = chosen["config"]

    # ---- честный OOF по документам ----
    oof = None
    if not args.skip_oof:
        real_records = read_jsonl(CACHE / "cand_real.jsonl")
        doc_list = sorted({row["doc_key"] for row in real_records})
        rng = np.random.RandomState(17)
        rng.shuffle(doc_list)
        fold_of = {doc: index % args.folds for index, doc in enumerate(doc_list)}
        pool_full = Pool(arms)
        real_pool = Pool(["real"])
        fold_rows = []
        for fold in range(args.folds):
            held_docs = {doc for doc, index in fold_of.items() if index == fold}
            doc_of_pair = {row["pair_id"]: row["doc_key"] for row in real_records}
            held_pairs = [pair for pair in train_pairs
                          if doc_of_pair[pair["pair_id"]] in held_docs]
            held_indices = [index for index, row in enumerate(pool_full.records)
                            if row["arm"] == "real" and row["doc_key"] in held_docs]
            held_records = [pool_full.records[index] for index in held_indices]
            started = time.time()
            if args.objective == "listwise":
                model_fold = build_model()
                optimizer_fold = torch.optim.AdamW(model_fold.parameters(), lr=5e-5,
                                                   weight_decay=0.01)
                rng_fold = np.random.RandomState(21 + fold)
                history_fold = []
                for epoch_fold in range(args.epochs_oof):
                    groups_fold = pair_sample(pool_full, held_docs, rng_fold, max_per_pair=6)
                    loss_fold = run_listwise_epoch(model_fold, pool_full, groups_fold,
                                                   optimizer_fold)
                    history_fold.append({"epoch": epoch_fold, "loss": round(loss_fold, 4),
                                         "groups": len(groups_fold)})
                    print(f"  oof{fold} эпоха {epoch_fold}: loss {loss_fold:.4f}, "
                          f"{len(groups_fold)} групп", flush=True)
            else:
                model_fold, _, history_fold = train_model(
                    arms, args.epochs_oof, exclude_docs=held_docs, scale=args.cap_scale,
                    log_prefix=f"oof{fold}: ")
            # скоры для held-пар: отдельный пул из реального арма
            real_index = [index for index, row in enumerate(real_pool.records)
                          if row["doc_key"] in held_docs]
            if real_index:
                real_scores = score_all(model_fold, real_pool, real_index)
            else:
                real_scores = np.zeros(0)
            held_tables = S.build_tables(held_pairs, L.weights(), CACHE / f"oof_tables_fold{fold}.json")
            set_risk(held_tables, [real_pool.records[index] for index in real_index], real_scores,
                     "risk_candce")
            cell_single = V.evaluate(held_pairs, held_tables, config, "risk_candce")
            row = {"fold": fold, "pairs": len(held_pairs), "candidates": len(held_records),
                   "history": history_fold, "seconds": round(time.time() - started, 1),
                   "candce": cell_single,
                   "auc": round(float(roc_auc_score(
                       [record["label"] for record in
                        [real_pool.records[index] for index in real_index]],
                       real_scores)), 4) if real_index else None,
                   "v11_reference": V.evaluate(held_pairs, held_tables, config, "risk_cand")}
            fold_rows.append(row)
            print(f"  oof {fold}: candCE Span {row['candce']['span']} (AUC {row['auc']}), "
                  f"v11 {row['v11_reference']['span']}", flush=True)
        mean = {key: round(float(np.mean([row["candce"][key] for row in fold_rows])), 4)
                for key in ("span", "token", "pair", "fpr")}
        oof = {"folds": fold_rows, "mean_candce": mean,
               "baseline_v11_oof": 0.2393, "required": 0.2637,
               "note": ("модель фолда не видит документов фолда ни в одном арме; пороги — с val; "
                        "held-out не читался"),
               "pass": bool(mean["span"] >= 0.2637)}

    # ---- бутстрэп выбранного варианта ----
    set_risk(val_tables, val_pool.records,
             (1 - best_weight) * base_scores + best_weight * scores
             if risk_key == "risk_mix" else scores, risk_key)
    picked = {table["pair_id"]: S.decode(table, config, risk_key) for table in val_tables}
    rng_boot = np.random.RandomState(31)
    spans = []
    for _ in range(300):
        sample = [val_pairs[index] for index in rng_boot.randint(0, len(val_pairs), len(val_pairs))]
        spans.append(contract_metrics(sample, lambda pair: picked[pair["pair_id"]])["span_level"]["f1"])
    bootstrap = {"samples": 300, "mean": round(float(np.mean(spans)), 4),
                 "ci95": [round(float(np.percentile(spans, 2.5)), 4),
                          round(float(np.percentile(spans, 97.5)), 4)]}

    result = {"rule": report["rule"], "data": report["data"], "best_arm": best_arm,
              "chosen": {"variant": chosen_name, **{key: chosen[key] for key in
                                                    ("span", "token", "pair", "fpr")},
                         "config": config, "blend_weight": best_weight if risk_key == "risk_mix"
                         else None},
              "val_auc": round(val_auc, 4),
              "val_variants": {"candce_single": single,
                               "blend_best": report["final"]["blend_best"]},
              "v24_reference": {"span": 0.3958, "token": 0.6667, "pair": 0.5205, "fpr": 0.0769},
              "bootstrap": bootstrap, "oof": oof}
    guard = {
        "span": {"value": chosen["span"], "need": 0.50, "pass": bool(chosen["span"] >= 0.50)},
        "token": {"value": chosen["token"], "need": 0.50, "pass": bool(chosen["token"] >= 0.50)},
        "pair": {"value": chosen["pair"], "need": 0.50, "pass": bool(chosen["pair"] >= 0.50)},
        "fpr": {"value": chosen["fpr"], "need": 0.40, "pass": bool(chosen["fpr"] <= 0.40)},
        "oof": {"value": (oof or {}).get("mean_candce", {}).get("span"), "need": 0.2637,
                "pass": bool((oof or {}).get("pass"))},
    }
    guard["pass_all"] = all(item["pass"] for item in guard.values())
    result["guard"] = guard
    result["verdict"] = "candidate" if guard["pass_all"] else "reject_by_guard"
    (ROOT / args.report).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("chosen:", json.dumps(result["chosen"], ensure_ascii=False), flush=True)
    print("bootstrap:", json.dumps(bootstrap, ensure_ascii=False), flush=True)
    print("oof:", json.dumps((oof or {}).get("mean_candce", {}), ensure_ascii=False), flush=True)
    print("guard:", json.dumps(guard, ensure_ascii=False), result["verdict"], flush=True)
    return result


if __name__ == "__main__":
    main()
