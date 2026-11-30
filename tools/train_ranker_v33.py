"""Ранжировщик v33: обучение на внешних span-размеченных наборах.

Почему v33
----------
Внутрипроектного train (549 пар) не хватает: v32 на нём дал Span F1 0,32,
на OOF 0,36. При этом в репозитории есть большие наборы с независимой
span-разметкой и **нулевым пересечением документов** с договорной частью:

* ``artifacts/ragtruth_ru/data_ru.jsonl`` — RAGTruth-ru, MIT, 6 721 train-пара;
* ``artifacts/new_data_v20/data.jsonl`` — 10 193 train-пары, CC-BY-4.0 / MIT.

Оба набора используются только как обучающие; вопрос пары не требуется.
Договорная отложенная часть (``gold1200_v3.jsonl``, split test/extra) этим
скриптом НЕ читается: её замер — отдельный, однократный шаг
``tools/evaluate_v33.py``.

Настройка порога — на ``gold_v3.jsonl`` split=val. OOF — по документам на
объединённом train (включая gold train), чтобы показать честное обобщение.
"""

import argparse
import hashlib
import json
import platform
import sys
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


def normalise_spans(pair):
    """Приводит разметку внешних наборов к {start, end}.

    В RAGTruth-ru у 1 615 train-пар есть неразмеченные записи
    (start=end=None, verified=False): это «предположительно есть искажение, но
    координаты не установлены». Такие записи выбрасываются — иначе они
    превращаются в ложные негативы и портят обучение. Пары, где после чистки
    не осталось ни одной размеченной записи, считаются негативными
    (разметка набора утверждает отсутствие подтверждённых искажений).
    """
    spans = []
    for item in pair.get("spans") or []:
        if not isinstance(item, dict):
            continue
        start, end = item.get("start"), item.get("end")
        if isinstance(start, int) and isinstance(end, int) and 0 <= start <= end:
            spans.append({"start": start, "end": end})
    return spans


def rows_for(pair, label_iou=0.5):
    answer = pair.get("model_output") or ""
    document = pair.get("document_text") or ""
    gold = normalise_spans(pair)
    if not answer.strip():
        return []
    context = document_context(document)
    rows = []
    for start, end, fragment in candidate_spans(answer):
        x = ranker.features(fragment, start, end, answer, document, context[0], context[2], context[1])
        best = max((iou(start, end, s["start"], s["end"]) for s in gold), default=0.0)
        rows.append({"start": start, "end": end, "text": fragment, "features": list(x), "label": 1 if best >= label_iou else 0})
    return rows


def decode(rows, threshold, max_spans, min_chars, nms_iou):
    chosen = []
    for item in sorted(rows, key=lambda row: (-row["risk"], row["start"])):
        if item["risk"] < threshold:
            break
        if len(chosen) >= max_spans:
            break
        if item["end"] - item["start"] + 1 < min_chars:
            continue
        if any(iou(item["start"], item["end"], other["start"], other["end"]) > nms_iou for other in chosen):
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
    return {"baseline": round(float(classifier._baseline_prediction[0, 0]), 6), "trees": trees, "n_features": ranker.FEATURE_COUNT}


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


