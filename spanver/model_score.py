import json
import math
from pathlib import Path

from .evaluate import metrics
from .model_features import ENCODER_ID_VERSION, FEATURE_SCHEMA_VERSION, HEAD_FEATURES
from .module import MAX_SPANS, confidence, predict_type

HEAD_NAMES = HEAD_FEATURES

THRESHOLD_GRID = tuple(round(0.50 + 0.01 * step, 2) for step in range(50))
MAX_FPR = 0.40
TRAIN_LIMIT = 400
TRAIN_ITERATIONS = 1200
TRAIN_RATE = 1.5
TRAIN_L2 = 0.0005
TAIL = 6


def sigmoid(value):
    if value < -30:
        return 0.0
    if value > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-value))


def column_stats(vectors):
    width = len(vectors[0]) if vectors else 0
    mean = []
    scale = []
    for index in range(width):
        values = [row[index] for row in vectors]
        average = sum(values) / len(values)
        variance = sum((value - average) ** 2 for value in values) / len(values)
        mean.append(average)
        scale.append(math.sqrt(variance) or 1.0)
    return mean, scale


def normalize_row(row, mean, scale):
    return [1.0] + [(row[index] - mean[index]) / scale[index] if scale[index] else 0.0 for index in range(1, len(row))]


def train_head(vectors, labels, balance=True):
    mean, scale = column_stats(vectors)
    rows = [normalize_row(row, mean, scale) for row in vectors]
    width = len(rows[0])
    weights = [0.0] * width
    count = len(rows)
    positives = sum(labels)
    negatives = count - positives
    positive_weight = 1.0
    if balance and positives and negatives:
        positive_weight = min(50.0, negatives / positives)
    sample_weights = [positive_weight if label else 1.0 for label in labels]
    total_weight = sum(sample_weights) or 1.0
    for _ in range(TRAIN_ITERATIONS):
        gradient = [0.0] * width
        for row, label, sample in zip(rows, labels, sample_weights):
            total = sum(weight * value for weight, value in zip(weights, row))
            error = (sigmoid(total) - label) * sample
            for index in range(width):
                gradient[index] += error * row[index]
        for index in range(width):
            penalty = TRAIN_L2 * weights[index] if index else 0.0
            weights[index] -= TRAIN_RATE * (gradient[index] / total_weight + penalty)
    return {"weights": [round(value, 6) for value in weights], "mean": [round(value, 6) for value in mean], "scale": [round(value, 6) for value in scale]}


def head_risk(values, head):
    row = normalize_row(values, head["mean"], head["scale"])
    total = sum(weight * value for weight, value in zip(head["weights"], row))
    return round(sigmoid(total), 4)


COMBINE = "head"


def score_rows(rows, head, combine=False):
    scored = []
    for row in rows:
        values = row["values"]
        model_risk = head_risk(values, head)
        lexical_risk = values[-1] if values else 0.0
        risk = max(model_risk, lexical_risk) if combine else model_risk
        scored.append(
            {
                "start": row["start"],
                "end": row["end"],
                "support": row.get("support", 0.0),
                "risk": round(risk, 4),
                "model_risk": model_risk,
                "lexical_risk": round(lexical_risk, 4),
                "values": values,
            }
        )
    return scored


def select_spans(scored, threshold, max_spans=MAX_SPANS):
    chosen = [item for item in scored if item["risk"] >= threshold]
    chosen.sort(key=lambda item: (-item["risk"], item["start"]))
    return chosen[:max_spans]


def spans_payload(chosen, answer):
    payload = []
    for item in chosen:
        fragment = answer[item["start"] : item["end"] + 1]
        payload.append(
            {
                "start": item["start"],
                "end": item["end"],
                "risk": item["risk"],
                "type": predict_type(fragment, item["support"]),
                "confidence": confidence(item["risk"]),
            }
        )
    return payload


def make_predictor(table, answers, threshold, max_spans=MAX_SPANS):
    def predictor(pair):
        pair_id = pair.get("pair_id")
        scored = table.get(pair_id) or []
        chosen = select_spans(scored, threshold, max_spans)
        return spans_payload(chosen, answers.get(pair_id, ""))

    return predictor


