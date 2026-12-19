# SPDX-License-Identifier: MIT
"""Real CI-only unlabeled-pool / two saved teachers / own-A pseudo packets.

No teacher refit, external text API, raw-public transport, gold relabeling or
C/T confidence tuning. A pool/stratum/quota infeasibility is an explicit FAIL.
"""
from collections import Counter
import gc
import hashlib
import os
from pathlib import Path
import shutil

from tools import v7_next_common_wave as c, v7_legal_prepare as a
from tools.protocol_common import provenance, sha256, write_json
from spanver import v7_self_training as p
from spanver.v7_inputs import decode_gold, digest, isolate_fit, nested_graph

SOURCE = {
    "collection": "complete original RusHallu-RAG two-domain unannotated retrieval/generation pair pool",
    "files": [
        {"path": "Dataset/2_rushallu_rag_pairs/sberquad-train-rag.parquet", "domain": "sberquad", "id_prefix": "sbert",
         "git_blob_sha1": "a425bde4d21a0f98c06c960b09833c7a046583fb", "bytes": 23054181,
         "sha256": "51720031fc6b048b0ce197c82b71701baddbfa3c3cfe4ed836b35a8d57ce31bb",
         "published_census_rows_NOT_new_admission": 1626, "transport": "original_git_blob"},
        {"path": "Dataset/2_rushallu_rag_pairs/ruscibench-train-rag.parquet", "domain": "ruscibench", "id_prefix": "ruscit",
         "git_blob_sha1": "3634729400c4bc34be935f234be1611692c1f7cd", "bytes": 53301312,
         "sha256": "8acc11ff6de0d81172d3abf1b943ff651d314413ac5e9dcf18d03ca09b46c8c8",
         "published_census_rows_NOT_new_admission": None, "transport": "exact_original_git_LFS_target"}],
    "registration_correction_before_first_execution": "SberQuAD-only draft could not meet minimum2048: published census1626. Register both original domains before any pool read/teacher inference; minima unchanged.",
    "rights": "upstream Apache-2.0 badge only; underlying terms retained; no raw redistribution clearance claimed",
    "annotations": "generated answers, NOT human span gold", "new_payload_QC_or_rights_clearance_claimed": False,
    "missing_target_source_substitution_or_quota_reduction": False,
}

POOL_NAME = "v7-common-self-unlabeled-pool"
SHARDS = 16
WARNING = "PSEUDO_LABELS_NOT_HUMAN_GOLD__UNCALIBRATED_TEACHER_CONFIDENCE__SOURCE_RIGHTS_RETAINED"


def packet_name(outer, name): return f"v7-common-self-packet-{outer}-{name}"
def label_name(shard): return f"v7-common-self-labels-{shard}"


def original_source(spec):
    """Authenticate exactly the two original stored objects; no replacement.

    Only the declared LFS object may be fetched. Its pointer is metadata, not
    the pool. No checkout of other LFS datasets, wildcard fetch or fallback.
    """
    import subprocess
    c.journal("intent_before_original_unannotated_source_hash_and_read", source=spec)
    source = c.ROOT / spec["path"]
    if spec["transport"] == "exact_original_git_LFS_target":
        pointer = subprocess.check_output(["git", "show", os.environ["GITHUB_SHA"] + ":" + spec["path"]], cwd=c.ROOT)
        expected = ("version https://git-lfs.github.com/spec/v1\noid sha256:" + spec["sha256"] + "\nsize " + str(spec["bytes"]) + "\n").encode()
        blob = hashlib.sha1(b"blob " + str(len(pointer)).encode() + b"\0" + pointer).hexdigest()
        if pointer != expected or blob != spec["git_blob_sha1"]:
            raise ValueError("exact original unannotated LFS pointer/OID/size required before transport")
        c.journal("intent_before_exact_original_LFS_target_fetch", source=spec, source_commit=os.environ["GITHUB_SHA"])
        subprocess.run(["git", "lfs", "fetch", "origin", os.environ["GITHUB_SHA"], "--include=" + spec["path"], "--exclude="],
                       cwd=c.ROOT, check=True, timeout=1800, stdout=subprocess.DEVNULL)
        source = c.ROOT / ".git/lfs/objects" / spec["sha256"][:2] / spec["sha256"][2:4] / spec["sha256"]
    elif spec["transport"] != "original_git_blob":
        raise ValueError("no alternate source or unregistered transport")
    a.regular(source)
    if source.stat().st_size != spec["bytes"] or sha256(source) != spec["sha256"]:
        raise ValueError("full original pool bytes required, not an unresolved LFS pointer or alternate source")
    if spec["transport"] == "original_git_blob":
        h = hashlib.sha1(b"blob " + str(spec["bytes"]).encode() + b"\0")
        with source.open("rb") as handle:
            while block := handle.read(4 * 1024 * 1024): h.update(block)
        if h.hexdigest() != spec["git_blob_sha1"]: raise ValueError("original unannotated Git blob changed")
    return source


