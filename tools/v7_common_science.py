# SPDX-License-Identifier: MIT
"""Authorized common-wave numerical stages; no independent CLI/VAL route."""
from copy import deepcopy
import gc
import os
from pathlib import Path
import shutil

from spanver import v7_common_schedule as slots, v7_common_meta as meta
from spanver import v7_candidate_stacking as native, v7_system_fusion as fusion
from spanver.v7_inputs import digest, nested_graph
from spanver.v7_budget_selection import expand_specs, select_policy
from tools.protocol_common import provenance, sha256, write_json
from tools import v7_next_common_wave as c, v7_legal_prepare as admission


def old_small(plan, outer, name, directory):
    path = c.external(plan, f"small/{outer}/{name}", directory)
    packet = admission.read(path / "base-result.json"); proof = packet["summary"]
    if (proof.get("complete_schedule") is not True or sha256(path / "fit/fit.json") != proof["fit_file_sha256"]
            or sha256(path / "base-emissions-and-membership.json") != proof["emissions_sha256"]
            or packet["record"] != admission.read(path / "base-emissions-and-membership.json")):
        raise ValueError("immutable completed TV0/e6 encoder/lexical/IDF record required")
    return packet["record"]


def fit_node(plan, lane, outer, name, section):
    import torch
    from safetensors.torch import load_file, save_file
    from tools import v7_learning as l, v7_wave5 as w, v7_wave5_finish as audit
    from tools.v7_common_fit import fit
    from tools.v7_engineering_pilot import configure_cpu, offline
    if lane not in meta.LANES or section not in range(c.SECTIONS): raise ValueError("exact common fit lane/section required")
    artifact = c.fit_name(lane, outer, name, section)
    if artifact in c.artifacts(os.environ["GITHUB_RUN_ID"]): raise ValueError("committed fit section exists; never replay it")
    l.OUT = w.OUT = c.OUT; l.RECIPE = plan["recipe"]; configure_cpu(plan["recipe"]["CPU"])
    from tools import v7_wave6_self as self_data
    opener = self_data.open_packet if lane == "self_training" else c.open_packet
    packet_dir, packet_report, gold, population, replay, slot_plan, node = opener(plan, outer, name)
    directory = c.OUT / "fit-output"; directory.mkdir(parents=True, exist_ok=False)
    previous = None
    if section:
        previous = c.current_artifact(plan, c.fit_name(lane, outer, name, section - 1), c.OUT / "previous-fit")
        parent = admission.read(previous / "stage-result.json"); c.provenance_check(parent)
        if parent["lane"] != lane or parent["outer"] != outer or parent["name"] != name or parent["packet_sha256"] != sha256(packet_dir / "packet-result.json"):
            raise ValueError("same actual own-A packet/lane/node across stateful sections required")
        if parent["fit"]["complete_schedule"]:
            raise ValueError("completed node must be adopted by the collector; section jobs must be skipped")
    if lane == "self_training":
        from spanver import v7_self_training as pseudo
        aliases, alias_audit = pseudo.materialize(slot_plan, population, excluded_ids=node["excluded_gold_ids"])
    else:
        aliases, alias_audit = slots.materialize(slot_plan, lane, population, excluded_ids=node["excluded_gold_ids"])
    initial = c.external(plan, "initializer", c.OUT / "initializer")
    pre = admission.read(initial / "pretrain.json")
    if (not pre["fit"]["complete_schedule"] or pre["fit"]["optimizer_updates"] != 5004
            or pre["fit"]["committed_counts"]["gold_pairs"] != 0
            or sha256(initial / "model.safetensors") != pre["model_file"]["sha256"]):
        raise ValueError("accepted full small20k2e initializer, no gold/shared-style contamination")
    model, tokenizer, upstream = w.provision("small")
    model.load_state_dict(load_file(str(initial / "model.safetensors"), device="cpu"), strict=True)
    if l.tensor_sha(model.state_dict()) != pre["fit"]["final_model_sha256"]:
        raise ValueError("exact common initial model weights required for treatment and controls")
    encoded = l.Encoded(population + aliases, tokenizer, directory / "encoded")
    reference = slots.reference_class_weight(encoded, node["fit_gold_ids"], [r["pair_id"] for r in replay])
    rng_seed = slots.CONFIG["seed"] + 100 * outer + (0 if name == "refit-A" else int(name[-1]) + 1)
    torch.manual_seed(rng_seed)
    resume = None if previous is None else {"fit_report": parent["fit"], "consumed_path": previous / "fit/consumed-ids.json",
        "lr_trace_path": previous / "fit/actual-LR-trace.json", "checkpoint_directory": previous / "fit/checkpoint"}
    identity = {"packet_report_sha256": sha256(packet_dir / "packet-result.json"), "alias_audit": alias_audit,
                "initializer_model_file": pre["model_file"], "source_manifest_sha256": packet_report["source_manifest_sha256"]}
    def progress(point):
        report = {"schema": "v7-common-actual-training-commit-v1", "provenance": provenance(), "lane": lane,
                  "outer": outer, "name": name, "section": section, "optimizer_updates": point["optimizer_updates"],
                  "scheduled_updates": point["scheduled_updates"], "committed_counts": point["committed_counts"],
                  "actual_commit": True, "quality_result": None, "VAL_opened": False, "held_opened": False}
        write_json(directory / "progress.json", point); c.publish(report, f"common-progress-{lane}-{outer}-{name}-{section}-{point['optimizer_updates']}")
    with offline():
        fitted = fit(model, encoded, slot_plan, {"name": f"common-{lane}-{outer}-{name}", **node}, directory / "fit",
            recipe=plan["recipe"], upstream=upstream, inventory=c.inventory(plan), input_identity=identity,
            reference=reference, rng_seed=rng_seed, resume_from=resume, max_new_updates=c.SECTION_UPDATES, progress=progress)
        if fitted["section_start_batch"] != section * c.SECTION_UPDATES:
            raise ValueError("one global explicit common cursor, never a fresh optimizer section")
        _, raw = audit.fit_journal(directory); audit.checkpoint_files(directory, fitted)
        if previous is not None:
            _, left = audit.fit_journal(previous); audit.checkpoint_files(previous, parent["fit"])
            audit.link_journals(left, raw, checkpoint=parent["fit"]["checkpoint"])
        if fitted["complete_schedule"]:
            if (fitted["actual_completed_baseline_gold_passes"] != 6 or fitted["supplemental_presentations"] != slot_plan["supplemental_presentations"]
                    or fitted["committed_counts"]["gold_pairs"] != slot_plan["baseline_gold_presentations"]
                    or fitted["committed_counts"]["pairs"] != slot_plan["schedule"]["total_pair_presentations"]):
                raise ValueError("all six baseline gold passes and every registered supplemental draw must actually commit")
            by_id = {r["pair_id"]: r for r in gold}; targets = [by_id[i] for i in node["predict_ids"]]
            encoder = l.infer(model, encoded, targets)
            lexical_record = old_small(plan, outer, name, c.OUT / "lexical-source")
            if lexical_record["node"] != node: raise ValueError("same original own-A lexical/IDF exclusion node required")
            record = {"inner_fold": None if name == "refit-A" else int(name[-1]), "node": node,
                "fit_gold_ids": {k: node["fit_gold_ids"] for k in ("encoder", "lexical", "idf")},
                "shared_pretrain_gold_labels_used": False,
                "scores": {"encoder": encoder, "lexical": lexical_record["scores"]["lexical"]},
                "native_lexical": lexical_record["native_lexical"], "new_lexical_or_IDF_fits": 0,
                "warnings": [c.WARNING], "source_attribution": packet_report["source_attribution"]}
            write_json(directory / "base-emissions-and-membership.json", record)
            if name == "refit-A":
                save_file({k: v.detach().contiguous() for k, v in model.state_dict().items()}, str(directory / "refit-model.safetensors"))
    from tools.v7_common_collect import inherit_history
    if previous is not None: inherit_history(previous, directory, section - 1)
    write_json(directory / "slot-plan.json", slot_plan)
    write_json(directory / "packet-result.json", packet_report)
    lineage = [] if previous is None else parent["sections"]
    lineage = lineage + [{"section": section, "private_artifact": artifact, "fit_sha256": sha256(directory / "fit/fit.json"),
        "raw_journal_sha256": raw["journal_sha256"], "checkpoint_manifest_sha256": fitted["checkpoint"]["manifest_sha256"]}]
    report = {"schema": "v7-common-own-A-fit-section-v1", "provenance": provenance(), "lane": lane, "outer": outer,
        "name": name, "section": section, "fit": fitted, "sections": lineage,
        "node": node, "packet_sha256": sha256(packet_dir / "packet-result.json"),
        "slot_plan_sha256": digest(slot_plan), "source_manifest_sha256": packet_report["source_manifest_sha256"],
        "source_attribution": packet_report["source_attribution"], "alias_audit": alias_audit,
        "actual_section_raw_journal": raw, "emissions_sha256": sha256(directory / "base-emissions-and-membership.json") if fitted["complete_schedule"] else None,
        "complete_schedule": fitted["complete_schedule"], "warnings": [c.WARNING], "human_review_completed": False,
        "VAL_opened": False, "held_opened": False, "all_pass": True}
    write_json(directory / "stage-result.json", report); c.seal(plan, directory, artifact)
    c.publish({"schema": "v7-common-own-A-actual-section-v1", "provenance": provenance(), "lane": lane, "outer": outer,
        "name": name, "section": section, "optimizer_updates": fitted["optimizer_updates"],
        "scheduled_updates": fitted["schedule"]["total_optimizer_updates"], "complete_schedule": fitted["complete_schedule"],
        "actual_completed_baseline_gold_passes": fitted["actual_completed_baseline_gold_passes"],
        "actual_supplemental_presentations": fitted["supplemental_presentations"], "committed_counts": fitted["committed_counts"],
        "raw_journal_sha256": raw["journal_sha256"], "checkpoint_manifest_sha256": fitted["checkpoint"]["manifest_sha256"],
        "warnings": [c.WARNING], "VAL_opened": False, "held_opened": False, "all_pass": True}, f"common-fit-{lane}-{outer}-{name}-{section}")
    return report


