"""Authenticated V7 preparation aggregates, never corpora, packets or weights.

Uses the existing SHA-framed aggregate publisher without changing its closed
stage1 fetch scope. V7 has its own exact workflow/schema verification. Failed
fixture outcomes may be inspected honestly; they cannot become success receipts.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as a
from tools import stage1_evidence as transport
from tools.protocol_common import write_json

BRANCH = "arena/a09b0669-smarty-chumkov"
WORKFLOW = ".github/workflows/v7-data-preparation.yml"
SCHEMAS = {"fixtures": "v7-preparation-fixtures-v1", "prepare": "v7-synthetic-preparation-v1"}


def validate_public(report):
    a.no_plaintext(report)
    if report.get("schema") not in set(SCHEMAS.values()):
        raise ValueError("registered V7 preparation aggregate schema required")
    if report["schema"] == SCHEMAS["fixtures"]:
        if (report.get("authored_tiny_fixtures_only") is not True or report.get("corpora_opened") is not False
                or report.get("pretrained_models_opened") is not False
                or report.get("large_dataset_generated") is not False or report.get("task_training_performed") is not False):
            raise ValueError("fixture report must not claim corpus/model task work")
        counts = [report.get(k) for k in ("tests", "failures", "errors", "skipped")]
        if any(type(v) is not int or v < 0 for v in counts) or counts[0] < sum(counts[1:]):
            raise ValueError("actual complete authored JUnit counts required")
        passed = counts[0] > 0 and not any(counts[1:])
        if report.get("all_pass") is not passed:
            raise ValueError("fixture pass claim disagrees with saved JUnit")
    else:
        if (report.get("semantic_review_completed") is not False or report.get("dataset_admitted_for_training") is not False
                or report.get("universal_semantic_zero_noise_proven") is not False
                or report.get("existing_corpora_opened") is not False or report.get("pretrained_models_opened") is not False
                or report.get("training_or_model_inference_performed") is not False
                or report.get("VAL_or_held_opened") is not False or report.get("runtime_promoted") is not False):
            raise ValueError("preparation is NOT semantic admission or model/contract acceptance")
    return report


def publish(report):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("V7 aggregate publishing is CI only")
    validate_public(report)
    transport.publish(report)  # no embedded files; raw synthetic review stays in CI artifacts


def fetch(run_id, out, *, gh=a.gh):
    run = gh(f"actions/runs/{run_id}")
    if (run.get("path") != WORKFLOW or run.get("head_branch") != BRANCH or run.get("run_attempt") != 1
            or run.get("status") != "completed" or run.get("event") not in {"push", "workflow_dispatch"}):
        raise ValueError("terminal exact-source first-attempt V7 preparation run required")
    pieces = run["display_title"].split(" / ")
    if len(pieces) != 3 or pieces[0] != "V7 data preparation" or pieces[1] not in SCHEMAS or pieces[2] != "v7-preparation-001":
        raise ValueError("registered V7 preparation stage title required")
    expected = SCHEMAS[pieces[1]]
    frames, page = {}, 1
    while True:
        comments = gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for comment in comments:
            body = comment.get("body", "")
            if comment.get("user", {}).get("login") != "github-actions[bot]" or not body.startswith(transport.MARKER):
                continue
            f = a.strict_json(body.split("```json\n", 1)[1].split("\n```", 1)[0])
            if str(f.get("run_id")) != str(run_id):
                continue
            if (f.get("schema") != "stage1-aggregate-frame-v1" or f.get("head_sha") != run["head_sha"]
                    or type(f.get("parts")) is not int or not 0 < f["parts"] <= 200
                    or type(f.get("part")) is not int or not 0 < f["part"] <= f["parts"]
                    or type(f.get("bytes")) is not int or not 0 < f["bytes"] <= a.MAX_BYTES or not a.valid_sha(f.get("sha256"))):
                raise ValueError("invalid V7 aggregate frame source/size")
            bucket = frames.setdefault((f["sha256"], f["bytes"], f["parts"]), {})
            if f["part"] in bucket and bucket[f["part"]] != f["data"]:
                raise ValueError("conflicting V7 evidence frame")
            bucket[f["part"]] = f["data"]
        if len(comments) < 100:
            break
        page += 1
    payloads = []
    for (sha, size, n), parts in frames.items():
        if set(parts) != set(range(1, n + 1)):
            raise ValueError("incomplete V7 aggregate payload")
        raw = a.unpack(a.un64("".join(parts[i] for i in range(1, n + 1))), size)
        if a.sha(raw) != sha:
            raise ValueError("V7 aggregate content SHA differs")
        payload = a.strict_json(raw)
        if payload.get("report", {}).get("schema") == expected:
            payloads.append(payload)
    if len(payloads) != 1 or payloads[0].get("aggregate_public_files") != {}:
        raise ValueError("one schema-matched aggregate and no embedded raw files required")
    report = validate_public(payloads[0]["report"])
    if (report["provenance"]["sha"] != run["head_sha"]
            or str(report["provenance"]["run_id"]) != str(run_id)
            or str(report["provenance"].get("run_attempt")) != "1"):
        raise ValueError("V7 aggregate CI provenance differs")
    artifacts = gh(f"actions/runs/{run_id}/artifacts?per_page=100")
    jobs = gh(f"actions/runs/{run_id}/jobs?per_page=100")
    if artifacts["total_count"] != len(artifacts["artifacts"]) or jobs["total_count"] != len(jobs["jobs"]):
        raise ValueError("complete V7 run metadata required")
    output = Path(out)
    if output.is_symlink() or any(p.is_symlink() for p in output.parents):
        raise ValueError("regular aggregate output directory required")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "report.json", report)
    write_json(output / "_verified-run.json", {"run": run, "artifacts": artifacts, "jobs": jobs,
               "aggregate_authenticated": True, "run_scope_success": run["conclusion"] == "success" and report.get("all_pass") is True,
               "does_not_authorize_training_or_VAL": True})
    print("Authenticated V7 preparation aggregate; no corpus, review packets or weights downloaded")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish")
    parser.add_argument("--fetch", type=int)
    parser.add_argument("--out")
    args = parser.parse_args()
    if args.publish and args.fetch is None:
        publish(a.strict_json(a.regular(args.publish).read_bytes()))
    elif args.fetch is not None and args.out and not args.publish:
        fetch(args.fetch, args.out)
    else:
        raise ValueError("explicit V7 aggregate publish or authenticated fetch required")


if __name__ == "__main__":
    main()
