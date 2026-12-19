"""New source-bound authored-only V7 TRAIN-loader/checkpoint mechanics fixtures.

No corpus/model download or task training stage exists. The previous integrity
controller is terminal at1683d26; its plans/negative findings are NOT repinned.
Local execution is limited to source checks and aggregate-only evidence fetch.
"""
import argparse
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as a, stage1_evidence as transport
from tools.protocol_common import provenance, sha256, write_json

BRANCH = "arena/a09b0669-smarty-chumkov"
REPOSITORY = "Igorr112323/Smarty_Chumkov"
WORKFLOW = ".github/workflows/v7-pilot-log-diagnostic.yml"
REGISTRATION = "v7-training-infrastructure-001"
TITLE = "V7 training infrastructure / fixtures / " + REGISTRATION
PLAN = "data/v7_training_infrastructure_plan.json"
OUT = "out/v7-training-infrastructure-fixtures"
SCHEMA = "v7-training-infrastructure-authored-fixtures-v1"
TEST_FILES = ("tests/test_v7_inputs.py", "tests/test_v7_train_inputs.py", "tests/test_v7_fit_engine.py",
              "tests/test_v7_checkpoint.py", "tests/test_v7_training_infrastructure.py", "tests/test_v7_streaming_mil.py")
DENIED = ("corpus_inputs_authorized", "real_gold551_read_authorized", "pretrained_download_authorized", "task_training_authorized",
          "large_generation_authorized", "OOF_authorized", "calibration_authorized", "VAL_authorized", "held_authorized",
          "contract_speed_acceptance_authorized", "runtime_promotion_authorized", "release_authorized", "production_resume_authorized")
MEASURED_FALSE = ("corpora_opened", "real_gold551_opened", "pretrained_models_opened", "large_dataset_generated",
                  "task_training_performed", "OOF_training_performed", "VAL_or_held_opened", "contract_speed_gate_measured",
                  "runtime_promoted", "production_resume_authorized")
PARENT = {"registration": "v7-integrity-001", "head_sha": "1683d263c3d57172a9ce45976353242eb078b3d5",
          "fixtures_run_id": 47685760430, "quantization_run_id": 47686089126,
          "plan_sha256": "2f1b8e7f393cecaaea5ce6d25fe6ecfe800858dfe3f05e48612e2cfddc084207"}
PIN_FILES = (WORKFLOW, "tools/v7_training_infrastructure.py", "tools/v7_train_inputs.py", "tools/v7_checkpoint.py",
             "spanver/v7_inputs.py", "spanver/v7_fit_engine.py", "spanver/v7_streaming_mil.py", "spanver/v7_windows.py",
             "spanver/v7_token_model.py", "spanver/v7_synthetic.py", "spanver/__init__.py", "tests/v7_authored_training.py",
             *TEST_FILES, "tests/conftest.py", "tests/isolation/sitecustomize.py", "tests/isolation/unit_data_guard.py",
             "tools/protocol_common.py", "tools/data_quality.py", "tools/auto_v6_evidence.py", "tools/stage1_evidence.py",
             "tools/v7_prepare_synthetic.py", "data/protected_fingerprints.json", "data/v6_qc_plaintext_rebuild_receipt.json",
             "data/v7_integrity_plan.json", "data/v7_integrity_initial_plan.json", "data/v7_integrity_fixtures_receipt.json",
             "data/v7_integrity_quantization_receipt.json", "requirements-stage1-modern.txt", "requirements-ci.txt",
             "requirements-train-lexical.txt", "docs/protocol/v7-training-infrastructure.md")


def read(path): return a.strict_json(a.regular(path).read_bytes())


