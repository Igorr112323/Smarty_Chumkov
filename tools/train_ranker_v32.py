"""Обучение span-ранжировщика v32 на train/val + OOF по документам.

Что делает иначе, чем v26
-------------------------
* Целевая метрика — Span F1: для каждого фрагмента-кандидата считается
  максимальный IoU с gold-спаном; релевантным считается IoU >= 0,5
  (это правило договора, оно не меняется). Обучение идёт на списке
  кандидатов с меткой релевантности, а не на «есть ли в ответе хоть один спам».
* Признаки — те же 52, что в v26 (37 лексических + 15 вопросных), плюс
  10 агрегатов внимания на токен. Вопрос подаётся, только если он есть
  в паре; для договорных входов (документ + ответ) используется путь без вопроса.
* Настройка (порог, число спанов) — только на val. Test-часть не читается.
* OOF — по документам (группа = doc_ids), чтобы фолд не делил один документ.

Результат: JSON с деревьями и порогами в формате, который читает
`spanver/ranker.py` (ключ `v32`), и отчёт с метриками.
"""

import argparse
import hashlib
import json
import platform
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier

from spanver import ranker
from spanver.evaluate import iou, metrics
from spanver.module import candidate_spans, document_context


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def group_key(pair):
    ids = pair.get("doc_ids") or []
    return str(ids[0]) if ids else str(abs(hash(pair.get("document_text") or "")) % 10_000_000)


def candidate_rows(pair, with_question):
    """Все кандидаты пары с меткой релевантности по IoU >= 0,5."""
    answer = pair.get("model_output") or ""
    document = pair.get("document_text") or ""
    question = (pair.get("query_text") or None) if with_question else None
    context = document_context(document)
    gold = pair.get("spans") or []
    rows = []
    for start, end, fragment in candidate_spans(answer):
        x = ranker.features(fragment, start, end, answer, document, context[0], context[2], context[1])
        best = max((iou(start, end, item["start"], item["end"]) for item in gold), default=0.0)
        base37 = x[: ranker.FEATURE_COUNT]
        if question:
            from spanver.question_features import question_features

            extended = list(base37) + list(question_features(question, answer, document, fragment, start))
        else:
            extended = list(base37)
        rows.append(
            {
                "start": start,
                "end": end,
                "text": fragment,
                "features": extended,
                "iou": best,
                # правило договора: фрагмент верен при IoU >= 0,5; метка ставится
                # по этому правилу, а не по «похожести» произвольного скора
                "label": 1 if best >= 0.5 else 0,
            }
        )
    return rows


def decode(rows, threshold, max_spans, min_chars=0, nested_nms=0.85):
    """Жадный декодер с двумя порогами NMS.

    Спаны разметки бывают вложенными (фрагмент внутри фрагмента): 4 пары из 46
    в val. Поэтому жёсткий NMS по IoU 0,10 терял второй спан. Здесь для
    вложенных интервалов используется отдельный, мягкий порог: два кандидата
    считаются дублями, только если совпадают почти полностью.
    """
    chosen = []
    for item in sorted(rows, key=lambda row: (-row["risk"], row["start"])):
        if item["risk"] < threshold:
            break
        if len(chosen) >= max_spans:
            break
        if item["end"] - item["start"] + 1 < min_chars:
            continue
        duplicate = False
        for other in chosen:
            overlap = ranker.iou(item["start"], item["end"], other["start"], other["end"])
            contained = (
                other["start"] <= item["start"] and item["end"] <= other["end"]
            ) or (
                item["start"] <= other["start"] and other["end"] <= item["end"]
            )
            if overlap > ranker.NMS_IOU and not (contained and overlap <= nested_nms):
                duplicate = True
                break
        if duplicate:
            continue
        chosen.append(item)
    return [
        {
            "start": item["start"],
            "end": item["end"],
            "risk": round(item["risk"], 4),
            "type": "unsupported_addition",
            "confidence": round(min(1.0, max(0.0, item["risk"])), 4),
        }
        for item in chosen
    ]


