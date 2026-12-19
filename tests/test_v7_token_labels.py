"""Authored offsets/probabilities only: no tokenizer download or corpus."""
import copy
import pytest
from spanver import v7_token_labels as t


def example():
    answer = "📎 Ёлка 12 кг."
    offsets = [(0, 0), (0, 120), (0, 0), (0, 1), (2, 6), (7, 9), (10, 12), (12, 13), (0, 0), (0, 0)]
    seq = [None, 0, None, 1, 1, 1, 1, 1, None, None]
    mask = [1] * 9 + [0]
    gold = [{"start": 7, "end": 8, "text": "12", "type": "number"}]
    return answer, offsets, seq, mask, gold


def test_answer_boundary_uses_sequence_ids_not_guessed_answer_token_count():
    answer, offsets, seq, mask, gold = example()
    result = t.answer_labels(answer, offsets, seq, mask, gold)
    assert result["labels"] == [-100, -100, -100, 0, 0, 1, 0, 0, -100, -100]
    assert result["start_labels"] == result["end_labels"] == [-100, -100, -100, 0, 0, 1, 0, 0, -100, -100]
    assert result["audit"]["answer_tokens"] == 5
    assert result["audit"]["masked_tokens"] == 5
    assert result["audit"]["unmapped_gold_spans"] == 0


def test_clean_row_has_zero_answer_targets_but_context_is_ignored_not_negative():
    answer, offsets, seq, mask, _ = example()
    labels = t.answer_labels(answer, offsets, seq, mask, [])["labels"]
    assert labels[1] == -100 and labels[3:8] == [0] * 5


def test_repeated_substring_uses_supplied_occurrence_without_find_or_relocation():
    answer = "число 12, затем 12"
    result = t.answer_labels(answer, [(0, 5), (6, 9), (10, 15), (16, 18)], [1] * 4, [1] * 4,
                             [{"start": 16, "end": 17, "text": "12"}])
    assert result["labels"] == [0, 0, 0, 1]


def test_subword_boundary_expansion_and_two_spans_on_one_token_are_disclosed():
    result = t.answer_labels("abcdef", [(0, 6)], [1], [1],
                             [{"start": 1, "end": 1, "text": "b"}, {"start": 4, "end": 4, "text": "e"}])
    assert result["labels"] == [1]
    assert result["audit"]["tokens_touching_multiple_gold_spans"] == 1
    assert result["audit"]["expanded_non_gold_characters_with_multiplicity"] == 4
    assert result["audit"]["boundary_targets_are_token_quantized_not_exact_character_targets"]


@pytest.mark.parametrize("bad", [
    {"start": 7, "end": 9, "text": "12"},
    {"start": True, "end": 8, "text": "12"},
    {"start": 7, "end": 6, "text": ""},
    {"start": -1, "end": 8, "text": "12"},
    {"start": 7, "end": 1000, "text": "12"},
    {"start": 7, "end": 8},
])
def test_invalid_inclusive_gold_or_exclusive_end_mistake_never_gets_repaired(bad):
    answer, offsets, seq, mask, _ = example()
    with pytest.raises(ValueError):
        t.answer_labels(answer, offsets, seq, mask, [bad])


def test_overlapping_gold_requires_explicit_upstream_policy_not_implicit_union():
    answer, offsets, seq, mask, gold = example()
    with pytest.raises(ValueError):
        t.answer_labels(answer, offsets, seq, mask, gold + copy.deepcopy(gold))


def test_truncation_of_even_negative_answer_text_is_not_silently_accepted():
    with pytest.raises(ValueError, match="truncated/unmapped"):
        t.answer_labels("верно и дальше", [(0, 5)], [1], [1], [])
    result = t.answer_labels("верно и дальше", [(0, 5)], [1], [1], [], require_full_answer=False)
    assert result["audit"]["unmapped_nonspace_answer_characters"] > 0


def test_gold_unmapped_in_an_explicit_partial_window_is_counted_not_erased():
    result = t.answer_labels("верно ошибка", [(0, 5)], [1], [1],
                             [{"start": 6, "end": 11, "text": "ошибка"}], require_full_answer=False)
    assert result["audit"]["unmapped_gold_spans"] == 1


@pytest.mark.parametrize("which,value", [
    ("seq", [None, 0, None, 2, 1, 1, 1, 1, None, None]),
    ("mask", [True] * 10),
    ("offset", [(True, 1)] * 10),
    ("offset", [(0, -1)] * 10),
])
def test_bad_token_metadata_fails(which, value):
    answer, offsets, seq, mask, gold = example()
    if which == "seq":
        seq = value
    elif which == "mask":
        mask = value
    else:
        offsets = value
    with pytest.raises(ValueError):
        t.answer_labels(answer, offsets, seq, mask, gold)


def test_missing_sequence_ids_cannot_fall_back_to_length_or_unmasked_cls():
    answer, offsets, _, mask, gold = example()
    with pytest.raises(ValueError, match="no actual answer tokens"):
        t.answer_labels(answer, offsets, [None] * len(offsets), mask, gold)


def test_decoder_ignores_context_probabilities_and_preserves_exact_unicode_slices():
    answer, offsets, seq, mask, _ = example()
    probabilities = [.99, .99, .99, .01, .01, .9, .1, .1, .99, .99]
    spans = t.probability_spans(answer, offsets, seq, mask, probabilities, threshold=.5, span_type="number")
    assert spans == [{"start": 7, "end": 8, "text": "12", "type": "number"}]


def test_decoder_joins_positive_whitespace_gap_but_not_negative_punctuation():
    spans = t.probability_spans("плохой факт, ещё", [(0, 6), (7, 11), (11, 12), (13, 16)], [1] * 4, [1] * 4,
                                [.9, .8, .1, .7], threshold=.5)
    assert [(s["start"], s["end"], s["text"]) for s in spans] == [(0, 10, "плохой факт"), (13, 15, "ещё")]


def test_adjacent_positive_token_offsets_join_even_without_whitespace():
    spans = t.probability_spans("1234", [(0, 2), (2, 4)], [1, 1], [1, 1], [.7, .8], threshold=.5)
    assert len(spans) == 1 and spans[0]["text"] == "1234"


def test_byte_fallback_overlaps_use_explicit_max_and_do_not_create_duplicate_spans():
    spans = t.probability_spans("📎", [(0, 1), (0, 1), (0, 1)], [1] * 3, [1] * 3, [.1, .9, .2], threshold=.5)
    assert len(spans) == 1 and spans[0]["start"] == spans[0]["end"] == 0
    assert spans[0]["text"] == "📎"


def test_leading_space_in_bpe_offset_does_not_shift_or_include_the_word_before_it():
    spans = t.probability_spans("да нет", [(0, 2), (2, 6)], [1, 1], [1, 1], [.1, .9], threshold=.5)
    assert spans[0]["start"] == 3 and spans[0]["text"] == "нет"


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1., 1.1, True])
def test_bad_thresholds_fail(bad):
    answer, offsets, seq, mask, _ = example()
    with pytest.raises(ValueError):
        t.probability_spans(answer, offsets, seq, mask, [0.] * len(offsets), threshold=bad)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -.1, 1.2, True])
def test_bad_probabilities_fail_even_on_masked_context_positions(bad):
    answer, offsets, seq, mask, _ = example()
    probs = [0.] * len(offsets)
    probs[0] = bad
    with pytest.raises(ValueError):
        t.probability_spans(answer, offsets, seq, mask, probs, threshold=.5)
