# SPDX-License-Identifier: MIT
"""Authored strings and probabilities only; no task examples or model IO."""
import pytest

from spanver import v7_decoding as m
from spanver.v7_token_labels import probability_spans


def policy(*, threshold=.5, pooling="subword", minimum=1, gap=0):
    return {"threshold": threshold, "decoder": {"pooling": pooling, "min_span_tokens": minimum, "merge_gap_tokens": gap}}


def scored(answer, probabilities):
    import re
    return {"offsets": [match.span() for match in re.finditer(r"\S+", answer)], "probabilities": probabilities}


def test_unmodified_raw_run_and_short_number_candidate_are_retained():
    answer = "Да 7 нет"
    values = scored(answer, [.1, .9, .1])
    expected = probability_spans(answer, values["offsets"], [1] * 3, [1] * 3, values["probabilities"], threshold=.5)
    assert m.decode_policy(answer, values, policy()) == expected
    assert [(s["start"], s["end"], s["text"]) for s in expected] == [(3, 3, "7")]
    assert m.decode_policy(answer, values, policy(minimum=2)) == []


def test_one_negative_token_can_be_bridged_then_minimum_length_is_applied():
    answer = "А Б В"
    values = scored(answer, [.9, .1, .9])
    raw = m.decode_policy(answer, values, policy())
    assert [(s["start"], s["end"]) for s in raw] == [(0, 0), (4, 4)]
    assert m.decode_policy(answer, values, policy(minimum=2)) == []
    merged = m.decode_policy(answer, values, policy(minimum=2, gap=1))
    assert [(s["start"], s["end"], s["text"]) for s in merged] == [(0, 4, answer)]


@pytest.mark.parametrize("answer,probabilities", [("А. Б В", [.9, .1, .9]), ("А\nБ В", [.9, .1, .9]),
                                                ("А Б Г В", [.9, .1, .1, .9])])
def test_extra_merge_never_bridges_sentence_line_or_more_than_one_negative_token(answer, probabilities):
    spans = m.decode_policy(answer, scored(answer, probabilities), policy(gap=1))
    assert len(spans) == 2
    assert all(s["text"] == answer[s["start"]:s["end"] + 1] for s in spans)


def test_word_pooling_uses_original_unicode_characters_not_first_subword_or_type():
    answer = "📎 12"
    values = {"offsets": [(0, 1), (2, 3), (3, 4)], "probabilities": [.1, .9, .1]}
    assert [s["text"] for s in m.decode_policy(answer, values, policy(threshold=.6))] == ["1"]
    assert m.decode_policy(answer, values, policy(threshold=.6, pooling="word_mean")) == []
    spans = m.decode_policy(answer, values, policy(threshold=.4, pooling="word_mean"))
    assert [(s["start"], s["end"], s["text"]) for s in spans] == [(2, 3, "12")]


def test_overlapping_byte_fallback_is_coalesced_before_word_mean():
    answer = "ё 12"
    values = {"offsets": [(0, 1), (0, 1), (2, 4)], "probabilities": [.8, .2, .1]}
    spans = m.decode_policy(answer, values, policy(threshold=.7, pooling="word_mean"))
    assert [(s["start"], s["end"], s["text"]) for s in spans] == [(0, 0, "ё")]


def test_grid_is_bounded_has_raw_choice_and_one_explicit_empty_endpoint():
    thresholds = tuple(i / 100 for i in range(101)) + (None,)
    grid = m.policy_candidates(thresholds)
    assert len(grid) == 1213 and sum(p["threshold"] is None for p in grid) == 1
    assert policy() in grid and len(m.DECODER_GRID) == 12
    assert m.decode_policy("А", scored("А", [1.]), policy(threshold=None)) == []


@pytest.mark.parametrize("config", [
    {"pooling": "subword", "min_span_tokens": True, "merge_gap_tokens": 0},
    {"pooling": "subword", "min_span_tokens": 0, "merge_gap_tokens": 0},
    {"pooling": "subword", "min_span_tokens": 1, "merge_gap_tokens": 2},
    {"pooling": "gold_type_router", "min_span_tokens": 1, "merge_gap_tokens": 0},
])
def test_decoder_has_no_silent_invalid_or_true_type_routing_fallback(config):
    with pytest.raises(ValueError):
        m.decode_policy("А", scored("А", [.9]), {"threshold": .5, "decoder": config})
