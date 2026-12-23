"""Contract tests for the series-54 wave (tools/rule54.py: span veto t_span = 0.32 over rule53)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule54, rule53, rule48

DOC = "Альфа бета гамма дельта эпсилон дзета эта тета. Кси омикрон пи ро сигма тау."
SENT30 = "Альфа бета гамма дельта эпсилон дзета эта чужое слово новое."
REST = "Кси омикрон пи ро сигма тау фи хи пси омега."
ANS30 = SENT30 + " " + REST


def sp(start, end, risk=0.6, type_="unsupported_addition", confidence=0.6):
    return dict(start=start, end=end, risk=risk, type=type_, confidence=confidence)


def test_constants_match_selected_config():
    assert rule54.T_SPAN == 0.32 and rule54.MERGE_G == 1 and rule54.MERGE_B is None
    assert rule54.METHOD_ID == "series54-span-veto-tspan-032-v1"


def test_tspan_032_drops_span_with_wsent_030():
    # winning mechanism: product span with sentence weight exactly 0.30 is kept at t_span=0.30
    # (rule53) and dropped at t_span=0.32 (rule54)
    span = sp(0, len(SENT30) - 1)
    assert [(s["start"], s["end"]) for s in rule53.transform([span], ANS30, DOC)] == [(0, len(SENT30) - 1)]
    assert rule54.transform([span], ANS30, DOC) == []


def test_tspan_override_reproduces_rule53():
    span = sp(0, len(SENT30) - 1)
    base = rule53.transform([span], ANS30, DOC)
    over = rule54.transform([span], ANS30, DOC, t_span=0.30)
    assert [(s["start"], s["end"]) for s in over] == [(s["start"], s["end"]) for s in base]


def test_transform_equals_merge_of_rule48_tspan_032():
    spans = [sp(0, len(SENT30) - 1), sp(len(SENT30) + 2, len(SENT30) + 20, 0.5, confidence=0.5)]
    expected = rule53.merge_adjacent(rule48.transform(spans, ANS30, DOC, t_span=0.32), 1, None)
    out = rule54.transform(spans, ANS30, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(s["start"], s["end"]) for s in expected]


def test_gap1_merge_preserved_from_rule53():
    # touching/whitespace-gap spans still merge under rule54 (G=1 glue unchanged); the fully
    # foreign first sentence has wu = 1.0, so both product spans survive t_span = 0.32
    ans = "Чужое новое другое слово тут. Кси омикрон пи ро сигма тау."
    spans = [sp(0, 10, 0.6), sp(12, 24, 0.5, confidence=0.5)]
    assert [(s["start"], s["end"]) for s in rule48.transform(spans, ans, DOC, t_span=0.32)] == [(0, 10), (12, 24)]
    assert [(s["start"], s["end"]) for s in rule54.transform(spans, ans, DOC)] == [(0, 24)]


def test_span_with_wsent_above_032_kept():
    # a fully foreign sentence has wu = 1.0 -> span survives t_span = 0.32
    ans = "Чужое новое другое слово тут. " + REST
    sent_len = len("Чужое новое другое слово тут.")
    span = sp(0, sent_len - 1)
    out = rule54.transform([span], ans, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(0, sent_len - 1)]


def test_champion_gate_preserved():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    ans = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    assert rule54.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc) == []
    assert rule54.transform([], ans, doc) == []


def test_whole_expansion_single_span_unchanged_by_merge():
    doc = "Альфа бета. Гамма дельта."
    ans = "Эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон."
    out = rule54.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "temporal"


def test_add_side_single_span_unchanged():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета."
    ans = "Альфа бета 12345 гамма дельта."
    base = rule53.transform([], ans, doc)
    out = rule54.transform([], ans, doc)
    assert [(s["start"], s["end"]) for s in out] == [(s["start"], s["end"]) for s in base]


def test_rule53_reference_available():
    span = sp(0, len(SENT30) - 1)
    assert [(s["start"], s["end"]) for s in rule54.transform_53([span], ANS30, DOC)] == [(0, len(SENT30) - 1)]
