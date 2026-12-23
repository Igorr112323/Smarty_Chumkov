"""Contract tests for the series-50 extension-precision wave (tools/rule50.py, t_span = 0.35)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule50, rule48, rule47, rule43b

DOC_A = "Альфа бета гамма дельта эпсилон дзета эта тета йота. Кси омикрон пи ро сигма тау."
ANS_A = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа лямда мю ню."
DOC_B = "Альфа бета гамма дельта эпсилон дзета эта. Кси омикрон пи ро сигма."
ANS_B = "Альфа бета гамма дельта эпсилон дзета эта каппа лямда мю."
DOC_C = "Альфа бета гамма дельта эпсилон дзета эта тета. Кси омикрон пи ро сигма."
ANS_C = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа лямда мю ню."


def test_constants_match_selected_config():
    assert rule50.VETO_THRESHOLD == 0.14
    assert rule50.T_WHOLE == 0.82 and rule50.P_THRESHOLD == 0.70 and rule50.PAD == 0
    assert rule50.T_LOC == 0.805 and rule50.T_LOW is None and rule50.MAX_SPANS == 1
    assert rule50.WEIGHT_NUM == 0.10 and rule50.SCORE_MODE == "comp"
    assert rule50.T_SPAN == 0.35
    assert rule50.METHOD_ID == "series50-extension-precision-tspan-035-v1"


def test_span_veto_035_removes_low_weight_span_kept_by_rule48():
    # sentence composite score = 0.3077 in [0.30, 0.35): rule50 vetoes, rule48 keeps
    sc = rule50.DocScore(DOC_A)
    v = rule50.sentence_score(sc, DOC_A, ANS_A, rule43b.numbers(DOC_A))
    assert 0.30 <= v < 0.35, v
    spans = [dict(start=0, end=13, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule50.transform(spans, ANS_A, DOC_A) == []
    kept = rule48.transform(spans, ANS_A, DOC_A)
    assert [(s["start"], s["end"]) for s in kept] == [(0, 13)]
    # rule50 with the champion's t_span = 0.30 reproduces rule48
    back = rule50.transform(spans, ANS_A, DOC_A, t_span=0.30)
    assert [(s["start"], s["end"]) for s in back] == [(0, 13)]


def test_span_veto_boundary_w_sent_exactly_030():
    # sber000557-like boundary: w_sent = 0.30 exactly; >= 0.30 keeps under rule48, < 0.35 vetoes here
    sc = rule50.DocScore(DOC_B)
    v = rule50.sentence_score(sc, DOC_B, ANS_B, rule43b.numbers(DOC_B))
    assert abs(v - 0.30) < 1e-12, v
    spans = [dict(start=0, end=10, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule50.transform(spans, ANS_B, DOC_B) == []
    assert [(s["start"], s["end"]) for s in rule48.transform(spans, ANS_B, DOC_B)] == [(0, 10)]


def test_span_veto_keeps_high_weight_span():
    # composite score 5/13 = 0.3846 >= 0.35: both rules keep the product span
    sc = rule50.DocScore(DOC_C)
    v = rule50.sentence_score(sc, DOC_C, ANS_C, rule43b.numbers(DOC_C))
    assert v >= 0.35, v
    spans = [dict(start=0, end=13, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out50 = rule50.transform(spans, ANS_C, DOC_C)
    out48 = rule48.transform(spans, ANS_C, DOC_C)
    assert [(s["start"], s["end"]) for s in out50] == [(0, 13)]
    assert [(s["start"], s["end"]) for s in out48] == [(0, 13)]


def test_whole_expansion_never_vetoed_by_span_veto():
    doc = "Альфа бета. Гамма дельта."
    ans = "Эпсилон дзета эта тета йота каппа лямда мю ню кси омикрон."
    sc = rule50.DocScore(doc)
    assert sc.wu(ans) >= 0.82
    spans = [dict(start=0, end=5, risk=0.7, type="temporal", confidence=0.7)]
    out = rule50.transform(spans, ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "temporal"


def test_veto_threshold_unchanged():
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    ans = "Альфа бета гамма дельта эпсилон дзета эта тета йота каппа."
    spans = [dict(start=0, end=5, risk=0.7, type="temporal", confidence=0.7)]
    assert rule50.transform(spans, ans, doc) == []


def test_add_side_kept_from_43b():
    doc = "Компания работает стабильно."
    ans = "Выручка 2024 составила 48 млрд."
    out = rule50.transform([], ans, doc)
    assert len(out) == 1
    assert (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)
    assert out[0]["type"] == "unsupported_addition"
    # no answer numbers -> add side does not fire
    assert rule50.transform([], "Прибыль заметно выросла за квартал.", doc) == []


def test_transform_48_reference_reproduces_rule48():
    spans = [dict(start=0, end=13, risk=0.6, type="unsupported_addition", confidence=0.6)]
    a = rule50.transform_48(spans, ANS_A, DOC_A)
    b = rule48.transform(spans, ANS_A, DOC_A)
    assert [(s["start"], s["end"]) for s in a] == [(s["start"], s["end"]) for s in b]


def test_pshare_trigger_still_fires_and_returns_whole_answer():
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета."
    ans = "Альфа бета гамма дельта эпсилон дзета каппа лямда."
    spans = [dict(start=0, end=40, risk=0.4, type="other", confidence=0.4)]
    sc = rule50.DocScore(doc)
    assert 0.14 <= sc.wu(ans) < 0.82
    assert rule50.pshare_of(spans, ans) >= 0.70
    out = rule50.transform(spans, ans, doc)
    assert len(out) == 1 and (out[0]["start"], out[0]["end"]) == (0, len(ans) - 1)


def test_identical_to_rule48_except_working_point():
    # same transform machinery: with equal t_span the two rules agree on a mixed sample
    doc = DOC_A
    ans = ANS_A
    spans = [dict(start=0, end=13, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule50.transform(spans, ans, doc, t_span=0.30) == rule48.transform(spans, ans, doc)
    assert rule50.transform(spans, ans, doc) != rule48.transform(spans, ans, doc)