def pool(plan):
    import pyarrow.parquet as pq
    from spanver.pairs import doc_ids
    from tools import v7_learning as l
    if plan["unlabeled_source"] != SOURCE: raise ValueError("exact original two-domain unannotated source required")
    # Authenticate BOTH complete payloads before either is parsed. Never make
    # the smaller one an unregistered substitute for an unavailable LFS object.
    sources = [(spec, original_source(spec)) for spec in SOURCE["files"]]
    gold, _ = l.load_gold(c.OUT / "inputs-gold")
    rows, rejected, observed = [], Counter(), []
    for spec, source in sources:
        table = pq.read_table(source, columns=["joined_reference", "model_output", "query_id", "query_text"])
        observed.append({"path": spec["path"], "sha256_observed_in_CI": sha256(source), "source_rows": table.num_rows})
        for i, value in enumerate(table.to_pylist()):
            document, answer = value.get("joined_reference"), value.get("model_output")
            if not isinstance(document, str) or not isinstance(answer, str) or not document.strip() or not answer.strip():
                rejected["empty_or_nontext_input"] += 1; continue
            rows.append({"pair_id": f"{spec['id_prefix']}{i:06d}", "split": "train", "source": spec["path"],
                "domain": spec["domain"], "document_text": document, "doc_ids": doc_ids(document), "model_output": answer,
                "query_text": value.get("query_text") or "", "query_id": str(value.get("query_id")),
                "spans": [], "clean": None, "label_source": "unlabeled", "unlabeled_NOT_negative": True})
    kept, isolation = p.isolate_unlabeled(rows, gold, a.read(c.ROOT / "data/protected_fingerprints.json"))
    if len(kept) < p.CONFIG["minimum_isolated_unlabeled_pool"]:
        raise ValueError("FAIL: insufficient isolated real unlabeled pool, no source substitution or synthetic padding")
    directory = c.OUT / "self-pool"; c.write_jsonl(directory / "unlabeled.jsonl", kept)
    report = {"schema": "v7-wave6-actual-unlabeled-pool-v1", "provenance": provenance(), "source": SOURCE,
        "source_payloads_observed_in_CI": observed, "source_rows": sum(e["source_rows"] for e in observed),
        "source_rejection_counts": dict(rejected), "isolation": isolation, "isolated_unlabeled_rows": len(kept),
        "pool_file_sha256": sha256(directory / "unlabeled.jsonl"), "pool_sha256": digest(kept),
        "empty_spans_are_NOT_negative_labels": True, "teachers_or_students_fitted": 0,
        "VAL_or_held_opened": False, "all_pass": True, "warnings": [WARNING]}
    write_json(directory / "result.json", report); c.seal(plan, directory, POOL_NAME); c.publish(report, "wave6-unlabeled-pool")


