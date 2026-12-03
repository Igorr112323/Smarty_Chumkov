"""Fresh char-encoder experiment mechanics, independent of legacy rankers.

This is an encoder-component experiment, NOT a new accepted product backend.
No legacy model/feature cache is loaded; validation uses all frozen candidates.
"""
import hashlib
import json
import math
import platform
import random
import re

from spanver import local_model
from spanver.evaluate import confusion, iou
from spanver.protocol_candidates import CANDIDATE_UNIVERSE_VERSION, candidate_spans

EXPERIMENT = {
    "version": "clean-char-encoder-v1",
    "seed": 0, "threads": 1, "epochs": 3, "batch": 16, "learning_rate": 0.001,
    "adam_betas": [0.9, 0.999], "adam_eps": 1e-8, "weight_decay": 0.0,
    "config": {"dim": 64, "layers": 2, "heads": 4, "ff": 128, "positions": 256},
    "document_chars": 160, "fragment_chars": 80, "context_stride": 80,
    "train_candidates_per_class_per_pair": 3,
    "classification_threshold": 0.5,
    "candidate_universe": CANDIDATE_UNIVERSE_VERSION,
    "train_sampling": "up to cap per label per pair, SHA256 order of pair_id/start/end; labels only from train",
    "validation_sampling": "all audit candidates in source order; no label-based selection or threshold scan",
    "context_selection": "max distinct lowercase word overlap in fixed char windows; first window breaks ties; no learned score",
    "loss": "train: inverse-frequency class-weighted cross entropy; val: unweighted cross entropy",
}
SCOPE = "Fresh encoder component only; not complete runtime provenance, M1-M20 acceptance, calibration, or held authorization."
DISALLOWED_CLAIMS = ("runtime_promoted", "complete_runtime_provenance", "held_inference_authorized", "quality_acceptance")
WORD_RE = re.compile(r"\w+", re.UNICODE)


