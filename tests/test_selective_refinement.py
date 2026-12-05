"""Authored rule/boundary mechanics only; no corpus scores or fixture tuning."""
import copy
import math

import pytest
from spanver import fresh_ranker, selective_refinement as refinement


def row(family='number', risk=.45, **features):
    vector = [0.]*len(fresh_ranker.FEATURE_NAMES)
    for name, value in features.items(): vector[refinement.EVIDENCE_INDEX[name]] = value
    return {'start': 0, 'end': 19, 'text': 'Учебная партия 87 шт.', 'risk': risk,
            'lexical_risk': .65, 'precision_type': family, 'vector': vector,
            'precision_evidence': {'content_words': 4, 'aligned_content_recall': .6,
                                   'supported_numbers': False, 'supported_entities': False}}


def policy(**extra):
    return dict(thresholds=dict.fromkeys(('number', 'entity', 'unsupported_addition', 'contradiction', 'scope'), .5),
                margin=.01, **extra)


def test_numeric_change_alone_is_not_context_corroboration():
    candidate = row(has_number=1., aligned_number_changed=1.)
    assert refinement.corroborates(candidate, 'number_context', 1)
    candidate['precision_evidence']['aligned_content_recall'] = 1.
    assert not refinement.corroborates(candidate, 'number_context', 1)
    candidate['precision_evidence']['operator_difference'] = True
    assert refinement.corroborates(candidate, 'number_context', 1)
    candidate['precision_evidence']['supported_numbers'] = True
    assert not refinement.corroborates(candidate, 'number_context', 1)


def test_entity_change_requires_both_missing_name_evidence_and_high_lexical_risk():
    candidate = row('entity', aligned_name_missing=1., global_name_missing=1.)
    assert not refinement.corroborates(candidate, 'entity_lexical', 2)
    candidate['precision_evidence']['missing_entities'] = ['учебное-имя']
    assert refinement.corroborates(candidate, 'entity_lexical', 2)
    candidate['lexical_risk'] = .59
    assert not refinement.corroborates(candidate, 'entity_lexical', 2)
    assert refinement.corroborates(candidate, 'entity_lexical', 1)
    candidate['precision_evidence']['supported_entities'] = True
    assert not refinement.corroborates(candidate, 'entity_lexical', 1)


def test_operator_change_requires_alignment_and_independent_discrepancy():
    candidate = row('unsupported_addition', aligned_negation_changed=1., aligned_common_content=3.)
    assert not refinement.corroborates(candidate, 'operator_context', 1)
    candidate['precision_evidence']['operator_difference'] = True
    assert refinement.corroborates(candidate, 'operator_context', 2)
    candidate['precision_evidence']['aligned_content_recall'] = .3
    assert not refinement.corroborates(candidate, 'operator_context', 1)


def test_novel_clause_is_not_a_global_unsupported_addition_cut():
    candidate = row('unsupported_addition', global_content_missing=.5, candidate_sentence_count=1.)
    assert not refinement.corroborates(candidate, 'novel_clause', 1)  # too few missing words
    candidate['precision_evidence']['aligned_content_recall'] = .4
    assert refinement.corroborates(candidate, 'novel_clause', 1)
    assert not refinement.corroborates(candidate, 'novel_clause', 2)
    candidate['precision_evidence']['refusal_only'] = True
    assert not refinement.corroborates(candidate, 'novel_clause', 1)


def test_below_cut_only_max_not_sum_nonmutating_and_idempotent():
    low = row(has_number=1., aligned_number_changed=1., aligned_common_content=3.)
    low['precision_evidence']['explicit_kind'] = 'contradiction'
    high = dict(low, risk=.7)
    untouched = row('entity')
    table = {'rows': [low, high, untouched]}; original = copy.deepcopy(table)
    settings = policy(conditional_recall={
        'number_context': {'delta': .1, 'level': 1}, 'operator_context': {'delta': .05, 'level': 1}})
    result = refinement.apply(table, settings)
    assert result['rows'][0]['risk'] == pytest.approx(.55)
    assert set(result['rows'][0]['conditional_rules']) == {'number_context', 'operator_context'}
    assert result['rows'][1] is high and result['rows'][2] is untouched
    assert result['rows'][0]['vector'] == low['vector'] and table == original
    assert refinement.apply(result, settings) is result
    assert refinement.apply(table, policy()) is table


@pytest.mark.parametrize('bad', [
    {'unknown': {'delta': .1, 'level': 1}}, {'number_context': {'delta': math.nan, 'level': 1}},
    {'number_context': {'delta': .21, 'level': 1}}, {'number_context': {'delta': .1, 'level': True}},
    {'number_context': {'delta': .1, 'level': 1, 'pair_id': 'forbidden'}},
])
def test_policy_bounds_and_no_silent_unknown_rules(bad):
    with pytest.raises(ValueError): refinement.validate(policy(conditional_recall=bad))


def test_type_aware_atom_snap_uses_existing_inclusive_number_not_arbitrary_substring():
    text = 'В партии 87 деталей.'
    whole = dict(row(risk=.8), start=0, end=len(text)-1, text=text)
    start = text.index('87')
    atom = dict(whole, start=start, end=start+1, text='87', risk=.78)
    span = {'start': 0, 'end': len(text)-1, 'type': 'number', 'risk': .8, 'confidence': .7}
    table = {'rows': [whole, atom], 'atomic_spans': {(0, len(text)-1)}}
    selected = refinement.localize([span], table, policy(type_localization={'mode': 'typed-atoms', 'slack': .05}))
    assert selected == [dict(span, start=start, end=start+1)]
    assert span['start'] == 0
    assert refinement.localize([span], dict(table, rows=[whole]),
                               policy(type_localization={'mode': 'typed-atoms', 'slack': .05})) == [span]


def test_clause_snap_cannot_overlap_a_different_original_prediction():
    first = {'start': 0, 'end': 14, 'risk': .8, 'confidence': .7, 'type': 'number'}
    second = dict(first, start=16, end=19)
    target = dict(row(risk=.79), start=4, end=18, text='Учебная клауза')
    table = {'rows': [target], 'atomic_spans': {(4, 18)}}
    assert refinement.localize([first, second], table,
                               policy(type_localization={'mode': 'clauses', 'slack': .05})) == [first, second]


def test_localization_defaults_and_invalid_configuration_are_not_silent():
    assert refinement.localize([], {'rows': []}, policy()) == []
    for config in ({'mode': 'gold', 'slack': 0.}, {'mode': 'clauses', 'slack': .11},
                   {'mode': 'clauses', 'slack': float('nan')}):
        with pytest.raises(ValueError): refinement.validate(policy(type_localization=config))


def test_ensemble_decode_is_opt_in_and_uses_the_same_existing_candidate():
    from spanver import ensemble
    candidate = row(has_number=1., aligned_number_changed=1.)
    table = {'rows': [candidate], 'gate_probability': 1.}
    base = policy(gate=0., max_spans=1, secondary_threshold=1., nms_iou=.1)
    assert ensemble.decode(table, base) == []
    selected = ensemble.decode(table, dict(base, conditional_recall={
        'number_context': {'delta': .1, 'level': 1}}))
    assert len(selected) == 1 and (selected[0]['start'], selected[0]['end']) == (candidate['start'], candidate['end'])
    assert candidate['risk'] == .45 and selected[0]['risk'] == .55
