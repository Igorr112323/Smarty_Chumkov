"""Тесты метрик: координаты, IoU, три уровня F1, FPR, границы."""

import json

import pytest

from spanver.evaluate import covered_tokens, iou, match_spans, metrics, token_positions
from spanver.module import candidate_spans, verify


def span(start, end, kind="unsupported_addition"):
    return {"start": start, "end": end, "type": kind}


def pair(answer, document="", spans=None, question=None):
    return {
        "model_output": answer,
        "document_text": document,
        "spans": spans or [],
        "query_text": question,
    }


# ---------------------------------------------------------------- IoU

def test_iou_identical():
    assert iou(10, 20, 10, 20) == 1.0


def test_iou_known_values():
    # пересечение 11 символов, объединение 21
    assert iou(10, 20, 10, 30) == pytest.approx(11 / 21)
    # граница касается в одной точке -> объединение, пересечение 1
    assert iou(10, 20, 20, 30) == pytest.approx(1 / 21)
    # непересекающиеся
    assert iou(10, 20, 21, 30) == 0.0
    assert iou(30, 40, 10, 20) == 0.0


def test_iou_threshold_is_inclusive():
    """Правило договора IoU >= 0.5 должно включать ровно 0.5."""
    # start/end включающие: 1..10 и 1..19 -> 10/19 < 0.5; подберём точное 0.5
    assert iou(0, 9, 0, 19) == pytest.approx(10 / 20)
    matched, used, _correct = match_spans([span(0, 9)], [span(0, 19)], iou_threshold=0.5)
    assert (matched, len(used)) == (1, 1)


def test_iou_below_threshold_is_not_a_match():
    matched, _used, _correct = match_spans([span(0, 8)], [span(0, 19)], iou_threshold=0.5)
    assert matched == 0


def test_match_spans_each_gold_used_once():
    predicted = [span(0, 9), span(1, 10)]
    gold = [span(0, 9)]
    matched, used, _ = match_spans(predicted, gold, iou_threshold=0.5)
    assert matched == 1
    assert len(used) == 1


def test_match_spans_type_accuracy():
    matched, _used, correct = match_spans(
        [span(0, 9, "scope")], [span(0, 9, "number")], iou_threshold=0.5
    )
    assert matched == 1
    assert correct == 0


# ---------------------------------------------------------------- токены

def test_token_positions_are_contiguous_slices():
    text = "Первое  слово, второе."
    positions = token_positions(text)
    assert positions
    for start, end in positions:
        assert text[start : end + 1].strip() == text[start : end + 1]
        assert end >= start


def test_covered_tokens_respects_boundaries():
    text = "альфа бета гамма"
    positions = token_positions(text)
    # интервал, покрывающий только первое слово
    covered = covered_tokens(text, [(positions[0][0], positions[0][1])])
    assert covered == {0}


def test_covered_tokens_partial_interval():
    text = "альфа бета"
    positions = token_positions(text)
    middle = (positions[0][0] + 1, positions[1][0])
    covered = covered_tokens(text, [middle])
    assert covered == {0, 1}


# ---------------------------------------------------------------- три уровня

def test_all_three_levels_present_and_consistent():
    pairs = [
        pair("Первое утверждение верно.", "Первое утверждение верно.", []),
        pair("Второе утверждение ложно.", "Первое утверждение верно.", [span(0, 24)]),
    ]
    result = metrics(pairs, lambda item: [span(0, 24)] if item["spans"] else [])
    assert set(result) >= {"span_level", "token_level", "pair_level", "fpr"}
    for key in ("span_level", "token_level", "pair_level"):
        level = result[key]
        for field in ("precision", "recall", "f1"):
            assert 0.0 <= level[field] <= 1.0
    # идеальное предсказание -> F1 = 1 на всех уровнях
    assert result["span_level"]["f1"] == 1.0
    assert result["pair_level"]["f1"] == 1.0


def test_fpr_counts_only_pairs_without_gold():
    pairs = [
        pair("текст без разметки", "документ", []),          # негатив
        pair("текст с разметкой", "документ", [span(0, 5)]),  # позитив
    ]

    def predict(item):
        return [span(0, 5)] if "без разметки" in item["model_output"] else []

    result = metrics(pairs, predict)
    assert result["fpr"] == 1.0
    assert result["n_neg_pairs"] == 1
    assert result["n_pairs_with_spans"] == 1


def test_fpr_is_zero_when_no_negatives():
    pairs = [pair("с разметкой", "док", [span(0, 5)])]
    result = metrics(pairs, lambda item: [span(0, 5)])
    assert result["fpr"] == 0.0


def test_empty_prediction_gives_zero_precision_recall():
    pairs = [pair("текст", "док", [span(0, 5)])]
    result = metrics(pairs, lambda item: [])
    assert result["span_level"]["f1"] == 0.0
    assert result["token_level"]["f1"] == 0.0


def test_metrics_are_deterministic():
    pairs = [pair("Второе утверждение ложно.", "Первое утверждение верно.", [span(0, 24)])]
    first = metrics(pairs, lambda item: [span(0, 10)])
    second = metrics(pairs, lambda item: [span(0, 10)])
    assert first == second


# ---------------------------------------------------------------- координаты продукта

def test_product_spans_are_within_answer_and_non_overlapping():
    answer = "Москва основана в 1147 году. Население — 13 миллионов человек. Это ложь."
    document = "Москва — столица Российской Федерации."
    result = verify(answer, document, question="Когда основана Москва?")
    for item in result["spans"]:
        assert 0 <= item["start"] <= item["end"] < len(answer)
        assert item["type"]
        assert 0.0 <= item["risk"] <= 1.0
        assert 0.0 <= item["confidence"] <= 1.0
    ordered = sorted(result["spans"], key=lambda item: item["start"])
    for left, right in zip(ordered, ordered[1:]):
        assert left["end"] < right["start"] or iou(left["start"], left["end"], right["start"], right["end"]) <= 0.1


def test_candidate_spans_are_valid_ranges():
    text = "Первое предложение. Второе, с запятой. Третье."
    for start, end, fragment in candidate_spans(text):
        assert 0 <= start <= end < len(text)
        assert text[start : end + 1].strip() == fragment
        assert len(fragment) >= 1


def test_answer_longer_than_limit_does_not_break_candidates():
    text = ("Предложение номер один. " * 2000).strip()
    spans = candidate_spans(text)
    assert spans
    for start, end, _fragment in spans:
        assert 0 <= start <= end < len(text)


# ---------------------------------------------------------------- граничные длины

@pytest.mark.parametrize("length", [0, 1, 5, 9, 10, 11, 100, 5000])
def test_verify_survives_lengths(length):
    answer = ("а" * length)
    result = verify(answer, "документ")
    assert set(result) == {"spans", "ai_share", "meta"}
    assert 0.0 <= result["ai_share"] <= 1.0
    assert result["meta"]["answer_len"] == length
    for item in result["spans"]:
        assert item["end"] < max(1, length)


def test_identical_answer_and_document_are_supported():
    text = "Москва — столица Российской Федерации."
    result = verify(text, text)
    assert result["spans"] == []
    assert result["ai_share"] == 0.0
