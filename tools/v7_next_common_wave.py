# SPDX-License-Identifier: MIT
"""One future common wave: legal+matched controls and genuinely missing combinations.

No entry point for VAL/held, no standalone legal dispatch, no encoder replay for
combinations. The committed plan remains unsealed until actual wave5 FULL5,
its complete table and explicit best/.372/.45 verdict have been authenticated.
Native Actions artifacts provide the inter-job handoff, authenticated by run,
head, API ZIP digest and per-file manifests. No workspace broker, extra secret
or external storage. This is Actions read access, not application encryption.
"""
import argparse
from copy import deepcopy
import gc
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import v7_legal_distortions as legal, v7_common_schedule as slots
from spanver.v7_inputs import canonical, decode_gold, digest, isolate_fit, nested_graph, strict_json, valid_sha
from tools import v7_legal_prepare as admission, v7_common_artifacts as handoff
from tools.protocol_common import _append_access_record, provenance, sha256, write_json

OUT = ROOT / "out/v7-next-common-wave"
PLAN = admission.COMMON_PLAN
NODES = ("refit-A", "inner-0", "inner-1", "inner-2")
SECTIONS = 19
SECTION_UPDATES = 128
WARNING = "HUMAN_REVIEW_NOT_PERFORMED__VERBATIM_QUOTATION_NOT_LEGAL_ENTAILMENT"
EXTRA_SOURCES = {
    48683635483: "989ae52a186e0f5e4ab06dcc39af4aafca999314",
    48482146980: "f6218dc4089d512fb0ca5499ce698ff84be94a30",
    48669322585: "dc16471e9898b6fd94efb2226b82c14d93e24424",
    48271491330: "5a4afeb04b9553ed725e47fd10e68b3f59a0d09b",
    48278920323: "5eda80d59a961c45f4733c786e1ffc27b1fe5ff5",
    47914936641: "00f85a15f3a0f6a748fbf8400472835045669c65",
}


def scope(*, root=ROOT, api=admission.gh):
    amendment, plan = admission.approved_scope(root=root, api=api, require_manifest=False)
    root = Path(root)
    if (plan.get("matched_schedule") != slots.CONFIG or plan.get("matched_schedule_binding_sha256") != digest(slots.CONFIG)
            or plan.get("sections") != {"count": SECTIONS, "max_new_updates": SECTION_UPDATES,
                "completed_prefix_is_adopted_without_step": True, "new_optimizer_per_section": False}
            or plan.get("legal_warning") != WARNING or plan.get("new_legal_encoder_fits") != 60
            or plan.get("new_legal_meta_fits") != 15
            or plan.get("source_runs") != {str(k): v for k, v in EXTRA_SOURCES.items()}
            or plan.get("legal_generation_parameters") != amendment["parameters"]
            or plan.get("artifact_transport") != handoff.CONTRACT
            or plan.get("new_user_command_required_for_VAL") is not True):
        raise ValueError("exact common numerical/transport/coverage registration required")
    closure = plan["wave5_closure"]
    for role in ("table", "verdict"):
        rel = Path(admission.policy.safe_path(closure.get(role + "_path")))
        if not valid_sha(closure.get(role + "_sha256")) or sha256(admission.regular(root / rel)) != closure[role + "_sha256"]:
            raise ValueError("actual FULL5 table and explicit verdict must be sealed BEFORE dispatch")
    verdict = admission.read(root / closure["verdict_path"])
    actual = admission.read(root / closure["report_path"])
    best = actual.get("best_bounded_arm")
    if (verdict.get("schema") != "v7-wave5-actual-FULL5-verdict-v1"
            or verdict.get("collector_sha256") != closure["report_sha256"]
            or verdict.get("complete_wave5") is not True or verdict.get("best_bounded_arm") != best
            or verdict.get("strictly_above_0_372") != bool(best and best["SpanF1"] > .372)
            or verdict.get("above_0_45") != bool(best and best["SpanF1"] > .45)
            or verdict.get("VAL_authorized") is not False or verdict.get("held_authorized") is not False):
        raise ValueError("source-bound full-wave verdict, not a partial/green-DAG decision, required")
    return plan


