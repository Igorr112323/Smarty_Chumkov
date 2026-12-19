"""Authored in-memory slot populations; no real gold/legal/model bytes."""
from copy import deepcopy
from collections import Counter

import numpy as np
import pytest
from spanver import v7_common_schedule as s
from spanver.v7_inputs import digest


def row(pid, word, *, parent=None):
    r = {"pair_id": pid, "split": "train", "document_text": "AUTHORED context " + word,
         "model_output": "AUTHORED answer " + word, "spans": [], "clean": True, "doc_ids": ["doc-" + pid]}
    if parent: r["parent_pair_id"] = parent
    return r


def fixture():
    gold = [row("a", "alpha"), row("b", "beta"), row("t", "target")]
    replay = [row("r", "replay", parent="a")]
    legal = [row("bad", "modified"), row("clean", "original")]
    draws = {"legal": ["bad", "clean"], "legal_clean_control": ["clean", "clean"], "gold_repeat_control": ["a", "b"]}
    plan = s.slot_plan(["b", "a"], ["r"], draws, node_identity={"outer": 0, "node": "inner-0"})
    return plan, gold + replay + legal


def test_three_arms_identical_slots_positions_steps_and_weights_not_token_exposure():
    plan, population = fixture()
    assert plan["actual_scheduler_epochs"] == 1 and plan["complete_baseline_gold_passes"] == 6
    assert plan["baseline_gold_presentations"] == 12 and plan["baseline_replay_presentations"] == 6
    assert plan["supplemental_presentations"] == 2
    assert plan["schedule"]["total_optimizer_updates"] == 3
    assert plan["schedule"]["total_pair_presentations"] == 20
    weights = {m["pair_id"]: (m["source"], m["weight"]) for m in plan["phases"][0]["members"]}
    payloads = {}
    for lane in s.LANES:
        aliases, audit = s.materialize(plan, lane, population, excluded_ids=["t"])
        assert set(weights) == {r["pair_id"] for r in aliases}
        assert not audit["equal_token_or_window_exposure_claimed"]
        assert audit["role_presentations"] == {"baseline_gold": 12, "baseline_replay": 6, "supplemental": 2}
        assert all(r["schedule_alias_NOT_independent_data"] for r in aliases)
        payloads[lane] = aliases
    gold_slots = {slt["pair_id"] for slt in plan["slots"] if slt["role"] == "baseline_gold"}
    for lane in s.LANES:
        assert {r["pair_id"]: r["parent_pair_id"] for r in payloads[lane] if r["pair_id"] in gold_slots} == {
            r["pair_id"]: r["parent_pair_id"] for r in payloads["legal"] if r["pair_id"] in gold_slots}
    supplements = {lane: [r["parent_pair_id"] for r in values if r["provenance"]["common_slot"]["role"] == "supplemental"]
                   for lane, values in payloads.items()}
    assert supplements == {"legal": ["bad", "clean"], "legal_clean_control": ["clean", "clean"], "gold_repeat_control": ["a", "b"]}
    # Aliases are repeated draws, not duplicate source JSONL rows.
    assert len({r["pair_id"] for r in payloads["legal_clean_control"]}) == 20


def test_slot_schedule_independent_of_gold_membership_input_order_and_content_labels():
    first, _ = fixture()
    second = s.slot_plan(["a", "b"], ["r"], {"legal": ["X", "Y"], "gold_repeat_control": ["a", "a"],
                                             "legal_clean_control": ["Z", "Z"]}, node_identity={"outer": 0, "node": "inner-0"})
    assert first["slots"] == second["slots"]
    assert first["phases"] == second["phases"] and first["schedule"] == second["schedule"]
    assert first["baseline_gold_positions_sha256"] == second["baseline_gold_positions_sha256"]
    assert first["mapping"] != second["mapping"]