def evaluate_with(table, pairs, threshold, max_spans=MAX_SPANS):
    answers = {pair.get("pair_id"): pair.get("model_output") or "" for pair in pairs}
    return metrics(pairs, make_predictor(table, answers, threshold, max_spans))


def scan_threshold(table, pairs, grid=THRESHOLD_GRID, max_fpr=MAX_FPR):
    best = None
    history = []
    for threshold in grid:
        result = evaluate_with(table, pairs, threshold)
        f1 = result["span_level"]["f1"]
        fpr = result["fpr"]
        history.append({"threshold": threshold, "f1": f1, "fpr": fpr})
        if fpr > max_fpr:
            continue
        if best is None or (f1, threshold) > (best["f1"], best["threshold"]):
            best = {"threshold": threshold, "f1": f1, "fpr": fpr}
    if best is None:
        best = {"threshold": float(grid[-1]), "f1": 0.0, "fpr": 1.0}
    return best, history


def label_rows(rows, gold):
    labelled = []
    for row in rows:
        label = 0
        for span in gold:
            left = max(row["start"], span["start"])
            right = min(row["end"], span["end"])
            if right < left:
                continue
            union = max(row["end"], span["end"]) - min(row["start"], span["start"]) + 1
            if union and (right - left + 1) / union >= 0.5:
                label = 1
                break
        labelled.append(label)
    return labelled


def training_subset(pairs, limit=TRAIN_LIMIT):
    positives = []
    negatives = []
    for pair in sorted(pairs, key=lambda item: item.get("pair_id") or ""):
        if pair.get("spans"):
            positives.append(pair)
        else:
            negatives.append(pair)
    chosen = positives[:limit]
    room = limit - len(chosen)
    if room > 0:
        chosen = chosen + negatives[:room]
    return chosen