def inventory(plan): return plan["files_sha256"]


def read_jsonl(path):
    with admission.regular(path).open(encoding="utf-8") as handle:
        return [strict_json(line) for line in handle if line.strip()]


def write_jsonl(path, rows):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        os.chmod(path, 0o600)
        for row in rows: handle.write(canonical(row) + b"\n")
        handle.flush(); os.fsync(handle.fileno())


def journal(phase, **fields):
    _append_access_record(OUT / "private-access.jsonl", {"phase": phase, "provenance": provenance(),
                          "VAL_or_held_to_be_opened": False, **fields})


def provenance_check(value, *, run_id=None, source_sha=None):
    prov = value.get("provenance", {})
    if (str(prov.get("run_id")) != str(run_id or os.environ["GITHUB_RUN_ID"])
            or prov.get("sha") != (source_sha or os.environ["GITHUB_SHA"])
            or str(prov.get("run_attempt")) != "1"):
        raise ValueError("exact actual scientific run/head/attempt provenance required")


def artifacts(run_id):
    result = {}; page = 1
    while True:
        batch = admission.gh(f"actions/runs/{run_id}/artifacts?per_page=100&page={page}")["artifacts"]
        for item in batch:
            if item["name"] in result: raise ValueError("duplicate artifact names cannot select a favorable result")
            result[item["name"]] = item
        if len(batch) < 100: return result
        page += 1


def artifact_identity(actual, *, run_id, source_sha, registered=None):
    run = actual.get("workflow_run", {})
    if (actual.get("expired") is not False or type(actual.get("id")) is not int
            or type(actual.get("size_in_bytes")) is not int or not 0 < actual["size_in_bytes"] <= handoff.MAX_BYTES
            or not isinstance(actual.get("digest"), str) or not actual["digest"].startswith("sha256:")
            or not valid_sha(actual["digest"][7:]) or run.get("id") != int(run_id)
            or run.get("head_sha") != source_sha or run.get("head_branch") != admission.BRANCH):
        raise ValueError("unexpired exact-source scientific artifact identity required")
    if registered is not None and any(actual.get(k) != registered.get(k) for k in ("id", "name", "size_in_bytes", "digest", "workflow_run")):
        raise ValueError("sealed predecessor artifact ID/size/digest/source changed")
    return actual


def extract_archive(archive, directory):
    directory = Path(directory)
    if directory.exists() or directory.is_symlink() or any(p.is_symlink() for p in directory.parents):
        raise ValueError("fresh non-linked authenticated artifact extraction required")
    directory.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as packet:
        entries = packet.infolist(); seen = set(); total = 0
        for info in entries:
            name = info.filename[:-1] if info.is_dir() else info.filename
            admission.policy.safe_path(name)
            mode = info.external_attr >> 16
            if (name in seen or info.flag_bits & 1 or info.file_size > handoff.MAX_FILE_BYTES
                    or stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR) or len(seen) >= handoff.MAX_FILES):
                raise ValueError("bounded unique regular CI archive members required")
            seen.add(name); total += info.file_size
            if total > handoff.MAX_BYTES: raise ValueError("CI archive extraction exceeds resource budget")
        for info in entries:
            path = directory / info.filename
            if info.is_dir(): path.mkdir(parents=True, exist_ok=True); continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with packet.open(info) as incoming, path.open("xb") as target:
                os.chmod(path, 0o600); shutil.copyfileobj(incoming, target, length=handoff.CHUNK)


