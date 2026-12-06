# SPDX-License-Identifier: MIT
# Original V7 experiment definitions; LICENSE-V7. No data/model IO or dispatch.
"""Prepared task hypotheses, not a scheduler, admission controller or results.

Legacy recipe identities remain explicit. Prepared comparisons change one
training knob relative to the same 10k/CE/4-epoch/gold-x2 control; decoding
ablations share its fitted emissions. None is launched by importing this file.
The first campaign result is the already-running long CE, NOT the toy prefix.
"""
from copy import deepcopy

SEED = 20261203
BASE = {
    "model": "small", "seed": SEED, "loss": "answer_only_pair_normalized_CE", "gamma": 0.,
    "encoder_lr": 2e-5, "token_head_lr": 1e-3, "weight_decay": .01, "effective_batch_size": 8,
    "max_grad_norm": 1., "positive_weight": "fit_local_weighted_token_ratio_clipped_1_to_20",
    "synthetic_epochs": 1, "gold_replay_epochs": 3, "gold_weight": 8., "synthetic_replay_weight": 1.,
    "replay_worlds": 10, "pretrain_training_seconds": 7200, "gold_training_seconds": 1800,
    "budget_note": "label-blind wall-time stop only after a committed batch; actual prefix is reported, not called a complete epoch",
    "window": {"max_length": 1024, "context_capacity": 768, "answer_capacity": 253,
               "context_overlap": 128, "answer_overlap": 32},
    "CPU": {"cpu_cores": 2, "torch_threads": 2, "interop_threads": 1, "seed": SEED},
    "outer_folds": 5, "gold_roles": "A=three folds; C=next fold; T=outer fold",
    "calibration_tokenFPR_budget": .35, "outer_contract_tokenFPR_limit": .40,
    "target_SpanF1": .50, "lexical_blend": .5, "learned_meta_head": False,
    "lexical_parameters": {"max_iter": 120, "max_leaf_nodes": 15, "min_samples_leaf": 10,
                           "l2_regularization": 1., "learning_rate": .05},
    "resamples": 20000,
    "pretrain_max_updates": None, "gold_max_updates": None,
    "checkpoint_resume_in_same_runner": True,
}

# These are choices for a FUTURE explicit manual dispatch, never a run queue.
# First comparison needs a matched control: it is not an isolated 20k-vs10k
# volume experiment if gold epochs/weights/decoding also change against long001.
PREPARED = {
    "small-ce-10k-gold4e-w2": {},
    "small-ce-20k-gold4e-w2": {"synthetic_train_pairs": 20016},
    "small-focal-10k-gold4e-w2": {"gamma": 2., "loss": "answer_only_pair_normalized_focal"},
    "small-ce-10k-gold4e-w4": {"gold_weight": 4.},
    "small-ce-10k-gold3e-w2": {"gold_replay_epochs": 3},
    "small-ce-10k-gold5e-w2": {"gold_replay_epochs": 5},
}
LEGACY = ("small-ce-001", "small-ce-prefix-001")


def recipe_for(iteration):
    recipe = deepcopy(BASE)
    recipe.update({"synthetic_train_pairs": 10008, "decoder_search": False,
                   "lexical_required_in_final_ensemble": True})
    if iteration == "small-ce-prefix-001":
        recipe.update({"pretrain_max_updates": 32, "gold_max_updates": 8,
                       "measurement_scope": "TOY_pipeline_only_NOT_paradigm_or_campaign_baseline"})
    elif iteration == "small-ce-001":
        recipe["measurement_scope"] = "campaign_first_long_CE"
    elif iteration in PREPARED:
        recipe.update({"gold_replay_epochs": 4, "gold_weight": 2.,
                       "pretrain_training_seconds": None, "gold_training_seconds": None,
                       "decoder_search": True, "measurement_scope": "campaign_full_epoch_comparison",
                       "budget_note": "full declared epochs; no toy/update or wall-time prefix inside fit; CI timeout/error is reported, never called a complete schedule"})
        recipe.update(deepcopy(PREPARED[iteration]))
    else:
        raise ValueError("explicit known V7 task recipe required")
    return recipe


def arm_specs(recipe):
    loss = "focal" if recipe["gamma"] else "ce"
    prefix = "small_" + loss
    arms = {
        prefix + "_tokens": {"score_source": "encoder", "decoder_search": False,
                             "eligible_for_final_ensemble": False},
        prefix + "_fixed_lexical_half": {"score_source": "fixed_blend", "decoder_search": False,
                                         "eligible_for_final_ensemble": True},
    }
    if recipe["decoder_search"]:
        arms[prefix + "_calibrated_spans"] = {"score_source": "encoder", "decoder_search": True,
                                             "eligible_for_final_ensemble": False}
        arms[prefix + "_calibrated_spans_lexical_half"] = {
            "score_source": "fixed_blend", "decoder_search": True, "eligible_for_final_ensemble": True}
    return arms


def gold_phases(fitting, replay, recipe):
    """Caller supplies A only; never expand A with C to reach an approximate n.

    All A members appear in each complete epoch. The accepted engine mixes gold
    and replay, normalizes weights over the effective batch and reports actual
    committed presentations separately from unique identities.
    """
    members = [{"pair_id": r["pair_id"], "source": "gold", "weight": recipe["gold_weight"]} for r in fitting]
    members += [{"pair_id": r["pair_id"], "source": "synthetic", "weight": recipe["synthetic_replay_weight"]} for r in replay]
    return [{"phase": "high_weight_gold_with_synthetic_replay", "epochs": recipe["gold_replay_epochs"], "members": members}]
