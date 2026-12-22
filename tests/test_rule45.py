"""Contract tests for the series-45 clause-wu + multi-span tool (tools/rule45.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule45, rule44, rule43b


DOC = ("Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. "
       "Ветер дует с моря. Солнце светит ярко. Трава растёт быстро.")


def test_constants_match_selected_config():
    assert rule45.VETO_THRESHOLD == 0.14 and rule45.WHOLE_THRESHOLD == 0.84
    assert rule45.T_LOC == 0.805 and rule45.T_CL is None and rule45.MAX_SPANS == 1
    assert rule45.VARIANT == "nonov"
    assert rule45.METHOD_ID == "series45-clause-wu-multispan-v1"


def test_doc_score_matches_rule44():
    a = "Кошка сидит на окне. Марсоход нашёл лёд."
    assert abs(rule45.DocScore(DOC).wu(a) - rule44.DocScore(DOC).wu(a)) < 1e-12


def test_clauses_split_by_separators_strip_min_len_inclusive():
    text = "Кошка сидит на окне, собака бежит по двору; птица поёт в саду. Да. Ветер дует с моря."
    cls = rule45.clause_spans(text)
    assert all(len(t) >= 10 for _, _, t in cls)
    for l, r, t in cls:
        assert text[l:r + 1] == t
        assert t == t.strip()
    kinds = [t for _, _, t in cls]
    assert "Кошка сидит на окне" in kinds
    assert "собака бежит по двору" in kinds
    assert "птица поёт в саду." in kinds
    assert "Ветер дует с моря." in kinds


def test_clause_spans_equals_sentence_when_no_separator():
    text = "Одно длинное предложение без разделителей тут."
    sents = rule45.answer_sentences(text)
    assert rule45.clause_spans(text, sents) == [(sents[0][0], sents[0][1], sents[0][2])]


def test_off_with_t_cl_none_equals_rule44_on_synthetic():
    spans = [dict(start=0, end=19, risk=0.8, type="unsupported_addition", confidence=0.8)]
    answer = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл лёд под кратером и доказал воду."
    assert rule45.transform(spans, answer, DOC) == rule44.transform(spans, answer, DOC)


def test_clause_trigger_adds_narrow_clause_span_when_enabled():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = "Кошка сидит на окне. Собака бежит по двору, марсоход нашёл лёд под кратером."
    score = rule45.DocScore(document)
    spans = [dict(start=0, end=39, risk=0.8, type="unsupported_addition", confidence=0.8)]
    u = score.wu(answer)
    assert rule45.VETO_THRESHOLD <= u < rule45.WHOLE_THRESHOLD, u
    out = rule45.transform(spans, answer, document, t_loc=None, t_cl=0.5, max_spans=3)
    extra = out[len(spans):]
    assert extra, out
    assert all(answer[s["start"]:s["end"] + 1].strip() == answer[s["start"]:s["end"] + 1] for s in extra)
    for s in extra:
        assert not rule44.overlaps(s, spans[0])
    assert all(s["risk"] == 0.8 and s["type"] == "unsupported_addition" for s in extra)


def test_multi_span_max_spans_limits_accepted_count():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = ("Кошка сидит на окне. Марсоход нашёл лёд под кратером. Венера вращается наоборот. "
              "Плутон лишился статуса планеты.")
    score = rule45.DocScore(document)
    spans = [dict(start=0, end=19, risk=0.8, type="unsupported_addition", confidence=0.8)]
    u = score.wu(answer)
    assert rule45.VETO_THRESHOLD <= u < rule45.WHOLE_THRESHOLD, u
    one = rule45.transform(spans, answer, document, t_loc=0.5, t_cl=None, max_spans=1)
    two = rule45.transform(spans, answer, document, t_loc=0.5, t_cl=None, max_spans=2)
    three = rule45.transform(spans, answer, document, t_loc=0.5, t_cl=None, max_spans=3)
    assert len(one) == 2
    assert len(two) == 3 and len(three) == 4
    coords = [tuple(sorted((s["start"], s["end"]))) for s in two[len(spans):]]
    assert len(set(coords)) == len(coords)


def test_veto_whole_and_add_side_match_43b():
    span = [dict(start=0, end=5, risk=0.9, type="unsupported_addition", confidence=0.9)]
    assert rule45.transform(span, "Кошка сидит на окне.", DOC) == []
    answer = "Марсоход обнаружил лёд под кратером и доказал существование воды."
    spans = [dict(start=0, end=20, risk=0.5, type="unsupported_addition", confidence=0.5),
             dict(start=30, end=40, risk=0.9, type="number", confidence=0.9)]
    out = rule45.transform(spans, answer, DOC)
    assert len(out) == 1 and out[0]["start"] == 0 and out[0]["end"] == len(answer) - 1
    assert out[0]["type"] == "number"
    doc = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    fired = rule45.transform([], "Поставки выросли на 48 процентов за квартал.", doc)
    assert len(fired) == 1 and fired[0]["end"] == len("Поставки выросли на 48 процентов за квартал.") - 1
    assert rule45.transform([], "Прибыль заметно выросла.", doc) == []


def test_overlap_filter_keeps_product_spans_and_skips_covered():
    document = "Кошка сидит на окне. Собака бежит по двору."
    answer = "Кошка сидит на окне. Марсоход нашёл лёд под кратером."
    spans = [dict(start=0, end=len(answer) - 1, risk=0.7, type="number", confidence=0.7)]
    out = rule45.transform(spans, answer, document, t_loc=0.5, t_cl=None, max_spans=3)
    assert out == spans