def object_sha(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def state_sha(model):
    digest = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        tensor = value.detach().cpu().contiguous()
        header = json.dumps([name, str(tensor.dtype), list(tensor.shape)], separators=(",", ":")).encode()
        digest.update(len(header).to_bytes(8, "big"))
        digest.update(header)
        raw = tensor.numpy().tobytes(order="C")
        digest.update(len(raw).to_bytes(8, "big"))
        digest.update(raw)
    return digest.hexdigest()


def context_for(document, fragment, spec):
    wanted = set(WORD_RE.findall(fragment.lower()))
    width, stride = spec["document_chars"], spec["context_stride"]
    best_start, best_overlap = 0, -1
    for start in range(0, len(document), stride):
        window = document[start:start + width]
        overlap = len(wanted & set(WORD_RE.findall(window.lower())))
        if overlap > best_overlap:
            best_start, best_overlap = start, overlap
    return document[best_start:best_start + width]


def examples(pairs, *, training, spec=EXPERIMENT):
    rows = []
    for pair in pairs:
        candidates = candidate_spans(pair["model_output"])
        labelled = []
        for start, end, fragment in candidates:
            label = int(any(iou(start, end, gold["start"], gold["end"]) >= 0.5 for gold in pair["spans"]))
            labelled.append({"pair_id": pair["pair_id"], "start": start, "end": end, "label": label, "fragment": fragment})
        if training:
            def order(row):
                return object_sha([row["pair_id"], row["start"], row["end"]])
            cap = spec["train_candidates_per_class_per_pair"]
            labelled = [row for label in (0, 1)
                        for row in sorted((row for row in labelled if row["label"] == label), key=order)[:cap]]
            labelled.sort(key=lambda row: (row["start"], row["end"]))
        for row in labelled:
            row["context"] = context_for(pair["document_text"], row["fragment"], spec)
            rows.append(row)
    if not rows:
        raise ValueError("no frozen candidates available for the encoder experiment")
    return rows


def encode_rows(tokenizer, rows, spec):
    encoded = []
    for row in rows:
        packed = local_model.encode(tokenizer, row["context"], row["fragment"], spec["document_chars"], spec["fragment_chars"])
        if packed is None:
            # Never silently alter validation membership to improve a result.
            raise ValueError("empty document/fragment cannot be encoded; candidate experiment aborted")
        if len(packed["ids"]) > spec["config"]["positions"]:
            raise ValueError("encoder context exceeds fixed position capacity")
        encoded.append((packed["ids"], row["label"]))
    return encoded


def batch_tensors(torch, encoded, indices, pad_id):
    width = max(len(encoded[index][0]) for index in indices)
    inputs = [encoded[index][0] + [pad_id] * (width - len(encoded[index][0])) for index in indices]
    return torch.tensor(inputs, dtype=torch.long), torch.tensor([encoded[index][1] for index in indices], dtype=torch.long)


def validate(torch, model, tokenizer, rows, spec):
    encoded = encode_rows(tokenizer, rows, spec)
    matrices = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    probabilities, total_loss = [], 0.0
    model.eval()
    with torch.no_grad():
        for start in range(0, len(encoded), spec["batch"]):
            indices = list(range(start, min(start + spec["batch"], len(encoded))))
            inputs, labels = batch_tensors(torch, encoded, indices, tokenizer.pad_id)
            logits, _, _ = model(inputs)
            total_loss += float(torch.nn.functional.cross_entropy(logits, labels, reduction="sum"))
            values = logits.softmax(dim=1)[:, 1].tolist()
            for index, probability in zip(indices, values):
                if not math.isfinite(probability):
                    raise ValueError("non-finite encoder validation probability")
                actual = encoded[index][1]
                predicted = probability >= spec["classification_threshold"]
                matrices["tp" if actual and predicted else "fn" if actual else "fp" if predicted else "tn"] += 1
                row = rows[index]
                probabilities.append([row["pair_id"], row["start"], row["end"], probability])
    return {
        "scope": "candidate classification only; these are not contract span/token/answer metrics",
        "candidates": len(encoded), "candidate_confusion": confusion(**matrices),
        "mean_cross_entropy": total_loss / len(encoded), "probabilities_sha256": object_sha(probabilities),
        "examples_sha256": object_sha(rows), "classification_threshold": spec["classification_threshold"],
        "fragment_truncated_candidates": sum(len(row["fragment"]) > spec["fragment_chars"] for row in rows),
    }


def fit(train_rows, *, spec=EXPERIMENT):
    # create() initializes every embedding/attention/FF/classifier tensor afresh.
    # It never accepts a directory/checkpoint, and no warm-start option exists.
    torch, model, tokenizer, config = local_model.create(config=spec["config"], seed=spec["seed"])
    torch.set_num_threads(spec["threads"])
    previous_determinism = torch.are_deterministic_algorithms_enabled()
    torch.use_deterministic_algorithms(True)
    try:
        initial_sha = state_sha(model)
        encoded = encode_rows(tokenizer, train_rows, spec)
        positive = sum(label for _, label in encoded)
        negative = len(encoded) - positive
        if not positive or not negative:
            raise ValueError("encoder fitting requires both training candidate classes")
        class_weights = torch.tensor([len(encoded) / (2 * negative), len(encoded) / (2 * positive)], dtype=torch.float32)
        optimizer = torch.optim.Adam(model.parameters(), lr=spec["learning_rate"], betas=tuple(spec["adam_betas"]),
                                     eps=spec["adam_eps"], weight_decay=spec["weight_decay"])
        loss_fn = torch.nn.CrossEntropyLoss(weight=class_weights)
        rng, history = random.Random(spec["seed"]), []
        for epoch in range(spec["epochs"]):
            model.train()
            indices = list(range(len(encoded)))
            rng.shuffle(indices)
            losses = []
            for start in range(0, len(indices), spec["batch"]):
                inputs, labels = batch_tensors(torch, encoded, indices[start:start + spec["batch"]], tokenizer.pad_id)
                optimizer.zero_grad(set_to_none=True)
                logits, _, _ = model(inputs)
                loss = loss_fn(logits, labels)
                if not bool(torch.isfinite(loss)):
                    raise ValueError("non-finite encoder training loss")
                loss.backward()
                optimizer.step()
                losses.append(float(loss.detach()))
            history.append(sum(losses) / len(losses))
            print(f"fresh encoder epoch {epoch + 1}/{spec['epochs']} completed", flush=True)
        model.eval()
        final_sha = state_sha(model)
        if final_sha == initial_sha:
            raise ValueError("encoder fit did not change any model parameter")
        details = {
            "initial_state_sha256": initial_sha, "state_sha256": final_sha,
            "train_candidates": len(encoded), "positive_train_candidates": positive, "negative_train_candidates": negative,
            "train_examples_sha256": object_sha(train_rows), "epoch_mean_batch_loss": history,
            "train_fragment_truncated_candidates": sum(len(row["fragment"]) > spec["fragment_chars"] for row in train_rows),
            "class_weights": class_weights.tolist(), "parameters": local_model.parameters(model), "config": config,
            "tokenizer_sha256": object_sha(tokenizer.vocab),
            "initialization": "fresh local_model.create; no pretrained, bundled checkpoint, cache or warm start",
            "versions": {"python": platform.python_version(), "torch": str(torch.__version__),
                         "numpy": __import__("numpy").__version__},
        }
        return torch, model, tokenizer, config, details
    finally:
        torch.use_deterministic_algorithms(previous_determinism)