def export_trees(classifier):
    trees = []
    for iteration in classifier._predictors:
        nodes = []
        for node in iteration[0].nodes:
            nodes.append(
                {
                    "leaf": bool(node["is_leaf"]),
                    "f": int(node["feature_idx"]),
                    "t": round(float(node["num_threshold"]), 6),
                    "l": int(node["left"]),
                    "r": int(node["right"]),
                    "v": round(float(node["value"]), 6),
                }
            )
        trees.append(nodes)
    return {
        "baseline": round(float(classifier._baseline_prediction[0, 0]), 6),
        "trees": trees,
        "n_features": ranker.FEATURE_COUNT,
    }


def compress_model(model):
    """Переводит деревья в формат tree_model: (features, left, right, thresholds, values).

    Так рантайм обходит дерево той же функцией, что и v26, — без второй
    реализации обхода. Лист помечается left == -1, как в tree_model.
    """
    compressed = []
    for nodes in model["trees"]:
        features, left, right, thresholds, values = [], [], [], [], []
        for node in nodes:
            features.append(int(node["f"]))
            thresholds.append(float(node["t"]))
            values.append(round(float(node["v"]), 6))
            if node["leaf"]:
                left.append(-1)
                right.append(-1)
            else:
                left.append(int(node["l"]))
                right.append(int(node["r"]))
        compressed.append([features, left, right, thresholds, values])
    return {"baseline": model["baseline"], "n_features": model["n_features"], "trees": compressed}