def fetch(actual, directory, *, run_id, source_sha, registered=None):
    """Check actual ZIP SHA too, not only an API digest string's shape."""
    artifact_identity(actual, run_id=run_id, source_sha=source_sha, registered=registered)
    directory = Path(directory); directory.parent.mkdir(parents=True, exist_ok=True)
    archive = directory.with_name(directory.name + ".download.zip")
    journal("intent_before_authenticated_artifact_download", artifact_id=actual["id"], name=actual["name"],
            source_run_id=int(run_id), expected_ZIP_SHA256=actual["digest"][7:])
    for attempt in range(1, 4):
        try:
            with archive.open("xb") as handle:
                os.chmod(archive, 0o600)
                subprocess.run(["gh", "api", f"repos/{admission.REPOSITORY}/actions/artifacts/{actual['id']}/zip"],
                               stdout=handle, check=True, timeout=1800)
            break
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            archive.unlink(missing_ok=True)
            journal("immutable_artifact_transport_failure_before_parse", artifact_id=actual["id"],
                    attempt=attempt, maximum_attempts=3, scientific_work_repeated=False)
            if attempt == 3: raise
    if archive.stat().st_size != actual["size_in_bytes"] or sha256(archive) != actual["digest"][7:]:
        raise ValueError("downloaded scientific ZIP bytes differ from the authenticated artifact digest")
    extract_archive(archive, directory); archive.unlink()
    write_json(directory.with_name(directory.name + ".downloaded-identity.json"), actual)
    return directory


def external(plan, logical, directory):
    spec = plan.get("external_artifacts", {}).get(logical)
    if not isinstance(spec, dict) or set(spec) != {"run_id", "head_sha", "artifact"}:
        raise ValueError("missing sealed completed source is NOT permission to refit: " + logical)
    if EXTRA_SOURCES.get(spec["run_id"]) != spec["head_sha"]:
        raise ValueError("only the accepted exact-source predecessor runs can supply fitted parts")
    actual = admission.gh("actions/artifacts/" + str(spec["artifact"]["id"]))
    return fetch(actual, directory, run_id=spec["run_id"], source_sha=spec["head_sha"], registered=spec["artifact"])


def packet_name(outer, name): return f"v7-common-legal-packet-{outer}-{name}"
def fit_name(lane, outer, name, section): return f"v7-common-fit-{lane.replace('_', '-')}-{outer}-{name}-{section}"
def meta_name(lane, outer): return f"v7-common-meta-{lane.replace('_', '-')}-{outer}"


def current_artifact(plan, name, directory):
    current = artifacts(os.environ["GITHUB_RUN_ID"])
    if name not in current: raise ValueError("missing common scientific packet; never restart a completed predecessor")
    downloaded = fetch(current[name], OUT / "downloads" / name,
        run_id=os.environ["GITHUB_RUN_ID"], source_sha=os.environ["GITHUB_SHA"])
    context = {"run_id": os.environ["GITHUB_RUN_ID"], "head_sha": os.environ["GITHUB_SHA"],
               "plan_sha256": sha256(ROOT / PLAN), "name": name}
    journal("intent_before_native_CI_handoff_open", artifact=name, artifact_id=current[name]["id"])
    handoff.open_directory(downloaded, directory, context=context)
    shutil.rmtree(downloaded)
    return Path(directory)


def publish(report, name):
    """Aggregate-only telemetry; a failed POST must not discard committed science."""
    from tools import v7_learning as l
    from tools.auto_v6_evidence import no_plaintext
    no_plaintext(report)
    l.OUT = OUT
    try: l.public(report, name)
    except (subprocess.SubprocessError, OSError):
        write_json(OUT / "telemetry-failures" / (name + ".json"), {"report_sha256": digest(report), "replay_authorized": False})


def seal(plan, directory, name):
    """Stage ONLY for the native upload-artifact step; never for Git/comments."""
    context = {"run_id": os.environ["GITHUB_RUN_ID"], "head_sha": os.environ["GITHUB_SHA"],
               "plan_sha256": sha256(ROOT / PLAN), "name": name}
    receipt = handoff.stage_directory(directory, OUT / "uploads" / name, context=context)
    journal("native_CI_artifact_staged", **receipt)
    return receipt


def graph_node(graph, outer, name):
    if type(outer) is not int or outer not in range(5) or name not in NODES:
        raise ValueError("exact own-A graph node required")
    chain = graph["chains"][outer]
    return chain["refit_A"] if name == "refit-A" else chain["inner_OOF"][int(name[-1])]


