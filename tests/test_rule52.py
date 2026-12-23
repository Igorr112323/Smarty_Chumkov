"""Contract tests for the series-52b merge wave (tools/rule52.py: M-adjacent G=None, B=200 over rule48)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule52, rule48, rule43b

DOC = "Альфа бета гамма дельта эпсилон дзета эта тета. Кси омикрон пи ро сигма тау."
ANS = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон пи ро сигма тау фи хи."


def sp(start, end, risk=0.6, type_="unsupported_addition", confidence=0.6):
    return dict(start=start, end=end, risk=risk, type=type_, confidence=confidence)


def test_constants_match_selected_config():
    assert rule52.MERGE_G is None and rule52.MERGE_B == 200
    assert rule52.METHOD_ID == "series52-merge-adjacent-B200-v1"


def test_merge_adjacent_merges_within_cumulative_b():
    out = rule52.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(60, 65, 0.9, "b", 0.9)], None, 200)
    assert [(s["start"], s["end"]) for s in out] == [(0, 65)]
    # attrs: max risk among parts (0.9), type/confidence of that part
    assert out[0]["risk"] == 0.9 and out[0]["type"] == "b" and out[0]["confidence"] == 0.9


def test_merge_adjacent_respects_cumulative_addition_limit():
    # gaps: 49 and 49; added after first merge = 49, second merge needs 49 + 49 <= 200 -> merges
    out = rule52.merge_adjacent([sp(0, 0, 0.3, "a", 0.3), sp(50, 50, 0.3, "a", 0.3), sp(100, 100, 0.3, "a", 0.3)], None, 200)
    assert [(s["start"], s["end"]) for s in out] == [(0, 100)]
    # B=50: first gap 49 merges (added=49), second needs 49 + 49 = 98 > 50 -> stays separate
    out2 = rule52.merge_adjacent([sp(0, 0, 0.3, "a", 0.3), sp(50, 50, 0.3, "a", 0.3), sp(100, 100, 0.3, "a", 0.3)], None, 50)
    assert [(s["start"], s["end"]) for s in out2] == [(0, 50), (100, 100)]


def test_merge_adjacent_large_gap_not_merged():
    out = rule52.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(300, 305, 0.9, "b", 0.9)], None, 200)
    assert [(s["start"], s["end"]) for s in out] == [(0, 5), (300, 305)]


def test_merge_adjacent_touching_and_gap_only_g():
    # touching spans (gap = -1) always merge under G=0
    out = rule52.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(6, 9, 0.9, "b", 0.9)], 0, None)
    assert [(s["start"], s["end"]) for s in out] == [(0, 9)]
    # G=0 only merges touching/overlapping; gap 1 stays separate
    out2 = rule52.merge_adjacent([sp(0, 5, 0.3, "a", 0.3), sp(6, 9, 0.3, "a", 0.3), sp(11, 15, 0.3, "a", 0.3)], 0, None)
    assert [(s["start"], s["end"]) for s in out2] == [(0, 9), (11, 15)]


def test_merge_adjacent_ties_keep_first_part_attrs():
    out = rule52.merge_adjacent([sp(0, 5, 0.5, "first", 0.5), sp(6, 9, 0.5, "second", 0.5)], 0, None)
    assert out[0]["type"] == "first" and out[0]["risk"] == 0.5


def test_merge_adjacent_single_and_empty_unchanged():
    assert rule52.merge_adjacent([], None, 200) == []
    one = [sp(3, 8)]
    assert [(s["start"], s["end"]) for s in rule52.merge_adjacent(one, None, 200)] == [(3, 8)]


def test_transform_equals_rule48_plus_merge_postprocessing():
    spans = [sp(0, 13, 0.6), sp(60, 75, 0.5, confidence=0.5)]
    base = rule48.transform(spans, ANS, DOC)
    assert [(s["start"], s["end"]) for s in base] == [(0, 13), (60, 75)]
    out = rule52.transform(spans, ANS, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(0, 75)]
    # composition identity on the same input
    assert [(s["start"], s["end"]) for s in rule52.merge_adjacent(base, None, 200)] == [(0, 75)]


def test_champion_gate_preserved():
    # veto wu < 0.14: rule52 keeps rule48's empty output (merge never creates spans)
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    ans = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    assert rule52.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc) == []
    assert rule52.transform([], ans, doc) == []


def test_whole_expansion_single_span_unchanged_by_merge():
    doc = "Альфа бета. Гамма дельта."
    ans = "Эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон."
    spans = [sp(0, 5, 0.7, "temporal", 0.7)]
    out = rule52.transform(spans, ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "temporal"


def test_non_empty_output_stays_non_empty():
    spans = [sp(0, 13, 0.6), sp(60, 75, 0.5, confidence=0.5)]
    out = rule52.transform(spans, ANS, DOC)
    assert out  # merging never empties a flagged pair


def test_add_side_single_span_unchanged():
    # unmarked pair, all answer numbers absent -> whole span; merge is a no-op
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета."
    ans = "Альфа бета 12345 гамма дельта."
    base = rule48.transform([], ans, doc)
    out = rule52.transform([], ans, doc)
    assert [(s["start"], s["end"]) for s in out] == [(s["start"], s["end"]) for s in base]


def test_rule48_reference_available():
    spans = [sp(0, 13, 0.6), sp(60, 75, 0.5, confidence=0.5)]
    assert [(s["start"], s["end"]) for s in rule52.transform_48(spans, ANS, DOC)] == [(0, 13), (60, 75)]
