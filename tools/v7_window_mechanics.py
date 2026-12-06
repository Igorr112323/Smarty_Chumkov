"""Source-bound authored-only CI for V7 window/MIL mechanics. No task authority."""
import argparse
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools.v7_prepare_synthetic import read, regular
from tools import stage1_evidence as transport
from tools import auto_v6_evidence as a

BRANCH = "arena/a09b0669-smarty-chumkov"
WORKFLOW = ".github/workflows/v7-pilot-log-diagnostic.yml"
PLAN = "data/v7_window_mechanics_plan.json"
SCHEMA = "v7-window-mechanics-fixtures-v1"
PIN_FILES = (
    WORKFLOW, ".github/workflows/v7-window-mechanics.yml", "tools/v7_window_mechanics.py", "spanver/v7_windows.py", "tests/test_v7_windows.py", "tests/test_v7_window_scope.py",
    "docs/protocol/v7-window-mechanics.md", "spanver/v7_token_labels.py", "spanver/evaluate.py",
    "spanver/module.py", "spanver/locate.py", "spanver/types.py", "spanver/protocol_candidates.py",
    "tools/protocol_common.py", "tools/v7_prepare_synthetic.py", "spanver/v7_synthetic.py",
    "tools/stage1_evidence.py", "tools/auto_v6_evidence.py", "tests/conftest.py",
    "tests/isolation/unit_data_guard.py", "tests/isolation/sitecustomize.py",
    "requirements-stage1-modern.txt", "requirements-ci.txt", "requirements-train-lexical.txt",
    "docs/protocol/v7-ci-isolation.md", "data/v7_diagnostic_registration_PR_scope_audit.json",
    "data/v7_manual_dispatch_bootstrap_amendment.json", "tools/v7_dispatch_amendment.py",
)
DENIED = ("corpus_inputs_authorized", "pretrained_models_authorized", "task_training_authorized",
          "OOF_authorized", "calibration_authorized", "VAL_authorized", "held_authorized",
          "contract_speed_acceptance_authorized", "runtime_promotion_authorized", "release_authorized")


def load_plan(*, root=ROOT):
    root = Path(root)
    p = read(root / PLAN)
    if (p.get("schema") != "v7-window-mechanics-authored-plan-v1" or p.get("registration") != "v7-window-mechanics-001"
            or p.get("authored_fixtures_only") is not True or any(p.get(k) is not False for k in DENIED)
            or set(p.get("files_sha256", {})) != set(PIN_FILES)):
        raise ValueError("exact authored-only window mechanics authority required")
    for name, expected in p["files_sha256"].items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or sha256(regular(root / rel)) != expected:
            raise ValueError("window mechanics source pin differs: " + name)
    from tools.v7_dispatch_amendment import validate
    validate(p, "windows", root=root)
    return p


def context():
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REPOSITORY") != "Igorr112323/Smarty_Chumkov"
            or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH or os.environ.get("GITHUB_EVENT_NAME") not in {"push", "workflow_dispatch"}
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("first-attempt exact-source authored-only CI required")


def validate(report):
    a.no_plaintext(report)
    counts = [report.get(k) for k in ("tests", "failures", "errors", "skipped")]
    if (report.get("schema") != SCHEMA or any(type(c) is not int or c < 0 for c in counts)
            or counts[0] < sum(counts[1:]) or report.get("all_pass") is not (counts[0] > 0 and not any(counts[1:]))
            or any(report.get(k) is not False for k in ("corpora_opened", "pretrained_models_opened",
                "task_training_performed", "task_quality_measured", "VAL_or_held_opened",
                "contract_speed_gate_measured", "runtime_promoted"))):
        raise ValueError("actual authored-only JUnit counts and scope required")
    return report