def prepare(plan):
    from spanver.v7_system_fusion import MIXED_VARIANTS
    expected = {f"{variant}/{outer}" for variant in MIXED_VARIANTS for outer in range(5)}
    sources = plan.get("mixed_sources", {})
    if set(sources) != expected or any(v.get("status") not in {"complete_fold", "head_only", "missing"} for v in sources.values()):
        raise ValueError("authenticate EVERY already fitted mixed head/fold before scheduling only missing work")
    pending = []
    for key, spec in sources.items():
        variant, outer = key.split("/")
        if spec["status"] != "missing":
            path = external(plan, spec["source"], OUT / "adoption" / variant / outer)
            from tools.v7_common_collect import verify_existing_mixed
            verify_existing_mixed(path, variant, int(outer), complete=spec["status"] == "complete_fold")
            shutil.rmtree(path)
        if spec["status"] != "complete_fold": pending.append({"variant": variant, "outer": int(outer)})
    report = {"schema": "v7-common-preparation-v1", "provenance": provenance(), "plan_sha256": sha256(ROOT / PLAN),
              "wave5_actual_FULL5_table_verdict_verified": True, "pending_combination_nodes": pending,
              "completed_combinations_replayed": 0, "new_encoder_fits_for_combinations": 0,
              "VAL_opened": False, "held_opened": False, "all_pass": True}
    directory = OUT / "public-prepare"; write_json(directory / "result.json", report)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as handle:
            handle.write("mixed=" + json.dumps(pending, separators=(",", ":")) + "\n")
            handle.write("run_mixed=" + str(bool(pending)).lower() + "\n")
    publish(report, "common-preparation")


def source(plan):
    from tools.v7_legal_transport import source_job, SEAL
    source_job()
    os.environ["SPANVER_V7_NEXT_COMMON_STAGE"] = "legal-catalog"
    report = admission.catalog_sources()
    catalog = ROOT / admission.OUT
    for origin, target in ((admission.SOURCE_MANIFEST, "source-manifest.json"), (SEAL, "manifest-seal.json"),
                           (admission.SOURCE_DIRECTORY + "/transport-access.jsonl", "transport-access.jsonl")):
        shutil.copyfile(ROOT / origin, catalog / target)
    seal(plan, catalog, "v7-common-legal-catalog")
    publish({"schema": "v7-common-legal-source-v1", "provenance": provenance(),
        "source_manifest_sha256": report["source_manifest_sha256"], "source_XML_files_read": report["source_XML_files_read"],
        "source_documents": report["source_documents"], "candidate_units": report["candidate_units"],
        "source_filter_counts": report["source_filter_counts"], "named_excluded_XML_files": report["individually_excluded_XML_files"],
        "source_attribution": report["source_attribution"], "truth_scope": legal.TRUTH_SCOPE, "warnings": [WARNING],
        "real_training_packet_generated": False, "training_performed": False, "VAL_opened": False, "held_opened": False,
        "all_pass": True, "PASS_means": "authenticated source catalog, not 8k feasibility or OOF gain"}, "common-legal-source")


def prune_population(population, roots):
    from spanver.v7_inputs import PARENT_FIELDS, PARENT_LIST_FIELDS
    index = {r["pair_id"]: r for r in population}
    if len(index) != len(population): raise ValueError("unique source population required")
    needed, active = set(), list(roots)
    while active:
        pid = active.pop()
        if pid in needed: continue
        if pid not in index: raise ValueError("explicit complete source/style ancestor required")
        needed.add(pid); row = index[pid]
        active.extend(row[k] for k in PARENT_FIELDS if row.get(k) is not None)
        for field in PARENT_LIST_FIELDS: active.extend(row.get(field, []))
    return [r for r in population if r["pair_id"] in needed]


