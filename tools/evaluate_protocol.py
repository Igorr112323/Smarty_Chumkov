"""CLI единого evaluator; protected splits доступны только явному acceptance run."""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver.evaluate import evaluate_pairs, load_split
from tools.protocol_common import log_access, provenance, require_acceptance, sha256, source_manifest
from tools.check_model_provenance import validate_runtime

TARGETS = {
    "span_f1_min": 0.55,
    "token_f1_min": 0.58,
    "pair_f1_min": 0.65,
    "token_fpr_max": 0.35,
    "pair_fpr_max": 0.30,
    "fragment_fpr_max": 0.20,
}


def target_status(result):
    checks = {
        "M1_span_f1": result["span_level"]["f1"] >= TARGETS["span_f1_min"],
        "M2_token_f1": result["token_level"]["f1"] >= TARGETS["token_f1_min"],
        "M3_pair_f1": result["pair_existence"]["f1"] >= TARGETS["pair_f1_min"],
        "M4_token_fpr": result["token_level"]["fpr"] <= TARGETS["token_fpr_max"],
        "M5_pair_fpr": result["pair_existence"]["fpr"] <= TARGETS["pair_fpr_max"],
        "M6_fragment_fpr": result["fragment_candidate_level"]["fpr"] <= TARGETS["fragment_fpr_max"],
    }
    return {"targets": TARGETS, "checks": checks, "all_pass": all(checks.values())}


def protected(dataset, split):
    name = Path(dataset).name.lower()
    return split not in {"train", "val", "train_extra"} or name == "gold.jsonl" or "gold1200" in name or "held" in name


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--split", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--question", action="store_true", help="Передавать query_text; baseline без вопроса — default.")
    parser.add_argument("--acceptance", action="store_true")
    parser.add_argument("--enforce-targets", action="store_true")
    parser.add_argument("--reason", default="")
    parser.add_argument("--access-log", default="out/acceptance/access.jsonl")
    args = parser.parse_args(argv)

    is_protected = protected(args.dataset, args.split)
    if is_protected and not (args.acceptance and os.environ.get("SPANVER_ACCEPTANCE") == "1"):
        raise SystemExit("protected data: разрешён только acceptance workflow с SPANVER_ACCEPTANCE=1")
    if args.acceptance and not is_protected:
        raise SystemExit("--acceptance используется только для protected dataset/split")

    dataset = Path(args.dataset)
    lineage = None
    if is_protected:
        require_acceptance(args.reason)
        # The workflow step alone is not a gate: direct manual invocation of
        # this CLI must also reject incomplete lineage BEFORE even hashing held.
        try:
            lineage = validate_runtime()
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            raise SystemExit(f"protected quality blocked: incomplete runtime provenance ({error})") from error
        held = lineage["held_dataset"]
        if args.split != "held" or dataset.name != held["name"] or args.question:
            raise SystemExit("protected quality uses only the approved held filename/split and document+answer baseline")
        log_access(args.access_log, [dataset], args.reason, "quality-evaluation",
                   expected_sha256={str(dataset.resolve()): held["sha256"]})
    pairs = load_split(dataset, args.split)
    if not pairs:
        raise SystemExit(f"пустой split {args.split} в {dataset}")
    # evaluate_pairs читает query_text; baseline должен быть строго document+answer.
    if not args.question:
        pairs = [dict(pair, query_text=None) for pair in pairs]
    result = evaluate_pairs(pairs)
    result.update(
        {
            "dataset": {"path": str(dataset), "split": args.split, "sha256": sha256(dataset), "pairs": len(pairs)},
            "question_mode": "with_question" if args.question else "document_plus_answer",
            "protected": is_protected,
            "acceptance": args.acceptance,
            "provenance": provenance(),
            "source_sha256": source_manifest(),
            "runtime_lineage": lineage,
            "target_status": target_status(result),
        }
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "dataset": result["dataset"],
        "span_f1": result["span_level"]["f1"],
        "token_f1": result["token_level"]["f1"],
        "token_fpr": result["token_level"]["fpr"],
        "pair_f1": result["pair_existence"]["f1"],
        "pair_fpr": result["pair_existence"]["fpr"],
        "fragment_fpr": result["fragment_candidate_level"]["fpr"],
        "target_status": result["target_status"],
    }, ensure_ascii=False, indent=2))
    if args.enforce_targets and not result["target_status"]["all_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
