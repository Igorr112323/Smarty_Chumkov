# SPDX-License-Identifier: MIT
"""Explicit matched *slots*, not a claim of equal token/window exposure.

Pure authored-data functions. The frozen MIL scheduler accepts unique row IDs,
not repeated draws. Aliases materialize the preregistered draws without changing
that scheduler or duplicating/repairing the source dataset. Every alias carries
its actual parent. The three new fits have identical slot IDs, order, optimizer
steps, LR rule, weights and six baseline gold/replay passes; only supplemental
payloads differ. Extra gold draws in the repeat control are intentionally extra
exposure, not six additional independent gold datasets.
"""
from collections import Counter
from copy import deepcopy
import math

from spanver.v7_inputs import digest, isolate_fit

VERSION = "v7-common-matched-slots-v1"
LANES = ("legal", "gold_repeat_control", "legal_clean_control")
PHASE = "six_gold_replay_passes_plus_one_supplemental_pass"
CONFIG = {
    "schema": VERSION,
    "gold_passes": 6,
    "replay_passes": 6,
    "supplemental_draws": 16000,
    "gold_weight": 2.0,
    "replay_weight": 1.0,
    "supplemental_weight": 0.25,
    "effective_batch_size": 8,
    "seed": 20261203,
    "gamma": 0.0,
    "positive_weight": "own_A_gold_and_TV0_replay_ONLY_pair_normalized_clipped_1_to_20_shared_across_lanes",
    "scheduler": {"warmup_fraction": 0.05, "warmup_start_factor": 0.1, "final_factor": 0.1},
    "optimizer": {"encoder_lr": 0.00002, "token_head_lr": 0.001, "weight_decay": 0.01,
                  "max_grad_norm": 1.0},
    "initializer": "immutable_small_shared_20016x2_complete5004_NOT_base_weights",
    "no_legal_frozen_is_schedule_matched": False,
    "equal_answer_token_or_window_exposure_claimed": False,
    "supplemental_gold_control_counts_as_new_data": False,
}


def validate_config(config):
    if config != CONFIG:
        raise ValueError("exact predeclared common optimizer/LR/slot recipe required")
    return digest(config)


def slot_plan(fit_ids, replay_ids, draws, *, node_identity):
    """Same IDs/roles for all arms, independently of their answer text/labels.

    `draws` is the output of legal.fit_packet, with all three 16k draw lists.
    Reduced fixture draw lists are allowed only by this pure function; the CI
    entry point separately enforces the actual 8k+8k production contract.
    """
    if (not isinstance(node_identity, dict) or not isinstance(fit_ids, list) or not fit_ids
            or not isinstance(replay_ids, list) or not replay_ids
            or any(not isinstance(p, str) or not p for p in fit_ids + replay_ids)
            or len(set(fit_ids + replay_ids)) != len(fit_ids + replay_ids)
            or set(draws) != set(LANES) or not isinstance(draws["legal"], list) or not draws["legal"]
            or any(not isinstance(v, list) or len(v) != len(draws["legal"])
                   or any(not isinstance(p, str) or not p for p in v) for v in draws.values())):
        raise ValueError("complete unique own-A/replay membership and equal supplemental draw lists required")
    slots, mappings = [], {lane: {} for lane in LANES}
    node_sha = digest([VERSION, node_identity, sorted(fit_ids), sorted(replay_ids)])
    def add(role, pass_index, ordinal, parents, source, weight):
        pid = "v7common-slot-" + digest([node_sha, role, pass_index, ordinal])
        slots.append({"pair_id": pid, "source": source, "weight": weight,
                      "role": role, "pass_index": pass_index, "ordinal": ordinal})
        for lane in LANES:
            mappings[lane][pid] = parents[lane]
    for role, ids, passes, source, weight in (
            ("baseline_gold", sorted(fit_ids), CONFIG["gold_passes"], "gold", CONFIG["gold_weight"]),
            ("baseline_replay", sorted(replay_ids), CONFIG["replay_passes"], "synthetic", CONFIG["replay_weight"])):
        for epoch in range(passes):
            for i, parent in enumerate(ids):
                add(role, epoch, i, dict.fromkeys(LANES, parent), source, weight)
    for i in range(len(draws["legal"])):
        add("supplemental", 0, i, {lane: draws[lane][i] for lane in LANES},
            "synthetic", CONFIG["supplemental_weight"])
    phases = [{"phase": PHASE, "epochs": 1,
               "members": [{k: slot[k] for k in ("pair_id", "source", "weight")} for slot in slots]}]
    from spanver.v7_fit_engine import build_schedule
    batches, summary = build_schedule(phases, effective_batch_size=CONFIG["effective_batch_size"], seed=CONFIG["seed"])
    roles = {s["pair_id"]: s["role"] for s in slots}
    # Location as well as total multiplicity is matched. The six complete passes
    # are randomized together; they are NOT misreported as six scheduler epochs.
    positions = [(i, j, m.pair_id) for i, b in enumerate(batches) for j, m in enumerate(b.members)
                 if roles[m.pair_id] == "baseline_gold"]
    return {"schema": VERSION, "node_sha256": node_sha, "slots": slots, "mapping": mappings,
            "phases": phases, "schedule": summary, "baseline_gold_positions_sha256": digest(positions),
            "baseline_gold_presentations": CONFIG["gold_passes"] * len(fit_ids),
            "baseline_replay_presentations": CONFIG["replay_passes"] * len(replay_ids),
            "supplemental_presentations": len(draws["legal"]),
            "actual_scheduler_epochs": 1, "complete_baseline_gold_passes": CONFIG["gold_passes"],
            "baseline_gold_mapping_sha256": digest({p: mappings["legal"][p] for _, _, p in positions}),
            "source_tokens_windows_and_class_balance_may_differ": True}


