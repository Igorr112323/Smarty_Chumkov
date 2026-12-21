"""Contract tests for the series-42b claim-substantiation veto + adaptive extent expansion (tools/rule42b.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule42b


def test_veto_branch_drops_supported_flag():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    span = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    assert rule42b.transform(span, "Кошка сидит на окне.", document) == []


def test_expand_branch_replaces_top_span_with_whole_answer():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = "Марсоход обнаружил лёд под кратером и доказал существование воды."
    spans = [dict(start=0, end=20, risk=0.5, type="unsupported_addition"),
             dict(start=30, end=40, risk=0.9, type="number")]
    out = rule42b.transform(spans, answer, document)
    assert len(out) == 1
    assert out[0]["start"] == 0 and out[0]["end"] == len(answer) - 1
    # the top-risk span supplies type/risk/confidence of the whole-answer span
    assert out[0]["type"] == "number" and out[0]["risk"] == 0.9


def test_point_error_is_kept_unchanged():
    document = ("Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. "
                "Ветер дует с моря. Солнце светит ярко. Трава растёт быстро.")
    answer = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. И марсоход нашёл лёд."
    spans = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    u = rule42b.unsupported_share(answer, document)
    assert rule42b.WU_THRESHOLD <= u < rule42b.EXPAND_THRESHOLD
    out = rule42b.transform(spans, answer, document)
    assert out == spans


def test_no_flag_never_creates_a_span():
    document = "Кошка сидит на окне. Собака бежит по двору."
    weird = "Марсоход обнаружил лёд под кратером и доказал существование воды."
    assert rule42b.transform([], weird, document) == []


def test_thresholds_are_module_constants_in_open_interval():
    assert 0.0 < rule42b.WU_THRESHOLD < rule42b.EXPAND_THRESHOLD < 1.0
    assert rule42b.WU_THRESHOLD == 0.08
    assert rule42b.EXPAND_THRESHOLD == 0.86
