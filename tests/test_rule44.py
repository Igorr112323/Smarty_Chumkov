"""Contract tests for the series-44 sentence-level wu localization (tools/rule44.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule44


DOC = ("Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. "
       "Ветер дует с моря. Солнце светит ярко. Трава растёт быстро.")


def test_doc_score_matches_rule42_unsupported_share():
    for answer in ("Кошка сидит на окне.", "Кошка сидит на окне. И марсоход нашёл лёд под кратером.",
                   "Марсоход обнаружил лёд под кратером и доказал существование воды."):
        assert abs(rule44.DocScore(DOC).wu(answer) - rule44.unsupported_share(answer, DOC)) < 1e-12


def test_answer_sentences_c1_rule_strip_and_min_length():
    text = "Первое предложение тут. Да.   Третье предложение длиннее десяти символов.  "
    out = rule44.answer_sentences(text)
    assert all(len(t.strip()) >= 10 for _, _, t in out)
    for b, e, t in out:
        assert text[b:e + 1] == t
    assert all(t == t.strip() for _, _, t in out)


def test_veto_branch_drops_supported_flag():
    span = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    assert rule44.transform(span, "Кошка сидит на окне.", DOC) == []


def test_whole_branch_replaces_top_span_with_whole_answer():
    answer = "Марсоход обнаружил лёд под кратером и доказал существование воды."
    spans = [dict(start=0, end=20, risk=0.5, type="unsupported_addition"),
             dict(start=30, end=40, risk=0.9, type="number")]
    out = rule44.transform(spans, answer, DOC)
    assert len(out) == 1
    assert out[0]["start"] == 0 and out[0]["end"] == len(answer) - 1
    assert out[0]["type"] == "number" and out[0]["risk"] == 0.9


def test_point_error_keeps_product_spans_when_no_sentence_passes():
    document = DOC + " Зима приносит снег и холод. Весна возвращает тепло и свет."
    answer = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    spans = [dict(start=0, end=10, risk=0.9, type="unsupported_addition")]
    u = rule44.DocScore(document).wu(answer)
    assert rule44.VETO_THRESHOLD <= u < rule44.WHOLE_THRESHOLD, u
    passing = rule44.passing_sentences(rule44.DocScore(document), answer)
    assert not [s for s in passing if s["wu"] >= rule44.T_LOC]
    out = rule44.transform(spans, answer, document)
    assert out == spans


def test_added_sentence_is_whole_sentence_and_does_not_overlap_product():
    document = ("Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. "
                "Ветер дует с моря. Солнце светит ярко. Трава растёт быстро.")
    answer = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл лёд под кратером и доказал воду."
    # product span covers the first two (supported) sentences only
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    u = rule44.DocScore(document).wu(answer)
    assert rule44.VETO_THRESHOLD <= u < rule44.WHOLE_THRESHOLD, u
    out = rule44.transform(spans, answer, document)
    extra = out[len(spans):]
    assert len(extra) == 1
    e = extra[0]
    assert answer[e["start"]:e["end"] + 1] == "Марсоход нашёл лёд под кратером и доказал воду."
    assert e["risk"] == 0.8 and e["type"] == "unsupported_addition"
    assert not rule44.overlaps(e, spans[0])


def test_add_side_fires_on_all_numbers_absent_and_stays_empty_otherwise():
    document = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    fired = rule44.transform([], "Поставки выросли на 48 процентов за квартал.", document)
    assert len(fired) == 1 and fired[0]["start"] == 0 and fired[0]["end"] == len("Поставки выросли на 48 процентов за квартал.") - 1
    assert rule44.transform([], "Выручка выросла на 15 процентов в 2024 году.", document) == []
    assert rule44.transform([], "Прибыль заметно выросла.", document) == []


def test_thresholds_and_variant_constants():
    assert 0.0 < rule44.VETO_THRESHOLD < rule44.T_LOC < rule44.WHOLE_THRESHOLD <= 1.0
    assert rule44.VETO_THRESHOLD == 0.14 and rule44.WHOLE_THRESHOLD == 0.84
    assert rule44.T_LOC == 0.805 and rule44.MAX_SPANS == 1 and rule44.VARIANT == "nonov"
    assert rule44.T_ADD is None