def publish(junit, output):
    context()
    load_plan()
    source = Path(junit)
    cases = list(ET.parse(regular(source)).getroot().iter("testcase")) if source.is_file() else []
    counts = {"tests": len(cases), **{k: sum(c.find(t) is not None for c in cases)
             for k, t in (("failures", "failure"), ("errors", "error"), ("skipped", "skipped"))}}
    diagnostics = [{"testcase": c.attrib.get("name"), "kind": t, "authored_diagnostic": (c.find(t).text or "")[:18000]}
                   for c in cases for t in ("failure", "error") if c.find(t) is not None]
    report = {"schema": SCHEMA, "provenance": provenance(), "plan_sha256": sha256(ROOT / PLAN), **counts,
              "authored_failure_diagnostics": diagnostics,
              **{k: False for k in ("corpora_opened", "pretrained_models_opened", "task_training_performed",
                  "task_quality_measured", "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted")},
              "all_pass": bool(cases) and not any(counts[k] for k in ("failures", "errors", "skipped"))}
    write_json(output, validate(report))
    transport.publish(report)
    return report


def fetch(run_id, out, *, gh=a.gh):
    run = gh(f"actions/runs/{run_id}")
    if (run.get("path") != WORKFLOW or run.get("head_branch") != BRANCH or run.get("run_attempt") != 1
            or run.get("status") != "completed" or run.get("event") not in {"push", "workflow_dispatch"}):
        raise ValueError("terminal first-attempt window authored CI required")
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
                raise ValueError("authored window frame source/size differs")
            parts = frames.setdefault((frame["sha256"], frame["bytes"], frame["parts"]), {})
            if frame["part"] in parts and parts[frame["part"]] != frame["data"]:
                raise ValueError("conflicting authored window evidence")
            parts[frame["part"]] = frame["data"]
        if len(comments) < 100:
            break
        page += 1
    if len(frames) != 1:
        raise ValueError("one complete authored window aggregate required")
    (digest, size, count), parts = next(iter(frames.items()))
    if set(parts) != set(range(1, count + 1)):
        raise ValueError("incomplete authored window aggregate")
    raw = a.unpack(a.un64("".join(parts[i] for i in range(1, count + 1))), size)
    if a.sha(raw) != digest:
        raise ValueError("authored window content SHA differs")
    payload = a.strict_json(raw)
    report = validate(payload["report"])
    if (payload.get("aggregate_public_files") != {} or report["provenance"]["sha"] != run["head_sha"]
            or str(report["provenance"]["run_id"]) != str(run_id) or str(report["provenance"]["run_attempt"]) != "1"):
        raise ValueError("source-bound authored-only report required")
    artifacts = gh(f"actions/runs/{run_id}/artifacts?per_page=100")
    jobs = gh(f"actions/runs/{run_id}/jobs?per_page=100")
    if artifacts["total_count"] != len(artifacts["artifacts"]) or jobs["total_count"] != len(jobs["jobs"]):
        raise ValueError("complete authored artifact/job metadata required")
    destination = Path(out)
    if destination.is_symlink() or any(p.is_symlink() for p in destination.parents):
        raise ValueError("regular aggregate destination required")
    write_json(destination / "fixtures.json", report)
    write_json(destination / "_verified-run.json", {"run": run, "artifacts": artifacts, "jobs": jobs,
        "aggregate_authenticated": True, "task_or_speed_acceptance_claimed": False})
    print("Authenticated authored window mechanics only; no corpus/model payloads")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guard", action="store_true")
    parser.add_argument("--junit")
    parser.add_argument("--out")
    parser.add_argument("--fetch", type=int)
    args = parser.parse_args()
    if args.guard and not any((args.junit, args.out, args.fetch)):
        context()
        load_plan()
        print("Source-bound authored-only windows; no task/model authority")
    elif args.junit and args.out and not args.guard and args.fetch is None:
        if not publish(args.junit, args.out)["all_pass"]:
            raise SystemExit(1)
    elif args.fetch is not None and args.out and not args.guard and not args.junit:
        fetch(args.fetch, args.out)
    else:
        raise ValueError("explicit guard, JUnit publication or aggregate fetch required")
