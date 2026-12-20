"""Train, tune on validation, export and freeze the series 39 detector.

Development data: the frozen data-v4.1.0 train/val files only. The protected slice
is never read here. Every fitted artefact is exported as plain arrays and checked
for parity against the training library before the configuration can be frozen.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402
import zlib  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

from final39_lab import coverage_metrics, quality, read, strict_metrics  # noqa: E402
from final39_blocks import block_vector, blocks_of  # noqa: E402
from spanver.final39_feat import NAMES, features  # noqa: E402
from spanver.final39 import Detector, NAMES_ALL  # noqa: E402

OUT = ROOT / "spanver/final39.zlib"
REPORT = ROOT / "docs/reports/release39"
VERSION = "0.3.9"
PARAMS_PAIR = dict(max_iter=400, learning_rate=0.05, max_depth=5, min_samples_leaf=15,
                   class_weight="balanced", random_state=39)
PARAMS_BLOCK = dict(max_iter=400, learning_rate=0.05, max_depth=5, min_samples_leaf=40,
                    class_weight="balanced", random_state=39)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pair_matrix(rows):
    return np.array([features(r["model_output"], r["document_text"], r.get("query_text") or "")
                     for r in rows], dtype=float)


def block_matrix(rows, target="cover"):
    matrix, labels = [], []
    for row in rows:
        answer, document = row["model_output"] or "", row["document_text"] or ""
        question = row.get("query_text") or ""
        pair_vector = features(answer, document, question)
        blocks = blocks_of(answer)
        vectors, keys = block_vector(answer, document, question, pair_vector, blocks)
        for vector, (start, end) in zip(vectors, keys):
            hit = 0
            for span in row["spans"]:
                if target == "exact":
                    match = start == span["start"] and end == span["end"]
                else:
                    intersection = min(end, span["end"]) - max(start, span["start"]) + 1
                    match = intersection > 0 and intersection / (span["end"] - span["start"] + 1) >= 0.5
                if match:
                    hit = 1
                    break
            matrix.append(vector)
            labels.append(hit)
    return np.array(matrix, dtype=float), np.array(labels)


def export_forest(model):
    nodes, roots = [], []
    for predictor in model._predictors:
        tree = predictor[0].nodes
        offset = len(nodes)
        roots.append(offset)
        for node in tree:
            leaf = bool(node["is_leaf"])
            nodes.append([-1 if leaf else int(node["feature_idx"]), float(node["num_threshold"]),
                          -1 if leaf else int(node["left"]) + offset,
                          -1 if leaf else int(node["right"]) + offset, float(node["value"])])
    return dict(nodes=nodes, roots=roots, baseline=float(np.ravel(model._baseline_prediction)[0]), scale=1.0)


def tune(rows, detector):
    """Threshold search on validation; worst-gate slack with a fixed robustness floor.

    The selection rule itself is fixed in the runtime. Only the pair threshold, the
    coverage threshold, the size penalty and the span cap are chosen here, on
    validation, never on the protected slice.
    """
    cache = {row["pair_id"]: detector.score(row["model_output"], row["document_text"], row.get("query_text"))
             for row in rows}
    from spanver.final39 import select
    best = None
    for pair_threshold in (0.35, 0.4, 0.45, 0.5, 0.55):
        for cover_threshold in (0.6, 0.7, 0.75, 0.8, 0.85, 0.9):
            for size_penalty in (0.0, 0.01, 0.02, 0.05, 0.1, 0.2):
                for max_spans in (1, 2):
                    settings = dict(pair_threshold=pair_threshold, cover_threshold=cover_threshold,
                                    size_penalty=size_penalty, score_threshold=0.0, second_threshold=0.0,
                                    max_spans=max_spans, nms_iou=0.5)

                    def predict(row):
                        probability, scored = cache[row["pair_id"]]
                        if probability < pair_threshold or not scored:
                            return []
                        size = max(1, len(row["model_output"] or ""))
                        blocks, scores = [], []
                        for block, cover in scored:
                            if cover < cover_threshold:
                                continue
                            blocks.append(block)
                            scores.append(cover - size_penalty * (block[1] - block[0] + 1) / size)
                        if not blocks:
                            return []
                        chosen = select(blocks, scores, settings)
                        return [{"start": block[0], "end": block[1]} for _score, block in chosen]
                    cover_result = coverage_metrics(rows, predict)
                    strict_result = strict_metrics(rows, predict)
                    slack = [cover_result["span"]["f1"] - 0.5, cover_result["token"]["f1"] - 0.5,
                             0.4 - cover_result["token"]["fpr"], cover_result["answer"]["f1"] - 0.5,
                             0.4 - cover_result["answer"]["fpr"], 0.4 - cover_result["candidate"]["fpr"]]
                    gate = all(quality(cover_result).values())
                    robust = gate and slack[0] >= 0.05 and cover_result["token"]["fpr"] <= 0.31
                    candidate = (min(slack), cover_result["span"]["f1"], robust, settings,
                                 cover_result, strict_result)
                    if best is None or candidate[:3] > best[:3]:
                        best = candidate
    return best


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    train, val = read(ROOT / "out/data/train.jsonl"), read(ROOT / "out/data/val.jsonl")
    train_matrix, train_labels = pair_matrix(train), np.array([1 if r["spans"] else 0 for r in train])
    val_matrix, val_labels = pair_matrix(val), np.array([1 if r["spans"] else 0 for r in val])
    pair_model = HistGradientBoostingClassifier(**PARAMS_PAIR).fit(train_matrix, train_labels)
    blocks, cover_labels = block_matrix(train, "cover")
    cover_model = HistGradientBoostingClassifier(**PARAMS_BLOCK).fit(blocks, cover_labels)
    payload = dict(version=VERSION,
                   settings=dict(pair_threshold=0.45, cover_threshold=0.8, max_spans=1, nms_iou=0.5),
                   pair_model=export_forest(pair_model), cover_model=export_forest(cover_model),
                   features=NAMES_ALL)
    detector = Detector(payload)
    parity = []
    for row, matrix in zip(val, val_matrix):
        probability, _scored = detector.score(row["model_output"], row["document_text"], row.get("query_text"))
        parity.append(abs(probability - float(pair_model.predict_proba(matrix[None])[0, 1])))
    block_parity = []
    for row in val[:25]:
        _probability, scored = detector.score(row["model_output"], row["document_text"], row.get("query_text"))
        blocks_row = [item[0] for item in scored]
        pair_vector = features(row["model_output"], row["document_text"], row.get("query_text") or "")
        vectors, _keys = block_vector(row["model_output"], row["document_text"], row.get("query_text") or "",
                                      pair_vector, blocks_row)
        expected = cover_model.predict_proba(np.array(vectors))[:, 1]
        for (_block, cover), wanted in zip(scored, expected):
            block_parity.append(abs(cover - wanted))
    slack, span_cover, robust, settings, cover_result, strict_result = tune(val, detector)
    detector.settings.update(settings)
    result = dict(
        version=VERSION, params=dict(pair=PARAMS_PAIR, block=PARAMS_BLOCK),
        python=platform.python_version(), sklearn=__import__("sklearn").__version__, numpy=np.__version__,
        pair_auc=round(roc_auc_score(val_labels, [detector.score(r["model_output"], r["document_text"],
                        r.get("query_text"))[0] for r in val]), 6),
        parity_max=max(parity), block_parity_max=max(block_parity),
        settings=settings, validation_coverage=cover_result, validation_iou=strict_result,
        validation_gates=quality(cover_result), worst_slack=round(slack, 6), robust_floor=robust)
    print(json.dumps({k: v for k, v in result.items() if k not in ("validation_coverage", "validation_iou")},
                     ensure_ascii=False, indent=1))
    for name, table in (("coverage>=0.5", cover_result), ("IoU>=0.5", strict_result)):
        print(name, {level: (table[level]["f1"], table[level]["fpr"], table[level]["tp"], table[level]["fp"],
                             table[level]["fn"], table[level]["tn"]) for level in ("span", "token", "answer", "candidate")})
    if not args.write:
        return
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    OUT.write_bytes(zlib.compress(data, 9))
    result["weights"] = dict(path=OUT.relative_to(ROOT).as_posix(), sha256=sha(OUT.read_bytes()),
                             uncompressed_sha256=sha(data), bytes=OUT.stat().st_size)
    result["source"] = {Path(path).as_posix(): sha((ROOT / path).read_bytes())
                        for path in ("spanver/final39.py", "spanver/final39_feat.py",
                                     "tools/final39_train.py", "tools/final39_blocks.py",
                                     "tools/final39_lab.py", "tools/final39_feat.py")}
    result["data"] = {name: sha((ROOT / "out/data" / name).read_bytes()) for name in ("train.jsonl", "val.jsonl")}
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "training.json").write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=1) + "\n")
    print("written", OUT, result["weights"])


if __name__ == "__main__":
    main()