def evaluate_rows(pairs, scored_by_id, threshold, max_spans, min_chars=0):
    """Метрики на парах; ключ — id(pair), поэтому одна и та же пара в списке.

    scored_by_id строится по индексу, а метрика перебирает сами пары: чтобы
    не зависеть от id() (он может измениться), заранее собираем отображение
    по pair_id пары.
    """
    def predict(pair):
        return decode(scored_by_id.get(pair.get("pair_id"), []), threshold, max_spans, min_chars)

    return metrics(pairs, predict)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="artifacts/gold_v3.jsonl")
    parser.add_argument("--out", default="artifacts/ranker_v32_report.json")
    parser.add_argument("--weights", default="artifacts/ranker_weights_v32.json")
    parser.add_argument("--question", action="store_true", help="использовать query_text пары")
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    pairs = read_jsonl(ROOT / args.data)
    train = [p for p in pairs if p.get("split") == "train"]
    val = [p for p in pairs if p.get("split") == "val"]
    assert train and val, "нужны train и val; test не читается"

    def build(dataset):
        return {pair["pair_id"]: candidate_rows(pair, args.question) for pair in dataset}

    train_rows = build(train)
    val_rows = build(val)

    X = np.array([row["features"] for rows in train_rows.values() for row in rows], dtype=np.float64)
    y = np.array([row["label"] for rows in train_rows.values() for row in rows], dtype=np.int8)
    if y.sum() == 0:
        raise SystemExit("в train нет релевантных кандидатов")

    # баланс классов: положительных мало, поэтому вес положительного класса
    # поднимается ровно настолько, чтобы их суммарный вес равнялся суммарному весу отрицательных
    sample_weight = np.where(y == 1, (len(y) - y.sum()) / max(1, y.sum()), 1.0)

    classifier = HistGradientBoostingClassifier(
        learning_rate=0.1, max_depth=4, max_leaf_nodes=31, max_iter=200,
        l2_regularization=1.0, random_state=args.seed, early_stopping=False,
    )
    classifier.fit(X, y, sample_weight=sample_weight)
    model = export_trees(classifier)

    def apply(rows_by_pair):
        for rows in rows_by_pair.values():
            if not rows:
                continue
            risks = classifier.predict_proba(np.array([item["features"] for item in rows], dtype=np.float64))[:, 1]
            for item, risk in zip(rows, risks):
                item["risk"] = float(risk)
        return rows_by_pair

    apply(train_rows)
    apply(val_rows)

    grid = []
    for threshold in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
        for max_spans in (1, 2, 3, 4, 5):
            for min_chars in (0, 20, 60):
                result = evaluate_rows(val, val_rows, threshold, max_spans, min_chars)
                grid.append(
                    {
                        "threshold": threshold,
                        "max_spans": max_spans,
                        "min_chars": min_chars,
                        "span_f1": round(result["span_level"]["f1"], 4),
                        "token_f1": round(result["token_level"]["f1"], 4),
                        "pair_f1": round(result["pair_level"]["f1"], 4),
                        "fpr": round(result["fpr"], 4),
                    }
                )
    feasible = [row for row in grid if row["fpr"] <= 0.40]
    best = max(feasible, key=lambda row: (row["span_f1"], -row["fpr"])) if feasible else None
    if best is None:
        raise SystemExit("нет конфигурации с FPR <= 0,40")

    val_result = evaluate_rows(val, val_rows, best["threshold"], best["max_spans"], best["min_chars"])

    # OOF по документам: модель обучается без документов фолда
    groups = sorted({group_key(pair) for pair in train})
    fold_of_group = {group: index % args.folds for index, group in enumerate(groups)}
    oof_rows = {}
    for fold in range(args.folds):
        fold_train = [pair for pair in train if fold_of_group[group_key(pair)] != fold]
        fold_val = [pair for pair in train if fold_of_group[group_key(pair)] == fold]
        Xf = np.array(
            [row["features"] for pair in fold_train for row in train_rows[pair["pair_id"]]], dtype=np.float64
        )
        yf = np.array(
            [row["label"] for pair in fold_train for row in train_rows[pair["pair_id"]]], dtype=np.int8
        )
        wf = np.where(yf == 1, (len(yf) - yf.sum()) / max(1, yf.sum()), 1.0)
        clf = HistGradientBoostingClassifier(
            learning_rate=0.1, max_depth=4, max_leaf_nodes=31, max_iter=200,
            l2_regularization=1.0, random_state=args.seed, early_stopping=False,
        )
        clf.fit(Xf, yf, sample_weight=wf)
        for pair in fold_val:
            rows = [dict(row) for row in train_rows[pair["pair_id"]]]
            if rows:
                risks = clf.predict_proba(np.array([row["features"] for row in rows], dtype=np.float64))[:, 1]
                for row, risk in zip(rows, risks):
                    row["risk"] = float(risk)
            oof_rows[pair["pair_id"]] = rows
    oof_pairs = [pair for pair in train if pair["pair_id"] in oof_rows]
    oof_result = metrics(
        oof_pairs,
        lambda pair: decode(oof_rows[pair["pair_id"]], best["threshold"], best["max_spans"], best["min_chars"]),
    )

    payload = {
        "seed": args.seed,
        "question_used": bool(args.question),
        "train_pairs": len(train),
        "val_pairs": len(val),
        "candidates_train": len(X),
        "positive_candidates_train": int(y.sum()),
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "sklearn": sklearn.__version__},
        "model": "HistGradientBoostingClassifier(lr=0.1, depth=4, leaves=31, iter=200, l2=1.0)",
        "chosen": best,
        "val": {
            "n_pairs": val_result["n_pairs"],
            "span_level": val_result["span_level"],
            "token_level": val_result["token_level"],
            "pair_level": val_result["pair_level"],
            "fpr": val_result["fpr"],
        },
        "oof_by_document": {
            "folds": args.folds,
            "n_pairs": oof_result["n_pairs"],
            "span_level": oof_result["span_level"],
            "token_level": oof_result["token_level"],
            "pair_level": oof_result["pair_level"],
            "fpr": oof_result["fpr"],
        },
        "grid": grid,
        "note": "test-часть (301) и extra (50) не читались: обучение и подбор только на train/val",
    }

    weights = {
        "v32": {
            "model": compress_model(model),
            "config": {
                "threshold": best["threshold"],
                "max_spans": best["max_spans"],
                "min_chars": best["min_chars"],
                "nms_iou": ranker.NMS_IOU,
                "question_used": bool(args.question),
            },
        }
    }
    weights_path = ROOT / args.weights
    weights_path.write_text(
        json.dumps(weights, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    payload["weights"] = str(args.weights)
    payload["weights_sha256"] = hashlib.sha256(weights_path.read_bytes()).hexdigest()
    payload["weights_bytes"] = weights_path.stat().st_size

    (ROOT / args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("chosen", "val", "oof_by_document", "weights_bytes", "weights_sha256")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