def label_shard(plan, shard):
    import torch
    from safetensors.torch import load_file
    from tools import v7_learning as l, v7_wave5 as w
    from tools.v7_engineering_pilot import configure_cpu, offline
    if type(shard) is not int or shard not in range(SHARDS): raise ValueError("fixed unlabeled shard required")
    configure_cpu(plan["recipe"]["CPU"])
    pool_dir = c.current_artifact(plan, POOL_NAME, c.OUT / "unlabeled-input")
    source = a.read(pool_dir / "result.json"); c.provenance_check(source)
    if sha256(pool_dir / "unlabeled.jsonl") != source["pool_file_sha256"]: raise ValueError("same isolated unlabeled pool required")
    whole = c.read_jsonl(pool_dir / "unlabeled.jsonl")
    if digest(whole) != source["pool_sha256"]: raise ValueError("original isolated pool membership differs")
    rows = [r for r in whole if int(digest(["wave6-self-shard", r["pair_id"]]), 16) % SHARDS == shard]
    directory = c.OUT / "self-labels"; directory.mkdir(parents=True, exist_ok=False)
    raw_scores, identities = {}, {}
    for slot, teacher in zip(("small", "base"), p.CONFIG["teachers"]):
        parent = c.external(plan, "initializer" if slot == "small" else "base_initializer", c.OUT / (slot + "-teacher-source"))
        pre = a.read(parent / "pretrain.json")
        if (not pre["fit"]["complete_schedule"] or pre["fit"]["optimizer_updates"] != 5004
                or pre["fit"]["committed_counts"]["gold_pairs"] != 0
                or sha256(parent / "model.safetensors") != pre["model_file"]["sha256"]):
            raise ValueError("both exact saved synthetic-only5004 teachers, no gold/refits required")
        model, tokenizer, _ = w.provision(slot)
        model.load_state_dict(load_file(str(parent / "model.safetensors"), device="cpu"), strict=True)
        if l.tensor_sha(model.state_dict()) != pre["fit"]["final_model_sha256"]: raise ValueError("saved teacher model state differs")
        encoded = l.Encoded(rows, tokenizer, directory / (teacher + "-inputs"))
        with offline(), torch.inference_mode(): scores = l.infer(model, encoded, rows) if rows else {}
        write_json(directory / (teacher + "-raw-emissions.json"), scores)
        raw_scores[teacher] = scores
        identities[teacher] = {"model_file": pre["model_file"], "model_state_sha256": pre["fit"]["final_model_sha256"],
            "gold_presentations": 0, "new_teacher_optimizer_updates": 0,
            "emissions_sha256": sha256(directory / (teacher + "-raw-emissions.json"))}
        del model, tokenizer, encoded; gc.collect(); shutil.rmtree(parent)
    admitted, decisions, counts = [], [], Counter()
    for row in rows:
        scores = {teacher: raw_scores[teacher][row["pair_id"]] for teacher in p.CONFIG["teachers"]}
        child, reason = p.confidence_label(row, scores); counts[reason] += 1
        decisions.append({"input_id": row["pair_id"], "input_sha256": digest(row), "decision": reason,
                          "pseudo_id": child["pair_id"] if child else None})
        if child: admitted.append(child)
    c.write_jsonl(directory / "source-parents.jsonl", rows); c.write_jsonl(directory / "pseudo.jsonl", admitted)
    write_json(directory / "admission-decisions.json", decisions)
    report = {"schema": "v7-wave6-actual-pseudo-label-shard-v1", "provenance": provenance(), "shard": shard,
        "shards": SHARDS, "input_pool_sha256": source["pool_sha256"], "input_rows": len(rows),
        "admitted_before_own_A_drift_control": len(admitted), "decision_counts": dict(counts), "teachers": identities,
        "recipe_sha256": digest(p.CONFIG), "threshold_or_teacher_tuning": False, "warnings": [WARNING],
        "new_teacher_or_student_fits": 0, "human_labels_created": 0, "VAL_opened": False, "held_opened": False,
        "files": {f.name: {"sha256": sha256(f), "bytes": f.stat().st_size} for f in directory.iterdir() if f.is_file()}, "all_pass": True}
    write_json(directory / "result.json", report); c.seal(plan, directory, label_name(shard))
    c.publish({k: v for k, v in report.items() if k != "files"}, f"wave6-self-labels-{shard}")


