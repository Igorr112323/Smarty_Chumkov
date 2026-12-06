"""Authenticated, aggregate-only evidence for the separately registered corpus-free V7 continuation.

Never fetch source snapshots, exported weights, task matrices or datasets.
Technical failures remain failures; this helper does not rerun experiments.
"""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as a
from tools import stage1_evidence as transport
from tools.protocol_common import write_json

BRANCH = "arena/a09b0669-smarty-chumkov"
WORKFLOW = ".github/workflows/v7-engineering-pilot-002.yml"
SCHEMAS = {"fixtures": "v7-engineering-pilot-002-fixtures-v1", "pilot": "v7-engineering-pilot-002-model-v1"}


def validate(report):
    a.no_plaintext(report)
    if report.get("schema") not in SCHEMAS.values():
        raise ValueError("registered corpus-free engineering schema required")
    if any(report.get(k) is not False for k in ("corpora_opened", "task_training_performed", "task_quality_measured",
            "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task")):
        raise ValueError("engineering must not claim task corpus, quality, speed acceptance or task weights")
    if report["schema"] == SCHEMAS["fixtures"]:
        counts = [report.get(k) for k in ("tests", "failures", "errors", "skipped")]
        if (any(type(v) is not int or v < 0 for v in counts) or counts[0] < sum(counts[1:])
                or report.get("pretrained_models_opened") is not False
                or report.get("all_pass") is not (counts[0] > 0 and not any(counts[1:]))):
            raise ValueError("complete actual corpus-free authored JUnit required")
    elif (report.get("registration") != "v7-pilot-002" or report.get("slot") not in {"small", "base"}
            or type(report.get("execution_complete")) is not bool or type(report.get("all_pass")) is not bool):
        raise ValueError("fixed model slot and actual technical outcome required")
    elif report["all_pass"] and (report["execution_complete"] is not True
            or report.get("export", {}).get("standalone_budget_met") is not True
            or report["export"].get("native_fp32_parity_pass") is not True
            or report["export"].get("int8_offline_reload_exact") is not True
            or report.get("backward", {}).get("all_parameters_trainable") is not True):
        raise ValueError("technical success requires saved full-backward and real ONNX/reload proofs")
    return report


def publish(report):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("CI-only corpus-free pilot aggregate publication")
    transport.publish(validate(report))


def fetch(run_id, out, *, gh=a.gh):
    run = gh(f"actions/runs/{run_id}")
    if (run.get("path") != WORKFLOW or run.get("head_branch") != BRANCH or run.get("run_attempt") != 1
            or run.get("status") != "completed" or run.get("event") not in {"push", "workflow_dispatch"}):
        raise ValueError("terminal exact-source first-attempt corpus-free pilot run required")
    title = run["display_title"].split(" / ")
    if len(title) != 3 or title[0] != "V7 corpus-free engineering" or title[1] not in SCHEMAS or title[2] != "v7-pilot-002":
        raise ValueError("fixed registered engineering stage title required")
    frames, page = {}, 1
    while True:
        comments = gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for comment in comments:
            text = comment.get("body", "")
            if comment.get("user", {}).get("login") != "github-actions[bot]" or not text.startswith(transport.MARKER):
                continue
            frame = a.strict_json(text.split("```json\n", 1)[1].split("\n```", 1)[0])
            if str(frame.get("run_id")) != str(run_id):
                continue
            if (frame.get("schema") != "stage1-aggregate-frame-v1" or frame.get("head_sha") != run["head_sha"]
                    or type(frame.get("parts")) is not int or not 0 < frame["parts"] <= 200
                    or type(frame.get("part")) is not int or not 0 < frame["part"] <= frame["parts"]
                    or type(frame.get("bytes")) is not int or not 0 < frame["bytes"] <= a.MAX_BYTES
                    or not a.valid_sha(frame.get("sha256"))):
                raise ValueError("engineering frame SHA/source/size differs")
            parts = frames.setdefault((frame["sha256"], frame["bytes"], frame["parts"]), {})
            if frame["part"] in parts and parts[frame["part"]] != frame["data"]:
                raise ValueError("conflicting engineering evidence frame")
            parts[frame["part"]] = frame["data"]
        if len(comments) < 100:
            break
        page += 1
    reports = {}
    for (digest, size, count), parts in frames.items():
        if set(parts) != set(range(1, count+1)):
            raise ValueError("incomplete engineering aggregate")
        raw = a.unpack(a.un64("".join(parts[i] for i in range(1, count+1))), size)
        if a.sha(raw) != digest:
            raise ValueError("engineering content SHA differs")
        payload = a.strict_json(raw)
        r = payload.get("report", {})
        if r.get("schema") != SCHEMAS[title[1]]:
            continue  # manual pilot also has its own source-bound authored fixtures
        if payload.get("aggregate_public_files") != {}:
            raise ValueError("no embedded data, snapshots or model exports in public transport")
        validate(r)
        if (r["provenance"]["sha"] != run["head_sha"] or str(r["provenance"]["run_id"]) != str(run_id)
                or str(r["provenance"]["run_attempt"]) != "1"):
            raise ValueError("engineering CI provenance differs")
        key = "fixtures" if title[1] == "fixtures" else r["slot"]
        if key in reports:
            raise ValueError("one aggregate per fixed slot required")
        reports[key] = r
    expected = {"fixtures"} if title[1] == "fixtures" else {"small", "base"}
    if set(reports) != expected:
        raise ValueError("complete authored or two-slot terminal engineering outcomes required")
    artifacts = gh(f"actions/runs/{run_id}/artifacts?per_page=100")
    jobs = gh(f"actions/runs/{run_id}/jobs?per_page=100")
    if artifacts["total_count"] != len(artifacts["artifacts"]) or jobs["total_count"] != len(jobs["jobs"]):
        raise ValueError("complete engineering artifact/job metadata required")
    output = Path(out)
    if output.is_symlink() or any(p.is_symlink() for p in output.parents):
        raise ValueError("regular evidence destination required")
    output.mkdir(parents=True, exist_ok=True)
    for key, report in reports.items():
        write_json(output / (key + ".json"), report)
    write_json(output / "_verified-run.json", {"run": run, "artifacts": artifacts, "jobs": jobs,
               "aggregate_authenticated": True, "all_reported_technical_checks_pass": all(r["all_pass"] for r in reports.values()),
               "task_or_speed_acceptance_claimed": False})
    print("Authenticated corpus-free engineering aggregates only; no raw snapshots, exports or task inputs fetched")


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
        raise ValueError("explicit aggregate publish or authenticated fetch required")


if __name__ == "__main__":
    main()
