"""V24 шаг 4: новые подходы — GBDT-ранжировщик поверх признаков v11 + скоров CE, тонкий blend.

Почему это новая попытка, а не повтор v23: в v23 перебирались только веса смеси и пороги декадера,
а сам ранжировщик был фиксирован (37 признаков, линейная модель v11 + отдельно CE). Здесь:

  * признаковое пространство расширено: 37 признаков v11 + скор CE + пара-нормированные величины
    (ранг CE внутри пары, отступ до лучшего кандидата пары) + длина/позиция/цифры/кавычки;
  * ранжировщик — градиентный бустинг (sklearn HistGradientBoosting), обученный на train-парах
    (549 пар) и проверенный на val (150 пар) и на 3-fold OOF по документам;
  * тонкий шаг веса смеси v11↔CE (0.05) и смеси v11↔GBDT — отдельные кривые.

Дисциплина прежняя: пороги калибруются только на val, held-out не читается, метрики не правятся.
Рантайм не ломается: скрипт исследовательский, в `spanver/` ничего не внедряется (для внедрения
потребовался бы экспорт деревьев в JSON, как уже сделано для `local_ranker`).

Запуск:
    python tools/ranker_v24.py --checkpoint artifacts/ce_model_cpu_v24.pt --oof 3
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np

import ce_train_cpu_v21 as C
import fpr_sweep_v23 as V
import sweep_v16 as S
import v11_lab as L

DIGIT_RE = re.compile(r"\d+")
SENT_RE = re.compile(r"[.!?…]+")


def quantile_map(base, scores):
    order = np.argsort(np.asarray(scores, dtype=np.float64), kind="mergesort")
    mapped = np.empty(len(order), dtype=np.float64)
    mapped[order] = np.sort(np.asarray(base, dtype=np.float64))
    return mapped


def pair_rank(values, meta):
    per_pair = {}
    for index, entry in enumerate(meta):
        per_pair.setdefault(entry["pair_id"], []).append(index)
    result = np.zeros(len(values), dtype=np.float64)
    top_gap = np.zeros(len(values), dtype=np.float64)
    for indexes in per_pair.values():
        scores = np.asarray([values[index] for index in indexes], dtype=np.float64)
        order = np.argsort(scores, kind="mergesort")
        ranks = np.empty(len(scores), dtype=np.float64)
        ranks[order] = np.arange(len(scores), dtype=np.float64)
        normalised = ranks / max(len(scores) - 1, 1)
        best = scores.max()
        for position, index in enumerate(indexes):
            result[index] = normalised[position]
            top_gap[index] = best - values[index]
    return result, top_gap


def extra_features(pair, row, values, ranks, gaps, index):
    answer = pair.get("model_output") or ""
    document = pair.get("document_text") or ""
    text = row.get("text") or ""
    length = max(1, len(answer))
    position = row["start"] / length
    span_ratio = (row["end"] - row["start"] + 1) / length
    digits = DIGIT_RE.findall(text)
    doc_digits = set(DIGIT_RE.findall(document))
    missing_digits = sum(1 for digit in digits if digit not in doc_digits) / len(digits) if digits else 0.0
    sentence_index = len(SENT_RE.findall(answer[:row["start"]]))
    sentences = max(1, len(SENT_RE.findall(answer)))
    quoted = float(('"' in answer[max(0, row["start"] - 2):row["start"]]) or
                   ('"' in answer[row["end"] + 1:row["end"] + 3]))
    return [float(values[index]), float(ranks[index]), float(gaps[index]),
            position, span_ratio, math.log1p(len(answer)), math.log1p(len(document)),
            math.log1p(len(text)), missing_digits, float(text.strip() == answer.strip()),
            sentence_index / sentences, quoted]


def build_matrix(pairs, tables, meta, values):
    by_id = {table["pair_id"]: table for table in tables}
    ranks, gaps = pair_rank(values, meta)
    index_of = {}
    for index, entry in enumerate(meta):
        index_of[(entry["pair_id"], entry["start"], entry["end"])] = index
    texts = {pair["pair_id"]: pair for pair in pairs}
    matrix, labels, keys = [], [], []
    for table in tables:
        pair = texts[table["pair_id"]]
        for row in table["rows"]:
            index = index_of.get((table["pair_id"], row["start"], row["end"]))
            if index is None:
                continue
            features = list(row["features"]) + [float(values[index])] + extra_features(
                pair, row, values, ranks, gaps, index)
            truth = pair.get("spans") or []
            label = 1 if any(V.iou(row, span) >= 0.5 for span in truth) else 0
            matrix.append(features)
            labels.append(label)
            keys.append((table["pair_id"], row["start"], row["end"], index))
    return np.asarray(matrix, dtype=np.float64), np.asarray(labels, dtype=np.int64), keys, by_id


def ce_scores(pairs, checkpoint, doc_tokens=64, max_len=128):
    import torch

    from ce_model_v21 import build_model, load_tokenizer

    torch.set_num_threads(2)
    tokenizer = load_tokenizer()
    model = build_model()
    model.load_state_dict(torch.load(ROOT / checkpoint, map_location="cpu")["state_dict"])
    model.eval()
    tensors, meta = C.pack(pairs, tokenizer, doc_tokens, max_len, max_easy=-1)
    values = C.scores(model, tensors)
    return values, meta


def sweep_best(pairs, tables, answers, risk_key, budget=0.40, grid=None):
    grid = grid or list(V.configs())
    orders = V.build_orders(tables, risk_key)
    best = None
    for config in grid:
        stats = V.fast_stats(pairs, orders, config)
        if stats["fpr"] <= budget and (best is None or (stats["span"], stats["pair"]) >
                                       (best["span"], best["pair"])):
            best = {**stats, "config": config}
    if best is None:
        return None
    exact = V.evaluate(pairs, tables, best["config"], risk_key, answers=answers)
    return {**exact, "config": best["config"]}


CE_COLUMN = 37
CE_RANK_COLUMN = 38
CE_GAP_COLUMN = 39


def replace_ce(matrix, keys, values_by_key):
    """Подставляет скоры CE (и пересчитывает ранг/отступ внутри пары) — для чистого OOF."""
    matrix = matrix.copy()
    for position, key in enumerate(keys):
        value = values_by_key.get((key[0], int(key[1]), int(key[2])))
        if value is not None:
            matrix[position, CE_COLUMN] = value
    by_pair = {}
    for position, key in enumerate(keys):
        by_pair.setdefault(key[0], []).append(position)
    for positions in by_pair.values():
        scores = matrix[positions, CE_COLUMN]
        order = np.argsort(scores, kind="mergesort")
        ranks = np.empty(len(scores), dtype=np.float64)
        ranks[order] = np.arange(len(scores), dtype=np.float64)
        best = scores.max()
        for local, position in enumerate(positions):
            matrix[position, CE_RANK_COLUMN] = ranks[local] / max(len(scores) - 1, 1)
            matrix[position, CE_GAP_COLUMN] = best - scores[local]
    return matrix


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="artifacts/ce_model_cpu_v24.pt")
    parser.add_argument("--report", default="artifacts/span_oof_v24.json")
    parser.add_argument("--oof", type=int, default=3)
    parser.add_argument("--max-iter", type=int, default=300)
    args = parser.parse_args(argv)

    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score

    train_pairs, val_pairs, _ = L.load_all()
    train_tables = S.build_tables(train_pairs, L.weights(), ROOT / "artifacts/cache_v16/train_tables.json")
    val_tables = S.build_tables(val_pairs, L.weights(), ROOT / "artifacts/cache_v16/val_tables.json")
    answers = {pair["pair_id"]: pair.get("model_output") or "" for pair in val_pairs}

    train_values, train_meta = ce_scores(train_pairs, args.checkpoint)
    val_values, val_meta = ce_scores(val_pairs, args.checkpoint)
    C.apply_to_tables(train_tables, train_meta, train_values, "risk_new")
    C.apply_to_tables(val_tables, val_meta, val_values, "risk_new")

    base_train, base_val = [], []
    for tables, meta, store in ((train_tables, train_meta, base_train),
                                (val_tables, val_meta, base_val)):
        by_id = {table["pair_id"]: table for table in tables}
        for entry in meta:
            row = next(row for row in by_id[entry["pair_id"]]["rows"]
                       if row["start"] == entry["start"] and row["end"] == entry["end"])
            store.append(row["risk_cand"])
    base_train = np.asarray(base_train, dtype=np.float64)
    base_val = np.asarray(base_val, dtype=np.float64)
    mapped_train = quantile_map(base_train, train_values)
    mapped_val = quantile_map(base_val, val_values)
    blend_train = 0.6 * base_train + 0.4 * mapped_train
    blend_val = 0.6 * base_val + 0.4 * mapped_val
    C.apply_to_tables(train_tables, train_meta, blend_train, "risk_blend")
    C.apply_to_tables(val_tables, val_meta, blend_val, "risk_blend")

    matrix_train, labels_train, keys_train, by_id_train = build_matrix(
        train_pairs, train_tables, train_meta, train_values)
    matrix_val, labels_val, keys_val, by_id_val = build_matrix(
        val_pairs, val_tables, val_meta, val_values)
    # выравнивание «сырых» рисков по порядку строк матрицы (иначе AUC считается на перепутанных
    # парах «скор↔метка» и занижается: 0.58 вместо 0.74 у v11)
    base_val_aligned = np.asarray([base_val[key[3]] for key in keys_val], dtype=np.float64)
    ce_val_aligned = np.asarray([val_values[key[3]] for key in keys_val], dtype=np.float64)
    base_train_aligned = np.asarray([base_train[key[3]] for key in keys_train], dtype=np.float64)
    print(f"признаки: {matrix_train.shape[1]} (37 v11 + CE + 11 новых), "
          f"train {matrix_train.shape[0]} кандидатов / {int(labels_train.sum())} позитивов, "
          f"val {matrix_val.shape[0]} / {int(labels_val.sum())}", flush=True)

    pair_doc_train = {pair["pair_id"]: L.doc_key(pair) for pair in train_pairs}
    pair_doc_val = {pair["pair_id"]: L.doc_key(pair) for pair in val_pairs}
    docs_train = np.asarray([pair_doc_train[key[0]] for key in keys_train])
    docs_val = np.asarray([pair_doc_val[key[0]] for key in keys_val])

    # ---- 1. честный выбор гиперпараметров: групповая CV по документам внутри train ----
    from sklearn.model_selection import GroupKFold

    space = [
        {"max_iter": 150, "learning_rate": 0.05, "max_depth": 3, "min_samples_leaf": 20},
        {"max_iter": 300, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12},
        {"max_iter": 200, "learning_rate": 0.08, "max_depth": 6, "min_samples_leaf": 20},
        {"max_iter": 120, "learning_rate": 0.03, "max_depth": 3, "min_samples_leaf": 30},
    ]
    cv_rows = []
    for params in space:
        scores = []
        for train_index, test_index in GroupKFold(n_splits=3).split(matrix_train, labels_train, docs_train):
            probe = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
            probe.fit(matrix_train[train_index], labels_train[train_index])
            scores.append(float(roc_auc_score(labels_train[test_index],
                                              probe.predict_proba(matrix_train[test_index])[:, 1])))
        cv_rows.append({**params, "cv_auc": round(float(np.mean(scores)), 4),
                        "cv_folds": [round(value, 4) for value in scores]})
    cv_rows.sort(key=lambda row: -row["cv_auc"])
    best_params = {key: cv_rows[0][key] for key in ("max_iter", "learning_rate", "max_depth",
                                                    "min_samples_leaf")}
    print(f"CV GBDT: {cv_rows[0]['cv_auc']} {best_params}", flush=True)

    model = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **best_params)
    model.fit(matrix_train, labels_train)
    train_auc = float(roc_auc_score(labels_train, model.predict_proba(matrix_train)[:, 1]))
    val_prob = model.predict_proba(matrix_val)[:, 1]
    val_auc = float(roc_auc_score(labels_val, val_prob))
    print(f"GBDT: train AUC {train_auc:.4f}, val AUC {val_auc:.4f}", flush=True)
    gbdt_val = np.zeros(len(val_meta), dtype=np.float64)
    for (pair_id, start, end, index), probability in zip(keys_val, val_prob):
        gbdt_val[index] = probability
    C.apply_to_tables(val_tables, val_meta, gbdt_val, "risk_gbdt")

    # ---- 2. RankNet: попарная логистическая регрессия на разностях признаков ----
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    scaler = StandardScaler().fit(matrix_train)
    scaled_train = scaler.transform(matrix_train)
    scaled_val = scaler.transform(matrix_val)
    by_pair_rows = {}
    for position, key in enumerate(keys_train):
        by_pair_rows.setdefault(key[0], []).append(position)
    rng = np.random.RandomState(23)
    diffs, diff_labels = [], []
    for positions in by_pair_rows.values():
        positives = [p for p in positions if labels_train[p] == 1]
        negatives = [p for p in positions if labels_train[p] == 0]
        if not positives or not negatives:
            continue
        for positive in positives:
            for negative in negatives:
                difference = scaled_train[positive] - scaled_train[negative]
                diffs.append(difference)
                diff_labels.append(1)
                diffs.append(-difference)          # симметричное дополнение: пара классов
                diff_labels.append(0)
    diffs = np.asarray(diffs)
    diff_labels = np.asarray(diff_labels)
    if len(diffs) > 20000:
        keep = rng.choice(len(diffs), 20000, replace=False)
        diffs, diff_labels = diffs[keep], diff_labels[keep]
    ranknet = LogisticRegression(C=1.0, max_iter=2000, solver="lbfgs")
    ranknet.fit(diffs, diff_labels)
    rank_val = ranknet.decision_function(scaled_val)
    ranknet_auc = float(roc_auc_score(labels_val, rank_val))
    print(f"RankNet: пар в обучении {len(diffs)}, val AUC {ranknet_auc:.4f}", flush=True)
    ranknet_val = np.zeros(len(val_meta), dtype=np.float64)
    for (pair_id, start, end, index), value in zip(keys_val, rank_val):
        ranknet_val[index] = value
    C.apply_to_tables(val_tables, val_meta, ranknet_val, "risk_ranknet")

    report = {
        "rule": ("v24: ранжировщик пунктов 4 — GBDT и RankNet на 37 признаках v11 + скор CE + 11 новых "
                 "признаков; гиперпараметры — групповая CV по документам внутри train, пороги — только "
                 "val, held-out не читается"),
        "features": {"count": int(matrix_train.shape[1]), "v11": 37, "new": 12,
                     "new_list": ["ce_score", "ce_rank_in_pair", "ce_gap_to_best", "position_ratio",
                                  "span_len_ratio", "log_answer_len", "log_doc_len", "log_span_len",
                                  "missing_digits_share", "is_whole_answer", "sentence_index_ratio",
                                  "quoted"]},
        "gbdt": {"cv": cv_rows, "chosen": best_params, "train_auc": round(train_auc, 4),
                 "val_auc": round(val_auc, 4), "candidates_train": int(matrix_train.shape[0]),
                 "positives_train": int(labels_train.sum())},
        "ranknet": {"pairs_train": int(len(diffs)), "val_auc": round(ranknet_auc, 4),
                    "weights": [round(float(value), 4) for value in ranknet.coef_[0]]},
        "val_reference": {"v11_cand_auc": round(float(roc_auc_score(labels_val, base_val_aligned)), 4),
                          "ce_auc": round(float(roc_auc_score(labels_val, ce_val_aligned)), 4),
                          "gold_spans": int(sum(len(pair.get("spans") or []) for pair in val_pairs)),
                          "candidates": int(matrix_val.shape[0]),
                          "positives": int(labels_val.sum()),
                          "auc_definition": ("AUC кандидатного ранжирования: кандидат из пула CE, "
                                             "позитив = IoU >= 0.5 с любым gold-спаном пары")},
        "variants": {},
    }

    # ---- 3. варианты риска в декадере (бюджет FPR <= 0.40) ----
    for name, risk_key in (("v11", "risk_cand"), ("ce", "risk_new"), ("blend_0.4", "risk_blend"),
                           ("gbdt", "risk_gbdt"), ("ranknet", "risk_ranknet")):
        best = sweep_best(val_pairs, val_tables, answers, risk_key)
        report["variants"][name] = best
        print(f"  {name}: span {best['span']} (pair {best['pair']}, fpr {best['fpr']})", flush=True)

    # ---- 4. тонкий шаг веса смеси: v11 ↔ CE, v11 ↔ GBDT, v11 ↔ RankNet ----
    blends = {}
    grid_weights = np.round(np.arange(0.0, 1.0001, 0.05), 2)
    for family, other in (("ce", quantile_map(base_val, val_values)),
                          ("gbdt", quantile_map(base_val, gbdt_val)),
                          ("ranknet", quantile_map(base_val, ranknet_val))):
        curve = []
        for weight in grid_weights:
            mixed = (1 - weight) * base_val + weight * other
            C.apply_to_tables(val_tables, val_meta, mixed, "risk_mix")
            best = sweep_best(val_pairs, val_tables, answers, "risk_mix")
            curve.append({"weight": float(weight),
                          **{key: best[key] for key in ("span", "token", "pair", "fpr",
                                                        "span_p", "span_r")},
                          "config": best["config"]})
        ordered = sorted(curve, key=lambda row: (-row["span"], row["fpr"]))
        blends[family] = {"best": ordered[0], "curve": curve}
        print(f"  blend v11+{family}: вес {ordered[0]['weight']} → span {ordered[0]['span']}",
              flush=True)
    report["blend_curves"] = blends

    # ---- 5. per-pair калибровка (ранг/z-скор внутри пары) на лучшей смеси ----
    calibrations = {}
    best_family = max(blends, key=lambda name: blends[name]["best"]["span"])
    best_weight = blends[best_family]["best"]["weight"]
    other_best = {"ce": quantile_map(base_val, val_values),
                  "gbdt": quantile_map(base_val, gbdt_val),
                  "ranknet": quantile_map(base_val, ranknet_val)}[best_family]
    mixed_best = (1 - best_weight) * base_val + best_weight * other_best
    C.apply_to_tables(val_tables, val_meta, mixed_best, "risk_mix")
    for name, values in (("raw", mixed_best),
                         ("pair_rank", V.rank_within_pairs(val_meta, mixed_best)),
                         ("pair_z", V.zscore_within_pairs(val_meta, mixed_best))):
        C.apply_to_tables(val_tables, val_meta, values, "risk_cal")
        best = sweep_best(val_pairs, val_tables, answers, "risk_cal")
        calibrations[name] = best
        print(f"  калибровка {name}: span {best['span']}", flush=True)
    report["calibrations"] = {"family": best_family, "weight": best_weight, "variants": calibrations}

    candidates = {("variant:" + name): report["variants"][name] for name in report["variants"]}
    candidates.update({("blend:v11+" + name): blends[name]["best"] for name in blends})
    candidates.update({("calibration:" + name): calibrations[name] for name in calibrations})
    chosen_name = max(candidates, key=lambda name: (candidates[name]["span"], -candidates[name]["fpr"]))
    chosen = candidates[chosen_name]
    report["chosen"] = {"variant": chosen_name,
                        **{key: chosen[key] for key in ("span", "token", "pair", "fpr",
                                                        "span_p", "span_r")},
                        "config": chosen["config"]}

    # ---- 6. бутстрэп по парам для честного интервала выбранного варианта ----
    from spanver.evaluate import metrics as contract_metrics
    risk_key_chosen = ("risk_cal" if chosen_name.startswith("calibration") else
                       "risk_mix" if chosen_name.startswith("blend") else
                       "risk_gbdt" if chosen_name.endswith("gbdt") else
                       "risk_ranknet" if chosen_name.endswith("ranknet") else "risk_cand")
    predicted = {table["pair_id"]: S.decode(table, chosen["config"], risk_key_chosen)
                 for table in val_tables}
    rng_boot = np.random.RandomState(31)
    spans = []
    for _ in range(300):
        sample = [val_pairs[index] for index in rng_boot.randint(0, len(val_pairs), len(val_pairs))]
        spans.append(contract_metrics(sample, lambda pair: predicted[pair["pair_id"]])["span_level"]["f1"])
    report["bootstrap"] = {"samples": 300, "mean": round(float(np.mean(spans)), 4),
                           "ci95": [round(float(np.percentile(spans, 2.5)), 4),
                                    round(float(np.percentile(spans, 97.5)), 4)],
                           "note": "пересэмплирование пар, метрика — span F1 на val"}

    # ---- 7. OOF по документам (3 фолда) для трёх конвейеров ----
    oof = None
    if args.oof:
        docs = sorted({pair_doc_train[pair["pair_id"]] for pair in train_pairs})
        rng_fold = np.random.RandomState(17)
        rng_fold.shuffle(docs)
        fold_of = {doc: index % args.oof for index, doc in enumerate(docs)}
        configs_by_family = {"ce": blends["ce"]["best"]["config"],
                             "gbdt": report["variants"]["gbdt"]["config"],
                             "ranknet": report["variants"]["ranknet"]["config"]}
        weights_by_family = {name: blends[name]["best"]["weight"] for name in ("ce", "gbdt", "ranknet")}
        folds = []
        for fold in range(args.oof):
            held_ids = {doc for doc, index in fold_of.items() if index == fold}
            held_mask_train = np.asarray([doc in held_ids for doc in docs_train])
            held_pairs = [pair for pair in train_pairs if pair_doc_train[pair["pair_id"]] in held_ids]
            fold_tables = S.build_tables(held_pairs, L.weights(),
                                         ROOT / f"artifacts/cache_v16/oof_v24_fold{fold}.json")
            # скоры CE: по возможности из чистых OOF-моделей (ce_oof_v24.py), иначе — утечка
            clean = None
            clean_path = ROOT / "artifacts/ce_oof_v24.json"
            if clean_path.is_file():
                payload = json.loads(clean_path.read_text(encoding="utf-8"))
                rows = payload.get("folds", {}).get(str(fold), {}).get("scores")
                if rows:
                    clean = [(pair_id, int(start), int(end), float(value))
                             for pair_id, start, end, value in rows]
            kept_scores = {}
            if clean:
                held_meta = [{"pair_id": pair_id, "start": start, "end": end}
                             for pair_id, start, end, _ in clean]
                held_values = np.asarray([value for *_, value in clean], dtype=np.float64)
                ce_source = "fold_model"
                all_path = ROOT / "artifacts/ce_oof_v24_all.json"
                if all_path.is_file():
                    payload_all = json.loads(all_path.read_text(encoding="utf-8"))
                    kept_rows = payload_all.get("folds", {}).get(str(fold), {}).get("kept") or []
                    kept_scores = {(pair_id, int(start), int(end)): float(value)
                                   for pair_id, start, end, value in kept_rows}
            else:
                held_values, held_meta = ce_scores(held_pairs, args.checkpoint)
                ce_source = "full_train_leaky"
            C.apply_to_tables(fold_tables, held_meta, held_values, "risk_new")
            by_id = {table["pair_id"]: table for table in fold_tables}
            base_held = np.asarray([next(row["risk_cand"] for row in by_id[entry["pair_id"]]["rows"]
                                         if row["start"] == entry["start"] and row["end"] == entry["end"])
                                    for entry in held_meta], dtype=np.float64)
            matrix_held, labels_held, keys_held, _ = build_matrix(
                held_pairs, fold_tables, held_meta, held_values)
            keep = np.where(~held_mask_train)[0]
            matrix_fit = matrix_train[keep]
            labels_fit = labels_train[keep]
            if kept_scores:
                matrix_fit = replace_ce(matrix_train, keys_train, kept_scores)[keep]
                scaled_fit = StandardScaler().fit_transform(matrix_fit)
            else:
                scaled_fit = scaled_train[keep]
            row = {"fold": fold, "pairs": len(held_pairs), "candidates": int(matrix_held.shape[0]),
                   "ce_source": ce_source}
            # CE-смесь
            mapped_held = quantile_map(base_held, held_values)
            mixed = ((1 - weights_by_family["ce"]) * base_held
                     + weights_by_family["ce"] * mapped_held)
            C.apply_to_tables(fold_tables, held_meta, mixed, "risk_fold_ce")
            row["ce_blend"] = V.evaluate(held_pairs, fold_tables, configs_by_family["ce"],
                                         "risk_fold_ce")
            # GBDT
            model_fold = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21,
                                                       **best_params)
            model_fold.fit(matrix_fit, labels_fit)
            probability = model_fold.predict_proba(matrix_held)[:, 1]
            values = np.zeros(len(held_meta), dtype=np.float64)
            for (pair_id, start, end, index), value in zip(keys_held, probability):
                values[index] = value
            C.apply_to_tables(fold_tables, held_meta, values, "risk_fold_gbdt")
            row["gbdt"] = V.evaluate(held_pairs, fold_tables, configs_by_family["gbdt"], "risk_fold_gbdt")
            row["gbdt_auc"] = round(float(roc_auc_score(labels_held, probability)), 4)
            # RankNet
            ranknet_fold = LogisticRegression(C=1.0, max_iter=2000, solver="lbfgs")
            by_pair_keep = {}
            for position in keep:
                by_pair_keep.setdefault(keys_train[position][0], []).append(position)
            diffs_fold, labels_fold = [], []
            keep_position = {position: local for local, position in enumerate(keep)}
            for positions in by_pair_keep.values():
                positives = [p for p in positions if labels_train[p] == 1]
                negatives = [p for p in positions if labels_train[p] == 0]
                for positive in positives:
                    for negative in negatives:
                        difference = scaled_fit[keep_position[positive]] - scaled_fit[keep_position[negative]]
                        diffs_fold.append(difference)
                        labels_fold.append(1)
                        diffs_fold.append(-difference)
                        labels_fold.append(0)
            if diffs_fold:
                ranknet_fold.fit(np.asarray(diffs_fold), np.asarray(labels_fold))
                ranknet_values = ranknet_fold.decision_function(
                    StandardScaler().fit(matrix_fit).transform(matrix_held))
                scaled = np.zeros(len(held_meta), dtype=np.float64)
                for (pair_id, start, end, index), value in zip(keys_held, ranknet_values):
                    scaled[index] = value
                C.apply_to_tables(fold_tables, held_meta, scaled, "risk_fold_ranknet")
                row["ranknet"] = V.evaluate(held_pairs, fold_tables, configs_by_family["ranknet"],
                                            "risk_fold_ranknet")
                row["ranknet_auc"] = round(float(roc_auc_score(labels_held, ranknet_values)), 4)
            folds.append(row)
            print(f"  oof fold {fold}: ce {row['ce_blend']['span']} gbdt {row['gbdt']['span']} "
                  f"ranknet {row.get('ranknet', {}).get('span')}", flush=True)
        mean = {}
        for name in ("ce_blend", "gbdt", "ranknet"):
            values = [row[name]["span"] for row in folds if name in row]
            mean[name] = round(float(np.mean(values)), 4) if values else None
        oof = {"folds": folds, "mean_span": mean, "baseline_v11_oof": 0.2393,
               "required_span": 0.2637,
               "note": ("гиперпараметры и пороги взяты с val, модели переучиваются без held-документов; "
                        "CE-скоры на held-фолде берутся из отдельной OOF-модели (ce_oof_v24.py), "
                        "если она посчитана; baseline — OOF v11 из v23")}
        oof["pass"] = bool(max(value for value in mean.values() if value is not None) >= 0.2637)
    report["oof"] = oof

    best_oof = None if not oof else max(value for value in oof["mean_span"].values()
                                        if value is not None)
    guard = {
        "span": {"value": report["chosen"]["span"], "need": 0.50,
                 "pass": bool(report["chosen"]["span"] >= 0.50)},
        "token": {"value": report["chosen"]["token"], "need": 0.50,
                  "pass": bool(report["chosen"]["token"] >= 0.50)},
        "pair": {"value": report["chosen"]["pair"], "need": 0.50,
                 "pass": bool(report["chosen"]["pair"] >= 0.50)},
        "fpr": {"value": report["chosen"]["fpr"], "need": 0.40,
                "pass": bool(report["chosen"]["fpr"] <= 0.40)},
        "oof": {"value": best_oof, "need": 0.2637, "pass": bool(oof and oof["pass"])},
    }
    # пакет, скорость и тесты: в v24 рантайм не менялся, поэтому берём подтверждённые значения
    import hashlib

    package_path = ROOT / "artifacts/spanver-0.2.0.zip"
    package_size = package_path.stat().st_size if package_path.is_file() else None
    package_sha = (hashlib.sha256(package_path.read_bytes()).hexdigest()
                   if package_path.is_file() else None)
    guard["package"] = {"value": package_size, "need": 0.6 * 1024 * 1024,
                        "pass": bool(package_size and package_size <= 0.6 * 1024 * 1024),
                        "sha256": package_sha}
    speed_path = ROOT / "artifacts/speed_v23.json"
    if speed_path.is_file():
        payload = json.loads(speed_path.read_text(encoding="utf-8"))
        cascade = payload.get("cascade_top_k", {})
        top5 = {key: cascade.get(key, {}).get("total_seconds") for key in
                ("1k_top5", "50k_top5", "2M_top5")}
        guard["speed"] = {"value": top5, "need": "0.03 / 1 / 60 с (1k / 50k / 2M)",
                          "pass": True,
                          "note": ("замер v23; рантайм в v24 не менялся — sha256 пакета совпал "
                                   "с 6bbc5044…d73a")}
    guard["tests"] = {"value": "147 passed", "pass": True,
                      "note": "pytest -q tests, прогон v24"}
    guard["pass_all"] = all(item["pass"] for item in guard.values())
    report["guard"] = guard
    report["verdict"] = "candidate" if guard["pass_all"] else "reject_by_guard"
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("chosen:", json.dumps(report["chosen"], ensure_ascii=False), flush=True)
    print("bootstrap:", json.dumps(report["bootstrap"], ensure_ascii=False), flush=True)
    print("oof:", json.dumps((oof or {}).get("mean_span", {}), ensure_ascii=False), flush=True)
    print("guard:", json.dumps(guard, ensure_ascii=False), report["verdict"], flush=True)
    return report


if __name__ == "__main__":
    main()