def specs(lane):
    return expand_specs({lane + "__" + objective: {"source": lane, "geometry": "native", "objective": objective,
        "category": "legal-quotation-supplement" if lane == "legal" else "confidence-agreement-self-training" if lane == "self_training" else "remaining-encoder-fusion" if lane in fusion.MIXED_VARIANTS else "schedule-matched-control",
        "decoder_family": "no_unit_merge", "eligible_for_final_ensemble": (lane == "legal" or lane == "self_training" or lane in fusion.MIXED_VARIANTS) and objective == "fpr_budget",
        "experimental_arm": lane in {"legal", "self_training"}, "mandatory_configuration_warning": c.WARNING if lane == "legal" else None}
        for objective in ("fpr_budget", "max_span_f1")})


def calibrate(rows_C, rows_T, scores, descriptions, chain, directory):
    from tools import v7_wave3 as v3, v7_wave3_budget40 as b
    directory = Path(directory); policies, predictions, grids = {}, {}, {}
    for source in {s["source"] for s in descriptions.values()}:
        v3.w.native_choose(rows_C, scores[source], directory / "calibration" / source, configs=native.CONFIGS)
        candidates, totals, order, hashes = b.cached_grid(directory, source, "native")
        if order != chain["C_calibration_ids"]: raise ValueError("complete original own-C ONLY can select decoder policies")
        grids[source] = hashes
        for arm, description in descriptions.items():
            if description["source"] != source: continue
            policy = select_policy(candidates, totals, geometry="native", family="no_unit_merge", budget=description["calibration_budget"])
            policies[arm] = policy
            predictions[arm] = {r["pair_id"]: native.decode_policy(r["model_output"], scores[source][r["pair_id"]], policy) for r in rows_T}
    points = b.measure(rows_T, predictions, descriptions, directory / "metrics")
    write_json(directory / "T-predictions.json", predictions); write_json(directory / "C-selected-policies.json", policies)
    write_json(directory / "C-T-emissions.json", scores); write_json(directory / "executed-DAG.json", chain)
    return points, grids


