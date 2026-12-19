"""Source-bound, corpus-free V7 streaming-gradient / int8 investigation.

This is a NEW registration, never a repeat of pilot001/002. The only model
inputs are immutable pilot002 ONNX exports; no backbone task fitting/download.
Local commands may inspect/compile source or fetch aggregate evidence, not run
fixtures/models. The historical controller/plan at c4ab235 stays immutable.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.v7_prepare_synthetic import read, regular
from tools.protocol_common import provenance, sha256, write_json
from tools import auto_v6_evidence as a, stage1_evidence as transport

BRANCH = "arena/a09b0669-smarty-chumkov"
REPOSITORY = "Igorr112323/Smarty_Chumkov"
WORKFLOW = ".github/workflows/v7-pilot-log-diagnostic.yml"
PLAN = "data/v7_integrity_plan.json"
REGISTRATION = "v7-integrity-001"
OUT = "out/v7-integrity"
PARENT_HEAD = "c4ab23513bffb69b7750f87be5535b3f453f3f57"
PARENT_PLAN_SHA = "6f431fb8a56b3331185b3751c46ad6ef2c5a526631ba94b3a85d08201b4356f0"
PARENT_RUN = 47683498608
PARENT_ARTIFACTS = {
    "small": {"id": 16002162052, "name": "v7-engineering-002-small-raw-exports-and-reports",
              "digest": "sha256:4be2d47fb638ab7f2ebe0948b999b885f92a600e56932ce1dfa9c87bf92c6287", "size_in_bytes": 214027194},
    "base": {"id": 16002595182, "name": "v7-engineering-002-base-raw-exports-and-reports",
             "digest": "sha256:2e6feb0c578551f60d2f10946d1dfb8333557eceb6cac38d422c5187316542d0", "size_in_bytes": 798040503},
}
RECIPE = {"seed": 20261203, "cpu_cores": 2, "torch_threads": 2, "interop_threads": 1,
          "shapes": [[1, 64], [2, 128], [1, 256]], "ort_intra_threads": 2, "ort_inter_threads": 1,
          "warmups": 1, "repeats": 3, "onnx_op_types": ["MatMul"], "per_channel": True,
          "variants": ["stored_parent_QInt8", "QInt8_reduce_range", "QUInt8_full_range"],
          "standalone_weight_budget_bytes": 530000000,
          "task_quality_preservation_measured": False, "runtime_candidate_selected": False}
DENIED = ("corpus_inputs_authorized", "pretrained_download_authorized", "task_training_authorized", "OOF_authorized",
          "calibration_authorized", "VAL_authorized", "held_authorized", "contract_speed_acceptance_authorized",
          "runtime_promotion_authorized", "release_authorized", "favorable_retry_authorized",
          "pilot_weights_for_task_initialization_authorized")
PIN_FILES = (
    WORKFLOW, "tools/v7_integrity.py", "tools/v7_quantization_diagnostic.py", "spanver/v7_streaming_mil.py",
    "tests/test_v7_streaming_mil.py", "tests/test_v7_integrity.py", "docs/protocol/v7-integrity.md",
    "docs/reports/v7-engineering-002.md", "data/v7_engineering_002_pilot_receipt.json",
    "data/v7_engineering_002_fixtures_receipt.json", "data/v7_window_mechanics_fixtures_receipt.json",
    "data/v7_manual_controller_PR_scope_receipt.json", "data/v7_engineering_pilot_002_plan.json",
    "data/v7_engineering_pilot_002_initial_plan.json", "data/v7_window_mechanics_plan.json",
    "data/v7_window_mechanics_initial_plan.json", "docs/reports/v7-evidence/engineering-pilot-002-small.json",
    "docs/reports/v7-evidence/engineering-pilot-002-base.json", "docs/reports/v7-evidence/engineering-002-fixtures.json",
    "docs/reports/v7-evidence/window-mechanics-fixtures.json", "spanver/v7_windows.py", "spanver/v7_token_model.py",
    "spanver/v7_synthetic.py", "tools/v7_engineering_pilot.py", "tools/v7_prepare_synthetic.py",
    "tools/protocol_common.py", "tools/auto_v6_evidence.py", "tools/stage1_evidence.py", "requirements-v7-engineering.txt",
    "requirements-stage1-modern.txt", "requirements-ci.txt", "requirements-train-lexical.txt", "tests/conftest.py",
    "tests/isolation/sitecustomize.py", "tests/isolation/unit_data_guard.py", "docs/protocol.md",
)
SCHEMAS = {"fixtures": "v7-integrity-fixtures-v1", "quantization": "v7-quantization-diagnostic-v1"}


def load_plan(*, root=ROOT):
    root = Path(root); p = read(root / PLAN)
    if (p.get("schema") != "v7-integrity-plan-v1" or p.get("registration") != REGISTRATION or p.get("recipe") != RECIPE
            or p.get("parent_run_id") != PARENT_RUN or p.get("parent_head_sha") != PARENT_HEAD
            or p.get("parent_plan_sha256") != PARENT_PLAN_SHA or p.get("parent_artifacts") != PARENT_ARTIFACTS
            or p.get("authored_streaming_fixtures_authorized") is not True
            or p.get("existing_corpus_free_ONNX_comparison_authorized") is not True
            or any(p.get(k) is not False for k in DENIED) or set(p.get("files_sha256", {})) != set(PIN_FILES)):
        raise ValueError("exact separate corpus-free gradient/quantization authority required")
    for name, expected in p["files_sha256"].items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or sha256(regular(root / rel)) != expected:
            raise ValueError("integrity source pin differs: " + name)
    receipt = read(root / "data/v7_engineering_002_pilot_receipt.json")
    if (receipt.get("run_id") != PARENT_RUN or receipt.get("head_sha") != PARENT_HEAD
            or receipt.get("plan_sha256") != PARENT_PLAN_SHA or receipt.get("conclusion") != "success"
            or receipt.get("aggregate_authenticated") is not True
            or sha256(root / "data/v7_engineering_pilot_002_plan.json") != PARENT_PLAN_SHA):
        raise ValueError("immutable authenticated parent engineering result required")
    for slot in PARENT_ARTIFACTS:
        spec = receipt["reports"][slot]
        if sha256(root / spec["path"]) != spec["sha256"]:
            raise ValueError("source-bound parent slot report required")
    return p


def context(stage):
    if (stage not in SCHEMAS or os.environ.get("SPANVER_V7_INTEGRITY_STAGE") != stage
            or os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("manual first-attempt exact-source corpus-free CI only")


def gh(path):
    return a.strict_json(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/" + path], timeout=60))


def sole_dispatch(p, *, root=ROOT, api=gh):
    if os.environ.get("SPANVER_V7_INTEGRITY_PLAN_SHA256") != sha256(Path(root) / PLAN):
        raise ValueError("explicit exact integrity plan SHA required")
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    history = api("actions/workflows/" + Path(WORKFLOW).name + "/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == BRANCH
           and r["display_title"] == "V7 integrity / quantization / " + REGISTRATION]
    if (history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]
            or current["path"] != WORKFLOW or current["head_sha"] != os.environ["GITHUB_SHA"]
            or current["event"] != "workflow_dispatch" or current["run_attempt"] != 1
            or (Path(root) / "data/v7_integrity_quantization_receipt.json").exists()):
        raise ValueError("one source-bound quantization investigation, no favorable numerical retry")


def validate(report):
    a.no_plaintext(report)
    if report.get("schema") not in SCHEMAS.values() or any(report.get(k) is not False for k in (
            "corpora_opened", "task_training_performed", "task_quality_measured", "VAL_or_held_opened",
            "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task")):
        raise ValueError("scoped authored/engineering evidence only, no task acceptance")
    if report["schema"] == SCHEMAS["fixtures"]:
        counts = [report.get(k) for k in ("tests", "failures", "errors", "skipped")]
        if (any(type(v) is not int or v < 0 for v in counts) or counts[0] < sum(counts[1:])
                or report.get("all_pass") is not (counts[0] > 0 and not any(counts[1:]))
                or report.get("pretrained_models_opened") is not False):
            raise ValueError("actual zero-skip authored JUnit, not an expected test count")
    elif (report.get("registration") != REGISTRATION or report.get("slot") not in PARENT_ARTIFACTS
            or type(report.get("execution_complete")) is not bool or type(report.get("all_pass")) is not bool
            or report.get("runtime_candidate_selected") is not False or report.get("new_backward_or_training_performed") is not False):
        raise ValueError("existing-export comparison only, no retraining or runtime selection")
    elif report["all_pass"] and (report["execution_complete"] is not True
            or set(report.get("variants", {})) != set(RECIPE["variants"])
            or any(v.get("finite_actual_int8_and_reload") is not True for v in report["variants"].values())):
        raise ValueError("complete actual finite/reload results for all fixed variants required")
    return report


def common(stage):
    return {"schema": SCHEMAS[stage], "registration": REGISTRATION, "provenance": provenance(),
            "plan_sha256": sha256(ROOT / PLAN), **{k: False for k in ("corpora_opened", "task_training_performed",
             "task_quality_measured", "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task")}}


def publish_junit(path, output):
    context("fixtures"); load_plan()
    path = Path(path)
    cases = list(ET.parse(regular(path)).getroot().iter("testcase")) if path.is_file() else []
    counts = {"tests": len(cases), **{k: sum(c.find(t) is not None for c in cases)
              for k, t in (("failures", "failure"), ("errors", "error"), ("skipped", "skipped"))}}
    report = {**common("fixtures"), **counts, "pretrained_models_opened": False,
              "authored_failure_diagnostics": [{"testcase": c.attrib.get("name"), "kind": t,
                  "authored_diagnostic": (c.find(t).text or "")[:18000]} for c in cases for t in ("failure", "error") if c.find(t) is not None],
              "all_pass": bool(cases) and not any(counts[k] for k in ("failures", "errors", "skipped"))}
    write_json(output, validate(report)); transport.publish(report)
    return report


def fetch(run_id, output, *, api=gh):
    run = api(f"actions/runs/{run_id}")
    title = run.get("display_title", "").split(" / ")
    if (run.get("path") != WORKFLOW or run.get("head_branch") != BRANCH or run.get("run_attempt") != 1
            or run.get("event") != "workflow_dispatch" or run.get("status") != "completed" or len(title) != 3
            or title[0] != "V7 integrity" or title[1] not in SCHEMAS or title[2] != REGISTRATION):
        raise ValueError("terminal first-attempt exact-workflow integrity run required")
    frames, page = {}, 1
    while True:
        comments = api(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for comment in comments:
            text = comment.get("body", "")
            if comment.get("user", {}).get("login") != "github-actions[bot]" or not text.startswith(transport.MARKER): continue
            frame = a.strict_json(text.split("```json\n", 1)[1].split("\n```", 1)[0])
            if str(frame.get("run_id")) != str(run_id): continue
            if (frame.get("schema") != "stage1-aggregate-frame-v1" or frame.get("head_sha") != run["head_sha"]
                    or type(frame.get("parts")) is not int or not 0 < frame["parts"] <= 200
                    or type(frame.get("part")) is not int or not 0 < frame["part"] <= frame["parts"]
                    or type(frame.get("bytes")) is not int or not 0 < frame["bytes"] <= a.MAX_BYTES
                    or not a.valid_sha(frame.get("sha256"))): raise ValueError("integrity evidence frame differs")
            parts = frames.setdefault((frame["sha256"], frame["bytes"], frame["parts"]), {})
            if frame["part"] in parts and parts[frame["part"]] != frame["data"]: raise ValueError("conflicting integrity frame")
            parts[frame["part"]] = frame["data"]
        if len(comments) < 100: break
        page += 1
    reports = {}
    for (digest, size, count), parts in frames.items():
        if set(parts) != set(range(1, count + 1)): raise ValueError("incomplete integrity evidence")
        raw = a.unpack(a.un64("".join(parts[i] for i in range(1, count + 1))), size)
        if a.sha(raw) != digest: raise ValueError("integrity evidence SHA differs")
        payload = a.strict_json(raw); report = payload.get("report", {})
        if report.get("schema") != SCHEMAS[title[1]]: continue  # Quantization includes its own fixture job.
        validate(report)
        if (payload.get("aggregate_public_files") != {} or report["provenance"]["sha"] != run["head_sha"]
                or str(report["provenance"]["run_id"]) != str(run_id) or str(report["provenance"]["run_attempt"]) != "1"):
            raise ValueError("source-bound aggregate only; no embedded raw model/data payloads")
        key = "fixtures" if title[1] == "fixtures" else report["slot"]
        if key in reports: raise ValueError("one actual result per scope/slot required")
        reports[key] = report
    if set(reports) != ({"fixtures"} if title[1] == "fixtures" else set(PARENT_ARTIFACTS)):
        raise ValueError("complete terminal integrity outcomes required")
    artifacts = api(f"actions/runs/{run_id}/artifacts?per_page=100"); jobs = api(f"actions/runs/{run_id}/jobs?per_page=100")
    if artifacts["total_count"] != len(artifacts["artifacts"]) or jobs["total_count"] != len(jobs["jobs"]):
        raise ValueError("complete artifact/job metadata required")
    out = Path(output)
    if out.is_symlink() or any(p.is_symlink() for p in out.parents): raise ValueError("regular output destination required")
    for key, report in reports.items():
        path = out / (key + ".json")
        if path.exists() and read(path) != report: raise ValueError("conflicting terminal evidence must not be overwritten")
        write_json(path, report)
    write_json(out / "_verified-run.json", {"run": run, "jobs": jobs, "artifacts": artifacts,
        "aggregate_authenticated": True, "task_or_speed_acceptance_claimed": False})
    print("Authenticated integrity aggregates only; no datasets, weights or raw matrices fetched")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guard", action="store_true"); parser.add_argument("--junit"); parser.add_argument("--out")
    parser.add_argument("--fetch", type=int); args = parser.parse_args()
    if args.guard and not any((args.junit, args.out, args.fetch)):
        stage = os.environ.get("SPANVER_V7_INTEGRITY_STAGE"); context(stage); p = load_plan()
        if stage == "quantization": sole_dispatch(p)
        print("Scoped authored replay or immutable corpus-free ONNX comparison, never task fitting")
    elif args.junit and args.out and not args.guard and args.fetch is None:
        if not publish_junit(args.junit, args.out)["all_pass"]: raise SystemExit(1)
    elif args.fetch is not None and args.out and not args.guard and not args.junit: fetch(args.fetch, args.out)
    else: raise ValueError("explicit guard, authored JUnit or authenticated aggregate fetch required")


if __name__ == "__main__": main()
