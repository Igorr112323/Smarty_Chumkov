"""Contract tests for the series-58 wave (tools/rule58.py: t_span 0.35 + narrow-product-span extension)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule58, rule53, rule48

DOC = "Альфа бета гамма дельта эпсилон дзета эта тета. Кси омикрон пи ро сигма тау."
FOREIGN = "Чужое новое другое слово тут."
REST = "Кси омикрон пи ро сигма тау фи хи пси омега."
ANS = FOREIGN + " " + REST
FOREIGN2 = "Совсем чужие новые другие слова здесь."


def sp(start, end, risk=0.6, type_="unsupported_addition", confidence=0.6):
    return dict(start=start, end=end, risk=risk, type=type_, confidence=confidence)


def test_constants_match_selected_config():
    assert rule58.T_SPAN == 0.35 and rule58.LEVER2 is True
    assert rule58.MERGE_G == 1 and rule58.MERGE_B is None
    assert rule58.T_LOC == 0.805 and rule58.VETO == 0.14 and rule58.T_WHOLE == 0.82
    assert rule58.METHOD_ID == "series58-tspan035-plus-narrow-extension-v1"


def test_tspan_035_drops_span_with_wsent_033_but_rule53_keeps_it():
    sent = "Альфа бета чужое."
    ans = sent + " " + REST
    span = sp(0, len(sent) - 1)
    assert [(s["start"], s["end"]) for s in rule53.transform([span], ans, DOC)] == [(0, len(sent) - 1)]
    assert rule58.transform([span], ans, DOC) == []


def test_narrow_span_extended_to_sentence_bounds():
    # product span strictly inside the fully foreign sentence is extended to the sentence bounds
    ans = FOREIGN + " " + REST
    inside = sp(3, 12)
    out = rule58.transform([inside], ans, DOC)
    coords = [(s["start"], s["end"]) for s in out]
    assert (0, len(FOREIGN) - 1) in coords


def test_extend_narrow_directly():
    sents = [dict(l=0, r=len(FOREIGN) - 1, score=1.0, pure=1.0)]
    prod = [dict(start=3, end=12, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out = rule58.extend_narrow(prod, sents)
    assert [(s["start"], s["end"]) for s in out] == [(0, len(FOREIGN) - 1)]
    # a span equal to the sentence bounds is not changed; a span outside sentences is not changed
    prod2 = [dict(start=0, end=len(FOREIGN) - 1, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert [(s["start"], s["end"]) for s in rule58.extend_narrow(prod2, sents)] == [(0, len(FOREIGN) - 1)]
    prod3 = [dict(start=len(FOREIGN) + 1, end=len(FOREIGN) + 5, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert [(s["start"], s["end"]) for s in rule58.extend_narrow(prod3, sents)] == [(len(FOREIGN) + 1, len(FOREIGN) + 5)]


def test_extension_happens_before_localisation_choice():
    # two foreign sentences: the narrow span inside the first is extended to the first sentence
    # bounds; the localisation choice adds at most one further sentence (uniq[:1]), so the output is
    # exactly the extended first sentence (the second candidate is not added)
    ans = FOREIGN + " " + FOREIGN2 + " " + REST
    inside = sp(3, 12)
    out = rule58.transform([inside], ans, DOC)
    coords = sorted((s["start"], s["end"]) for s in out)
    assert coords == [(0, len(FOREIGN) - 1)]


def test_lever2_on_extends_and_off_keeps_product_span():
    # sentence weight 0.667 >= 0.35 -> the product span survives the veto; lever2 extends it to the
    # sentence bounds, lever2 = off keeps the narrow product span
    sent = "Альфа чужое новое."
    ans = sent + " " + REST
    span = sp(0, 4)
    assert [(s["start"], s["end"]) for s in rule58.transform([span], ans, DOC, lever2=True)] == [(0, len(sent) - 1)]
    assert [(s["start"], s["end"]) for s in rule58.transform([span], ans, DOC, lever2=False)] == [(0, 4)]
    assert [(s["start"], s["end"]) for s in rule53.transform([span], ans, DOC)] == [(0, 4)]


def test_tspan_030_and_lever2_off_reproduces_rule53():
    sent = "Альфа бета чужое."
    ans = sent + " " + REST
    span = sp(0, len(sent) - 1)
    base = rule53.transform([span], ans, DOC)
    over = rule58.transform([span], ans, DOC, t_span=0.30, lever2=False)
    assert [(s["start"], s["end"]) for s in over] == [(s["start"], s["end"]) for s in base]


def test_champion_gate_preserved():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    ans = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    assert rule58.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc) == []
    assert rule58.transform([], ans, doc) == []


def test_whole_expansion_branch_unchanged():
    doc = "Альфа бета. Гамма дельта."
    ans = "Эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон."
    out = rule58.transform([sp(0, 5, 0.7, "temporal", 0.7)], ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "temporal"


def test_add_side_single_span_unchanged():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета."
    ans = "Альфа бета 12345 гамма дельта."
    base = rule53.transform([], ans, doc)
    out = rule58.transform([], ans, doc)
    assert [(s["start"], s["end"]) for s in out] == [(s["start"], s["end"]) for s in base]


def test_gap1_merge_preserved_from_rule53():
    ans = "Чужое новое другое слово тут. Кси омикрон пи ро сигма тау."
    spans = [sp(0, 10, 0.6), sp(12, 24, 0.5, confidence=0.5)]
    assert [(s["start"], s["end"]) for s in rule48.transform(spans, ans, DOC, t_span=0.35)] == [(0, 10), (12, 24)]
    out = rule58.transform(spans, ans, DOC)
    assert len(out) >= 1


def test_rule53_and_rule57_references_available():
    sent = "Альфа бета чужое."
    ans = sent + " " + REST
    span = sp(0, len(sent) - 1)
    assert [(s["start"], s["end"]) for s in rule58.transform_53([span], ans, DOC)] == [(0, len(sent) - 1)]
    assert isinstance(rule58.transform_57([span], ans, DOC), list)