def load_plan(*, root=ROOT):
    root = Path(root); p = read(root / PLAN)
    if (p.get("schema") != "v7-training-infrastructure-plan-v1" or p.get("registration") != REGISTRATION
            or p.get("stage") != "authored-fixtures-only" or p.get("parent_terminal_controller") != PARENT
            or p.get("authored_fixtures_authorized") is not True or p.get("prior_scientific_plans_repinned") is not False
            or p.get("actual_task_recipe_selected") is not False or any(p.get(k) is not False for k in DENIED)
            or set(p.get("files_sha256", {})) != set(PIN_FILES)):
        raise ValueError("complete new authored-only infrastructure scope required; no task training/admission permission")
    for name, expected in p["files_sha256"].items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or sha256(a.regular(root / rel)) != expected:
            raise ValueError("training infrastructure source pin differs: " + name)
    if (sha256(root / "data/v7_integrity_plan.json") != PARENT["plan_sha256"]
            or sha256(root / "data/v7_integrity_initial_plan.json") != PARENT["plan_sha256"]):
        raise ValueError("past numerical investigation must remain unchanged")
    for stage in ("fixtures", "quantization"):
        receipt = read(root / f"data/v7_integrity_{stage}_receipt.json")
        if (receipt["head_sha"] != PARENT["head_sha"] or receipt["run_id"] != PARENT[stage + "_run_id"]
                or receipt["run_attempt"] != 1 or receipt["conclusion"] != "success" or receipt["aggregate_authenticated"] is not True):
            raise ValueError("prior controller must be terminal/authenticated before replacement")
    return p


def context():
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_V7_TRAINING_INFRA_STAGE") != "fixtures" or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("first-attempt exact-source manual authored CI only; no local/acceptance bypass")


def guard(*, root=ROOT, api=a.gh):
    context(); p = load_plan(root=root)
    if os.environ.get("SPANVER_V7_TRAINING_INFRA_PLAN_SHA256") != sha256(Path(root) / PLAN):
        raise ValueError("explicit exact infrastructure plan SHA required")
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    history = api("actions/workflows/" + Path(WORKFLOW).name + "/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == BRANCH and r["display_title"] == TITLE
           and r["head_sha"] == os.environ["GITHUB_SHA"]]
    if (history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]
            or current["path"] != WORKFLOW or current["head_branch"] != BRANCH or current["display_title"] != TITLE
            or current["head_sha"] != os.environ["GITHUB_SHA"] or current["event"] != "workflow_dispatch"
            or current["run_attempt"] != 1 or current["repository"]["full_name"] != REPOSITORY):
        raise ValueError("one exact source-bound authored fixture dispatch required")
    return p


def install_io_guard(*, root=ROOT):
    """Python accidental-access boundary, NOT an OS sandbox/security boundary."""
    root = Path(root).resolve(); allowed = root / OUT
    def audit(event, args):
        if event != "open" or isinstance(args[0], int) or args[2] & getattr(os, "O_DIRECTORY", 0): return
        try: paths = (Path(os.path.abspath(os.fsdecode(args[0]))), Path(os.fsdecode(args[0])).resolve())
        except (TypeError, ValueError): return
        for path in paths:
            if not path.is_relative_to(root): continue
            rel = path.relative_to(root)
            if not rel.parts: continue
            if (rel.parts[0] in {"Dataset", "artifacts", "models", "weights", "model_weights", ".private"}
                    or (rel.parts[0] in {"out", "tmp"} and not path.is_relative_to(allowed))):
                raise PermissionError("V7 authored infrastructure refuses repository corpus/model/other-run payloads")
    sys.addaudithook(audit)


def run_fixtures():
    guard(); install_io_guard()
    import pytest
    return pytest.main(["-q", *TEST_FILES, "--junitxml=" + OUT + "/unit.xml"])


def validate(report):
    a.no_plaintext(report)
    counts = [report.get(k) for k in ("tests", "failures", "errors", "skipped")]
    if (report.get("schema") != SCHEMA or report.get("registration") != REGISTRATION
            or any(report.get(k) is not False for k in MEASURED_FALSE)
            or any(type(n) is not int or n < 0 for n in counts) or type(report.get("junit_present")) is not bool
            or report.get("prior_job_status") not in {"success", "failure", "cancelled"}
            or report.get("all_pass") is not (report["junit_present"] and report["prior_job_status"] == "success" and counts[0] > 0 and not any(counts[1:]))):
        raise ValueError("actual zero-skip source-bound authored JUnit only, never task/contract acceptance")
    return report


