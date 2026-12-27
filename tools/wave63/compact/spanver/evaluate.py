"""Единый evaluator протокола 1.0.0 (docs/protocol.md)."""
import json
import os
import re
from pathlib import Path

from .module import verify
from .protocol_candidates import CANDIDATE_UNIVERSE_VERSION, candidate_spans

IOU_THRESHOLD = 0.5

PROTOCOL_VERSION = "1.0.0"
TOKEN_RE = re.compile(r"\S+")
FORMULAS = {
    "precision": "TP/(TP+FP)",
    "recall": "TP/(TP+FN)",
    "f1": "2*TP/(2*TP+FP+FN)",
    "fpr": "FP/(FP+TN)",
    "zero_denominator": 0,
}


def _protected_access(path, split=None):
    name = Path(path).name.lower()
    requires_acceptance = name == "gold.jsonl" or "gold1200" in name or "held" in name or (split is not None and split not in {"train", "val", "train_extra"})
    if not requires_acceptance:
        return
    try:
        logged = json.loads(os.environ.get("SPANVER_LOGGED_DATASETS", "[]"))
    except ValueError:
        logged = []
    allowed = (os.environ.get("SPANVER_ACCEPTANCE") == "1" and os.environ.get("GITHUB_ACTIONS") == "true"
               and os.environ.get("GITHUB_EVENT_NAME") in {"workflow_dispatch", "schedule"}
               and os.environ.get("GITHUB_RUN_ID") and os.environ.get("GITHUB_SHA")
               and isinstance(logged, list) and all(isinstance(item, str) for item in logged)
               and str(Path(path).resolve()) in logged)
    if not allowed:
        raise ValueError("protected dataset/split: use logged manual/nightly metrics.yml acceptance; development uses frozen train/val files")


def read_jsonl(path):
    _protected_access(path)
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def iou(first_start, first_end, second_start, second_end):
    intersection = min(first_end, second_end) - max(first_start, second_start) + 1
    if intersection <= 0:
        return 0.0
    union = max(first_end, second_end) - min(first_start, second_start) + 1
    return intersection / union if union else 0.0


def match_spans(predicted, gold, iou_threshold=IOU_THRESHOLD):
    """Однозначный matching baseline: predicted order, затем max IoU и исходный индекс gold."""
    used = set()
    matched = 0
    type_correct = 0
    for span in predicted:
        best = None
        for index, truth in enumerate(gold):
            if index in used:
                continue
            score = iou(span["start"], span["end"], truth["start"], truth["end"])
            if score < iou_threshold:
                continue
            key = (-score, index)
            if best is None or key < best[0]:
                best = (key, index)
        if best is not None:
            index = best[1]
            used.add(index)
            matched += 1
            if gold[index].get("type") == span.get("type"):
                type_correct += 1
    return matched, used, type_correct


def token_positions(text):
    return [(match.start(), match.end() - 1) for match in TOKEN_RE.finditer(text)]


def covered_tokens(text, intervals):
    positions = token_positions(text)
    covered = set()
    for index, (start, end) in enumerate(positions):
        if any(left <= start <= right or left <= end <= right for left, right in intervals):
            covered.add(index)
    return covered


