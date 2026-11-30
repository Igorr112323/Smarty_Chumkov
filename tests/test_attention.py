"""Тесты признаков внимания на токен (поставочный stdlib-бэкенд)."""

import math

from spanver.attention import (
    FEATURE_NAMES,
    attention_vector,
    char_ngrams,
    cosine,
    span_attention,
    token_attention,
)

ANSWER = "Москва — столица России. Город основан в 1147 году. Возможно, это неверно."
DOCUMENT = "Москва — столица Российской Федерации. Первое летописное упоминание — 1147 год."


def test_five_features_per_token_and_ranges():
    rows = token_attention(ANSWER, DOCUMENT)
    assert rows, "признаки должны считаться хотя бы на одном токене"
    for row in rows:
        assert set(row) == {
            "start",
            "end",
            "token",
            FEATURE_NAMES[0],
            FEATURE_NAMES[1],
            FEATURE_NAMES[2],
            FEATURE_NAMES[3],
            FEATURE_NAMES[4],
        }
        assert 0.0 <= row["doc_attention_share"] <= 1.0
        assert 0.0 <= row["attention_entropy"] <= 1.0
        assert 0.0 <= row["cos_proximity"] <= 1.0
        assert row["doc_overlap"] in (0.0, 1.0)
        assert row["uncertainty"] in (0.0, 1.0)


def test_features_are_numeric_and_not_constant():
    rows = token_attention(ANSWER, DOCUMENT)
    shares = {row["doc_attention_share"] for row in rows}
    assert len(shares) > 1, "доля внимания не должна быть константой"
    assert any(value > 0 for value in shares)
    # токен, которого нет в документе, не может иметь полное внимание
    assert min(shares) < 1.0


def test_offsets_are_valid_and_map_back_to_text():
    rows = token_attention(ANSWER, DOCUMENT)
    for row in rows:
        assert 0 <= row["start"] < row["end"] <= len(ANSWER)
        assert ANSWER[row["start"] : row["end"]] == row["token"]


def test_attention_entropy_bounds():
    rows = token_attention(ANSWER, DOCUMENT)
    for row in rows:
        assert 0.0 <= row["attention_entropy"] <= 1.0 + 1e-9
        if row["doc_attention_share"] == 0.0:
            assert row["attention_entropy"] == 0.0


def test_matching_token_gets_higher_attention_than_absent_one():
    rows = token_attention("Москва и абракадабраквадрат", DOCUMENT)
    by_token = {row["token"].lower(): row for row in rows}
    assert by_token["москва"]["doc_attention_share"] > by_token["абракадабраквадрат"]["doc_attention_share"]


def test_span_aggregation_and_vector_shape():
    start, end = 0, len(ANSWER) - 1
    aggregated = span_attention(ANSWER, DOCUMENT, start, end)
    assert set(aggregated) == set(FEATURE_NAMES)
    for name in FEATURE_NAMES:
        assert set(aggregated[name]) == {"mean", "max"}
        assert 0.0 <= aggregated[name]["mean"] <= 1.0
        assert aggregated[name]["max"] >= aggregated[name]["mean"]
    vector = attention_vector(aggregated)
    assert len(vector) == 10
    assert all(isinstance(value, float) for value in vector)


def test_empty_inputs_do_not_crash():
    assert token_attention("", DOCUMENT) == []
    rows = token_attention(ANSWER, "")
    assert rows
    assert all(row["doc_attention_share"] == 0.0 for row in rows)


def test_deterministic():
    first = token_attention(ANSWER, DOCUMENT)
    second = token_attention(ANSWER, DOCUMENT)
    assert first == second


def test_char_ngrams_and_cosine():
    assert char_ngrams("") == frozenset()
    grams = char_ngrams("москва")
    assert all(len(gram) == 3 for gram in grams)
    assert cosine(grams, char_ngrams("москва")) > 0.99
    assert cosine(grams, char_ngrams("токио")) == 0.0
    assert cosine(frozenset(), grams) == 0.0


def test_long_document_stays_fast_enough():
    """2 000 000 знаков не должны превращаться в квадратичный взрыв."""
    import time

    document = (DOCUMENT + " ") * (2_000_000 // (len(DOCUMENT) + 1))
    started = time.perf_counter()
    rows = token_attention(ANSWER, document)
    elapsed = time.perf_counter() - started
    assert rows
    assert elapsed < 60.0, f"признаки считались {elapsed:.1f} с"