def legal_meta(plan, lane, outer):
    import numpy as np
    from tools import v7_learning as l
    from tools.v7_common_collect import audit_own_fit, completed_fit
    if c.meta_name(lane, outer) in c.artifacts(os.environ["GITHUB_RUN_ID"]): raise ValueError("completed legal/control meta fit cannot be repeated")
    l.OUT = c.OUT; l.RECIPE = plan["recipe"]
    gold, _ = l.load_gold(c.OUT / "inputs-gold"); chain = nested_graph(gold)["chains"][outer]; by_id = {r["pair_id"]: r for r in gold}
    records, audits = {}, {}
    directory = c.OUT / "meta-output"; directory.mkdir(parents=True, exist_ok=False)
    for name in c.NODES:
        path = completed_fit(plan, lane, outer, name, c.OUT / "fit-input" / name)
        records[name], audits[name] = audit_own_fit(plan, path, lane, outer, name, gold=gold)
        shutil.rmtree(path)
    rows_A = [by_id[i] for i in chain["A_fit_ids"]]; rows_C = [by_id[i] for i in chain["C_calibration_ids"]]
    targets = [by_id[i] for i in chain["outer_target_ids"]]; predicted = [by_id[i] for i in chain["refit_A"]["predict_ids"]]
    head, matrix = meta.fit(rows_A, [records[f"inner-{i}"] for i in range(3)], lane)
    write_json(directory / "head.json", head); np.savez_compressed(directory / "A-inner-matrix.npz", **matrix)
    write_json(directory / "actual-meta-fit.json", {"schema": "v7-common-actual-single-view-meta-v1", "provenance": provenance(),
        "lane": lane, "outer_fold": outer, "phase": "actual_meta_fit_completed", "iterations_completed": 240,
        "head_sha256": sha256(directory / "head.json"), "matrix_sha256": sha256(directory / "A-inner-matrix.npz"),
        "C_or_T_used_for_fit": False})
    scores = meta.apply(predicted, records["refit-A"]["scores"]["encoder"], records["refit-A"]["native_lexical"], head)
    points, grids = calibrate(rows_C, targets, {lane: scores}, specs(lane), chain, directory)
    write_json(directory / "A-inner-records.json", [records[f"inner-{i}"] for i in range(3)])
    write_json(directory / "refit-record.json", records["refit-A"]); write_json(directory / "raw-fit-audits.json", audits)
    proof = {"schema": "v7-common-legal-meta-fold-v1", "provenance": provenance(), "lane": lane, "outer_fold": outer,
        "head_sha256": sha256(directory / "head.json"), "matrix_sha256": sha256(directory / "A-inner-matrix.npz"),
        "iterations_completed": head["iterations_completed"], "C_or_T_used_for_meta_fit": False,
        "actual_own_A_raw_fit_audits_sha256": sha256(directory / "raw-fit-audits.json"), "arms": points,
        "raw_evidence_files": {f.name: {"sha256": sha256(f), "bytes": f.stat().st_size} for f in directory.iterdir() if f.is_file()},
        "C_grid_files": grids, "truth_scope": c.legal.TRUTH_SCOPE, "warnings": [c.WARNING],
        "new_lexical_or_IDF_fits": 0, "new_meta_fits": 1, "new_encoder_updates_in_meta_job": 0,
        "human_review_completed": False, "VAL_opened": False, "held_opened": False, "all_pass": True}
    write_json(directory / "fold-result.json", proof); c.seal(plan, directory, c.meta_name(lane, outer))
    c.publish(proof, f"common-meta-{lane}-{outer}")


