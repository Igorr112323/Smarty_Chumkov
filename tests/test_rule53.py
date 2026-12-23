"""Contract tests for the series-53 merge wave (tools/rule53.py: M-adjacent G=1, B=None over rule48)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule53, rule48

DOC = "Альфа бета гамма дельта эпсилон дзета эта тета. Кси омикрон пи ро сигма тау."
ANS = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон пи ро сигма тау фи хи."


def sp(start, end, risk=0.6, type_="unsupported_addition", confidence=0.6):
    return dict(start=start, end=end, risk=risk, type=type_, confidence=confidence)


def test_constants_match_selected_config():
    assert rule53.MERGE_G == 1 and rule53.MERGE_B is None
    assert rule53.METHOD_ID == "series53-merge-touching-G1-v1"


def test_merge_adjacent_merges_touching_and_gap1():
    # touching (gap = -1) and gap = 1 (single whitespace char) merge under G = 1
    out = rule53.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(6, 9, 0.9, "b", 0.9)], 1, None)
    assert [(s["start"], s["end"]) for s in out] == [(0, 9)]
    assert out[0]["risk"] == 0.9 and out[0]["type"] == "b" and out[0]["confidence"] == 0.9
    out2 = rule53.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(7, 9, 0.3, "a", 0.3)], 1, None)
    assert [(s["start"], s["end"]) for s in out2] == [(0, 9)]


def test_merge_adjacent_gap2_not_merged():
    out = rule53.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(8, 9, 0.3, "a", 0.3)], 1, None)
    assert [(s["start"], s["end"]) for s in out] == [(0, 5), (8, 9)]


def test_merge_adjacent_b_none_only_g():
    # B = None: only the G trigger fires; cumulative addition limit disabled
    out = rule53.merge_adjacent([sp(0, 0, 0.3, "a", 0.3), sp(2, 2, 0.3, "a", 0.3), sp(4, 4, 0.3, "a", 0.3)], 1, None)
    assert [(s["start"], s["end"]) for s in out] == [(0, 4)]
    out2 = rule53.merge_adjacent([sp(0, 0, 0.3, "a", 0.3), sp(3, 3, 0.3, "a", 0.3)], 1, None)
    assert [(s["start"], s["end"]) for s in out2] == [(0, 0), (3, 3)]


def test_merge_adjacent_ties_keep_first_part_attrs():
    out = rule53.merge_adjacent([sp(0, 5, 0.5, "first", 0.5), sp(6, 9, 0.5, "second", 0.5)], 1, None)
    assert out[0]["type"] == "first" and out[0]["risk"] == 0.5


def test_merge_adjacent_single_and_empty_unchanged():
    assert rule53.merge_adjacent([], 1, None) == []
    one = [sp(3, 8)]
    assert [(s["start"], s["end"]) for s in rule53.merge_adjacent(one, 1, None)] == [(3, 8)]


def test_transform_merges_touching_pair_rule48_keeps_separate():
    spans = [sp(0, 13, 0.6), sp(14, 26, 0.5, confidence=0.5)]
    base = rule48.transform(spans, ANS, DOC)
    assert [(s["start"], s["end"]) for s in base] == [(0, 13), (14, 26)]
    out = rule53.transform(spans, ANS, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(0, 26)]


def test_transform_merges_whitespace_gap_pair():
    # gap = 1 char (whitespace, no words between) -> merged, zero words added
    spans = [sp(0, 13, 0.6), sp(15, 26, 0.5, confidence=0.5)]
    assert [(s["start"], s["end"]) for s in rule48.transform(spans, ANS, DOC)] == [(0, 13), (15, 26)]
    out = rule53.transform(spans, ANS, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(0, 26)]


def test_transform_gap2_stays_separate():
    spans = [sp(0, 13, 0.6), sp(16, 26, 0.5, confidence=0.5)]
    out = rule53.transform(spans, ANS, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(0, 13), (16, 26)]


def test_champion_gate_preserved():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    ans = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    assert rule53.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc) == []
    assert rule53.transform([], ans, doc) == []


def test_whole_expansion_single_span_unchanged_by_merge():
    doc = "Альфа бета. Гамма дельта."
    ans = "Эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон."
    out = rule53.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "temporal"


def test_non_empty_output_stays_non_empty():
    spans = [sp(0, 13, 0.6), sp(14, 26, 0.5, confidence=0.5)]
    assert rule53.transform(spans, ANS, DOC)


def test_add_side_single_span_unchanged():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета."
    ans = "Альфа бета 12345 гамма дельта."
    base = rule48.transform([], ans, doc)
    out = rule53.transform([], ans, doc)
    assert [(s["start"], s["end"]) for s in out] == [(s["start"], s["end"]) for s in base]


def test_rule48_reference_available():
    spans = [sp(0, 13, 0.6), sp(15, 26, 0.5, confidence=0.5)]
    assert [(s["start"], s["end"]) for s in rule53.transform_48(spans, ANS, DOC)] == [(0, 13), (15, 26)]
