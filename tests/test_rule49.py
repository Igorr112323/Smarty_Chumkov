"""Contract tests for the series-49 independent second veto rule (tools/rule49.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule49, rule48, rule47, rule43b

DOC = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. В 2024 году выросла выручка компании."
DOC_NUM = "В 2024 году выручка компании выросла на 15 процентов. Инвестиции составили 3 млрд рублей."


def test_constants_match_selected_config():
    assert rule49.VETO_THRESHOLD == 0.08
    assert rule49.T_WHOLE == 0.82 and rule49.P_THRESHOLD == 0.70 and rule49.PAD == 0
    assert rule49.T_LOC == 0.805 and rule49.T_LOW is None and rule49.MAX_SPANS == 1
    assert rule49.WEIGHT_NUM == 0.10 and rule49.SCORE_MODE == "comp"
    assert rule49.T_SPAN is None
    assert rule49.SECOND_VETO_FRAC == 0.5 and rule49.SECOND_VETO_MIN_NUMS == 2
    assert rule49.METHOD_ID == "series49-independent-second-veto-v1"


def test_hard_numbers_condition_counts_absent_numbers():
    # 2 answer numbers, 1 absent -> 1 absent < min_nums 2 -> does not fire
    assert rule49.hard_numbers("Выручка 2024 составила 48 млрд.", DOC_NUM) is False
    # 2 answer numbers, both absent -> fires (share 1.0 >= 0.5, absent 2 >= 2)
    assert rule49.hard_numbers("Поставки 48 и 77 процентов.", DOC_NUM) is True
    # 3 answer numbers, 2 absent -> fires (share 0.667 >= 0.5, absent 2 >= 2)
    assert rule49.hard_numbers("В 2024 году 48 и 77 процентов.", DOC_NUM) is True
    # no numbers at all -> does not fire
    assert rule49.hard_numbers("Прибыль заметно выросла за квартал.", DOC_NUM) is False
    # k = 1 variant fires on a single absent number
    assert rule49.hard_numbers("Выручка 2024 составила 48 млрд.", DOC_NUM, frac=0.5, min_nums=1) is True


def test_independent_second_veto_removes_flag_or_semantics():
    # product flagged, u above the veto threshold, not whole, but hard numbers condition fires
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета."
    ans = "Альфа бета гамма каппа 77 и 88."
    sc = rule49.DocScore(doc)
    u = sc.wu(ans)
    assert 0.08 <= u < 0.82, u
    spans = [dict(start=0, end=10, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule49.hard_numbers(ans, doc) is True
    out = rule49.transform(spans, ans, doc)
    assert out == []
    # second veto disabled -> the flag survives (localisation branch keeps the product span)
    out2 = rule49.transform(spans, ans, doc, second_veto=False, t_span=None)
    assert len(out2) >= 1 and (out2[0]["start"], out2[0]["end"]) == (0, 10)


def test_whole_expansion_is_never_touched_by_second_veto():
    doc = "Альфа бета гамма. Дельта эпсилон дзета."
    ans = "Альфа 77 каппа 88 мю ню кси."
    sc = rule49.DocScore(doc)
    u = sc.wu(ans)
    assert u >= 0.82, u
    spans = [dict(start=0, end=5, risk=0.7, type="temporal", confidence=0.7)]
    out = rule49.transform(spans, ans, doc, p_threshold=None)
    assert len(out) == 1 and out[0]["start"] == 0 and out[0]["end"] == len(ans) - 1


def test_lower_veto_threshold_keeps_flags_at_0_08():
    # u in [0.08, 0.14) is kept by rule49 (veto 0.08) but vetoed by rule48 (veto 0.14)
    doc = "Альфа бета гамма дельта эпсилон дзета эта тета."
    ans = "альфа бета гамма дельта эпсилон дзета эта каппа."
    sc = rule49.DocScore(doc)
    u = sc.wu(ans)
    assert 0.08 <= u < 0.14, u
    spans = [dict(start=0, end=10, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule49.transform(spans, ans, doc) != []
    assert rule48.transform(spans, ans, doc) == []
    # below 0.08 both veto (same sample as the veto test)
    spans_doc = [dict(start=0, end=5, risk=0.9, type="unsupported_addition", confidence=0.9)]
    assert rule49.transform(spans_doc, "Кошка сидит на окне.", DOC) == []


def test_veto_and_add_side_match_43b():
    span = [dict(start=0, end=5, risk=0.9, type="unsupported_addition", confidence=0.9)]
    assert rule49.transform(span, "Кошка сидит на окне.", DOC) == []
    doc = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    fired = rule49.transform([], "Поставки выросли на 48 процентов за квартал.", doc)
    assert len(fired) == 1 and fired[0]["end"] == len("Поставки выросли на 48 процентов за квартал.") - 1
    assert rule49.transform([], "Прибыль заметно выросла.", doc) == []


def test_span_veto_optional_and_off_in_selected_config():
    # selected config: t_span = None -> span veto never removes a product span in localisation
    doc = "Альфа бета гамма дельта. Эпсилон дзета эта тета."
    ans = "Альфа бета гамма каппа."
    spans = [dict(start=0, end=4, risk=0.6, type="unsupported_addition", confidence=0.6)]
    assert rule49.T_SPAN is None
    assert [(s["start"], s["end"]) for s in rule49.transform(spans, ans, doc)] == [(0, 4)]
    # with t_span = 0.99 the span is removed (sentence score 0.25 < 0.99)
    assert rule49.transform(spans, ans, doc, t_span=0.99) == []


def test_transform_48_reference_available():
    ans = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    assert rule49.transform_48(spans, ans, DOC) == rule48.transform(spans, ans, DOC)


def test_transform_47_reference_available():
    ans = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    assert rule49.transform_47(spans, ans, DOC) == rule47.transform(spans, ans, DOC)


def test_without_second_veto_and_with_08_threshold_equals_rule48_on_plain_veto():
    # rule49(second_veto=False, veto=0.14, t_span=0.30) reproduces rule48 exactly on any input
    ans = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    got = rule49.transform(spans, ans, DOC, veto=0.14, t_span=0.30, second_veto=False)
    ref = rule48.transform(spans, ans, DOC)
    assert [(s["start"], s["end"]) for s in got] == [(s["start"], s["end"]) for s in ref]
