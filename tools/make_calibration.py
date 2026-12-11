"""Build synthetic source mixtures from approved train/val, never legacy gold.

These are mechanical document-source/response-source sentence mixtures, NOT
verified human/AI-origin labels. They cannot establish M8 or fit/promote runtime
calibration. Real calibration still needs separately justified labels/protocol.
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.training_registry import load_registry

SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")
SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
SENTENCES_PER_MIXTURE = 40
MIN_SENTENCE = 40
MAX_SENTENCE = 220
SEED = 0
DOCUMENT_CHARS = 12000
SHARE_DEFINITION = "response-source sentence count / total sampled sentence count; not true AI-origin share"
SCOPE = "Synthetic registry source mixtures only; not M8 ground truth or runtime calibration acceptance."


def sentences(text):
    return [match.group(0).strip() for match in SENTENCE_RE.finditer(text)
            if MIN_SENTENCE <= len(match.group(0).strip()) <= MAX_SENTENCE]


def build_document(pairs):
    parts, total = [], 0
    for pair in pairs:
        document = pair["document_text"]
        if not document:
            continue
        parts.append(document)
        total += len(document) + 1
        if total >= DOCUMENT_CHARS:
            break
    return " ".join(parts)[:DOCUMENT_CHARS]


def pick(pool, count, rng):
    if count > len(pool):
        raise ValueError("insufficient source sentences; do not silently mislabel a shorter mixture")
    indexes = sorted(rng.sample(range(len(pool)), count))
    return [pool[index] for index in indexes]


def interleave(document, response):
    total = len(document) + len(response)
    fraction = len(response) / total if total else 0.0
    result, document_index, response_index = [], 0, 0
    for position in range(total):
        if round((position + 1) * fraction) > round(position * fraction) and response_index < len(response):
            result.append(("response", response[response_index]))
            response_index += 1
        elif document_index < len(document):
            result.append(("document", document[document_index]))
            document_index += 1
        elif response_index < len(response):
            result.append(("response", response[response_index]))
            response_index += 1
    return result


def build_mixtures(pairs, *, count=SENTENCES_PER_MIXTURE):
    """Pure transformation; usable with temporary synthetic fixtures in tests."""
    if type(count) is not int or count <= 0:
        raise ValueError("mixture sentence count must be a positive integer")
    document = build_document(pairs)
    document_pool = sentences(document)
    response_pool = [sentence for pair in pairs for sentence in sentences(pair["model_output"])]
    rows = []
    for requested in SHARES:
        rng = random.Random(SEED)
        n_document = int(round(count * (1.0 - requested)))
        n_response = count - n_document
        sampled = interleave(pick(document_pool, n_document, rng), pick(response_pool, n_response, rng))
        components, cursor = [], 0
        for source, text in sampled:
            components.append({"source": source, "text": text, "start": cursor, "end": cursor + len(text) - 1})
            cursor += len(text) + 1
        text = " ".join(component["text"] for component in components)
        rows.append({
            "share": n_response / count, "requested_share": requested, "share_definition": SHARE_DEFINITION,
            "text": text, "document": document, "n_document": n_document, "n_response": n_response,
            "chars": len(text), "components": components, "ai_origin_ground_truth": False,
        })
    return rows


def _output_path(path, root):
    path = Path(path)
    # Check both names: a symlinked parent must not make a protected lexical
    # destination appear to be an allowed external output, or vice versa.
    for candidate in (Path(path.absolute()), path.resolve()):
        if candidate.is_relative_to(root) and not candidate.is_relative_to(root / "out"):
            raise ValueError("synthetic mixtures may write only project out/ or an external output directory; cannot overwrite evidence or runtime")
    if path.is_symlink():
        raise ValueError("synthetic mixture outputs must not be symlinks")
    return path


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", help="Approved registry directory (default: out/data)")
    parser.add_argument("--split", choices=("train", "val"), default="train")
    parser.add_argument("--out", help="Synthetic mixture output (default: out/calibration/calib_mixture.jsonl)")
    parser.add_argument("--report", help="Metadata output (default: out/calibration/mixture-report.json)")
    args = parser.parse_args(argv)
    root = Path(root).resolve()
    try:
        output = _output_path(args.out or root / "out/calibration/calib_mixture.jsonl", root)
        report_path = _output_path(args.report or root / "out/calibration/mixture-report.json", root)
        if output.resolve() == report_path.resolve():
            raise ValueError("mixture and report must be different files")
        train, val, registry = load_registry(args.registry, root=root, with_provenance=True)
        rows = build_mixtures(train if args.split == "train" else val)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
    report = {
        "scope": SCOPE, "provenance": provenance(), "source_sha256": source_manifest(),
        "registry": registry, "mixture_source_split": args.split, "mixtures": len(rows),
        "output_sha256": sha256(output), "share_definition": SHARE_DEFINITION,
        "parameters": {"seed": SEED, "shares": SHARES, "sentences_per_mixture": SENTENCES_PER_MIXTURE,
                       "document_chars": DOCUMENT_CHARS, "min_sentence": MIN_SENTENCE, "max_sentence": MAX_SENTENCE},
        "ai_origin_ground_truth": False, "calibration_fitted": False,
        "runtime_promoted": False, "quality_acceptance": False,
    }
    write_json(report_path, report)
    print(json.dumps({"scope": SCOPE, "mixtures": len(rows), "sha256": report["output_sha256"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
