"""Separate corpus-free technical continuation after pilot-001's early failure.

Original registration and failure stay immutable. Reuses its exact numerical
recipe and core operations, not its entry/dispatch authority. No corpus, task
fit/weights, quality/OOF/VAL/held or contractual speed acceptance is authorized.
"""
import argparse
import gc
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_engineering_pilot as core
from tools.protocol_common import provenance, sha256, write_json
from tools.v7_prepare_synthetic import read, regular

BRANCH = core.BRANCH
REPOSITORY = core.REPOSITORY
WORKFLOW = ".github/workflows/v7-pilot-log-diagnostic.yml"
PLAN = "data/v7_engineering_pilot_002_plan.json"
OUT = "out/v7-engineering-pilot/continuation-002"
RECIPE = core.RECIPE
MODELS = core.MODELS
DENIED_SCOPES = core.DENIED_SCOPES
PARENT_PLAN_SHA = "50ff93ba0f68fa8f9d8b79f710f940e750b16ed7d97654912b2ee49eabb35c7b"
PIN_FILES = (*core.PIN_FILES,
    WORKFLOW, ".github/workflows/v7-engineering-pilot-002.yml", "tools/v7_engineering_pilot_002.py", "tools/v7_pilot_002_evidence.py",
    "tests/test_v7_engineering_pilot_002.py", "docs/protocol/v7-engineering-pilot-002.md",
    "data/v7_engineering_pilot_plan.json", "data/v7_engineering_pilot_initial_plan.json",
    "data/v7_engineering_pilot_receipt.json", "data/v7_engineering_fixtures_receipt.json",
    "docs/reports/v7-evidence/engineering-fixtures.json",
    "docs/reports/v7-evidence/engineering-pilot-001-small.json",
    "docs/reports/v7-evidence/engineering-pilot-001-base.json",
    "docs/reports/v7-evidence/engineering-pilot-log-transport-failure.json",
    "docs/protocol/v7-ci-isolation.md", "data/v7_diagnostic_registration_PR_scope_audit.json",
    "data/v7_manual_dispatch_bootstrap_amendment.json", "tools/v7_dispatch_amendment.py",
)
# Core operations are unchanged; exporting these names also lets authored
# tests exercise them without ever loading a real source snapshot.
generated_inputs = core.generated_inputs
profile_backward = core.profile_backward
export_onnx = core.export_onnx
offline = core.offline
install_io_guard = core.install_io_guard
provision = core.provision
configure_cpu = core.configure_cpu
load_native = core.load_native


def load_plan(*, root=ROOT):
    root = Path(root)
    p = read(root / PLAN)
    if (p.get("schema") != "v7-engineering-pilot-002-plan-v1" or p.get("registration") != "v7-pilot-002"
            or p.get("parent_plan_sha256") != PARENT_PLAN_SHA or p.get("recipe") != RECIPE
            or p.get("pretrained_provisioning_authorized") is not True
            or p.get("full_encoder_backward_on_generated_ids_authorized") is not True
            or any(p.get(k) is not False for k in DENIED_SCOPES)
            or set(p.get("files_sha256", {})) != set(PIN_FILES)):
        raise ValueError("separate exact corpus-free technical-continuation authority required")
    for name, expected in p["files_sha256"].items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or sha256(regular(root / rel)) != expected:
            raise ValueError("V7 engineering continuation source pin differs: " + name)
    if sha256(regular(root / core.PLAN)) != PARENT_PLAN_SHA:
        raise ValueError("original failed pilot plan remains immutable")
    parent = core.load_plan(root=root)
    if p.get("models") != parent["models"]:
        raise ValueError("same immutable model/tokenizer specs; no scientific recipe/model changes")
    receipt = read(root / "data/v7_engineering_pilot_receipt.json")
    if (receipt.get("run_id") != 47680642922 or receipt.get("conclusion") != "failure"
            or receipt.get("head_sha") != "ce69315ab987fa7cb7e35670c771b288037c40e1"
            or receipt.get("aggregate_authenticated") is not True or receipt.get("same_registration_may_reopen") is not False):
        raise ValueError("immutable negative parent outcome required, not a favorable retry")
    fixtures = read(root / "data/v7_engineering_fixtures_receipt.json")
    if (fixtures.get("run_id") != 47680273168 or fixtures.get("head_sha") != receipt["head_sha"]
            or fixtures.get("aggregate_authenticated") is not True
            or fixtures.get("authored_fixtures") != {"tests": 30, "failures": 0, "errors": 0, "skipped": 0, "all_pass": True}
            or sha256(regular(root / fixtures["report"]["path"])) != fixtures["report"]["sha256"]):
        raise ValueError("authenticated existing 30/30 authored prerequisite required")
    from tools.v7_dispatch_amendment import validate
    validate(p, "pilot002", root=root)
    return p


