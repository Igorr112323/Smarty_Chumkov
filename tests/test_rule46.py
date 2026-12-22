"""Contract tests for the series-46 composite sentence score + re-optimised working point."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule46, rule44, rule43b


DOC = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду. В 2024 году выросла выручка компании."


def test_constants_match_selected_config():
    assert rule46.VETO_THRESHOLD == 0.14 and rule46.WHOLE_THRESHOLD == 0.84
    assert rule46.T_LOC == 0.805 and rule46.MAX_SPANS == 1
    assert rule46.WEIGHT_NUM == 0.10 and rule46.WEIGHT_NEG == 0.0 and rule46.WEIGHT_BOOST == 0.0
    assert rule46.METHOD_ID == "series46-composite-wu-currency-v1"


def test_doc_score_matches_rule44():
    a = "Кошка сидит на окне. Марсоход нашёл лёд."
    assert abs(rule46.DocScore(DOC).wu(a) - rule44.DocScore(DOC).wu(a)) < 1e-12


def test_number_penalty_only_for_numbers_absent_from_document():
    score = rule46.DocScore(DOC)
    # 2024 present in document -> no penalty
    t_ok = "В 2024 году выросла выручка компании."
    assert rule46.sentence_score(score, DOC, t_ok) == score.wu(t_ok)
    # 48 absent -> penalty 0.10
    t_bad = "Поставки выросли на 48 процентов за квартал."
    assert abs(rule46.sentence_score(score, DOC, t_bad) - (score.wu(t_bad) - 0.10)) < 1e-12


def test_negation_and_boost_helpers():
    assert rule46.has_neg("Компания не растёт.")
    assert not rule46.has_neg("Компания растёт.")
    assert rule46.has_boost("Это всегда верно.")
    assert not rule46.has_boost("Это верно.")


def test_ranking_sentences_prefers_unpenalised_and_sorts_by_score_left_right():
    score = rule46.DocScore(DOC)
    answer = "Кошка сидит на окне. Марсоход нашёл 48 образцов. Ветер дует с моря."
    rows = rule46.ranking_sentences(score, answer, DOC, t_loc=0.5, max_spans=3)
    assert rows
    assert all(answer[r["l"]:r["r"] + 1].strip() == answer[r["l"]:r["r"] + 1] for r in rows)
    keys = [(-r["score"], r["l"], r["r"]) for r in rows]
    assert keys == sorted(keys)


def test_transform_matches_rule44_when_sentence_has_no_foreign_number():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл лёд под кратером и доказал воду."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    assert rule46.transform(spans, answer, document) == rule44.transform(spans, answer, document)


def test_transform_sentence_score_with_foreign_number():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    score = rule46.DocScore(document)
    t = answer[43:]
    assert abs(score.wu(t) - 1.0) < 1e-9
    assert abs(rule46.sentence_score(score, document, t) - 0.90) < 1e-9
    # the same sentence without the foreign number is not penalised
    t_ok = "Марсоход нашёл образцы под кратером."
    assert rule46.sentence_score(score, document, t_ok) == score.wu(t_ok)
    # a sentence whose wu lands in [0.805, 0.905) is dropped by the penalty
    partial = "Кошка сидит на окне, а марсоход нашёл 48 образцов под кратером и доказал воду."
    plain = score.wu(partial)
    pen = rule46.sentence_score(score, document, partial)
    assert abs(plain - pen - 0.10) < 1e-12


def test_composite_changes_selection_vs_rule44_with_tight_t_loc():
    document = "Кошка сидит на окне. Собака бежит по двору. Птица поёт в саду."
    answer = "Кошка сидит на окне. Собака бежит по двору. Марсоход нашёл 48 образцов под кратером."
    spans = [dict(start=0, end=41, risk=0.8, type="unsupported_addition", confidence=0.8)]
    score = rule46.DocScore(document)
    sentence = "Марсоход нашёл 48 образцов под кратером."
    assert rule43b.numbers(sentence) - rule43b.numbers(document)
    assert abs(score.wu(sentence) - 1.0) < 1e-9
    assert abs(rule46.sentence_score(score, document, sentence) - 0.90) < 1e-9
    # at the selected threshold 0.805 both rules still add the sentence (no penalty pressure)
    assert len(rule46.transform(spans, answer, document)) == 2
    assert len(rule44.transform(spans, answer, document)) == 2
    # the penalty is what separates them once the threshold sits in [0.805, 0.905)
    tight = rule46.transform(spans, answer, document, t_loc=0.905)
    assert len(tight) == 1 and tight[0] == spans[0]


def test_transform_veto_whole_and_add_side_match_43b():
    span = [dict(start=0, end=5, risk=0.9, type="unsupported_addition", confidence=0.9)]
    assert rule46.transform(span, "Кошка сидит на окне.", DOC) == []
    answer = "Марсоход обнаружил лёд под кратером и доказал существование воды."
    spans = [dict(start=0, end=20, risk=0.5, type="unsupported_addition", confidence=0.5),
             dict(start=30, end=40, risk=0.9, type="number", confidence=0.9)]
    out = rule46.transform(spans, answer, DOC)
    assert len(out) == 1 and out[0]["start"] == 0 and out[0]["end"] == len(answer) - 1
    assert out[0]["type"] == "number"
    doc = "В 2024 году компания открыла 3 завода. Выручка выросла на 15 процентов."
    fired = rule46.transform([], "Поставки выросли на 48 процентов за квартал.", doc)
    assert len(fired) == 1 and fired[0]["end"] == len("Поставки выросли на 48 процентов за квартал.") - 1
    assert rule46.transform([], "Прибыль заметно выросла.", doc) == []