def publish_junit(path, output):
    context(); load_plan()
    path = Path(path); cases = list(ET.parse(a.regular(path)).getroot().iter("testcase")) if path.is_file() else []
    counts = {"tests": len(cases), **{k: sum(c.find(t) is not None for c in cases)
              for k, t in (("failures", "failure"), ("errors", "error"), ("skipped", "skipped"))}}
    prior = os.environ.get("SPANVER_V7_TRAINING_INFRA_PRIOR_STATUS", "failure")
    report = {"schema": SCHEMA, "registration": REGISTRATION, "provenance": provenance(), "plan_sha256": sha256(ROOT / PLAN),
              **counts, **{k: False for k in MEASURED_FALSE}, "junit_present": path.is_file(), "prior_job_status": prior,
              "authored_random_model_optimization_tests_in_scope": True,
              "authored_failure_diagnostics": [{"testcase": c.attrib.get("name"), "kind": t,
                  "authored_diagnostic": (c.find(t).text or "")[:18000]} for c in cases for t in ("failure", "error") if c.find(t) is not None],
              "all_pass": path.is_file() and prior == "success" and bool(cases) and not any(counts[k] for k in ("failures", "errors", "skipped"))}
    write_json(output, validate(report)); transport.publish(report)
    return report


def fetch(run_id, output, *, api=a.gh):
    run = api(f"actions/runs/{run_id}")
    if (run.get("path") != WORKFLOW or run.get("head_branch") != BRANCH or run.get("display_title") != TITLE
            or run.get("run_attempt") != 1 or run.get("event") != "workflow_dispatch" or run.get("status") != "completed"):
        raise ValueError("terminal first-attempt exact-workflow infrastructure run required")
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
                    or not a.valid_sha(frame.get("sha256"))): raise ValueError("infrastructure aggregate frame differs")
            parts = frames.setdefault((frame["sha256"], frame["bytes"], frame["parts"]), {})
            if frame["part"] in parts and parts[frame["part"]] != frame["data"]: raise ValueError("conflicting evidence frame")
            parts[frame["part"]] = frame["data"]
        if len(comments) < 100: break
        page += 1
    reports = []
    for (digest, size, count), parts in frames.items():
        if set(parts) != set(range(1, count + 1)): raise ValueError("incomplete infrastructure evidence")
        raw = a.unpack(a.un64("".join(parts[i] for i in range(1, count + 1))), size)
        if a.sha(raw) != digest: raise ValueError("aggregate evidence SHA differs")
        payload = a.strict_json(raw); report = validate(payload.get("report", {}))
        if (payload.get("aggregate_public_files") != {} or report["plan_sha256"] != sha256(ROOT / PLAN)
                or report["provenance"]["sha"] != run["head_sha"] or str(report["provenance"]["run_id"]) != str(run_id)
                or str(report["provenance"]["run_attempt"]) != "1"):
            raise ValueError("exact source-bound aggregate only; no raw model/data state transport")
        reports.append(report)
    if len(reports) != 1: raise ValueError("one complete actual outcome required")
    artifacts = api(f"actions/runs/{run_id}/artifacts?per_page=100"); jobs = api(f"actions/runs/{run_id}/jobs?per_page=100")
    if artifacts["total_count"] != len(artifacts["artifacts"]) or jobs["total_count"] != len(jobs["jobs"]):
        raise ValueError("complete artifact/job metadata required")
    out = Path(output)
    if any(p.is_symlink() for p in (out, *out.parents)): raise ValueError("regular aggregate output required")
    target = out / "fixtures.json"
    if target.exists() and read(target) != reports[0]: raise ValueError("conflicting terminal evidence must not be overwritten")
    write_json(target, reports[0]); write_json(out / "_verified-run.json", {"run": run, "artifacts": artifacts, "jobs": jobs,
                                                                        "aggregate_authenticated": True, "corpus_or_checkpoint_downloaded": False})
    print("Authenticated authored infrastructure aggregate only; no gold, weights or raw checkpoints fetched")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guard", action="store_true"); parser.add_argument("--run-fixtures", action="store_true")
    parser.add_argument("--junit"); parser.add_argument("--out"); parser.add_argument("--fetch", type=int)
    args = parser.parse_args()
    if args.guard and not any((args.run_fixtures, args.junit, args.out, args.fetch)): guard()
    elif args.run_fixtures and not any((args.guard, args.junit, args.out, args.fetch)): raise SystemExit(run_fixtures())
    elif args.junit and args.out and not any((args.guard, args.run_fixtures, args.fetch)):
        if not publish_junit(args.junit, args.out)["all_pass"]: raise SystemExit(1)
    elif args.fetch is not None and args.out and not any((args.guard, args.run_fixtures, args.junit)): fetch(args.fetch, args.out)
    else: raise ValueError("explicit scoped guard/fixtures/JUnit or aggregate-only fetch required")


if __name__ == "__main__": main()