@pytest.mark.parametrize("mutation", ("missing_parent", "source_descendant_of_T", "own_A_is_T", "unknown_ancestor", "duplicate_population"))
def test_aliases_do_not_bypass_ancestor_exclusion(mutation):
    plan, population = fixture()
    if mutation == "missing_parent": population = [r for r in population if r["pair_id"] != "bad"]
    elif mutation == "source_descendant_of_T": next(r for r in population if r["pair_id"] == "bad")["parent_pair_id"] = "t"
    elif mutation == "own_A_is_T": next(r for r in population if r["pair_id"] == "a")["parent_pair_id"] = "t"
    elif mutation == "unknown_ancestor": next(r for r in population if r["pair_id"] == "bad")["parent_pair_id"] = "absent"
    else: population.append(deepcopy(population[0]))
    with pytest.raises(ValueError): s.materialize(plan, "legal", population, excluded_ids=["t"])


@pytest.mark.parametrize("mutation", ("missing_control", "unequal_draws", "empty", "duplicate_gold", "replay_gold_collision", "bad_id"))
def test_matched_slots_cannot_hide_unequal_row_counts_or_origins(mutation):
    fit, replay = ["a", "b"], ["r"]
    draws = {"legal": ["x", "y"], "legal_clean_control": ["y", "y"], "gold_repeat_control": ["a", "b"]}
    if mutation == "missing_control": del draws["legal_clean_control"]
    elif mutation == "unequal_draws": draws["gold_repeat_control"].append("a")
    elif mutation == "empty": fit = []
    elif mutation == "duplicate_gold": fit.append("a")
    elif mutation == "replay_gold_collision": replay = ["a"]
    else: draws["legal"] = ["x", None]
    with pytest.raises(ValueError): s.slot_plan(fit, replay, draws, node_identity={"outer": 0})


def test_shared_class_weight_uses_only_own_A_gold_and_replay():
    labels = {"a": np.asarray([1, 0, -100]), "b": np.asarray([0, 0]), "r": np.asarray([1, 0, 0, 0])}
    calls = []
    def encoded(pid):
        calls.append(pid); return None, labels[pid]
    result = s.reference_class_weight(encoded, ["a", "b"], ["r"])
    assert calls == ["a", "b", "r"]
    assert result["positive_mass"] == 1.25 and result["negative_mass"] == 3.75
    assert result["positive_weight"] == 3.0 and not result["supplemental_labels_used"]
    assert result["shared_across_all_new_lanes"]


@pytest.mark.parametrize("bad", ([0, 0], [-100, -100], [2, 1]))
def test_missing_or_nonbinary_reference_classes_fail(bad):
    with pytest.raises(ValueError): s.reference_class_weight(lambda _: (None, np.asarray(bad)), ["a"], ["r"])


def test_config_changes_require_a_new_explicit_registration_not_silent_control_drift():
    assert s.validate_config(deepcopy(s.CONFIG)) == digest(s.CONFIG)
    changed = deepcopy(s.CONFIG); changed["supplemental_weight"] = 1.0
    with pytest.raises(ValueError): s.validate_config(changed)


def actual():
    return {lane: {"initial_model_sha256": "a" * 64, "schedule": {"total_optimizer_updates": 3},
                   "positive_weight": 3.0, "baseline_gold_positions_sha256": "b" * 64,
                   "reference_class_weight": {"shared": True}, "rng_seed": 20261203, "actual_LR_trace_sha256": "e" * 64,
                   "matched_schedule_binding_sha256": digest(s.CONFIG), "complete_schedule": True,
                   "actual_completed_baseline_gold_passes": 6, "supplemental_presentations": 16000,
                   "token_or_window_exposure_matched": False} for lane in s.LANES}


def test_only_raw_audited_complete_reports_can_establish_matching():
    result = s.validate_actual_matching(actual())
    assert result["optimizer_LR_and_baseline_gold_slots_matched"] and not result["token_or_window_exposure_matched"]
    assert not result["no_legal_frozen_is_matched"]


@pytest.mark.parametrize("field,value", (("initial_model_sha256", "c" * 64), ("schedule", {"total_optimizer_updates": 4}),
    ("positive_weight", 7.0), ("baseline_gold_positions_sha256", "d" * 64), ("rng_seed", 20261204),
    ("complete_schedule", False), ("actual_completed_baseline_gold_passes", 5), ("supplemental_presentations", 15999),
    ("token_or_window_exposure_matched", True)))
def test_arithmetic_or_schedule_equality_alone_cannot_establish_all_matching(field, value):
    reports = actual(); reports["legal_clean_control"][field] = value
    with pytest.raises(ValueError): s.validate_actual_matching(reports)
