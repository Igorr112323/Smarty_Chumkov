"""Contract tests for the series-48 span precision veto rule (tools/rule48.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule48, rule47, rule46, rule44, rule43b

DOC = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. В 2024 году выросла выручка компании."


def test_constants_match_selected_config():
    assert rule48.VETO_THRESHOLD == 0.14
    assert rule48.T_WHOLE == 0.82 and rule48.P_THRESHOLD == 0.70 and rule48.PAD == 0
    assert rule48.T_LOC == 0.805 and rule48.T_LOW is None and rule48.MAX_SPANS == 1
    assert rule48.WEIGHT_NUM == 0.10 and rule48.SCORE_MODE == "comp"
    assert rule48.T_SPAN == 0.30
    assert rule48.METHOD_ID == "series48-span-veto-working-point-v1"


def test_span_weight_is_max_score_of_intersecting_sentences():
    sents = [dict(l=0, r=9, score=0.2), dict(l=10, r=19, score=0.9), dict(l=20, r=29, score=0.5)]
    assert rule48.span_weight(sents, 0, 5) == 0.2
    assert rule48.span_weight(sents, 5, 12) == 0.9
    assert rule48.span_weight(sents, 0, 29) == 0.9
    assert rule48.span_weight(sents, 20, 29) == 0.5
    assert rule48.span_weight(sents, 100, 110) == 0.0


def test_veto_drops_product_span_without_intersecting_support():
    # product span lies in the first sentence (score 0.0 < t_span); candidate sentence in the
    # second sentence has score 1.0 and does not overlap the span, so it is chosen instead
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета. Йота каппа лямбда мю."
    ans = "Альфа бета гамма дельта. Совершенно чужая фраза про марсоход и кратер. Йота каппа лямбда мю."
    sc = rule48.DocScore(doc)
    u = sc.wu(ans)
    assert 0.14 <= u < 0.82, u
    spans = [dict(start=0, end=20, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out = rule48.transform(spans, ans, doc)
    assert len(out) == 1 and (out[0]["start"], out[0]["end"]) == (25, 69), out
    # with t_span disabled the product span survives and the candidate sentence is added too
    same = rule48.transform(spans, ans, doc, t_span=None)
    assert [(x["start"], x["end"]) for x in same] == [(0, 20), (25, 69)], same


def test_veto_only_drops_span_when_no_candidate_passes():
    # single sentence answer: span inside a sentence with score 0.25 < t_span -> empty output
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета."
    ans = "Альфа бета гамма каппа."
    sc = rule48.DocScore(doc)
    u = sc.wu(ans)
    assert 0.14 <= u < 0.82, u
    spans = [dict(start=0, end=4, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule48.transform(spans, ans, doc) == []
    # with t_span disabled the span survives and no candidate is added (score 0.25 < t_loc)
    assert rule48.transform(spans, ans, doc, t_span=None) == spans


def test_span_kept_when_weight_at_least_t_span():
    # span inside a sentence whose own score (1.0) is above t_span (0.30)
    ans = "Кошка сидит на окне. Марсоход нашёл 48 образцов под кратером."
    sc = rule48.DocScore(DOC)
    u = sc.wu(ans)
    assert 0.14 <= u < 0.82, u
    spans = [dict(start=21, end=60, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out = rule48.transform(spans, ans, DOC)
    assert len(out) == 1 and (out[0]["start"], out[0]["end"]) == (21, 60)
    # sensitivity: a span in the first sentence (score 0.0 < t_span) is removed
    spans2 = [dict(start=0, end=19, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out2 = rule48.transform(spans2, ans, DOC, t_loc=0.805)
    assert [(s["start"], s["end"]) for s in out2] == [(21, 60)]


def test_whole_expansion_is_never_vetoed_by_t_span():
    # u >= 0.82 -> whole answer even though the product span would fail the span veto
    doc = "Альфа бета гамма. Дельта эпсилон дзета."
    ans = "Альфа каппа лямбда мю ню кси."
    sc = rule48.DocScore(doc)
    u = sc.wu(ans)
    assert 0.82 <= u < 0.84, u
    spans = [dict(start=0, end=5, risk=0.7, type="temporal", confidence=0.7)]
    out = rule48.transform(spans, ans, doc, p_threshold=None)
    assert len(out) == 1 and out[0]["start"] == 0 and out[0]["end"] == len(ans) - 1
    assert out[0]["risk"] == 0.7
    # pshare >= 0.70 also expands to whole and is untouched by the span veto
    ans2 = "а" * 70 + "б" * 10 + "в" * 20
    spans2 = [dict(start=0, end=69, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out2 = rule48.transform(spans2, ans2, DOC)
    assert len(out2) == 1 and (out2[0]["start"], out2[0]["end"]) == (0, 99)


def test_veto_and_add_side_match_43b():
    span = [dict(start=0, end=5, risk=0.9, type="unsupported_addition", confidence=0.9)]
    assert rule48.transform(span, "Кошка сидит на окне.", DOC) == []
    doc = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    fired = rule48.transform([], "Поставки выросли на 48 процентов за квартал.", doc)
    assert len(fired) == 1 and fired[0]["end"] == len("Поставки выросли на 48 процентов за квартал.") - 1
    assert rule48.transform([], "Прибыль заметно выросла.", doc) == []


def test_span_veto_applies_to_candidate_sentences_too():
    # a candidate sentence passes t_loc but fails t_span (score >= t_loc < t_span impossible
    # when t_span <= t_loc); with t_span above t_loc candidates below it are dropped
    ans = "Кошка сидит на окне. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=19, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out = rule48.transform(spans, ans, DOC, t_span=0.99)
    assert out == []


def test_padding_only_when_enabled_and_never_whole():
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета."
    ans = "Альфа бета каппа лямбда."
    spans = [dict(start=5, end=10, risk=0.5, type="entity", confidence=0.5)]
    out = rule48.transform(spans, ans, doc, t_whole=2.0, p_threshold=None, t_loc=0.99,
                           t_span=None, pad=3)
    assert len(out) == 1 and (out[0]["start"], out[0]["end"]) == (2, 13)
    whole = rule48.transform([dict(spans[0], start=0, end=len(ans) - 1)], ans, doc,
                             t_whole=0.5, p_threshold=None, pad=3)
    assert len(whole) == 1 and (whole[0]["start"], whole[0]["end"]) == (0, len(ans) - 1)


def test_transform_47_reference_available():
    ans = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    assert rule48.transform_47(spans, ans, DOC) == rule47.transform(spans, ans, DOC)


def test_differs_from_rule47_on_span_veto_only():
    # rule48 with t_span=None is identical to rule47 on any input
    ans = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    assert rule48.transform(spans, ans, DOC, t_span=None) == rule47.transform(spans, ans, DOC)