def load_table(path):
    target = Path(path)
    if not target.exists():
        return {}
    table = {}
    with open(target, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            table[row["pair_id"]] = row["rows"]
    return table


def save_table(table, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        for pair_id in sorted(table):
            handle.write(json.dumps({"pair_id": pair_id, "rows": table[pair_id]}, ensure_ascii=False) + "\n")
    return target


def ai_share(scored, answer):
    # Historical aggregate rows can supply grounding, not provenance of AI.
    # Never average head risks: the classifier predicts factual mismatch, not
    # response-source mixture fraction.
    from .share_calibration import predict
    weighted, total = 0.0, 0
    for row in scored:
        size = row['end'] - row['start'] + 1
        weighted += size * (1.0-row['values'][7])
        total += size
    return predict(weighted/total if total else 0.0, backend='model')


HEAD_FILE = str(Path(__file__).with_name("model_head.json"))


HEAD_SCHEMA_VERSION = "spanver-model-head-v1"


class HeadMissing(RuntimeError):
    pass


class HeadInvalid(HeadMissing):
    """Unavailable head, including corrupt, unbound or incompatible metadata."""


def _valid_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _validate_head(data):
    if not isinstance(data, dict):
        raise HeadInvalid("model head must be a JSON object")
    if (data.get("schema") != HEAD_SCHEMA_VERSION or data.get("encoder_id_version") != ENCODER_ID_VERSION
            or data.get("feature_schema_version") != FEATURE_SCHEMA_VERSION):
        raise HeadInvalid("model head schema/encoder identity/feature version mismatch; refit on the approved registry")
    if data.get("features") != list(HEAD_NAMES):
        raise HeadInvalid("model head features/order differ from the active feature schema")
    for name in ("weights", "mean", "scale"):
        values = data.get(name)
        if not isinstance(values, list) or len(values) != len(HEAD_NAMES) or not all(_valid_number(value) for value in values):
            raise HeadInvalid(f"model head {name} must have one finite numeric value per feature")
    if any(value <= 0 for value in data["scale"]):
        raise HeadInvalid("model head scales must be strictly positive")
    threshold = data.get("threshold")
    if not _valid_number(threshold) or not 0.0 <= threshold <= 1.0:
        raise HeadInvalid("model head requires an explicit finite threshold in [0, 1]")
    sha = data.get("weights_sha256")
    if not isinstance(sha, str) or len(sha) != 64 or any(char not in "0123456789abcdef" for char in sha):
        raise HeadInvalid("model head requires the exact encoder bundle SHA-256")


def save_head(path, head, threshold, sha, extra=None):
    payload = {
        "schema": HEAD_SCHEMA_VERSION,
        "encoder_id_version": ENCODER_ID_VERSION,
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
        "features": list(HEAD_NAMES),
        "weights": head["weights"],
        "mean": head["mean"],
        "scale": head["scale"],
        "threshold": threshold,
        "weights_sha256": sha,
    }
    if extra:
        if not isinstance(extra, dict) or set(extra) & set(payload):
            raise HeadInvalid("extra head metadata cannot override model/schema/encoder binding")
        payload.update(extra)
    _validate_head(payload)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return target


def load_head(path=HEAD_FILE):
    target = Path(path)
    if not target.exists():
        raise HeadMissing(f"веса головки не найдены: {target}")
    if target.is_symlink() or any(parent.is_symlink() for parent in target.parents):
        raise HeadInvalid("model head/parents must not be symlinks")
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise HeadInvalid("model head is unreadable or invalid JSON") from error
    if isinstance(data, dict) and data.get("schema") == "lexical-token-ensemble-v1":
        from .ensemble import load_head as load_ensemble_head
        ensemble_head = load_ensemble_head(path)
        return dict(ensemble_head, ensemble_head=ensemble_head)
    _validate_head(data)
    return {
        "head": {"weights": data["weights"], "mean": data["mean"], "scale": data["scale"]},
        "threshold": data["threshold"], "features": data["features"],
        "weights_sha256": data["weights_sha256"],
    }


def verify_model(answer, document, weights, head_path=HEAD_FILE, threshold=None, max_spans=MAX_SPANS):
    from .model_features import MAX_MODEL_CANDIDATES, load_model, pair_features, weights_files, weights_sha

    weights_files(weights)
    pack = load_head(head_path)
    if "ensemble_head" in pack:
        from .ensemble import verify_ensemble
        return verify_ensemble(answer, document, weights, head_path)
    if pack["weights_sha256"] != weights_sha(weights):
        raise HeadInvalid("model head encoder bundle SHA-256 mismatch (weights/config/tokenizer); refit the matching head")
    limit = pack["threshold"] if threshold is None else threshold
    if not _valid_number(limit) or not 0.0 <= limit <= 1.0:
        raise HeadInvalid("model threshold must be finite and in [0, 1]")
    if type(max_spans) is not int or max_spans < 1:
        raise HeadInvalid("model max_spans must be a positive integer")
    bundle = load_model(weights)
    if bundle["sha"] != pack["weights_sha256"]:
        raise HeadInvalid("encoder bundle changed while loading the model")
    text = answer or ""
    rows = pair_features(bundle, text, document or "", MAX_MODEL_CANDIDATES)
    from .module import verify as lexical_verify
    from .share_calibration import model_signal, predict as calibrate_source_share
    from .model_features import answer_token_features
    source_raw = lexical_verify(text, document or '')['meta']['ai_share_raw']
    source_raw = model_signal(source_raw, answer_token_features(bundle, text, document or ''))
    scored = score_rows(rows, pack["head"])
    chosen = select_spans(scored, limit, max_spans)
    return {
        "spans": spans_payload(chosen, text),
        "ai_share": calibrate_source_share(source_raw, backend="model"),
        "meta": {
            "answer_len": len(text),
            "doc_len": len(document or ""),
            "n_spans": len(chosen),
            "backend": "model",
            "ai_share_raw": source_raw,
            "ai_share_scope": "synthetic source-mixture curve; not verified AI authorship",
            "candidates": len(rows),
            "weights_key": bundle["sha"][:16],
        },
    }