def ratio(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def f1(precision, recall):
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def confusion(tp, fp, fn, tn=None):
    precision = ratio(tp, tp + fp)
    recall = ratio(tp, tp + fn)
    result = {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "fpr": ratio(fp, fp + tn) if tn is not None else None,
        "denominators": {
            "precision": tp + fp,
            "recall": tp + fn,
            "f1": 2 * tp + fp + fn,
            "fpr": fp + tn if tn is not None else None,
        },
    }
    return result


def metrics(pairs, predictor, iou_threshold=IOU_THRESHOLD):
    tp = fp = fn = 0
    pair_tp = pair_fp = pair_fn = 0
    pair_tn = 0
    legacy_tp = legacy_fp = legacy_fn = 0
    negatives = 0
    negatives_flagged = 0
    token_tp = token_fp = token_fn = token_tn = 0
    fragment_tp = fragment_fp = fragment_fn = fragment_tn = 0
    type_correct = 0
    out_of_universe = 0
    with_spans = 0
    for pair in pairs:
        answer = pair.get("model_output") or ""
        gold = pair.get("spans") or []
        if gold:
            with_spans += 1
        predicted = predictor(pair)
        matched, used, correct = match_spans(predicted, gold, iou_threshold)
        type_correct += correct
        tp += matched
        fp += len(predicted) - matched
        fn += len(gold) - matched

        actual_pair = bool(gold)
        predicted_pair = bool(predicted)
        if actual_pair and predicted_pair:
            pair_tp += 1
        elif not actual_pair and predicted_pair:
            pair_fp += 1
        elif actual_pair and not predicted_pair:
            pair_fn += 1
        else:
            pair_tn += 1

        if gold:
            if matched:
                legacy_tp += 1
            else:
                legacy_fn += 1
        else:
            negatives += 1
            if predicted:
                legacy_fp += 1
                negatives_flagged += 1

        gold_intervals = [(span["start"], span["end"]) for span in gold]
        predicted_intervals = [(span["start"], span["end"]) for span in predicted]
        gold_tokens = covered_tokens(answer, gold_intervals)
        predicted_tokens = covered_tokens(answer, predicted_intervals)
        token_tp += len(gold_tokens & predicted_tokens)
        token_fp += len(predicted_tokens - gold_tokens)
        token_fn += len(gold_tokens - predicted_tokens)
        token_tn += len(token_positions(answer)) - len(gold_tokens | predicted_tokens)

        selected = {(span["start"], span["end"]) for span in predicted}
        universe = candidate_spans(answer)
        universe_coordinates = {(start, end) for start, end, _ in universe}
        out_of_universe += sum((span["start"], span["end"]) not in universe_coordinates for span in predicted)
        for start, end, _fragment in universe:
            actual = any(iou(start, end, span["start"], span["end"]) >= iou_threshold for span in gold)
            flagged = (start, end) in selected
            if actual and flagged:
                fragment_tp += 1
            elif not actual and flagged:
                fragment_fp += 1
            elif actual and not flagged:
                fragment_fn += 1
            else:
                fragment_tn += 1

    span_result = confusion(tp, fp, fn, None)
    token_result = confusion(token_tp, token_fp, token_fn, token_tn)
    legacy_pair_result = confusion(legacy_tp, legacy_fp, legacy_fn, negatives - negatives_flagged)
    pair_result = confusion(pair_tp, pair_fp, pair_fn, pair_tn)
    fragment_result = confusion(fragment_tp, fragment_fp, fragment_fn, fragment_tn)
    fragment_result["universe_version"] = CANDIDATE_UNIVERSE_VERSION
    fragment_result["out_of_universe_predictions"] = out_of_universe
    fragment_result["candidate_universe_size"] = fragment_tp + fragment_fp + fragment_fn + fragment_tn
    return {
        "protocol_version": PROTOCOL_VERSION,
        "formulas": FORMULAS,
        "n_pairs": len(pairs),
        "n_pairs_with_spans": with_spans,
        "n_neg_pairs": negatives,
        "span_level": span_result,
        "token_level": token_result,
        "pair_existence": pair_result,
        "fragment_candidate_level": fragment_result,
        "legacy_pair_level": legacy_pair_result,
        # Старое поле сохранено для чтения исторических tools; M3/M5 используют pair_existence.
        "pair_level": legacy_pair_result,
        "fpr": pair_result["fpr"],
        "type_accuracy": ratio(type_correct, tp),
        "type_correct": type_correct,
        "iou_threshold": iou_threshold,
        "tokenization": {"pattern": TOKEN_RE.pattern, "coverage": "either token endpoint inside inclusive span"},
        "span_matching": "predicted order; unmatched gold with maximum IoU; original gold index tie-break",
    }


def evaluate_pairs(pairs, threshold=None, iou_threshold=IOU_THRESHOLD, max_spans=None, nms_iou=None, weights=None):
    def predictor(pair):
        return verify(
            pair.get("model_output") or "",
            pair.get("document_text") or "",
            threshold=threshold,
            weights=weights,
            max_spans=max_spans,
            nms_iou=nms_iou,
            question=pair.get("query_text"),
        )["spans"]

    return metrics(pairs, predictor, iou_threshold)


def load_split(path, split):
    _protected_access(path, split)
    return [pair for pair in read_jsonl(Path(path)) if pair.get("split") == split]


def run(path="out/data/val.jsonl", split="val", threshold=None):
    pairs = load_split(path, split)
    return evaluate_pairs(pairs, threshold=threshold)
