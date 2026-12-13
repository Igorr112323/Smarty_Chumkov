# SPDX-License-Identifier: MIT
"""Authorized THREE-branch wave6, after the actual wave5 FULL5/table/verdict.

A new scoped adapter, not a rewrite of either executed wave5 registration or
of the original pending legal amendment. Native artifacts only. No VAL route.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_next_common_wave as c, v7_legal_prepare as a
from tools import v7_common_artifacts as handoff
from tools.protocol_common import provenance, sha256, write_json
from spanver import v7_common_schedule as slots, v7_self_training as pseudo, v7_annotation_diagnostics as diagnostics
from copy import deepcopy
from spanver.v7_inputs import digest, valid_sha

PLAN = "data/v7_wave6_common_plan.json"
AUTHORIZATION = "data/v7_wave6_three_branch_authorization.json"
WORKFLOW = ".github/workflows/v7-wave6-common.yml"
FIT_WORKFLOW = ".github/workflows/v7-wave6-fit-node.yml"
LAUNCHER = ".github/workflows/v7-data-preparation.yml"
REGISTRATION = "v7-next-common-three-branch-001"
TITLE = "V7 next common wave / " + REGISTRATION
BRANCHES = ["legal", "self_training", "annotation_consistency_diagnostic"]
LANES = (*slots.LANES, "self_training")
SOURCE = {"run_id": 48683635483, "head_sha": "989ae52a186e0f5e4ab06dcc39af4aafca999314"}
BASE_SOURCES = dict(c.EXTRA_SOURCES)
BASE_APPROVED_SCOPE = a.approved_scope
_CACHE = {}
_ARTIFACTS = {}
ORIGINAL_ARTIFACTS = c.artifacts

def artifacts(run):
    if str(run) not in _ARTIFACTS: _ARTIFACTS[str(run)] = ORIGINAL_ARTIFACTS(run)
    return _ARTIFACTS[str(run)]


def numerical_recipe(root=ROOT):
    recipe = deepcopy(a.read(Path(root) / "docs/reports/v7-evidence/learning-wave5/executed-plan.json")["recipes"]["small"])
    recipe.update(common_schedule=deepcopy(slots.CONFIG), calibration_tokenFPR_budget=.40,
        measurement_scope="wave6-three-branch-common-registered", loss_scope="baseline_gold_TV0_replay_plus_registered_weighted_supplement",
        positive_weight=slots.CONFIG["positive_weight"])
    return recipe


def context():
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REPOSITORY") != a.REPOSITORY
            or os.environ.get("GITHUB_REF") != "refs/heads/" + a.BRANCH or not os.environ.get("GITHUB_RUN_ID")
            or not re.fullmatch(r"[0-9a-f]{40}", os.environ.get("GITHUB_SHA", ""))
            or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE") != "1"):
        raise ValueError("exact first-attempt authorized common-wave CI required before data IO")


def validate_closure(plan, *, root=ROOT):
    root = Path(root); closure = plan["wave5_closure"]
    for role in ("report", "table", "verdict"):
        rel = a.policy.safe_path(closure[role + "_path"])
        if not valid_sha(closure[role + "_sha256"]) or sha256(a.regular(root / rel)) != closure[role + "_sha256"]:
            raise ValueError("actual source-authenticated FULL5/table/verdict required before wave6")
    report = a.read(root / closure["report_path"]); a.check_wave5_closure(report)
    lineage = report.get("missing_only_completion", {})
    if (lineage.get("source_run_id") != SOURCE["run_id"] or lineage.get("source_sha") != SOURCE["head_sha"]
            or lineage.get("completed_fits_repeated") != 0
            or lineage.get("new_encoder_lexical_or_IDF_fits") != 0):
        raise ValueError("mechanical collector must adopt the exact authorized original wave5")
    verdict = a.read(root / closure["verdict_path"]); best = report["best_bounded_arm"]
    if (verdict.get("schema") != "v7-wave5-actual-FULL5-verdict-v1"
            or verdict.get("collector_sha256") != closure["collector_artifact_result_sha256"]
            or verdict.get("complete_wave5") is not True or verdict.get("best_bounded_arm") != best
            or verdict.get("strictly_above_0_372") != bool(best and best["SpanF1"] > .372)
            or verdict.get("above_0_45") != bool(best and best["SpanF1"] > .45)
            or verdict.get("VAL_authorized") is not False or verdict.get("held_authorized") is not False):
        raise ValueError("real full-wave verdict, not aggregate plateau conjecture, required")
    return report


def scope(*, root=ROOT, api=a.gh, require_manifest=False):
    context(); root = Path(root)
    plan = a.read(root / PLAN); authority = a.read(root / AUTHORIZATION)
    if (plan.get("schema") != "v7-wave6-three-branch-common-plan-v1" or plan.get("registration") != REGISTRATION
            or plan.get("execution_sealed") is not True or plan.get("branches") != BRANCHES
            or plan.get("three_branch_authorization_sha256") != sha256(root / AUTHORIZATION)
            or authority.get("same_wave_branches") != BRANCHES
            or authority.get("no_renewed_source_or_successor_consent_required") is not True
            or any(plan.get(k) is not False or authority.get(k) is not False for k in ("VAL_authorized", "held_authorized"))
            or plan.get("new_user_command_required_for_VAL") is not True
            or plan.get("matched_schedule") != slots.CONFIG or plan.get("self_training") != pseudo.CONFIG
            or plan.get("annotation_diagnostic") != diagnostics.CONFIG
            or plan.get("recipe") != numerical_recipe(root)
            or plan.get("sections") != {"count": c.SECTIONS, "max_new_updates": c.SECTION_UPDATES, "new_optimizer_per_section": False}
            or plan.get("matched_schedule_binding_sha256") != digest(slots.CONFIG)
            or plan.get("artifact_transport") != handoff.CONTRACT
            or plan.get("new_encoder_fits") != {"legal_and_matched_controls": 60, "self_training": 20, "combinations": 0}
            or plan.get("new_lexical_or_IDF_fits") != 0):
        raise ValueError("exact three-branch TRAIN-only successor registration required")
    for name, expected in plan["files_sha256"].items():
        if sha256(a.regular(root / a.policy.safe_path(name))) != expected:
            raise ValueError("sealed common scientific source changed: " + name)
    original = a.read(root / "data/v7_learning_wave5_close_plan.json")
    for name, expected in {**original["files_sha256"], **original["frozen_verification_files_sha256"]}.items():
        if sha256(root / name) != expected: raise ValueError("frozen original numerical/verification byte changed: " + name)
    amendment = a.checked_plan(root=root)
    approval, resolution, exclusions = (a.read(root / n) for n in (a.APPROVAL, a.LICENSE_RESOLUTION, a.EXCLUSIONS))
    a.policy.validate_resolution(approval, resolution, exclusions, approval_sha256=sha256(root / a.APPROVAL))
    if (plan["legal_amendment_sha256"] != sha256(root / a.PLAN)
            or plan["legal_license_resolution_sha256"] != sha256(root / a.LICENSE_RESOLUTION)
            or plan["legal_generation_parameters"] != amendment["parameters"]):
        raise ValueError("existing restricted RusLawOD scope/exclusions, not renewed source consent, required")
    actual = validate_closure(plan, root=root); closure = plan["wave5_closure"]
    if plan["source_runs"] != {str(k): v for k, v in {**BASE_SOURCES, closure["run_id"]: closure["head_sha"]}.items()}:
        raise ValueError("only original accepted predecessors and their exact mechanical collector may supply saved science")
    prior = api("actions/runs/" + str(closure["run_id"]))
    if (prior.get("status") != "completed" or prior.get("head_sha") != closure["head_sha"]
            or prior.get("run_attempt") != 1 or prior.get("head_branch") != a.BRANCH
            or str(actual["provenance"]["run_id"]) != str(prior["id"])
            or actual["provenance"]["sha"] != prior["head_sha"]):
        raise ValueError("terminal exact-source actual mechanical closure required")
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    if (current.get("path") != LAUNCHER or current.get("head_sha") != os.environ["GITHUB_SHA"]
            or current.get("head_branch") != a.BRANCH or current.get("event") != "workflow_dispatch"
            or current.get("run_attempt") != 1 or current.get("display_title") != TITLE):
        raise ValueError("registered common-wave launcher/source identity required")
    history = api("actions/workflows/" + Path(LAUNCHER).name + "/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == a.BRANCH and r["display_title"] == TITLE]
    if history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]:
        raise ValueError("one predeclared common scientific wave, never favorable fit/seed repeat")
    if require_manifest:
        from tools.v7_legal_transport import SEAL_SPEC
        seal = a.read(root / SEAL_SPEC["path"])
        if (os.environ.get("GITHUB_JOB") != "legal_source" or seal.get("producer_job") != "legal_source"
                or seal.get("schema") != SEAL_SPEC["schema"] or seal.get("XML_parsing_started") is not False
                or seal.get("common_plan_sha256") != sha256(root / PLAN)
                or seal.get("manifest_path") != a.SOURCE_MANIFEST or seal.get("volume_count") != 5
                or not valid_sha(seal.get("manifest_sha256"))):
            raise ValueError("same-job manifest-last legal seal required BEFORE XML")
        c.provenance_check(seal)
        plan = {**plan, "legal_source_manifest_sha256": seal["manifest_sha256"],
                "runtime_source_seal_sha256": sha256(root / SEAL_SPEC["path"])}
    return amendment, plan


def approved_legal_scope(*, root=ROOT, api=a.gh, require_manifest=True):
    return scope(root=root, api=api, require_manifest=require_manifest)


def cached_current(plan, name, directory):
    key = (name, str(directory))
    if key not in _CACHE or not _CACHE[key].is_dir():
        _CACHE[key] = ORIGINAL_CURRENT(plan, name, directory)
    return _CACHE[key]


ORIGINAL_CURRENT = c.current_artifact
ORIGINAL_SEAL = c.seal

def seal(plan, directory, name):
    receipt = ORIGINAL_SEAL(plan, directory, name)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as handle: handle.write("artifact=" + name + "\n")
    return receipt


def activate(plan):
    """Explicit successor adapter. Historical source files/plans stay unchanged."""
    c.PLAN = a.COMMON_PLAN = PLAN
    c.EXTRA_SOURCES = {int(k): v for k, v in plan["source_runs"].items()}
    a.approved_scope = approved_legal_scope
    c.current_artifact = cached_current
    c.artifacts = artifacts
    c.seal = seal
    from tools import v7_learning as l, v7_wave5 as w
    l.OUT = w.OUT = c.OUT
    l.RECIPE = plan["recipe"]


def validate_predecessor_inventory(plan, *, root=ROOT):
    """No missing flag can conceal an already saved mixed head/fold.

    This is source metadata, not another evaluation or a fit-success proxy.
    Actual selected files/journals/tensors are still read and audited in CI.
    """
    inventory = a.read(Path(root) / a.policy.safe_path(plan["predecessor_inventory_path"]))
    if set(inventory["runs"]) != set(plan["source_runs"]): raise ValueError("complete predecessor inventory required")
    for run_id, source_sha in plan["source_runs"].items():
        record = inventory["runs"][run_id]; run = record["run"]
        if (run["id"] != int(run_id) or run["head_sha"] != source_sha or run["head_branch"] != a.BRANCH
                or run["status"] != "completed" or run["run_attempt"] != 1):
            raise ValueError("exact terminal predecessor run/source inventory required")
        for name, artifact in record["artifacts"].items():
            if artifact["name"] != name: raise ValueError("unique source artifact name binding required")
            c.artifact_identity(artifact, run_id=run_id, source_sha=source_sha)
    for logical, spec in plan["external_artifacts"].items():
        if (set(spec) != {"run_id", "head_sha", "artifact"} or plan["source_runs"].get(str(spec["run_id"])) != spec["head_sha"]
                or inventory["runs"][str(spec["run_id"])]["artifacts"].get(spec["artifact"]["name"]) != spec["artifact"]):
            raise ValueError("selected artifact must be one exact registered predecessor: " + logical)
    from spanver.v7_system_fusion import MIXED_VARIANTS
    if set(plan["mixed_sources"]) != {f"{v}/{i}" for v in MIXED_VARIANTS for i in range(5)}:
        raise ValueError("all genuinely remaining combinations must be inventoried")
    for key, status in plan["mixed_sources"].items():
        variant, outer = key.split("/"); name = f"v7-wave5-{variant}-outer-{outer}"
        matches = [artifact for r in inventory["runs"].values() for artifact in r["artifacts"].values() if artifact["name"] == name]
        if status["status"] == "missing":
            if matches or set(status) != {"status"}: raise ValueError("saved mixed head/fold cannot be declared missing/refitted")
        elif status["status"] in {"head_only", "complete_fold"}:
            if not matches or plan["external_artifacts"][status["source"]]["artifact"] not in matches:
                raise ValueError("saved mixed head/fold source is not the inventoried artifact")
        else: raise ValueError("explicit complete/head-only/missing combination identity required")
    return inventory


def prepare(plan):
    inventory = validate_predecessor_inventory(plan)
    for run_id, expected in inventory["runs"].items():
        actual = c.artifacts(run_id)
        if set(actual) != set(expected["artifacts"]): raise ValueError("predecessor artifact coverage changed before dispatch")
        for name, spec in expected["artifacts"].items():
            c.artifact_identity(actual[name], run_id=run_id, source_sha=plan["source_runs"][run_id], registered=spec)
    # The public receipt is re-bound to the actual native collector artifact
    # before any new input/model. No task evaluation or fit is repeated.
    path = c.external(plan, "wave5_closure", c.OUT / "actual-wave5-closure")
    closure = plan["wave5_closure"]
    if (sha256(path / "result.json") != closure["collector_artifact_result_sha256"]
            or a.read(path / "result.json") != a.read(ROOT / closure["report_path"])
            or a.read(path / "VERDICT.json") != a.read(ROOT / closure["verdict_path"])
            or not (path / "RESULTS.md").is_file()):
        raise ValueError("actual collector artifact and authenticated aggregate closure differ")
    # Comment transport canonicalizes object order. Its authenticated decoded
    # copy is structurally identical, NOT falsely called the original file SHA.
    write_json(c.OUT / "public-prepare/actual-closure-artifact-binding.json", {
        "collector_original_file_sha256": sha256(path / "result.json"),
        "decoded_authenticated_report_file_sha256": closure["report_sha256"],
        "original_CI_table_sha256": sha256(path / "RESULTS.md"),
        "original_CI_verdict_sha256": sha256(path / "VERDICT.json"),
        "semantic_report_and_verdict_identity_checked": True})
    c.prepare(plan)
    report = {"schema": "v7-wave6-three-branch-launch-v1", "provenance": provenance(),
        "branches": BRANCHES, "actual_wave5_closure_run": closure["run_id"],
        "actual_wave5_collector_sha256": closure["report_sha256"],
        "new_encoder_fits_registered_NOT_completed": plan["new_encoder_fits"],
        "diagnostic_is_NOT_human_human_agreement_or_annotation_ceiling": True,
        "VAL_opened": False, "held_opened": False, "all_pass": True}
    write_json(c.OUT / "public-prepare/three-branch-launch.json", report); c.publish(report, "wave6-three-branch-launch")


def emit_complete(value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as handle: handle.write("complete=" + str(bool(value)).lower() + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("guard", "prepare", "legal-source", "legal-packet", "fit", "meta",
        "combinations", "self-pool", "self-label", "self-packet", "diagnostics", "collect"))
    parser.add_argument("--outer", type=int, choices=range(5)); parser.add_argument("--node", choices=c.NODES)
    parser.add_argument("--lane", choices=LANES); parser.add_argument("--section", type=int, choices=range(c.SECTIONS))
    parser.add_argument("--shard", type=int, choices=range(16))
    parser.add_argument("--variant", choices=("mixed-gbm-small-base-boundary", "mixed-gbm-base-boundary"))
    args = parser.parse_args()
    os.environ["SPANVER_V7_NEXT_COMMON_STAGE"] = args.stage if args.stage.startswith("legal-") else "prepare"
    _, plan = scope(); activate(plan)
    if args.stage == "guard": return
    try:
        if args.stage == "prepare": return prepare(plan)
        if args.stage == "legal-source": return c.source(plan)
        if args.stage == "legal-packet": return c.packet(plan, args.outer, args.node)
        if args.stage == "fit":
            from tools.v7_common_science import fit_node
            result = fit_node(plan, args.lane, args.outer, args.node, args.section)
            emit_complete(result["complete_schedule"]); return
        if args.stage == "meta":
            from tools.v7_common_science import legal_meta
            return legal_meta(plan, args.lane, args.outer)
        if args.stage == "combinations":
            from tools.v7_common_science import remaining_combination
            return remaining_combination(plan, args.variant, args.outer)
        if args.stage.startswith("self-"):
            from tools import v7_wave6_self as s
            if args.stage == "self-pool": return s.pool(plan)
            if args.stage == "self-label": return s.label_shard(plan, args.shard)
            return s.packet(plan, args.outer, args.node)
        if args.stage == "diagnostics":
            from tools.v7_wave6_diagnostics import diagnose
            return diagnose(plan, args.outer)
        from tools.v7_common_collect import collect
        return collect(plan)
    except BaseException as error:
        directory = c.OUT / "local-failure"; directory.mkdir(parents=True, exist_ok=True)
        (directory / "traceback.txt").write_text(traceback.format_exc())
        report = {"schema": "v7-wave6-stage-failure-v1", "provenance": provenance(), "stage": args.stage,
            "lane": args.lane, "outer": args.outer, "node": args.node, "section": args.section,
            "exception_type": type(error).__name__, "traceback_sha256": sha256(directory / "traceback.txt"),
            "finished_fits_must_be_adopted": True, "all_pass": False, "VAL_opened": False, "held_opened": False}
        write_json(directory / "context.json", report); c.publish(report, "wave6-stage-failure")
        raise


if __name__ == "__main__": main()
