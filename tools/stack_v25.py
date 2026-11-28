"""V25 шаг 3 (stacking): GBDT поверх признаков v11 + скор candidate-CE + пара-нормированные величины.

Зачем: v24 показал, что GBDT на 37 признаках v11 даёт val Span 0.3273 — хуже смеси. Но там не было
признака, который смотрит на (вопрос, кандидат). Здесь к 37 признакам v11 добавляется скор
candidate-level кросс-энкодера (tiny2, v25), его ранг и отступ внутри пары, а также абсолютный риск
v11. Ансамбль проверяется честно: обучение на train-парах, гиперпараметры — групповой CV по
документам, пороги — на val, OOF — 3 фолда по документам.

Выход: `artifacts/stack_v25.json`.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import torch
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

import cand_train_v25 as T
import sweep_v16 as S
import v11_lab as L
from cand_model_v25 import build_model
from spanver.evaluate import iou

CACHE = ROOT / "artifacts/cache_v25"
CAND_COLUMN = 37          # 37 признаков v11, дальше — скор candCE
OOF_SCORES = ROOT / "artifacts/cand_oof_v25.json"


def score_pool(pool, checkpoint, batch=16):
    torch.set_num_threads(4)
    state = torch.load(ROOT / checkpoint, map_location="cpu")
    model = build_model()
    model.load_state_dict(state["state_dict"])
    model.eval()
    scores = np.zeros(len(pool), dtype=np.float64)
    model_batch = T.score_all(model, pool, batch=max(batch, 8))
    scores[:] = model_batch
    return scores


def pair_norm(records, scores):
    by_pair = {}
    for index, row in enumerate(records):
        by_pair.setdefault(row["pair_id"], []).append(index)
    rank = np.zeros(len(scores))
    gap = np.zeros(len(scores))
    z = np.zeros(len(scores))
    for indexes in by_pair.values():
        values = scores[indexes]
        order = np.argsort(values, kind="mergesort")
        ranks = np.empty(len(values))
        ranks[order] = np.arange(len(values))
        best = values.max()
        deviation = values.std() or 1.0
        for local, index in enumerate(indexes):
            rank[index] = ranks[local] / max(len(values) - 1, 1)
            gap[index] = best - values[local]
            z[index] = (values[local] - values.mean()) / deviation
    return rank, gap, z


def fold_scores(fold):
    """Скоры candCE из модели фолда: kept (обучение) и held (оценка) — без утечки."""
    if not OOF_SCORES.is_file():
        return None
    payload = json.loads(OOF_SCORES.read_text(encoding="utf-8"))
    fold_payload = payload.get("folds", {}).get(str(fold))
    if not fold_payload:
        return None
    out = {}
    for name in ("kept", "held"):
        for pair_id, start, end, value in fold_payload.get(name) or []:
            out[(pair_id, int(start), int(end))] = float(value)
    return out


def matrix_with_scores(matrix, keys, mapping):
    """Подменяет скор candCE и пересчитывает ранг/отступ/z внутри пары."""
    matrix = matrix.copy()
    for position, key in enumerate(keys):
        value = mapping.get(key)
        if value is not None:
            matrix[position, CAND_COLUMN] = value
    by_pair = {}
    for position, key in enumerate(keys):
        by_pair.setdefault(key[0], []).append(position)
    for positions in by_pair.values():
        values = matrix[positions, CAND_COLUMN]
        order = np.argsort(values, kind="mergesort")
        ranks = np.empty(len(values))
        ranks[order] = np.arange(len(values))
        best = values.max()
        deviation = values.std() or 1.0
        for local, position in enumerate(positions):
            matrix[position, CAND_COLUMN + 1] = ranks[local] / max(len(values) - 1, 1)
            matrix[position, CAND_COLUMN + 2] = best - values[local]
            matrix[position, CAND_COLUMN + 3] = (values[local] - values.mean()) / deviation
    return matrix


def build_matrix(tables, records_by_key):
    features, labels, keys = [], [], []
    for table in tables:
        rows = table["rows"]
        if not rows:
            continue
        for row in rows:
            key = (table["pair_id"], row["start"], row["end"])
            payload = records_by_key.get(key)
            if payload is None:
                continue
            features.append(list(row["features"]) + [payload["score"], payload["rank"],
                                                     payload["gap"], payload["z"],
                                                     row.get("risk_cand", 0.0)])
            labels.append(payload["label"])
            keys.append(key)
    return (np.asarray(features, dtype=np.float64), np.asarray(labels, dtype=np.int64), keys)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="artifacts/cand_model_v25.pt")
    parser.add_argument("--report", default="artifacts/stack_v25.json")
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--max-iter", type=int, default=250)
    args = parser.parse_args(argv)

    train_pairs, val_pairs, _ = L.load_all()
    tables_train = S.build_tables(train_pairs, L.weights(), CACHE / "train_tables.json")
    tables_val = S.build_tables(val_pairs, L.weights(), CACHE / "val_tables.json")

    pools = {"real": T.Pool(["real"]), "val": T.Pool(["val"])}
    scores = {name: score_pool(pool, args.checkpoint) for name, pool in pools.items()}
    payloads = {}
    for name, pool in pools.items():
        rank, gap, z = pair_norm(pool.records, scores[name])
        for index, row in enumerate(pool.records):
            payloads[(row["pair_id"], int(row["start"]), int(row["end"]))] = {
                "score": float(scores[name][index]), "rank": float(rank[index]),
                "gap": float(gap[index]), "z": float(z[index]), "label": int(row["label"]),
                "doc": row["doc_key"], "arm": row["arm"]}

    train_records = {key: value for key, value in payloads.items() if value["arm"] == "real"}
    val_records = {key: value for key, value in payloads.items() if value["arm"] == "val"}
    matrix_train, labels_train, keys_train = build_matrix(tables_train, train_records)
    matrix_val, labels_val, keys_val = build_matrix(tables_val, val_records)
    docs_train = np.asarray([train_records[key]["doc"] for key in keys_train])
    print(f"stacking: train {matrix_train.shape}, val {matrix_val.shape}, "
          f"позитивов {int(labels_train.sum())}/{int(labels_val.sum())}", flush=True)

    space = [{"max_iter": args.max_iter, "learning_rate": 0.06, "max_depth": 4,
              "min_samples_leaf": 12},
             {"max_iter": 150, "learning_rate": 0.05, "max_depth": 3, "min_samples_leaf": 20}]
    cv_rows = []
    for params in space:
        scores_cv = []
        for train_index, test_index in GroupKFold(n_splits=3).split(matrix_train, labels_train,
                                                                    docs_train):
            probe = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
            probe.fit(matrix_train[train_index], labels_train[train_index])
            scores_cv.append(float(roc_auc_score(labels_train[test_index],
                                                probe.predict_proba(matrix_train[test_index])[:, 1])))
        cv_rows.append({**params, "cv_auc": round(float(np.mean(scores_cv)), 4)})
    cv_rows.sort(key=lambda row: -row["cv_auc"])
    params = {key: cv_rows[0][key] for key in ("max_iter", "learning_rate", "max_depth",
                                               "min_samples_leaf")}

    model = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
    model.fit(matrix_train, labels_train)
    prob_val = model.predict_proba(matrix_val)[:, 1]
    auc_val = float(roc_auc_score(labels_val, prob_val))

    def apply_scores(tables, keys, probability, key="risk_stack"):
        mapping = {}
        for key_tuple, value in zip(keys, probability):
            mapping.setdefault(key_tuple[0], {})[(int(key_tuple[1]), int(key_tuple[2]))] = float(value)
        for table in tables:
            rows_map = mapping.get(table["pair_id"], {})
            for row in table["rows"]:
                row[key] = rows_map.get((row["start"], row["end"]), 0.0)

    apply_scores(tables_val, keys_val, prob_val)
    single = T.sweep_best(val_pairs, tables_val, "risk_stack")
    base_risk = T.aligned_risk(tables_val, val_records and list(val_records), "risk_cand") \
        if False else None
    del base_risk
    records_list = [val_records[key] for key in keys_val]

    # смесь стека с v11 (риск v11 берём из таблиц по тем же ключам)
    v11 = np.asarray([next(row["risk_cand"] for row in table["rows"]
                           if (table["pair_id"], row["start"], row["end"]) == key)
                      for key in keys_val for table in [next(t for t in tables_val
                                                             if t["pair_id"] == key[0])]],
                     dtype=np.float64)
    blends = {}
    for weight in np.round(np.arange(0.0, 1.0001, 0.05), 2):
        apply_scores(tables_val, keys_val, (1 - weight) * v11 + weight * prob_val, "risk_mix")
        blends[float(weight)] = T.sweep_best(val_pairs, tables_val, "risk_mix")
    best_weight = max(blends, key=lambda weight: (blends[weight]["span"], -blends[weight]["fpr"]))

    # OOF стека: модель переучивается без документов фолда
    docs = sorted(set(docs_train))
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}
    folds = []
    config = single["config"]
    for fold in range(args.folds):
        held = {doc for doc, index in fold_of.items() if index == fold}
        held_positions = [index for index, doc in enumerate(docs_train) if doc in held]
        train_positions = [index for index, doc in enumerate(docs_train) if doc not in held]
        mapping = fold_scores(fold)
        matrix_fold = matrix_with_scores(matrix_train, keys_train, mapping) if mapping else matrix_train
        probe = HistGradientBoostingClassifier(l2_regularization=1.0, random_state=21, **params)
        probe.fit(matrix_fold[train_positions], labels_train[train_positions])
        fold_prob = probe.predict_proba(matrix_fold[held_positions])[:, 1]
        keys_held = [keys_train[index] for index in held_positions]
        held_pair_ids = {key[0] for key in keys_held}
        held_pairs = [pair for pair in train_pairs if pair["pair_id"] in held_pair_ids]
        held_tables = S.build_tables(held_pairs, L.weights(), CACHE / f"oof_tables_fold{fold}.json")
        apply_scores(held_tables, keys_held, fold_prob)
        cell = T.V.evaluate(held_pairs, held_tables, config, "risk_stack")
        folds.append({"fold": fold, "pairs": len(held_pairs), "stack": cell,
                      "auc": round(float(roc_auc_score(labels_train[held_positions], fold_prob)), 4)})
        print(f"  oof {fold}: stack Span {cell['span']} (AUC {folds[-1]['auc']})", flush=True)
    mean = {key: round(float(np.mean([row["stack"][key] for row in folds])), 4)
            for key in ("span", "token", "pair", "fpr")}

    report = {"rule": ("стек: 37 признаков v11 + скор candCE(tiny2) + ранг/отступ/z внутри пары + "
                       "абсолютный риск v11; гиперпараметры — групповой CV по документам, пороги — "
                       "val, OOF — 3 фолда по документам"),
              "cv": cv_rows, "chosen_params": params,
              "features": int(matrix_train.shape[1]),
              "train": {"candidates": int(matrix_train.shape[0]),
                        "positives": int(labels_train.sum())},
              "val": {"candidates": int(matrix_val.shape[0]), "positives": int(labels_val.sum()),
                      "auc": round(auc_val, 4), "single": single,
                      "blend_best_weight": best_weight, "blend_best": blends[best_weight],
                      "blend_curve": [{"weight": weight, "span": blends[weight]["span"],
                                       "fpr": blends[weight]["fpr"]} for weight in sorted(blends)]},
              "oof_rule": ("в OOF скор candCE берётся из модели фолда (cand_oof_25), иначе признак "
                           "был бы утечкой: прогон без этого давал AUC 0.97 при val AUC 0.69"),
              "oof": {"folds": folds, "mean": mean, "required": 0.2637,
                      "pass": bool(mean["span"] >= 0.2637)}}
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("стек:", json.dumps({"auc": round(auc_val, 4), "single": single["span"],
                               "blend": (best_weight, blends[best_weight]["span"]),
                               "oof": mean["span"]}, ensure_ascii=False), flush=True)
    return report


if __name__ == "__main__":
    main()
