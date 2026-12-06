# SPDX-License-Identifier: MIT
# Original orchestration; see LICENSE-V7 and docs/reports/v7-learning-cycles.md.
"""V7 short numerical cycles: original synthetic data -> small token DL -> OOF.

The user explicitly waived the research/semantic-admission waiting barrier.
Semantic review runs alongside training, not as a pretraining prerequisite.
Reuse the accepted generator/loader/MIL/checkpoint/evaluator; no VAL or held IO.
All corpus/model execution belongs to manual CI. Raw rows/states stay in CI.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, require_acceptance, sha256, write_json
from tools.auto_v6_evidence import gh, regular, strict_json
from tools.stage1_evidence import publish

OUT = ROOT / "out/v7-learning"
SEED = 20261203
TRAIN_WORLDS = 834
DEV_WORLDS = 84
ITERATION = "small-ce-001"


def source_files():
    names = ["tools/v7_train.py", "spanver/v7_synthetic.py", "spanver/v7_token_labels.py", "spanver/v7_token_model.py",
             "spanver/v7_windows.py", "spanver/v7_streaming_mil.py", "spanver/v7_fit_engine.py", "spanver/v7_inputs.py",
             "tools/v7_train_inputs.py", "tools/v7_checkpoint.py", "spanver/evaluate.py", "requirements-stage1-modern.txt"]
    return {name: sha256(ROOT / name) for name in names}


def generate():
    from spanver import v7_synthetic as s
    from tools.v7_prepare_synthetic import check_opaque_isolation, partition_worlds, _jsonl, _journal
    from tools.data_quality import inspect_strict, split_integrity
    output = OUT / "generation"; output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    _journal(output / "generation-access.jsonl", {"phase": "intent_before_generation", "provenance": provenance(),
        "requested_train_pairs": 10000, "complete_world_train_pairs": TRAIN_WORLDS * 12,
        "user_authorized_training_before_sample_semantic_review": True})
    config = {"parameters": {"training_worlds": TRAIN_WORLDS, "synthetic_development_worlds": DEV_WORLDS,
                            "seed": SEED}}
    rows = []
    for index, split in partition_worlds(config).items():
        rows.extend(s.world_pairs(SEED, index, split=split))
    expected = {"train": TRAIN_WORLDS * 12, "synthetic_dev": DEV_WORLDS * 12}
    if Counter(row["split"] for row in rows) != Counter(expected):
        raise ValueError("complete requested role counts differ; no silent reduction")
    constructed = s.validate_collection(rows, expected_worlds=TRAIN_WORLDS + DEV_WORLDS)
    pools = {split: [r for r in rows if r["split"] == split] for split in expected}
    qc = {split: inspect_strict(items) for split, items in pools.items()}
    cross = split_integrity(pools)
    isolation = check_opaque_isolation(rows, strict_json(regular(ROOT / "data/protected_fingerprints.json").read_bytes()))
    if not all(v["ok"] for v in qc.values()) or not cross["ok"]:
        raise ValueError("constructed truth/coordinates/isolation checks failed; no repair")
    packet, key = s.sample_packet(pools["train"])
    for filename, items in [("synthetic_train.jsonl", pools["train"]), ("synthetic_dev.jsonl", pools["synthetic_dev"]),
                            ("semantic-review-blind.jsonl", packet), ("semantic-review-key.jsonl", key)]:
        _jsonl(output / filename, items)
    write_json(output / "structural-QC.json", {"constructed": constructed, "repository": qc,
                                               "split_integrity": cross, "opaque_isolation": isolation})
    names = ("synthetic_train.jsonl", "synthetic_dev.jsonl", "semantic-review-blind.jsonl", "semantic-review-key.jsonl", "structural-QC.json")
    report = {"schema": "v7-learning-generation-v1", "iteration": ITERATION, "provenance": provenance(),
              "generator_version": s.VERSION, "source_sha256": source_files(),
              "outputs": {name: {"sha256": sha256(output / name), "bytes": (output / name).stat().st_size} for name in names},
              "counts": {"pairs_by_role": expected, "source_worlds": constructed["source_worlds"],
                         "spans": constructed["spans"], "span_types": constructed["span_types"],
                         "claim_support_counts": constructed["claim_support_counts"], "dimensions": constructed["dimensions"],
                         "review_pairs": len(packet)},
              "structural_and_constructed_truth_QC_pass": True, "semantic_review_completed": False,
              "user_authorized_parallel_semantic_review": True, "research_completion_claimed": False,
              "universal_semantic_zero_noise_proven": False, "elapsed_seconds": time.perf_counter() - start,
              "existing_corpora_opened": False, "pretrained_models_opened": False, "VAL_or_held_opened": False,
              "training_performed": False, "all_pass": True}
    write_json(output / "generation.json", report)
    _journal(output / "generation-access.jsonl", {"phase": "completed", "report_sha256": sha256(output / "generation.json")})
    print(json.dumps({"pairs": expected, "review_pairs": len(packet), "elapsed_seconds": report["elapsed_seconds"]}), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("generate", "expand", "pretrain", "fold", "collect"))
    parser.add_argument("--fold", type=int, choices=range(5))
    args = parser.parse_args()
    require_acceptance("User-directed V7 numerical cycles: original synthesis and approved TRAIN only; VAL/held closed")
    if args.stage == "generate":
        report = generate()
        (OUT / "public").mkdir(parents=True, exist_ok=True)
        write_json(OUT / "public/generation.json", report)
        publish(report)
    else:
        from tools.v7_learning import run
        run(args.stage, args.fold)


if __name__ == "__main__": main()