def packet(plan, outer, name):
    from tools import v7_learning as l, v7_wave3 as v3
    from tools.data_quality import inspect_strict
    if packet_name(outer, name) in artifacts(os.environ["GITHUB_RUN_ID"]):
        raise ValueError("existing legal packet cannot be regenerated for a favorable quota")
    l.OUT = OUT; l.RECIPE = plan["recipe"]; v3.ACTIVE_LANE = "gold-e6-tv0"
    gold, gold_info = l.load_gold(OUT / "inputs-gold"); graph = nested_graph(gold); node = graph_node(graph, outer, name)
    fitting, _ = isolate_fit(gold, node["fit_gold_ids"], node["excluded_gold_ids"])
    synthetic, _ = l.load_synthetic(OUT / "generation", download=True, pairs=20016)
    retained, _ = isolate_fit(gold + synthetic, [r["pair_id"] for r in synthetic], [r["pair_id"] for r in gold])
    replay, style = v3.replay_for(gold, retained, fitting, node["excluded_gold_ids"])
    catalog = current_artifact(plan, "v7-common-legal-catalog", OUT / "catalog-input")
    report = admission.read(catalog / "catalog-report.json"); provenance_check(report)
    for file in ("source-parents.jsonl", "candidates.jsonl", "named-file-exclusions.json"):
        if sha256(catalog / file) != report["outputs"][file]["sha256"]: raise ValueError("source catalog payload differs")
    parents, candidates = read_jsonl(catalog / "source-parents.jsonl"), read_jsonl(catalog / "candidates.jsonl")
    selected = legal.fit_packet(parents, candidates, gold, fit_ids=node["fit_gold_ids"], excluded_ids=node["excluded_gold_ids"])
    selected_report = selected["report"]
    if selected_report.get("source_attribution") != report["source_attribution"]:
        raise ValueError("both source notices must survive every own-A packet/control")
    population = prune_population(gold + synthetic + replay + parents + selected["positive"] + selected["clean"],
        [r["pair_id"] for r in gold + replay + selected["positive"] + selected["clean"]])
    slot_plan = slots.slot_plan(node["fit_gold_ids"], [r["pair_id"] for r in replay], selected["draws"],
                                node_identity={"outer": outer, "name": name, "node": node})
    if len(selected["positive"]) != 8000 or len(selected["clean"]) != 8000 or slot_plan["schedule"]["total_optimizer_updates"] > SECTIONS * SECTION_UPDATES:
        raise ValueError("complete production8k+8k and explicit section capacity required")
    directory = OUT / "packets" / str(outer) / name; directory.mkdir(parents=True, exist_ok=False)
    write_jsonl(directory / "population.jsonl", population); write_jsonl(directory / "actual-replay.jsonl", replay)
    write_json(directory / "slot-plan.json", slot_plan); write_json(directory / "legal-QC.json", selected_report)
    write_json(directory / "style-audit.json", style); write_json(directory / "source-catalog-report.json", report)
    for filename in ("source-manifest.json", "manifest-seal.json"):
        shutil.copyfile(catalog / filename, directory / filename)
    shutil.copyfile(OUT / "inputs-gold/registry/gold-qc.json", directory / "gold-qc.json")
    blind, answers = legal.review_packet(selected)
    write_jsonl(directory / "review-blind.jsonl", blind); write_jsonl(directory / "review-key.jsonl", answers)
    proof = {"schema": "v7-common-own-A-legal-packet-v1", "provenance": provenance(), "outer": outer, "name": name,
        "node": node, "gold": gold_info, "plan_sha256": sha256(ROOT / PLAN), "population_sha256": digest(population),
        "source_manifest_sha256": report["source_manifest_sha256"], "source_attribution": report["source_attribution"],
        "slot_plan_sha256": digest(slot_plan), "positive_packet_sha256": selected_report["positive_packet_sha256"],
        "clean_packet_sha256": selected_report["clean_packet_sha256"], "own_A_TV": selected_report["annotation_vs_own_A"]["histogram_total_variation"],
        "legal_counts": {"distorted": 8000, "clean": 8000, "per_type": 1000}, "blind_review_rows": len(blind),
        "human_review_completed": False, "warnings": [WARNING], "fitting_performed": False,
        "VAL_opened": False, "held_opened": False, "all_pass": True}
    proof["files"] = {f.name: {"sha256": sha256(f), "bytes": f.stat().st_size} for f in directory.iterdir() if f.is_file()}
    write_json(directory / "packet-result.json", proof)
    seal(plan, directory, packet_name(outer, name))
    publish({k: v for k, v in proof.items() if k not in {"node", "gold", "files"}}, f"common-packet-{outer}-{name}")


