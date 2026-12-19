# SPDX-License-Identifier: MIT
"""Explicitly reauthorized mechanical wave5 close: ONE missing base/outer4 meta, no encoder fit.

Source48683635483 completed all60 encoder fits; base/outer4 failed during an
artifact download BEFORE meta fitting. All19 completed new fold/meta artifacts,
all10 earlier fitted heads, all60 encoder outputs and the5004 initializer are
immutable inputs. The frozen numerical/evaluation/checkpoint code is unchanged.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave5 as w, v7_wave5_close as close, v7_wave5_finish as audit, v7_learning as l
from tools import v7_next_common_wave as transport
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import digest, nested_graph

PLAN = "data/v7_wave5_mechanical_close_plan.json"
AUTHORIZATION = "data/v7_wave5_mechanical_completion_authorization.json"
WORKFLOW = ".github/workflows/v7-wave5-mechanical-close.yml"
LAUNCHER = ".github/workflows/v7-data-preparation.yml"
TITLE = "V7 mechanical wave5 closure / v7-wave5-mechanical-001"
SOURCE = 48683635483
SOURCE_SHA = "989ae52a186e0f5e4ab06dcc39af4aafca999314"
OUT = ROOT / "out/v7-wave5-mechanical-close"
ORIGINAL_ARTIFACTS = w.b.artifacts
ORIGINAL_LOAD_GOLD = l.load_gold
_ARTIFACTS = {}

def immutable_artifacts(run):
    run = int(run)
    if run not in _ARTIFACTS: _ARTIFACTS[run] = ORIGINAL_ARTIFACTS(run)
    return _ARTIFACTS[run]


def registration():
    p = l.read(ROOT / PLAN)
    original = l.read(ROOT / "data/v7_wave5_last_close_plan.json")
    if sha256(ROOT / "data/v7_wave5_last_close_plan.json") != p["prior_registration_sha256"]:
        raise ValueError("historical execution registration must not be repinned")
    return {**p, "source_artifacts": original["source_artifacts"]}


def scope():
    p = registration()
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REPOSITORY") != "Igorr112323/Smarty_Chumkov"
            or os.environ.get("GITHUB_REF") != "refs/heads/" + p["branch"]
            or os.environ.get("GITHUB_SHA") != os.environ.get("SPANVER_SOURCE_SHA")
            or not os.environ.get("GITHUB_RUN_ID") or p["mechanical_completion_only"] is not True
            or p["missing_meta_fits"] != [{"variant": "base", "outer_fold": 4}]
            or p["new_encoder_lexical_or_IDF_fits"] != 0 or p["VAL_authorized"] or p["held_authorized"]):
        raise ValueError("exact first-attempt mechanically reauthorized missing-only wave5 completion CI required")
    consent = l.read(ROOT / AUTHORIZATION)
    if (sha256(ROOT / AUTHORIZATION) != p["authorization_sha256"]
            or consent.get("supersedes_previous_two_dispatch_limit_for_mechanical_completion") is not True
            or consent.get("new_experiments_in_closing_dispatches_authorized") is not False):
        raise ValueError("latest exact mechanical completion authority required")
    for name, expected in p["files_sha256"].items():
        if sha256(ROOT / name) != expected: raise ValueError("registered completion source changed: " + name)
    old = l.read(ROOT / "data/v7_learning_wave5_close_plan.json")
    for name, expected in {**old["files_sha256"], **old["frozen_verification_files_sha256"]}.items():
        if sha256(ROOT / name) != expected: raise ValueError("original wave5/frozen source changed: " + name)
    l.OUT = w.OUT = transport.OUT = OUT
    return p


def available(run):
    """The old run is immutable; the new run may ONLY add the missing fold/table."""
    current = immutable_artifacts(run)
    if int(run) == int(os.environ["GITHUB_RUN_ID"]):
        return {**registration()["source_artifacts"], **current}
    return current


def resolve(name, *, current, available=None, cached=None, original=None):
    p = registration(); current_items = immutable_artifacts(current)
    if name in current_items: return int(current), name
    if name in p["source_artifacts"]: return SOURCE, name
    old = close.registration()
    if name in old["cached_artifacts"]: return close.CACHED, name
    original = l.read(ROOT / "data/v7_learning_wave5_finish_plan.json")["parent_artifacts"]
    if name in original: return close.ORIGINAL, name
    raise ValueError("unavailable immutable artifact is not permission to refit: " + name)


def download(name, directory, *, run=None):
    p = registration(); current = int(os.environ["GITHUB_RUN_ID"])
    if run is None: run, name = resolve(name, current=current)
    run = int(run); items = immutable_artifacts(run)
    if name not in items: raise ValueError("missing source artifact: " + name)
    actual = items[name]
    source_sha = os.environ["GITHUB_SHA"] if run == current else w.SOURCE_SHAS[run]
    registered = None
    if run == SOURCE: registered = p["source_artifacts"][name]
    elif run == close.CACHED: registered = close.registration()["cached_artifacts"][name]
    elif run == close.ORIGINAL: registered = l.read(ROOT / "data/v7_learning_wave5_finish_plan.json")["parent_artifacts"][name]
    if registered is not None:
        for k in ("id", "digest", "size_in_bytes"):
            if actual[k] != registered[k]: raise ValueError("immutable source identity changed")
    directory = Path(directory); receipt = directory.with_name(directory.name + ".downloaded-identity.json")
    if directory.is_dir() and receipt.is_file():
        if l.read(receipt) != actual: raise ValueError("existing immutable input cache identity differs")
        return directory
    # Bounded retries of IDENTICAL authenticated bytes happen before parsing;
    # never retry a fit, seed, generated packet, estimator or numerical result.
    return transport.fetch(actual, directory, run_id=run, source_sha=source_sha)


def public(report, name):
    if report.get("schema") == "v7-wave5-close-OOF-v1":
        report["missing_only_completion"] = {"source_run_id": SOURCE, "source_sha": SOURCE_SHA,
            "new_encoder_lexical_or_IDF_fits": 0, "new_meta_fits": [{"variant": "base", "outer_fold": 4}],
            "completed_fits_repeated": 0, "mechanical_completion_reauthorized_limit_removed": True,
            "authorization_sha256": sha256(ROOT / AUTHORIZATION),
            "actual_raw_audit_sha256": sha256(OUT / "raw-audit/result.json")}
        write_json(OUT / "OOF/result.json", report)
    return audit.public(report, name)


def plan_source():
    path = download("v7-wave5-plan", OUT / "source-plan", run=SOURCE)
    p = l.read(path / "result.json")
    if p["provenance"]["sha"] != SOURCE_SHA or int(p["provenance"]["run_id"]) != SOURCE:
        raise ValueError("exact executed first-closing plan required")
    return p


def load_records(view, outer):
    records = close.ORIGINAL_LOAD_RECORDS(view, outer)
    if view not in ("base", "aug", "repeat"): return records
    for name in w.NODES:
        path = OUT / f"records/{view}/{outer}/{name}"
        packet = l.read(path / "base-result.json"); proof = l.read(path / "actual-journal-audit.json")
        fitted, raw = audit.fit_journal(path)
        if (not fitted["complete_schedule"] or fitted["completed_epochs_by_phase"] != {"high_weight_gold_with_synthetic_replay": 6}
                or proof["provenance"]["sha"] != SOURCE_SHA or int(proof["provenance"]["run_id"]) != SOURCE
                or proof["fit_file_sha256"] != sha256(path / "fit/fit.json") or proof["actual_section_journal"] != raw
                or packet["summary"]["raw_actual_journal_audit_sha256"] != sha256(path / "actual-journal-audit.json")):
            raise ValueError("original complete actual raw own-A fit required, never a DAG count")
        audit.link_journals(proof["actual_prefix_journal"], raw, checkpoint=proof["prefix_checkpoint"])
        membership = l.read(path / "fit/membership.json")
        if (digest(membership["node"]) != fitted["binding"]["graph_node_sha256"]
                or digest(membership["phases"]) != fitted["binding"]["fit_membership_sha256"]
                or {m["pair_id"] for phase in membership["phases"] for m in phase["members"] if m["source"] == "gold"}
                != set(records[name]["node"]["fit_gold_ids"])):
            raise ValueError("unchanged exact own-A membership and exclusions required")
    return records


def activate(stage):
    w.OUT = l.OUT = transport.OUT = OUT
    l.load_gold = lambda directory: ORIGINAL_LOAD_GOLD(Path(directory).with_name(Path(directory).name + "-" + stage))
    w.SOURCE_SHAS.update({SOURCE: SOURCE_SHA, close.CACHED: close.CACHED_SHA, close.ORIGINAL: audit.PARENT_SHA})
    w.ci_scope = scope; w.plan_source = plan_source; w.download = download
    close.download = download; close.artifact_source = resolve
    w.b.artifacts = available
    w.public = close.public = public
    w.arm_specs = close.arm_specs; w.load_records = load_records


def prepare():
    p = scope(); original = l.gh(f"actions/runs/{SOURCE}")
    if (original["head_sha"] != SOURCE_SHA or original["status"] != "completed" or original["conclusion"] != "failure"
            or original["run_attempt"] != 1 or original["head_branch"] != p["branch"]):
        raise ValueError("exact terminal original close run required")
    live = immutable_artifacts(SOURCE)
    if live != p["source_artifacts"]: raise ValueError("complete terminal source artifact inventory must stay immutable")
    if "v7-wave5-base-outer-4" in live:
        raise ValueError("a saved base4 artifact exists; authenticate/adopt instead of fitting again")
    own = l.gh("actions/workflows/" + Path(LAUNCHER).name + "/runs?event=workflow_dispatch&per_page=100")
    runs = [r for r in own["workflow_runs"] if r["head_branch"] == p["branch"] and r["display_title"] == TITLE]
    if len(runs) != 1 or str(runs[0]["id"]) != os.environ["GITHUB_RUN_ID"] or runs[0]["run_attempt"] != 1:
        raise ValueError("one current mechanically registered closure, adopt previous work rather than score retries")
    current = l.gh("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    if current["path"] != LAUNCHER or current["head_sha"] != os.environ["GITHUB_SHA"] or current["display_title"] != TITLE:
        raise ValueError("exact registered current scientific launcher/source required")
    plan_source()
    # Authenticate actual failure trace bytes BEFORE deciding that the missing
    # estimator never ran. Never publish arbitrary exception/source strings.
    failed = download("v7-wave5-close-context-base_meta-base-4", OUT / "failed-base4", run=SOURCE)
    trace = failed / "failure/traceback.txt"
    if not trace.is_file(): trace = failed / "traceback.txt"
    if sha256(trace) != p["base4_failure_trace_sha256"]:
        raise ValueError("source-bound original failure trace required")
    content = trace.read_text()
    if "in fit_meta" in content or "in apply_meta" in content or "in fold\n" not in content:
        raise ValueError("unexpected failure phase: cannot authorize a replacement meta fit")
    if 'subprocess.CalledProcessError' not in content or 'gh' not in content:
        raise ValueError("actual download subprocess failure required, not a scientific/quality failure")
    report = {"schema": "v7-wave5-mechanical-close-raw-audit-v1", "provenance": provenance(),
        "source_run_id": SOURCE, "source_sha": SOURCE_SHA, "own_A": [], "completed_meta_matrices": [],
        "original_failure_trace_sha256": sha256(trace), "original_failure_kind": "artifact_download_subprocess_before_meta_fit",
        "new_encoder_lexical_or_IDF_fits": 0, "only_new_meta_fit": {"variant": "base", "outer_fold": 4},
        "mechanical_completion_authorization_sha256": sha256(ROOT / AUTHORIZATION),
        "VAL_opened": False, "held_opened": False}
    gold, _ = l.load_gold(OUT / "inputs-gold"); graph = nested_graph(gold)
    for lane in ("base", "aug", "repeat"):
        for outer in range(5):
            records = load_records(lane, outer)
            for name in w.NODES:
                path = OUT / f"records/{lane}/{outer}/{name}"
                fitted, raw = audit.fit_journal(path)
                expected = graph["chains"][outer]["refit_A"] if name == "refit-A" else graph["chains"][outer]["inner_OOF"][int(name[-1])]
                if records[name]["node"] != expected: raise ValueError("original frozen own-A graph required")
                report["own_A"].append({"lane": lane, "outer_fold": outer, "node": name,
                    "optimizer_updates": fitted["optimizer_updates"], "complete_six_epoch_fit": True,
                    "raw_journal_sha256": raw["journal_sha256"], "fit_sha256": sha256(path / "fit/fit.json")})
            shutil.rmtree(OUT / f"records/{lane}/{outer}")
    for variant in close.MISSING_VARIANTS:
        for outer in range(5):
            if (variant, outer) == ("base", 4): continue
            path = download(f"v7-wave5-{variant}-outer-{outer}", OUT / "audit-fold", run=SOURCE)
            proof = close.check_fold(path, variant, outer, SOURCE, graph)
            report["completed_meta_matrices"].append({"variant": variant, "outer_fold": outer,
                "head_sha256": proof["actual_meta_fit"]["head_sha256"],
                "matrix_sha256": proof["actual_meta_fit"]["matrix_sha256"], "iterations": 240})
            shutil.rmtree(path); path.with_name(path.name + ".downloaded-identity.json").unlink()
    path = download("v7-wave5-base-shared-17", OUT / "base-final-state", run=SOURCE)
    fitted, raw = audit.fit_journal(path); audit.checkpoint_files(path, fitted)
    if not fitted["complete_schedule"] or fitted["optimizer_updates"] != 5004:
        raise ValueError("actual complete5004 journal and checkpoint tensor bytes required")
    report["base_final_checkpoint"] = {"optimizer_updates": 5004, "raw_journal_sha256": raw["journal_sha256"],
        "checkpoint_manifest_sha256": fitted["checkpoint"]["manifest_sha256"],
        "checkpoint_state_sha256": fitted["checkpoint"]["manifest"]["state_file"]["sha256"]}
    shutil.rmtree(path)
    report.update(all_pass=True, completed_six_epoch_fits=len(report["own_A"]), completed_meta_matrices_count=len(report["completed_meta_matrices"]))
    write_json(OUT / "raw-audit/result.json", report); public(report, "mechanical-close-raw-audit")


def fold():
    scope()
    if "v7-wave5-base-outer-4" in immutable_artifacts(os.environ["GITHUB_RUN_ID"]):
        raise ValueError("base4 head already exists; never fit it twice")
    if not l.read(OUT / "raw-audit/result.json")["all_pass"]:
        raise ValueError("actual original raw journals/matrices must be audited first")
    w.fold("base", 4)


def seal_verdict():
    report = l.read(OUT / "OOF/result.json")
    if not report.get("complete_wave5") or not report.get("all_pass"):
        raise ValueError("only actual complete collector can produce a wave5 verdict")
    best = report["best_bounded_arm"]
    verdict = {"schema": "v7-wave5-actual-FULL5-verdict-v1", "provenance": provenance(),
        "collector_sha256": sha256(OUT / "OOF/result.json"), "complete_wave5": True,
        "best_bounded_arm": best, "strictly_above_0_372": bool(best and best["SpanF1"] > .372),
        "above_0_45": bool(best and best["SpanF1"] > .45),
        "frozen_TV0_control": report["previous_TV0_e6_stronger"],
        "negative_ensemble_results_are_observed_NOT_proof_of_identical_errors": True,
        "data_signal_bottleneck_is_explanatory_hypothesis_pending_wave6_diagnostics": True,
        "VAL_authorized": False, "held_authorized": False}
    write_json(OUT / "OOF/VERDICT.json", verdict)
    public(verdict, "mechanical-wave5-verdict")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("prepare", "fold", "collect"))
    args = parser.parse_args(); activate(args.stage)
    if args.stage == "prepare": return prepare()
    if args.stage == "fold": return fold()
    scope(); close.collect(); return seal_verdict()


if __name__ == "__main__":
    try: main()
    except BaseException:
        (OUT / "local-failure").mkdir(parents=True, exist_ok=True)
        (OUT / "local-failure/traceback.txt").write_text(traceback.format_exc())
        try:
            scope(); public({"schema": "v7-wave5-mechanical-close-failure-v1", "provenance": provenance(),
                "failure": audit.trace_receipt(OUT / "local-failure"), "VAL_opened": False,
                "held_opened": False, "all_pass": False}, "mechanical-close-failure")
        except Exception: pass
        raise
