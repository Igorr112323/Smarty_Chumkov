# SPDX-License-Identifier: MIT
# Original V7 wave2 definitions; LICENSE-V7. No IO, fitting or dispatch.
"""Measured domain-gap branch: one full20k pretrain, eight gold profiles.

Same20k/2epoch synthetic-only initializer for every lane. Gold-style replay
is fitted inside each base's own A, never from the global551/T histograms.
Fixed profile list, not a scheduler or a promise that any arm beats the GBM.
"""
SHARED = "wave2-shared-20k-ce2"
WAVE = "wave2-domain-001"
CHUNK_UPDATES = 1251
CHUNKS = 4  # 20,016 /batch8 =2,502 updates/epoch; two full epochs=5,004.
PROFILES = {
    "wave2-ce-w2-e5-minimal": {"gold_weight": 2., "gold_replay_epochs": 5, "goldstyle": False},
    "wave2-ce-w2-e5-goldstyle": {"gold_weight": 2., "gold_replay_epochs": 5, "goldstyle": True},
    "wave2-ce-w4-e5-minimal": {"gold_weight": 4., "gold_replay_epochs": 5, "goldstyle": False},
    "wave2-ce-w4-e5-goldstyle": {"gold_weight": 4., "gold_replay_epochs": 5, "goldstyle": True},
    "wave2-ce-w4-e6-minimal": {"gold_weight": 4., "gold_replay_epochs": 6, "goldstyle": False},
    "wave2-ce-w4-e6-goldstyle": {"gold_weight": 4., "gold_replay_epochs": 6, "goldstyle": True},
    "wave2-ce-w2-e6-goldstyle": {"gold_weight": 2., "gold_replay_epochs": 6, "goldstyle": True},
    "wave2-focal-w4-e5-goldstyle": {"gold_weight": 4., "gold_replay_epochs": 5, "goldstyle": True,
        "gamma": 2., "loss": "answer_only_pair_normalized_focal"},
}
LEXICAL_WEIGHTS = (0., .5, .8, .9, .95, 1.)
ADDED_VALUE_F1_FLOOR = .372


def overrides(name):
    if name != SHARED and name not in PROFILES:
        raise ValueError("known shared pretrain or one of8 fixed wave2 profiles required")
    return {"synthetic_train_pairs": 20016, "synthetic_epochs": 2, "pretrain_training_seconds": None,
        "gold_training_seconds": None, "pretrain_max_updates": None, "gold_max_updates": None,
        "gold_weight": 4., "gold_replay_epochs": 5, "decoder_search": True,
        "learned_meta_head": name != SHARED, "require_completed_diagnostics": True,
        "measurement_scope": "wave2_full20k2e_shared_domain_gap_A_local_style_nested_OOF",
        "goldstyle": False, "loss_scope": "gold_replay_only; shared20k_synthetic_CE",
        "budget_note": "global pretrain5004updates split into4stateful CI sections, NOT4fits; full declared gold epochs. All prefixes/failures retained, never called full schedules",
        **PROFILES.get(name, {})}
