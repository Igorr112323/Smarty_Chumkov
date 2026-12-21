"""Contract tests for the series-43b bilateral gate + add-side rule (tools/rule43b.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule43b


def test_add_side_fires_only_when_all_answer_numbers_are_absent():
    document = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    assert rule43b.add_side_fires("Компания открыла 3 завода в 2024 году.", document) is False
    assert rule43b.add_side_fires("Поставки выросли на 48 процентов за квартал.", document) is True
    # word numerals count as numbers
    assert rule43b.add_side_fires("На складе осталось два миллиона единиц.", document) is True


def test_add_side_applies_to_unmarked_pair_and_adds_whole_span():
    document = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    answer = "Поставки выросли на 48 процентов за квартал."
    out = rule43b.transform([], answer, document)
    assert len(out) == 1
    assert out[0]["start"] == 0 and out[0]["end"] == len(answer) - 1
    assert out[0]["type"] == "unsupported_addition"


def test_unmarked_pair_without_absent_numbers_stays_empty():
    document = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    answer = "Выручка выросла на 15 процентов в 2024 году."
    assert rule43b.transform([], answer, document) == []
    # no numbers at all on the add side -> no flag
    assert rule43b.transform([], "Прибыль заметно выросла.", document) == []


def test_veto_branch_drops_supported_flag():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    span = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    assert rule43b.transform(span, "Кошка сидит на окне.", document) == []


def test_expand_branch_replaces_top_span_with_whole_answer():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = "Марсоход обнаружил лёд под кратером и доказал существование воды."
    spans = [dict(start=0, end=20, risk=0.5, type="unsupported_addition"),
             dict(start=30, end=40, risk=0.9, type="number")]
    out = rule43b.transform(spans, answer, document)
    assert len(out) == 1
    assert out[0]["start"] == 0 and out[0]["end"] == len(answer) - 1
    assert out[0]["type"] == "number" and out[0]["risk"] == 0.9


def test_point_error_is_kept_unchanged():
    document = ("Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. "
                "Ветер дует с моря. Солнце светит ярко. Трава растёт быстро.")
    answer = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. И марсоход нашёл лёд."
    spans = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    u = rule43b.unsupported_share(answer, document)
    assert rule43b.VETO_THRESHOLD <= u < rule43b.WHOLE_THRESHOLD
    assert rule43b.transform(spans, answer, document) == spans


def test_thresholds_and_add_constants():
    assert 0.0 < rule43b.VETO_THRESHOLD < rule43b.WHOLE_THRESHOLD < 1.0
    assert rule43b.VETO_THRESHOLD == 0.14
    assert rule43b.WHOLE_THRESHOLD == 0.84
    assert rule43b.ADD_FRAC == 1.0 and rule43b.ADD_MIN_NUMS == 1