def context(stage):
    allowed = {"push", "workflow_dispatch"} if stage == "fixtures" else {"workflow_dispatch"}
    if (stage not in {"fixtures", "pilot"} or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY
            or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or os.environ.get("GITHUB_EVENT_NAME") not in allowed or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("SPANVER_V7_PILOT_002_STAGE") != stage or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("first-attempt exact-source V7 continuation CI only; no local/acceptance bypass")


def _gh(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/" + path]))


def sole_dispatch(p, *, root=ROOT, gh=_gh):
    if os.environ.get("SPANVER_V7_PILOT_002_PLAN_SHA256") != sha256(Path(root) / PLAN):
        raise ValueError("explicit exact engineering continuation plan SHA required")
    current = gh("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    history = gh("actions/workflows/v7-pilot-log-diagnostic.yml/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == BRANCH
           and r["display_title"] == "V7 corpus-free engineering / pilot / " + p["registration"]]
    if (history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]
            or current["path"] != WORKFLOW or current["head_sha"] != os.environ["GITHUB_SHA"]
            or current["event"] != "workflow_dispatch" or current["run_attempt"] != 1
            or (Path(root) / "data/v7_engineering_pilot_002_receipt.json").exists()):
        raise ValueError("one separate source-bound continuation, no reopen or favorable repeat")


def run_pilot(slot):
    context("pilot")
    p = load_plan()
    sole_dispatch(p)
    if slot not in MODELS:
        raise ValueError("fixed small/base slot required")
    digest = sha256(ROOT / PLAN)  # before the original strict metadata IO guard
    out = ROOT / OUT / slot
    report = {"schema": "v7-engineering-pilot-002-model-v1", "registration": p["registration"], "slot": slot,
              "provenance": provenance(), "plan_sha256": digest, "parent_failed_run_id": 47680642922,
              "all_pass": False, "execution_complete": False,
              **{k: False for k in ("corpora_opened", "task_training_performed", "task_quality_measured",
                  "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task")}}
    if out.is_symlink() or any(parent.is_symlink() for parent in out.parents):
        raise ValueError("fresh regular continuation destination required")
    phase = "fresh destination before cache creation"
    try:
        out.mkdir(parents=True, exist_ok=False)
        write_json(out / "intent.json", report)
        # Do not set XDG_CACHE_HOME/HF_HOME during pip installation: pip may
        # otherwise create a future 'fresh' model output directory in advance.
        os.environ["HF_HOME"] = str(out / "hub-cache")
        os.environ["XDG_CACHE_HOME"] = str(out / "system-cache")
        install_io_guard()
        phase = "exact pretrained provisioning"
        report["source"] = provision(p["models"][slot], out / "pretrained")
        phase = "two-core CPU configuration and strict native load"
        report["cpu"] = configure_cpu(p["recipe"])
        with offline():
            from spanver.v7_token_model import build_token_classifier
            encoder, tokenizer, report["loading_info"] = load_native(out / "pretrained")
            model = build_token_classifier(encoder)
            phase = "full encoder answer-only backward on fabricated IDs"
            report["backward"] = profile_backward(model, p["recipe"])
            write_json(out / "backward.json", report["backward"])
            phase = "real dynamic-shape fp32 and dynamic-int8 ONNX export/reload"
            report["export"] = export_onnx(model, tokenizer, out / "exports", p["recipe"])
        report["execution_complete"] = True
        report["all_pass"] = report["export"]["standalone_budget_met"]
    except Exception as error:
        report["failure"] = {"phase": phase, "exception_type": type(error).__name__, "message": str(error),
                             "traceback": traceback.format_exc()[-18000:],
                             "task_quality_inferred_from_technical_failure": False}
    finally:
        report["peak_process_rss_KiB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        write_json(out / "report.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("guard", "pilot"), required=True)
    parser.add_argument("--slot", choices=sorted(MODELS))
    args = parser.parse_args()
    if args.stage == "guard":
        stage = os.environ.get("SPANVER_V7_PILOT_002_STAGE")
        context(stage)
        p = load_plan()
        if stage == "pilot":
            sole_dispatch(p)
        print("Separate exact corpus-free continuation; no task or speed authority")
    elif not args.slot:
        raise ValueError("explicit fixed model slot required")
    elif not run_pilot(args.slot)["all_pass"]:
        raise SystemExit(1)