def remaining_combination(plan, variant, outer):
    import numpy as np
    from tools import v7_learning as l, v7_wave5_finish as prior
    from tools.v7_common_collect import verify_existing_mixed
    spec = fusion.MIXED_VARIANTS[variant]; status = plan["mixed_sources"][f"{variant}/{outer}"]
    if status["status"] == "complete_fold": raise ValueError("complete mixed fold must be adopted, never fitted/evaluated again")
    artifact = f"v7-common-{variant}-{outer}"
    if artifact in c.artifacts(os.environ["GITHUB_RUN_ID"]): raise ValueError("completed mixed head cannot be repeated")
    l.OUT = c.OUT; l.RECIPE = plan["recipe"]
    gold, _ = l.load_gold(c.OUT / "inputs-gold"); graph = nested_graph(gold); chain = graph["chains"][outer]
    by_id = {r["pair_id"]: r for r in gold}; records = {}
    for view in spec["views"]:
        records[view] = {}
        for name in c.NODES:
            path = c.OUT / "combination-inputs" / view / name
            if view == "small": records[view][name] = old_small(plan, outer, name, path)
            else:
                c.external(plan, f"{view}/{outer}/{name}", path)
                packet = admission.read(path / "base-result.json")
                if (not packet["summary"]["complete_schedule"] or sha256(path / "fit/fit.json") != packet["summary"]["fit_file_sha256"]
                        or sha256(path / "base-emissions-and-membership.json") != packet["summary"]["emissions_sha256"]):
                    raise ValueError("completed unchanged base/boundary record required; no encoder refit")
                records[view][name] = admission.read(path / "base-emissions-and-membership.json")
                if records[view][name] != packet["record"]: raise ValueError("immutable existing encoder emissions differ")
                prior.fit_journal(path)
            if records[view][name]["node"] != c.graph_node(graph, outer, name): raise ValueError("same original own-A exclusions required")
    systems = {}
    for name in c.NODES:
        path = c.external(plan, f"historical/{outer}/{name}", c.OUT / "historical-inputs" / name)
        proof = admission.read(path / "result.json")
        if sha256(path / "system-record.json") != proof["system_record_sha256"]: raise ValueError("historical whole-system evidence changed")
        systems[name] = admission.read(path / "system-record.json")
        if systems[name]["node"] != c.graph_node(graph, outer, name): raise ValueError("whole historical system shares exact own-A exclusions")
    rows_A = [by_id[i] for i in chain["A_fit_ids"]]; rows_C = [by_id[i] for i in chain["C_calibration_ids"]]
    targets = [by_id[i] for i in chain["outer_target_ids"]]; predicted = [by_id[i] for i in chain["refit_A"]["predict_ids"]]
    directory = c.OUT / "combination-output"; directory.mkdir(parents=True, exist_ok=False)
    reused = status["status"] == "head_only"
    if reused:
        old = c.external(plan, status["source"], c.OUT / "saved-mixed-head")
        witness, head = verify_existing_mixed(old, variant, outer, complete=False)
        expected = fusion_design(rows_A, records, systems, variant)
        with np.load(old / "A-inner-matrix.npz", allow_pickle=False) as matrix:
            if set(matrix.files) != set(expected) or any(not np.array_equal(matrix[k], v) for k, v in expected.items()):
                raise ValueError("saved mixed head must bind this exact raw excluded A design")
        for file in ("head.json", "A-inner-matrix.npz"): shutil.copyfile(old / file, directory / file)
    else:
        head, matrix = fusion.fit_meta(rows_A, {v: [r[f"inner-{i}"] for i in range(3)] for v, r in records.items()},
                                       [systems[f"inner-{i}"] for i in range(3)], variant)
        write_json(directory / "head.json", head); np.savez_compressed(directory / "A-inner-matrix.npz", **matrix)
        witness = {"schema": "v7-common-actual-combination-meta-v1", "provenance": provenance(), "variant": variant,
            "outer_fold": outer, "phase": "actual_meta_fit_completed", "iterations_completed": head["iterations_completed"],
            "head_sha256": sha256(directory / "head.json"), "matrix_sha256": sha256(directory / "A-inner-matrix.npz"),
            "C_or_T_used_for_fit": False}
    write_json(directory / "actual-meta-fit.json", witness)
    scores = fusion.apply_meta(predicted, {v: r["refit-A"]["scores"]["encoder"] for v, r in records.items()},
        records[spec["views"][0]]["refit-A"]["native_lexical"], systems["refit-A"]["system_scores"], head)
    points, grids = calibrate(rows_C, targets, {variant: scores}, specs(variant), chain, directory)
    # Combination eligibility is independent of the legal/control label names.
    for point in points.values(): point["specification"]["eligible_for_final_ensemble"] = point["specification"]["objective"] == "fpr_budget"
    write_json(directory / "raw-view-records.json", records); write_json(directory / "raw-system-records.json", systems)
    report = {"schema": "v7-common-combination-fold-v1", "provenance": provenance(), "lane": variant, "outer_fold": outer,
        "arms": points, "actual_meta_fit": witness, "saved_head_adopted_without_refit": reused,
        "new_encoder_lexical_or_IDF_fits": 0, "new_meta_fits": 0 if reused else 1, "C_grid_files": grids,
        "raw_evidence_files": {f.name: {"sha256": sha256(f), "bytes": f.stat().st_size} for f in directory.iterdir() if f.is_file()},
        "VAL_opened": False, "held_opened": False, "all_pass": True}
    write_json(directory / "fold-result.json", report); c.seal(plan, directory, artifact)
    c.publish(report, f"common-combination-{variant}-{outer}")