def packet(plan, outer, name):
    from tools import v7_learning as l, v7_wave3 as v3
    p.validate_config(plan["self_training"]); v3.ACTIVE_LANE = "gold-e6-tv0"
    gold, gold_info = l.load_gold(c.OUT / "inputs-gold"); node = c.graph_node(nested_graph(gold), outer, name)
    fitting, _ = isolate_fit(gold, node["fit_gold_ids"], node["excluded_gold_ids"])
    candidates, parents, sources, seen = [], [], [], set()
    for shard in range(SHARDS):
        path = c.current_artifact(plan, label_name(shard), c.OUT / "self-label-inputs" / str(shard))
        report = a.read(path / "result.json"); c.provenance_check(report)
        if report["shard"] != shard or report["recipe_sha256"] != digest(p.CONFIG): raise ValueError("all exact current pseudo shards required")
        for file, spec in report["files"].items():
            if sha256(path / a.policy.safe_path(file)) != spec["sha256"]: raise ValueError("raw teacher scores/admission payload changed")
        own_parents = c.read_jsonl(path / "source-parents.jsonl"); own = c.read_jsonl(path / "pseudo.jsonl")
        if len(own_parents) != report["input_rows"] or len(own) != report["admitted_before_own_A_drift_control"]:
            raise ValueError("no missing/adaptively replaced pseudo row")
        if seen & {r["pair_id"] for r in own_parents}: raise ValueError("fixed pool shard overlap")
        seen.update(r["pair_id"] for r in own_parents); parents.extend(own_parents); candidates.extend(own)
        sources.append({"shard": shard, "report_sha256": sha256(path / "result.json"), "input_pool_sha256": report["input_pool_sha256"]})
    if len({r["input_pool_sha256"] for r in sources}) != 1: raise ValueError("one immutable unlabeled pool across all shards")
    admitted, isolation = isolate_fit(gold + parents + candidates, [r["pair_id"] for r in candidates], node["excluded_gold_ids"])
    selected, qc = p.select_packet(admitted, fitting)
    synthetic, _ = l.load_synthetic(c.OUT / "generation", download=True, pairs=20016)
    retained, _ = isolate_fit(gold + synthetic, [r["pair_id"] for r in synthetic], [r["pair_id"] for r in gold])
    replay, style = v3.replay_for(gold, retained, fitting, node["excluded_gold_ids"])
    population = c.prune_population(gold + synthetic + replay + parents + selected,
        [r["pair_id"] for r in gold + replay + selected])
    schedule = p.slot_plan(node["fit_gold_ids"], [r["pair_id"] for r in replay], selected,
                           node_identity={"outer": outer, "name": name, "node": node, "branch": "self_training"})
    if schedule["schedule"]["total_optimizer_updates"] > c.SECTIONS * c.SECTION_UPDATES:
        raise ValueError("registered section capacity insufficient; never truncate training")
    directory = c.OUT / "self-packet"; c.write_jsonl(directory / "population.jsonl", population)
    c.write_jsonl(directory / "actual-replay.jsonl", replay)
    write_json(directory / "slot-plan.json", schedule); write_json(directory / "pseudo-QC.json", qc)
    write_json(directory / "teacher-shard-lineage.json", sources); write_json(directory / "style-audit.json", style)
    shutil.copyfile(c.OUT / "inputs-gold/registry/gold-qc.json", directory / "gold-qc.json")
    proof = {"schema": "v7-wave6-own-A-self-packet-v1", "provenance": provenance(), "outer": outer, "name": name,
        "node": node, "gold": gold_info, "plan_sha256": sha256(c.ROOT / c.PLAN), "population_sha256": digest(population),
        "slot_plan_sha256": digest(schedule), "pseudo_admission": qc, "pseudo_isolation": isolation,
        "source_manifest_sha256": digest(sources), "source_attribution": SOURCE,
        "warnings": [WARNING], "new_gold_annotations": 0, "fitting_performed": False,
        "VAL_opened": False, "held_opened": False, "all_pass": True}
    proof["files"] = {f.name: {"sha256": sha256(f), "bytes": f.stat().st_size} for f in directory.iterdir() if f.is_file()}
    write_json(directory / "packet-result.json", proof); c.seal(plan, directory, packet_name(outer, name))
    c.publish({k: v for k, v in proof.items() if k not in {"node", "gold", "files"}}, f"wave6-self-packet-{outer}-{name}")


def open_packet(plan, outer, name):
    from tools.v7_train_inputs import GOLD_CONTRACT
    path = c.current_artifact(plan, packet_name(outer, name), c.OUT / f"own-self-packet-{outer}-{name}")
    report = a.read(path / "packet-result.json"); c.provenance_check(report)
    for file, spec in report["files"].items():
        if sha256(a.regular(path / a.policy.safe_path(file))) != spec["sha256"]: raise ValueError("same exact own-A self packet required")
    gold, _ = decode_gold((path / "gold-qc.json").read_bytes(), GOLD_CONTRACT)
    population = c.read_jsonl(path / "population.jsonl"); replay = c.read_jsonl(path / "actual-replay.jsonl")
    schedule = a.read(path / "slot-plan.json"); node = c.graph_node(nested_graph(gold), outer, name)
    if (report["node"] != node or report["outer"] != outer or report["name"] != name
            or report["plan_sha256"] != sha256(c.ROOT / c.PLAN)
            or digest(population) != report["population_sha256"] or digest(schedule) != report["slot_plan_sha256"]):
        raise ValueError("self packet frozen graph/population/schedule mismatch")
    by_id = {r["pair_id"]: r for r in population}
    if any(by_id.get(r["pair_id"]) != r for r in gold): raise ValueError("original gold must not be relabeled by self-training")
    return path, report, gold, population, replay, schedule, node
