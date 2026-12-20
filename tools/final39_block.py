"""Series 39 block-level features over the frozen audit candidate universe."""
from __future__ import annotations
import math

from final39_feat import features as pair_features, features_names as _unused  # noqa: F401

BLOCK_NAMES = [
    "block_ratio", "is_whole", "is_sentence", "is_clause", "is_merge", "position",
    "block_chars", "block_sentences", "support_minus_best", "support_rank",
]