def train_model(X, y, seed, iterations):
    weight = np.where(y == 1, (len(y) - y.sum()) / max(1, y.sum()), 1.0)
    classifier = HistGradientBoostingClassifier(
        learning_rate=0.08, max_depth=5, max_leaf_nodes=31, max_iter=iterations,
        l2_regularization=1.0, random_state=seed, early_stopping=False,
    )
    classifier.fit(X, y, sample_weight=weight)
    return classifier


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default="artifacts/gold_v3.jsonl")
    parser.add_argument("--extra", nargs="*", default=["artifacts/ragtruth_ru/data_ru.jsonl", "artifacts/new_data_v20/data.jsonl"])
    parser.add_argument("--iterations", type=int, default=300)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--weights", default="spanver/ranker_weights_v33.json")
    parser.add_argument("--report", default="artifacts/ranker_v33_report.json")
    args = parser.parse_args(argv)

    gold = read_jsonl(ROOT / args.gold)
    train_gold = [p for p in gold if p.get("split") == "train"]
    val = [p for p in gold if p.get("split") == "val"]
    assert train_gold and val

    sources = []
    extra_train = []
    for path in args.extra:
        rows = [p for p in read_jsonl(ROOT / path) if p.get("split") == "train"]
        sources.append({"path": path, "train_pairs": len(rows), "sha256": hashlib.sha256((ROOT / path).read_bytes()).hexdigest()})
        extra_train += rows

    print(f"gold train {len(train_gold)}, extra {len(extra_train)}, val {len(val)}", file=sys.stderr)

    def build(dataset):
        out = {}
        for index, pair in enumerate(dataset):
            rows = rows_for(pair)
            if rows:
                out[index] = rows
        return out

    gold_rows = build(train_gold)
    extra_rows = build(extra_train)
    val_rows = build(val)

    X = np.array(
        [row["features"] for rows in list(gold_rows.values()) + list(extra_rows.values()) for row in rows],
        dtype=np.float64,
    )
    y = np.array(
        [row["label"] for rows in list(gold_rows.values()) + list(extra_rows.values()) for row in rows],
        dtype=np.int8,
    )
    print(f"candidates {len(y)}, positives {int(y.sum())}", file=sys.stderr)

    classifier = train_model(X, y, args.seed, args.iterations)

    def score(rows_by_index):
        for rows in rows_by_index.values():
            if not rows:
                continue
            risks = classifier.predict_proba(np.array([r["features"] for r in rows], dtype=np.float64))[:, 1]
            for row, risk in zip(rows, risks):
                row["risk"] = float(risk)
        return rows_by_index

    score(val_rows)

    val_index = {id(pair): index for index, pair in enumerate(val)}
    grid = []
    for threshold in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        for max_spans in (1, 2, 3, 5):
            for min_chars in (0, 25):
                result = metrics(
                    val,
                    lambda pair, t=threshold, m=max_spans, c=min_chars: decode(
                        val_rows.get(val_index[id(pair)], []), t, m, c, ranker.NMS_IOU
                    ),
                )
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
    if not feasible:
        raise SystemExit("нет конфигурации с FPR <= 0,40")
    best = max(feasible, key=lambda row: (row["span_f1"], -row["fpr"]))
    val_result = metrics(
        val,
        lambda pair: decode(
            val_rows.get(val_index[id(pair)], []), best["threshold"], best["max_spans"], best["min_chars"], ranker.NMS_IOU
        ),
    )

    # OOF по документам на объединённом train
    combined = [(pair, gold_rows[i]) for i, pair in enumerate(train_gold) if i in gold_rows]
    combined += [(pair, extra_rows[i]) for i, pair in enumerate(extra_train) if i in extra_rows]

    def group(pair):
        ids = pair.get("doc_ids") or ([pair.get("doc_id")] if pair.get("doc_id") else [])
        return str(ids[0]) if ids else str(len(pair.get("document_text") or "")) + "|" + (pair.get("pair_id") or "")

    groups = sorted({group(pair) for pair, _rows in combined})
    fold_of = {name: index % args.folds for index, name in enumerate(groups)}
    oof = {}
    for fold in range(args.folds):
        fit = [(p, r) for p, r in combined if fold_of[group(p)] != fold]
        held = [(p, r) for p, r in combined if fold_of[group(p)] == fold]
        Xf = np.array([row["features"] for _p, rows in fit for row in rows], dtype=np.float64)
        yf = np.array([row["label"] for _p, rows in fit for row in rows], dtype=np.int8)
        model = train_model(Xf, yf, args.seed, args.iterations)
        for pair, rows in held:
            copy = [dict(row) for row in rows]
            risks = model.predict_proba(np.array([r["features"] for r in copy], dtype=np.float64))[:, 1]
            for row, risk in zip(copy, risks):
                row["risk"] = float(risk)
            oof[id(pair)] = copy
    # Метрики OOF считаем только на gold-train: формат разметки внешних наборов
    # отличается (в RAGTruth есть записи без координат), а метрика evaluate
    # определена для gold-формата. Скор OOF для внешних пар всё равно обучен
    # без своего фолда — это видно по fold_of.
    oof_pairs = [pair for pair, _rows in combined if id(pair) in oof and pair.get("pair_id", "").startswith("gold") or pair in train_gold]
    oof_pairs = [pair for pair, _rows in combined if id(pair) in oof and any(pair is item for item in train_gold)]
    oof_result = metrics(
        oof_pairs,
        lambda pair: decode(oof[id(pair)], best["threshold"], best["max_spans"], best["min_chars"], ranker.NMS_IOU),
    )

    weights = {
        "v33": {
            "model": compress_model(export_trees(classifier)),
            "config": {
                "threshold": best["threshold"],
                "max_spans": best["max_spans"],
                "min_chars": best["min_chars"],
                "nms_iou": ranker.NMS_IOU,
                "question_used": False,
            },
        }
    }
    weights_path = ROOT / args.weights
    weights_path.write_text(json.dumps(weights, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    report = {
        "seed": args.seed,
        "iterations": args.iterations,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "sklearn": sklearn.__version__},
        "data": {
            "gold_train_pairs": len(gold_rows),
            "extra_pairs": len(extra_rows),
            "val_pairs": len(val),
            "sources": sources,
            "licences": {"ragtruth_ru": "MIT", "new_data_v20": "CC-BY-4.0 + MIT (поле license в каждой паре)"},
        },
        "candidates": int(len(y)),
        "positive_candidates": int(y.sum()),
        "grid": grid,
        "chosen": best,
        "val": {
            "span_level": val_result["span_level"],
            "token_level": val_result["token_level"],
            "pair_level": val_result["pair_level"],
            "fpr": val_result["fpr"],
            "n_pairs": val_result["n_pairs"],
        },
        "oof_by_document": {
            "folds": args.folds,
            "n_pairs": oof_result["n_pairs"],
            "span_level": oof_result["span_level"],
            "token_level": oof_result["token_level"],
            "pair_level": oof_result["pair_level"],
            "fpr": oof_result["fpr"],
        },
        "weights": str(args.weights),
        "weights_sha256": hashlib.sha256(weights_path.read_bytes()).hexdigest(),
        "weights_bytes": weights_path.stat().st_size,
        "note": "договорная отложенная часть не читалась; её замер — tools/evaluate_v33.py",
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("chosen", "val", "oof_by_document", "weights_bytes")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