def open_packet(plan, outer, name):
    from tools.v7_train_inputs import GOLD_CONTRACT
    directory = current_artifact(plan, packet_name(outer, name), OUT / f"own-packet-{outer}-{name}")
    report = admission.read(directory / "packet-result.json"); provenance_check(report)
    if report.get("plan_sha256") != sha256(ROOT / PLAN) or report.get("outer") != outer or report.get("name") != name:
        raise ValueError("exact current own-A packet required")
    for file, spec in report["files"].items():
        admission.policy.safe_path(file)
        path = admission.regular(directory / file)
        if sha256(path) != spec["sha256"] or path.stat().st_size != spec["bytes"]: raise ValueError("own-A packet payload changed")
    gold, _ = decode_gold((directory / "gold-qc.json").read_bytes(), GOLD_CONTRACT)
    node = graph_node(nested_graph(gold), outer, name)
    population = read_jsonl(directory / "population.jsonl"); slot_plan = admission.read(directory / "slot-plan.json")
    if report["node"] != node or digest(population) != report["population_sha256"] or digest(slot_plan) != report["slot_plan_sha256"]:
        raise ValueError("same frozen graph/complete packet/slot binding required")
    by_id = {r["pair_id"]: r for r in population}
    if any(by_id.get(r["pair_id"]) != r for r in gold): raise ValueError("unchanged original TRAIN gold required in alias population")
    replay = read_jsonl(directory / "actual-replay.jsonl")
    return directory, report, gold, population, replay, slot_plan, node


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("guard", "prepare", "legal-source", "legal-packet", "legal-fit", "legal-meta", "combinations", "collect"), required=True)
    parser.add_argument("--outer", type=int, choices=range(5)); parser.add_argument("--node", choices=NODES)
    parser.add_argument("--lane", choices=slots.LANES); parser.add_argument("--section", type=int, choices=range(SECTIONS))
    parser.add_argument("--variant", choices=("mixed-gbm-small-base-boundary", "mixed-gbm-base-boundary"))
    args = parser.parse_args()
    os.environ["SPANVER_V7_NEXT_COMMON_STAGE"] = "prepare" if args.stage == "guard" else args.stage
    os.environ["SPANVER_V7_NEXT_COMMON_PLAN_SHA256"] = sha256(ROOT / PLAN)
    plan = scope()
    if args.stage == "guard": return
    if args.stage == "prepare": return prepare(plan)
    try:
        if args.stage == "legal-source": return source(plan)
        if args.stage == "legal-packet": return packet(plan, args.outer, args.node)
        if args.stage == "legal-fit":
            from tools.v7_common_science import fit_node
            return fit_node(plan, args.lane, args.outer, args.node, args.section)
        if args.stage == "legal-meta":
            from tools.v7_common_science import legal_meta
            return legal_meta(plan, args.lane, args.outer)
        if args.stage == "combinations":
            from tools.v7_common_science import remaining_combination
            return remaining_combination(plan, args.variant, args.outer)
        from tools.v7_common_collect import collect
        return collect(plan)
    except BaseException as error:
        # Tracebacks can include parser/source text: retain them CI-local only.
        # The native failure artifact contains a fixed-schema context, NOT trace text.
        failure = OUT / "local-failure"; failure.mkdir(parents=True, exist_ok=True)
        (failure / "traceback.txt").write_text(traceback.format_exc())
        sanitized = OUT / "failure-context"
        write_json(sanitized / "context.json", {"provenance": provenance(), "exception_type": type(error).__name__,
            "stage": args.stage, "VAL_opened": False, "held_opened": False, "all_pass": False})
        failure_name = "v7-common-failure-" + "-".join(str(v if v is not None else "na").lower().replace("_", "-")
            for v in (os.environ["GITHUB_JOB"], args.outer, args.node, args.section))
        try:
            seal(plan, sanitized, failure_name)
        except Exception:
            raise SystemExit("Common stage failed; context artifact could not be staged. No raw trace uploaded; no automatic retry.") from None
        raise SystemExit("Common scientific stage failed; sanitized context staged in CI artifacts. Raw trace CI-local only; no automatic retry.") from None


if __name__ == "__main__": main()
