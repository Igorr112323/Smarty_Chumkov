"""Candidate reachability is tested independently of score/threshold selection.

The immutable acceptance oracle is read ONLY by this test, never by training or
candidate construction. Actual semantic acceptance remains its own 32 tests.
"""
import json
from pathlib import Path

import pytest

from spanver.claims import candidate_spans, reasons
from spanver.evaluate import iou

CASES = json.loads((Path(__file__).parent / 'fixtures/semantic_acceptance.json').read_text(encoding='utf-8'))['cases']
ERRORS = [case for case in CASES if case['oracle_spans']]


@pytest.mark.parametrize('case', ERRORS, ids=[case['name'] for case in ERRORS])
def test_each_error_has_candidates_before_any_threshold(case):
    pool = candidate_spans(case['answer'])
    for gold in case['oracle_spans']:
        assert any(iou(start, end, gold['start'], gold['end']) >= .5 for start, end, _ in pool)
    for start, end, fragment in pool:
        assert 0 <= start <= end < len(case['answer'])
        assert fragment == case['answer'][start:end + 1]


def test_short_amount_percent_date_names_and_connective_clauses_are_not_dropped():
    answer = 'Бюро «Орион» перечислило 7 ₽; однако филиал не получил 12,5% до 09.11.2028.'
    pieces = {fragment for _, _, fragment in candidate_spans(answer)}
    assert {'7 ₽', '12,5%', '09.11.2028', 'Орион'} <= pieces
    assert any('не получил' in piece and 'Бюро' not in piece for piece in pieces)
    tags = set(reasons(answer + ' Сумма ровно 2 миллиона.'))
    assert {'substantive_clause', 'number_amount_percent_date', 'name_organization_location_object',
            'negation_contradiction', 'quantity_comparison'} <= tags


def test_one_sentence_local_mode_keeps_the_claim_carrying_the_mismatch(monkeypatch):
    from spanver import ranker, local_ranker
    model = {'cand': {}, 'mode': {}, 'local_hgb': {},
             'local_config': {'max_spans': 1, 'threshold': .5, 'nms_iou': .1}}
    monkeypatch.setattr(ranker, '_model', lambda: model)
    monkeypatch.setattr(ranker, '_v26', lambda: {})
    monkeypatch.setattr(ranker, 'decoder_config', lambda: {})
    monkeypatch.setattr(ranker, '_logit', lambda *_args: .9)
    monkeypatch.setattr(local_ranker, 'logistic', lambda *_args: 1.0)
    monkeypatch.setattr(local_ranker, 'predict_trees', lambda _model, row: row[12])
    answer = 'Цех изготовил 64 насоса.'
    spans = ranker.select_spans(answer, 'Цех изготовил 38 насосов.')
    assert len(spans) == 1
    # The forced synthetic scorer prefers full claims, not short atoms.
    assert (spans[0]['start'], spans[0]['end']) == (0, len(answer) - 1)
