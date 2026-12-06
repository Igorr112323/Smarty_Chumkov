# SPDX-License-Identifier: MIT
"""Prepared definitions and authored fold membership; never real corpus IO."""
import pytest

from tools import v7_learning_recipes as m


def differences(a, b):
    return {key for key in a if a[key] != b[key]}


def test_toy_is_explicit_and_not_the_campaign_baseline():
    long, toy = (m.recipe_for(name) for name in m.LEGACY)
    assert long["measurement_scope"] == "campaign_first_long_CE"
    assert toy["measurement_scope"].startswith("TOY_")
    assert toy["pretrain_max_updates"] == 32 and toy["gold_max_updates"] == 8
    assert long["gold_max_updates"] is None


def test_prepared_comparisons_change_only_the_named_training_knob():
    control = m.recipe_for("small-ce-10k-gold4e-w2")
    expected = {"small-ce-20k-gold4e-w2": {"synthetic_train_pairs"},
                "small-focal-10k-gold4e-w2": {"gamma", "loss"},
                "small-ce-10k-gold4e-w4": {"gold_weight"},
                "small-ce-10k-gold3e-w2": {"gold_replay_epochs"},
                "small-ce-10k-gold5e-w2": {"gold_replay_epochs"}}
    assert set(m.PREPARED) == set(expected) | {"small-ce-10k-gold4e-w2"}
    for name, keys in expected.items():
        assert differences(control, m.recipe_for(name)) == keys
    assert m.recipe_for("small-ce-20k-gold4e-w2")["synthetic_train_pairs"] == 20016
    assert m.recipe_for("small-focal-10k-gold4e-w2")["gamma"] == 2.


@pytest.mark.parametrize("name", tuple(m.PREPARED))
def test_prepared_profiles_have_full_declared_gold_epochs_not_eight_updates(name):
    recipe = m.recipe_for(name)
    assert 3 <= recipe["gold_replay_epochs"] <= 5 and recipe["gold_weight"] in {2., 4.}
    assert recipe["pretrain_max_updates"] is None and recipe["gold_max_updates"] is None
    assert recipe["pretrain_training_seconds"] is None and recipe["gold_training_seconds"] is None
    assert recipe["positive_weight"] == "fit_local_weighted_token_ratio_clipped_1_to_20"
    assert recipe["synthetic_replay_weight"] == 1. and recipe["replay_worlds"] == 10
    arms = m.arm_specs(recipe)
    assert len(arms) == 4 and recipe["lexical_required_in_final_ensemble"]
    assert {a["score_source"] for a in arms.values() if a["eligible_for_final_ensemble"]} == {"fixed_blend"}
    assert len([a for a in arms.values() if a["decoder_search"]]) == 2


def test_gold_epochs_keep_C_and_T_excluded_instead_of_inflating_A_to_440():
    from spanver.v7_inputs import nested_graph
    from test_v7_inputs import population
    graph = nested_graph(population())
    for chain in graph["chains"]:
        a, c, t = (set(chain[key]) for key in ("A_fit_ids", "C_calibration_ids", "outer_target_ids"))
        for name in m.PREPARED:
            recipe = m.recipe_for(name)
            phases = m.gold_phases([{"pair_id": pid} for pid in sorted(a)], [{"pair_id": "authored-replay"}], recipe)
            gold = [member for member in phases[0]["members"] if member["source"] == "gold"]
            assert {member["pair_id"] for member in gold} == a and not a & (c | t)
            assert phases[0]["epochs"] == recipe["gold_replay_epochs"]
            assert all(member["weight"] == recipe["gold_weight"] for member in gold)


def test_recipe_values_are_not_mutated_by_another_iteration():
    recipe = m.recipe_for("small-ce-10k-gold4e-w2")
    recipe["window"]["max_length"] = 1
    assert m.recipe_for("small-ce-10k-gold4e-w2")["window"]["max_length"] == 1024
    with pytest.raises(ValueError):
        m.recipe_for("unregistered-accidental-toy")


def test_first_wave_is_six_independent_profiles_with_one_shared_synthetic_CE_source():
    assert len(m.WAVE1) == 6
    recipes = [m.recipe_for(name) for name in m.WAVE1]
    assert {recipe["shared_pretrain_receipt"] for recipe in recipes} == {"data/v7_learning_shared_pretrain_001.json"}
    assert {recipe["synthetic_pretrain_gamma"] for recipe in recipes} == {0.}
    assert {recipe["gold_replay_epochs"] for recipe in recipes} == {3, 4, 5}
    assert {recipe["gold_weight"] for recipe in recipes} == {2., 4.}
    assert {recipe["gamma"] for recipe in recipes} == {0., 2.}
    assert all(recipe["gold_max_updates"] is None and recipe["gold_training_seconds"] is None for recipe in recipes)
    assert all(recipe["loss_scope"].startswith("gold_replay_only") for recipe in recipes)
    ce = m.recipe_for("wave1-ce-w2-e4")
    focal = m.recipe_for("wave1-focal-w2-e4")
    assert differences(ce, focal) == {"gamma", "loss"}
    assert differences(ce, m.recipe_for("wave1-ce-w4-e4")) == {"gold_weight"}
