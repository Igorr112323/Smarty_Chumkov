"""Contract tests for the series-47 extent/pshare rule (tools/rule47.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule47, rule46, rule44, rule43b

DOC = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. В 2024 году выросла выручка компании."


def test_constants_match_selected_config():
    assert rule47.VETO_THRESHOLD == 0.14
    assert rule47.T_WHOLE == 0.82 and rule47.P_THRESHOLD == 0.70 and rule47.PAD == 0
    assert rule47.T_LOC == 0.805 and rule47.T_LOW is None and rule47.MAX_SPANS == 1
    assert rule47.WEIGHT_NUM == 0.10 and rule47.SCORE_MODE == "comp"
    assert rule47.METHOD_ID == "series47-extent-pshare-working-point-v1"


def test_pshare_definition():
    ans = "abcdefghij"
    assert rule47.pshare_of([dict(start=0, end=4)], ans) == 0.5
    assert rule47.pshare_of([dict(start=0, end=4), dict(start=5, end=7)], ans) == 0.8
    assert rule47.pshare_of([], ans) == 0.0
    assert rule47.pshare_of([dict(start=-5, end=100)], ans) == 1.0


def test_pshare_above_threshold_expands_to_whole():
    ans = "а" * 70 + "б" * 10 + "в" * 20     # 100 chars
    # product covers 70 chars -> pshare 0.70 -> whole answer
    spans = [dict(start=0, end=69, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out = rule47.transform(spans, ans, DOC)
    assert len(out) == 1 and out[0]["start"] == 0 and out[0]["end"] == 99
    assert out[0]["risk"] == 0.6 and out[0]["type"] == "unsupported_addition"
    # just below threshold: no whole expansion
    spans2 = [dict(start=0, end=68, risk=0.6, type="unsupported_addition", confidence=0.6)]
    out2 = rule47.transform(spans2, ans, DOC, t_whole=2.0)
    assert out2 == spans2


def test_whole_by_t_whole_0_82_differs_from_rule46_0_84():
    doc = "Альфа бета гамма. Дельта эпсилон дзета."
    ans = "Альфа каппа лямбда мю ню кси."
    sc = rule47.DocScore(doc)
    u = sc.wu(ans)
    assert 0.82 <= u < 0.84, u
    spans = [dict(start=0, end=5, risk=0.7, type="temporal", confidence=0.7)]
    out47 = rule47.transform(spans, ans, doc, p_threshold=None)
    out46 = rule46.transform(spans, ans, doc)
    assert len(out47) == 1 and out47[0]["start"] == 0 and out47[0]["end"] == len(ans) - 1
    assert out46 == spans


def test_hard_mismatch_and_t_low():
    sc = rule47.DocScore(DOC)
    nums = rule43b.numbers(DOC)
    assert rule47.hard_mismatch(sc, DOC, "Поставки выросли на 48 процентов.", nums)
    assert not rule47.hard_mismatch(sc, DOC, "В 2024 году выросла выручка компании.", nums)
    doc2 = "В 2024 году выручка компании выросла на 15 процентов. Инвестиции составили 3 млрд рублей."
    ans2 = "Поставки выросли на 48 процентов за квартал."
    sc2 = rule47.DocScore(doc2)
    assert sc2.wu(ans2) == 0.6
    assert rule47.ranking_sentences(sc2, ans2, doc2, t_loc=0.805, t_low=None) == []
    got = rule47.ranking_sentences(sc2, ans2, doc2, t_loc=0.805, t_low=0.45)
    assert len(got) == 1 and got[0]["score"] == 0.5
    # t_low=None is the selected config: no sentence below t_loc passes
    rows = rule47.ranking_sentences(sc2, ans2, doc2, t_loc=0.805, t_low=None)
    assert all(r["score"] >= 0.805 for r in rows)


def test_padding_only_when_enabled_and_never_whole():
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета."
    ans = "Альфа бета гамма каппа."
    spans = [dict(start=10, end=15, risk=0.5, type="entity", confidence=0.5)]
    out = rule47.transform(spans, ans, doc, t_whole=2.0, p_threshold=None, t_loc=0.99, pad=3)
    assert len(out) == 1 and (out[0]["start"], out[0]["end"]) == (7, 18)
    whole = rule47.transform([dict(spans[0], start=0, end=len(ans) - 1)], ans, doc,
                             t_whole=0.5, p_threshold=None, pad=3)
    assert len(whole) == 1 and (whole[0]["start"], whole[0]["end"]) == (0, len(ans) - 1)


def test_veto_and_add_side_match_43b():
    span = [dict(start=0, end=5, risk=0.9, type="unsupported_addition", confidence=0.9)]
    assert rule47.transform(span, "Кошка сидит на окне.", DOC) == []
    doc = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    fired = rule47.transform([], "Поставки выросли на 48 процентов за квартал.", doc)
    assert len(fired) == 1 and fired[0]["end"] == len("Поставки выросли на 48 процентов за квартал.") - 1
    assert rule47.transform([], "Прибыль заметно выросла.", doc) == []


def test_transform_46_reference_available():
    ans = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    assert rule47.transform_46(spans, ans, DOC) == rule46.transform(spans, ans, DOC)