def materialize(plan, lane, population, *, excluded_ids):
    """Alias only admitted TRAIN parents; check closure on both sides.

    The parent pool contains gold, original synthetic ancestors, the own-A TV0
    replay, original legal source parents and selected legal/clean rows. A
    schedule alias is not a new source document or a new independent example.
    """
    if lane not in LANES or plan.get("schema") != VERSION:
        raise ValueError("one fixed common slot lane required")
    index = {r["pair_id"]: r for r in population}
    if len(index) != len(population):
        raise ValueError("unique admitted source population required")
    mapping = plan["mapping"][lane]
    if set(mapping) != {s["pair_id"] for s in plan["slots"]} or set(mapping.values()) - set(index):
        raise ValueError("all actual slot parents must be present before source exclusion")
    aliases = []
    for slot in plan["slots"]:
        parent = index[mapping[slot["pair_id"]]]
        row = deepcopy(parent)
        row.update(pair_id=slot["pair_id"], parent_pair_id=parent["pair_id"],
                   schedule_alias_NOT_independent_data=True)
        row.setdefault("provenance", {})["common_slot"] = {
            "version": VERSION, "lane": lane, "role": slot["role"], "pass_index": slot["pass_index"],
            "ordinal": slot["ordinal"], "parent_payload_sha256": digest(parent),
            "parent_is_original_gold_in_repeat_control": lane == "gold_repeat_control" and slot["role"] == "supplemental",
            "synthetic_engine_counter_means_supplemental_slot_not_claim_of_synthetic_parent": slot["role"] == "supplemental"}
        aliases.append(row)
    kept, isolation = isolate_fit(population + aliases, [r["pair_id"] for r in aliases], excluded_ids)
    if len(kept) != len(aliases):
        raise ValueError("common slot/parent/style ancestor touched excluded C/T/inner target")
    # Exact literal preservation matters for both repetition controls.
    if any((r["document_text"], r["model_output"], r["spans"]) !=
           tuple(index[mapping[r["pair_id"]]][k] for k in ("document_text", "model_output", "spans")) for r in aliases):
        raise ValueError("slot alias cannot relabel, pad or edit its admitted parent")
    return aliases, {"lane": lane, "slot_plan_sha256": digest(plan), "slot_mapping_sha256": digest(mapping),
                     "alias_payload_sha256": digest(aliases), "isolation": isolation,
                     "unique_actual_parents": len(set(mapping.values())),
                     "role_presentations": dict(Counter(s["role"] for s in plan["slots"])),
                     "equal_token_or_window_exposure_claimed": False}


def reference_class_weight(encoded, gold_ids, replay_ids):
    """Same loss class weight for all three fits; supplemental labels NEVER fit it.

    encoded returns the frozen answer-only token labels. This helper performs
    no IO itself and is called only inside the authorized offline CI fit job.
    """
    positive = negative = 0.0
    for ids, weight in ((gold_ids, CONFIG["gold_weight"]), (replay_ids, CONFIG["replay_weight"])):
        for pid in ids:
            _, labels = encoded(pid)
            active = int((labels != -100).sum())
            pos = int((labels == 1).sum()); neg = int((labels == 0).sum())
            if active < 1 or active != pos + neg:
                raise ValueError("complete binary answer-only reference labels required")
            positive += weight * pos / active
            negative += weight * neg / active
    if not positive or not negative or not all(math.isfinite(v) for v in (positive, negative)):
        raise ValueError("both own-A baseline reference classes required")
    return {"positive_weight": min(20.0, max(1.0, negative / positive)),
            "positive_mass": positive, "negative_mass": negative,
            "reference_ids_sha256": digest([sorted(gold_ids), sorted(replay_ids)]),
            "supplemental_labels_used": False, "shared_across_all_new_lanes": True}


def validate_actual_matching(fits):
    """Raw-bound fit reports only; called AFTER the common collector's audit."""
    if set(fits) != set(LANES):
        raise ValueError("all three complete matched fits required")
    keys = ("initial_model_sha256", "schedule", "positive_weight", "baseline_gold_positions_sha256",
            "reference_class_weight", "rng_seed", "matched_schedule_binding_sha256", "actual_LR_trace_sha256")
    first = fits["legal"]
    for lane, fit in fits.items():
        if (fit.get("complete_schedule") is not True or any(k not in fit or fit[k] != first[k] for k in keys)
                or fit.get("actual_completed_baseline_gold_passes") != CONFIG["gold_passes"]
                or fit.get("supplemental_presentations") != CONFIG["supplemental_draws"]
                or fit.get("token_or_window_exposure_matched") is not False):
            raise ValueError("actual initialization/class-weight/gold-position/optimizer/LR matching failed: " + lane)
    return {"all_three_full_schedules": True, "optimizer_LR_and_baseline_gold_slots_matched": True,
            "supplemental_content_is_treatment": True, "token_or_window_exposure_matched": False,
            "no_legal_frozen_is_matched": False}
