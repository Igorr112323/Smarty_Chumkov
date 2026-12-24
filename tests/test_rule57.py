"""Contract tests for the series-57 wave (tools/rule57.py: t_span 0.35 + additive sentence fragments)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule57, rule53, rule54, rule48

DOC = "Альфа бета гамма дельта эпсилон дзета эта тета. Кси омикрон пи ро сигма тау."
SENT30 = "Альфа бета чужое."
REST = "Кси омикрон пи ро сигма тау фи хи пси омега."
ANS30 = SENT30 + " " + REST
FOREIGN = "Чужое новое другое слово тут."
FOREIGN2 = "Совсем чужие новые другие слова здесь."


def sp(start, end, risk=0.6, type_="unsupported_addition", confidence=0.6):
    return dict(start=start, end=end, risk=risk, type=type_, confidence=confidence)


def test_constants_match_selected_config():
    assert rule57.T_SPAN == 0.35 and rule57.T_LOC2 == 0.90 and rule57.MAX_SPANS == 2
    assert rule57.MERGE_G == 1 and rule57.MERGE_B is None
    assert rule57.METHOD_ID == "series57-tspan035-plus-sentence-addon-v1"


def test_tspan_035_drops_span_with_wsent_033_but_032_keeps_it():
    # product span with sentence weight 1/3 ~= 0.3333 in [0.32, 0.35): kept by rule53 (t_span 0.30)
    # and rule54 (t_span 0.32), dropped by rule57 (t_span 0.35) -- the measured mechanism
    span = sp(0, len(SENT30) - 1)
    assert [(s["start"], s["end"]) for s in rule53.transform([span], ANS30, DOC)] == [(0, len(SENT30) - 1)]
    assert [(s["start"], s["end"]) for s in rule54.transform([span], ANS30, DOC)] == [(0, len(SENT30) - 1)]
    assert rule57.transform([span], ANS30, DOC) == []


def test_tspan_override_reproduces_rule53_base():
    span = sp(0, len(SENT30) - 1)
    base = rule53.transform([span], ANS30, DOC)
    over = rule57.transform([span], ANS30, DOC, t_span=0.30, max_spans=1)
    assert [(s["start"], s["end"]) for s in over] == [(s["start"], s["end"]) for s in base]


def test_addon_adds_second_sentence_with_high_score():
    # two fully foreign sentences: product span covers the first one; the add-on appends the second
    # (composite score >= 0.90), non-overlapping, not merged
    ans = FOREIGN + " " + FOREIGN2 + " " + REST
    f1 = len(FOREIGN)
    f2 = len(FOREIGN) + 1 + len(FOREIGN2)
    spans = [sp(0, f1 - 1)]
    out = rule57.transform(spans, ans, DOC)
    coords = [(s["start"], s["end"]) for s in out]
    assert (0, f1 - 1) in coords and (f1 + 1, f2 - 1) in coords
    assert len(out) == 2


def test_addon_not_added_when_score_below_tloc2():
    # the second sentence is fully supported by the document -> composite score low -> no add-on
    ans = FOREIGN + " " + REST
    spans = [sp(0, len(FOREIGN) - 1)]
    out = rule57.transform(spans, ans, DOC)
    assert [(s["start"], s["end"]) for s in out] == [(0, len(FOREIGN) - 1)]


def test_addon_not_added_when_overlapping_base():
    # single foreign sentence is already covered by the base -> add-on has nothing non-overlapping
    ans = FOREIGN + " " + REST
    spans = [sp(0, len(FOREIGN) - 1), sp(len(FOREIGN) + 1, len(FOREIGN) + 1 + 5, 0.5, confidence=0.5)]
    out = rule57.transform(spans, ans, DOC)
    assert len(out) <= 2
    coords = [(s["start"], s["end"]) for s in out]
    assert coords[0][0] == 0


def test_max_spans_one_means_no_addon():
    ans = FOREIGN + " " + FOREIGN2 + " " + REST
    spans = [sp(0, len(FOREIGN) - 1)]
    out = rule57.transform(spans, ans, DOC, max_spans=1)
    assert [(s["start"], s["end"]) for s in out] == [(0, len(FOREIGN) - 1)]


def test_added_span_inherits_top_risk_attributes():
    ans = FOREIGN + " " + FOREIGN2 + " " + REST
    spans = [sp(0, len(FOREIGN) - 1, 0.7, "temporal", 0.7)]
    out = rule57.transform(spans, ans, DOC)
    assert len(out) == 2
    added = [s for s in out if (s["start"], s["end"]) != (0, len(FOREIGN) - 1)][0]
    assert added["type"] == "temporal" and added["risk"] == 0.7 and added["confidence"] == 0.7


def test_addon_on_empty_base_uses_default_attributes():
    # no product spans and no numbers -> base empty; two fully foreign sentences with score >= 0.90
    ans = FOREIGN + " " + FOREIGN2
    out = rule57.transform([], ans, DOC)
    assert len(out) == 2
    assert all(s["type"] == "unsupported_addition" and s["risk"] == 0.5 and s["confidence"] == 0.5 for s in out)


def test_champion_gate_preserved():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    ans = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    assert rule57.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc) == []
    assert rule57.transform([], ans, doc) == []


def test_whole_expansion_single_span_unchanged_by_merge():
    doc = "Альфа бета. Гамма дельта."
    ans = "Эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон."
    out = rule57.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "temporal"


def test_add_side_single_span_unchanged():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета."
    ans = "Альфа бета 12345 гамма дельта."
    base = rule53.transform([], ans, doc)
    out = rule57.transform([], ans, doc)
    assert [(s["start"], s["end"]) for s in out] == [(s["start"], s["end"]) for s in base]


def test_gap1_merge_preserved_from_rule53():
    ans = "Чужое новое другое слово тут. Кси омикрон пи ро сигма тау."
    spans = [sp(0, 10, 0.6), sp(12, 24, 0.5, confidence=0.5)]
    assert [(s["start"], s["end"]) for s in rule48.transform(spans, ans, DOC, t_span=0.35)] == [(0, 10), (12, 24)]
    assert [(s["start"], s["end"]) for s in rule57.transform(spans, ans, DOC)] == [(0, 24)]


def test_rule53_and_rule54_references_available():
    span = sp(0, len(SENT30) - 1)
    assert [(s["start"], s["end"]) for s in rule57.transform_53([span], ANS30, DOC)] == [(0, len(SENT30) - 1)]
    assert [(s["start"], s["end"]) for s in rule57.transform_54([span], ANS30, DOC)] == [(0, len(SENT30) - 1)]
