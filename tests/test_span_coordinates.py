"""Authored boundary fixtures only, never repository corpora."""
import pytest
from tools.span_coordinates import (
    CoordinateError, EXCLUSIVE, INCLUSIVE, from_start_and_text, inspect_pairs,
    length_summary, to_inclusive,
)


def pair(answer="А🙂 Б", spans=None, pid="toy"):
    return {"pair_id": pid, "document_text": "Искусственный документ.",
            "model_output": answer, "spans": [] if spans is None else spans}


@pytest.mark.parametrize("text,start,end,annotation,expected", [
    ("я", 0, 1, "я", (0, 0)),
    ("абв", 2, 3, "в", (2, 2)),
    ("абв", 0, 3, "абв", (0, 2)),
    ("А🙂 Б", 1, 2, "🙂", (1, 1)),
    ("е\u0301ж", 0, 2, "е\u0301", (0, 1)),
    (" а ", 0, 3, " а ", (0, 2)),
])
def test_exclusive_boundary_conversion(text, start, end, annotation, expected):
    value = to_inclusive(text, start, end, source_convention=EXCLUSIVE, annotated_text=annotation)
    assert (value["start"], value["end"]) == expected
    assert text[value["start"]:value["end"] + 1] == annotation


@pytest.mark.parametrize("start,end", [(0, 0), (2, 1), (-1, 1), (0, 4), (3, 3), (True, 2), (0, False), (0., 1), ("0", 1)])
def test_bad_exclusive_ranges_fail(start, end):
    with pytest.raises(CoordinateError):
        to_inclusive("абв", start, end, source_convention=EXCLUSIVE)


@pytest.mark.parametrize("start,end", [(-1, 0), (1, 0), (0, 3), (3, 3)])
def test_bad_inclusive_ranges_fail(start, end):
    with pytest.raises(CoordinateError):
        to_inclusive("абв", start, end, source_convention=INCLUSIVE)


def test_inclusive_one_character_does_not_shrink_twice():
    assert to_inclusive("я", 0, 0, source_convention=INCLUSIVE, annotated_text="я")["end"] == 0


@pytest.mark.parametrize("convention", [None, "auto", "bytes", "end-exclusive", ""])
def test_no_implicit_coordinate_convention(convention):
    with pytest.raises(CoordinateError):
        to_inclusive("abc", 0, 1, source_convention=convention)


def test_end_start_plus_len_off_by_one_is_rejected():
    with pytest.raises(CoordinateError, match="exact source slice"):
        to_inclusive("абв", 0, 2, source_convention=INCLUSIVE, annotated_text="аб")
    assert from_start_and_text("абв", 0, "аб") == {"start": 0, "end": 1, "text": "аб"}


def test_text_end_off_by_one_fails_instead_of_clipping():
    with pytest.raises(CoordinateError):
        to_inclusive("аб", 0, 2, source_convention=INCLUSIVE, annotated_text="аб")


def test_no_text_normalization_during_conversion():
    with pytest.raises(CoordinateError):
        to_inclusive("а\u00a0б", 0, 3, source_convention=EXCLUSIVE, annotated_text="а б")


def test_empty_or_nontext_annotation_not_invented():
    for text in ("", None, 4):
        with pytest.raises((CoordinateError, TypeError)):
            from_start_and_text("аб", 0, text)


def test_qc_reports_missing_text_without_claiming_independent_text_match():
    report = inspect_pairs([pair(spans=[{"start": 1, "end": 1}])], source_convention=INCLUSIVE)
    assert report["coordinate_text_ok"]
    assert report["original_annotation_text_missing"] == 1
    assert report["original_annotation_text_present"] == 0


def test_qc_duplicate_and_overlap_receipts():
    p = pair(spans=[{"start": 1, "end": 1, "text": "🙂"}] * 2)
    r = inspect_pairs([p, dict(p)], source_convention=INCLUSIVE)
    assert r["duplicate_pair_ids"] == r["duplicate_normalized_inputs"] == 1
    assert r["duplicate_spans"] == r["overlapping_or_nested_spans"] == 2
    assert not r["deduplicated_admission_ok"]


def test_qc_bad_text_is_blocking():
    r = inspect_pairs([pair(spans=[{"start": 1, "end": 2, "text": "🙂"}])], source_convention=INCLUSIVE)
    assert not r["coordinate_text_ok"]
    assert sum(r["errors"].values()) == 1


def test_empty_distributions_are_null_not_zero_evidence():
    assert length_summary([])["median"] is None
    assert length_summary([1, 2, 4])["median"] == 2