def fusion_design(rows, records, systems, variant):
    """Rebuild the frozen fusion design WITHOUT fitting another estimator."""
    import numpy as np
    from spanver.evaluate import iou
    spec = fusion.MIXED_VARIANTS[variant]
    indexed = {v: fusion.indexed_records([r[f"inner-{i}"] for i in range(3)]) for v, r in records.items()}
    system_index = fusion.indexed_records([systems[f"inner-{i}"] for i in range(3)], system=True)
    ids = {r["pair_id"] for r in rows}
    if any(set(values) != ids for values in [*indexed.values(), system_index]): raise ValueError("complete excluded inner-A designs required")
    xs, ys, ws, coords, offsets = [], [], [], [], [0]
    for row in rows:
        pid = row["pair_id"]; own = {v: index[pid] for v, index in indexed.items()}; system = system_index[pid]
        if any(r["node"] != system["node"] for r in own.values()): raise ValueError("aligned own-A system/encoder nodes required")
        lexical = own[spec["views"][0]]["native_lexical"][pid]
        x = fusion.features(row, {v: r["scores"]["encoder"][pid] for v, r in own.items()}, lexical, system["system_scores"][pid], variant)
        y = np.asarray([int(max((iou(a, b, s["start"], s["end"]) for s in row["spans"]), default=0.) >= .5)
                        for a, b in lexical["coordinates"]], dtype=np.int32)
        weights = np.where(y == 1, 4., 1.); weights /= weights.sum()
        xs.append(x); ys.append(y); ws.append(weights); coords.extend(lexical["coordinates"]); offsets.append(offsets[-1] + len(y))
    return {"vectors": np.concatenate(xs), "labels": np.concatenate(ys), "weights": np.concatenate(ws),
            "coordinates": np.asarray(coords, dtype=np.int32), "pair_offsets": np.asarray(offsets, dtype=np.int64)}
