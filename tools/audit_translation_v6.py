"""Audit the existing completed RAGTruth translation in CI; never retranslate."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.auxiliary_census_v6 import records, deny_protected_opens
from tools.protocol_common import provenance, sha256, write_json
from tools.span_coordinates import CoordinateError, EXCLUSIVE, INCLUSIVE, length_summary, to_inclusive
from tools.translate_ragtruth_actions import build_plan, cyrillic_share

SOURCE_RUN = 46279155125
SOURCE_SHA = "830ebd7257b5853b687615db3c9bb0e2f63a124f"
MFAVA_BLOB = "5ceadcb8d156b89782f9386614cdaa1c5de5dedd"


def unique(folder, name, *, required=True):
    paths = list(Path(folder).rglob(name))
    if len(paths) == 1:
        return paths[0]
    if required:
        raise ValueError("requires one recovered translation artifact file: " + name)
    return None


def run(args):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("SPANVER_ACCEPTANCE"):
        raise ValueError("translation corpus audit is CI-only without held access")
    deny_protected_opens()
    folder = Path(args.recovered)
    run = json.loads(Path(args.source_run).read_text())
    jobs = json.loads(Path(args.source_jobs).read_text())["jobs"]
    if run["id"] != SOURCE_RUN or run["head_sha"] != SOURCE_SHA or run["conclusion"] != "success" or run["run_attempt"] != 1:
        raise ValueError("translation recovery source identity changed")
    responses = list(records(ROOT / "Dataset/RAGTruth_en/response.jsonl"))
    sources = {str(s["source_id"]): s for s in records(ROOT / "Dataset/RAGTruth_en/source_info.jsonl")}
    chosen, items, _ = build_plan(responses, sources, "spans", 6)
    expected = {(item["kind"], item["key"]) for item in items if item["chars"] > 0}
    bundle_path = unique(folder, "translations.jsonl.gz", required=False)
    actual, bundle_errors, engines = {}, Counter(), Counter()
    if bundle_path:
        with gzip.open(bundle_path, "rt", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                key = row.get("kind"), row.get("key")
                if key in actual:
                    bundle_errors["duplicate_keys"] += 1
                    bundle_errors["conflicting_duplicate_keys"] += actual[key] != row
                actual[key] = row
                if not isinstance(row.get("ru"), str) or not row["ru"].strip():
                    bundle_errors["empty_translation"] += 1
                engines[str(row.get("engine"))] += 1
    progress = json.loads(unique(folder, "progress.json").read_text())
    progress_keys = {(item["kind"], item["key"]) for item in progress["items"]}
    data_path = unique(folder, "data_ru.jsonl")
    en_path = unique(folder, "original_en.jsonl")
    russian = list(records(data_path))
    originals = {p["pair_id"]: p for p in records(en_path)}
    counters, methods, source_types = Counter(), Counter(), Counter()
    lengths, ratios = [], []
    per_pair = {}
    for p in russian:
        spans = p.get("spans", [])
        raw = originals.get(p["pair_id"])
        if not raw:
            counters["missing_original_pair"] += 1
            continue
        ratios.append(len(p["model_output"]) / max(1, len(raw["model_output"])))
        flags = []
        if cyrillic_share(p["model_output"]) < .6:
            counters["response_cyrillic_share_below_0.6"] += 1
            flags.append("low_cyrillic_share")
        for s in raw.get("spans", []):
            try:
                to_inclusive(raw["model_output"], s["start"], s.get("end_exclusive", s.get("end")),
                             source_convention=EXCLUSIVE, annotated_text=s.get("text"))
            except CoordinateError:
                counters["original_EN_coordinate_or_text_error"] += 1
        for s in spans:
            counters["spans_total"] += 1
            source_types[str(s.get("label_type"))] += 1
            if s.get("verified") is not True:
                counters["unverified_algorithmic_transfer"] += 1
                flags.append("unverified_span")
                continue
            counters["algorithmic_verified_flag"] += 1
            methods[str(s.get("method"))] += 1
            if str(s.get("method", "")).startswith("fuzzy"):
                counters["fuzzy_transfer_NOT_human_verification"] += 1
                flags.append("fuzzy_transfer")
            try:
                value = to_inclusive(p["model_output"], s["start"], s["end"],
                                     source_convention=INCLUSIVE, annotated_text=s.get("text"))
                lengths.append(value["end"] - value["start"] + 1)
            except CoordinateError:
                counters["RU_coordinate_or_text_error"] += 1
                flags.append("coordinate_or_text_error")
        per_pair[p["pair_id"]] = sorted(set(flags))
    sample_ids = sorted(per_pair, key=lambda key: hashlib.sha256(key.encode()).hexdigest())[:32]
    sample = [{"pair_id": ident, "mechanical_flags": per_pair[ident],
               "human_semantic_review": "not_performed"} for ident in sample_ids]
    mfava_path = ROOT / "Dataset/mFAVA_ru/test.json"
    raw = mfava_path.read_bytes()
    git_blob_sha1 = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    shard_jobs = {str(i): [j for j in jobs if j["name"] == f"translate ({i})"] for i in range(6)}
    shard_status = {key: {"found": len(value), "conclusion": value[0]["conclusion"] if len(value) == 1 else None,
                          "job_id": value[0]["id"] if len(value) == 1 else None} for key, value in shard_jobs.items()}
    tracked_match = {name: sha256(unique(folder, name)) == sha256(ROOT / "artifacts/ragtruth_ru" / name)
                     for name in ("data_ru.jsonl", "original_en.jsonl", "plan.json", "progress.json", "verify.json")}
    complete = bool(bundle_path) and set(actual) == expected and progress_keys == expected and not any(bundle_errors.values())
    report = {"schema": "translation-audit-v6-v1", "provenance": provenance(),
              "translation_source": {"run_id": SOURCE_RUN, "head_sha": SOURCE_SHA, "run_attempt": 1,
                  "run_url": run["html_url"], "conclusion": run["conclusion"], "shard_status": shard_status},
              "no_translation_dispatched": True, "bundle_present": bool(bundle_path),
              "bundle_sha256": sha256(bundle_path) if bundle_path else None,
              "bundle_expected_keys": len(expected), "bundle_actual_unique_keys": len(actual),
              "bundle_missing_keys": len(expected - set(actual)), "bundle_unplanned_keys": len(set(actual) - expected),
              "bundle_errors": dict(bundle_errors), "bundle_complete": complete,
              "progress_keys": len(progress_keys), "progress_missing_keys": len(expected - progress_keys),
              "translation_engines": dict(engines), "tracked_artifact_matches_recovered": tracked_match,
              "planned_positive_response_pairs": len(chosen), "aligned_pairs": len(russian),
              "aligned_original_pairs": len(originals), "coordinate_and_transfer_counts": dict(counters),
              "transfer_methods": dict(methods), "source_types": dict(source_types),
              "verified_flag_span_lengths": length_summary(lengths), "RU_EN_response_length_ratios": length_summary(ratios),
              "sample_rule": "first32 by SHA256(pair_id), fixed before sample inspection; mechanical flags only",
              "sample": sample, "human_translation_quality_agreement": None,
              "Russian_human_verified_spans": None,
              "quality_limit": "verified is a transfer algorithm flag, often fuzzy, NOT Russian human verification. Sample script/coordinate checks do not establish semantic translation correctness.",
              "two_RU_collections_are_distinct": {"Dataset_RAGTruth_ru": "6000 positive +1500 negative piecewise Google MT from earlier translation; research silver experiment uses only this collection", "artifacts_ragtruth_ru": "7664 span-positive whole-field Actions translations with aligned/unverified spans; audit only, not silently substituted into the experiment"},
              "mfava_source_identity": {"local_git_blob_sha1": git_blob_sha1, "upstream_combined_gold_blob_sha1": MFAVA_BLOB,
                  "exact_primary_source_blob_match": git_blob_sha1 == MFAVA_BLOB,
                  "repository": "https://github.com/WorldHellow/mHallucinations-LLM",
                  "revision": "41a57fdfce79e05bfa8a943ff4e92517c6b9309d",
                  "path": "datasets/hallucination_detection/gold-languages/combined_gold_languages.json",
                  "method_evidence": "primary README: gold human annotations in five languages; exact blob is under gold-languages and has separate gold_annotations/silver_annotations fields; individual annotator IDs and original annotation guide absent",
                  "license": "CC-BY4 reported in ARBML/masader catalog; primary GitHub has no LICENSE. Do not assert independently verified unrestricted rights or redistribute new source copies."},
              "protected_files_opened": [], "all_pass": complete and len(russian) == len(chosen) and all(v["conclusion"] == "success" for v in shard_status.values()) and not counters["RU_coordinate_or_text_error"]}
    write_json(ROOT / args.out / "translation-audit-v6.json", report)
    return 0 if report["all_pass"] else 2


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recovered", required=True)
    p.add_argument("--source-run", required=True)
    p.add_argument("--source-jobs", required=True)
    p.add_argument("--out", default="out/v6-auxiliary-qc")
    return run(p.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
