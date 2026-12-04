"""Decoder mechanics only: no corpus or blind-suite examples."""
import pytest
from spanver import ensemble, multispan
from tools import select_multispan


def policy(power=.5):
    return {'decoder': multispan.SCHEMA, 'gate': .1, 'margin': .01,
            'thresholds': dict.fromkeys(ensemble.FAMILIES, .3), 'length_power': power,
            'max_spans': 0, 'alpha': .1}


def row(start, end, risk=.9, family='unsupported_addition'):
    return {'start': start, 'end': end, 'risk': risk, 'precision_type': family}


def test_joint_evidence_selects_two_children_instead_of_high_risk_compound():
    table = {'gate_probability': 1., 'rows': [row(0, 79, .96), row(0, 34, .9), row(40, 79, .92)]}
    result = ensemble.decode(table, policy())
    assert {(s['start'], s['end']) for s in result} == {(0, 34), (40, 79)}
    assert [s['risk'] for s in result] == sorted((s['risk'] for s in result), reverse=True)


def test_no_implicit_max1_or_max2_for_independent_errors():
    table = {'gate_probability': 1., 'rows': [row(i * 20, i * 20 + 12) for i in range(7)]}
    assert len(multispan.decode(table, policy())) == 7


def test_compound_is_not_blindly_split_when_children_have_insufficient_evidence():
    table = {'gate_probability': 1., 'rows': [row(0, 79, .98), row(0, 34, .32), row(40, 79, .32)]}
    assert [(s['start'], s['end']) for s in multispan.decode(table, policy())] == [(0, 79)]


def test_thresholds_gate_empty_and_inclusive_interval_edges():
    p = policy()
    table = {'gate_probability': 1., 'rows': [row(0, 4), row(4, 8), row(9, 14, family='number')]}
    result = multispan.decode(table, p)
    assert len(result) == 2 and result[-1]['start'] != result[0]['end']
    p['thresholds']['number'] = .99
    assert len(multispan.decode(table, p)) == 1
    assert multispan.decode(dict(table, gate_probability=0.), p) == []
    assert multispan.decode(dict(table, rows=[]), p) == []


def test_selection_refuses_local_before_registry_or_blind_data_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(select_multispan, 'load_registry', lambda *a, **k: pytest.fail('must refuse before IO'))
    with pytest.raises(SystemExit) as error:
        select_multispan.main(['--feature-cache', 'not-read'])
    assert error.value.code == 2


def test_fp_analysis_uses_prediction_order_matching_not_type_correct_counter():
    pair = {'pair_id': 'synthetic', 'model_output': 'ошибка здесь. ещё ошибка.',
            'document_text': 'учебный документ', 'spans': [{'start': 0, 'end': 12, 'type': 'number'}]}
    table = {'gate_probability': 1., 'rows': [row(0, 12, family='number'), row(14, 24, family='entity')]}
    result = select_multispan.diagnostics([pair], {'synthetic': table}, {'synthetic': table}, policy())
    assert result['stages'] == {'matched': 1}
    assert result['fp_by_candidate_type']['entity']['total'] == 1


def test_anchored_decoder_splits_compound_using_existing_units_without_losing_primary():
    from spanver.module import sentence_spans
    text = 'Первый учебный блок. Второй учебный блок. Третий учебный блок.'
    units = sentence_spans(text)
    rows = [row(0, len(text)-1, .99)] + [row(left, right, .9) for left, right in units]
    p = dict(policy(), decoder=multispan.ANCHORED, split_coverage=.8, secondary_strength=.5)
    table = multispan.with_units({'rows': rows, 'gate_probability': 1.}, text)
    assert {(s['start'], s['end']) for s in multispan.decode(table, p)} == set(units)
    table['rows'] = [rows[0], rows[1]]  # only one independently scored child
    assert [(s['start'], s['end']) for s in multispan.decode(table, p)] == [(0, len(text)-1)]


def test_anchored_additions_are_unit_aligned_not_extra_isolated_digits():
    text = 'Основной учебный блок. Далее стоит 987.'
    from spanver.module import sentence_spans
    first, second = sentence_spans(text)
    digit = text.index('987')
    table = multispan.with_units({'gate_probability': 1., 'rows': [row(*first, .99), row(digit, digit+2, .98)]}, text)
    p = dict(policy(), decoder=multispan.ANCHORED, split_coverage=.8, secondary_strength=0.)
    assert len(multispan.decode(table, p)) == 1
    table['rows'].append(row(*second, .95))
    assert len(multispan.decode(table, p)) == 2


def test_structured_unit_evidence_preserves_supported_paraphrase_and_splits_two_local_errors():
    p = dict(policy(), decoder=multispan.EVIDENCE, split_coverage=.8, secondary_strength=1.,
             split_min_alignment=.5, minimum_novel_words=2., split_risk_drop=.15,
             minimum_content_words=2, addition_support_cutoff=.9)
    evidence = {'content_words': 5, 'aligned_content_recall': .6, 'operator_difference': False,
                'role_difference': False, 'explicit_kind': None}
    def scored(left, right, risk, **extra):
        return dict(row(left,right,risk), precision_evidence=dict(evidence, **extra))
    table = {'gate_probability': 1., 'atomic_spans': {(0,30), (32,63)},
             'rows': [scored(0,63,.99), scored(0,30,.9), scored(32,63,.9)]}
    assert len(multispan.decode(table, p)) == 2
    table['rows'][2]['precision_evidence']['aligned_content_recall'] = 0.
    assert len(multispan.decode(table,p)) == 1  # unrelated unit lacks local alignment
    supported = scored(0,30,.99, aligned_content_recall=.95)
    assert not multispan.evidence_allowed(supported,p)
    supported['precision_evidence']['operator_difference'] = True
    assert multispan.evidence_allowed(supported,p)  # never erase an operator change as a paraphrase


def test_fn_diagnostic_separates_score_failure_from_eligible_decoder_suppression():
    p = policy()
    pair = {'pair_id': 'diagnostic', 'model_output': 'учебный пример контрастных границ', 'document_text': '',
            'spans': [{'start': 1, 'end': 3, 'type': 'entity'}]}
    table = {'gate_probability':1., 'rows': [row(1,3,.1,'entity')]}
    assert select_multispan.diagnostics([pair], {'diagnostic': table}, {'diagnostic': table}, p)['stages'] == {'below_type_cut': 1}
    table['gate_probability'] = 0.
    assert select_multispan.diagnostics([pair], {'diagnostic': table}, {'diagnostic': table}, p)['stages'] == {'gate': 1}


def test_structured_primary_length_prior_does_not_let_a_numeric_atom_hide_an_existing_whole_claim():
    p = dict(policy(), decoder=multispan.EVIDENCE3, split_coverage=.8, secondary_strength=1.,
             split_min_alignment=.5, minimum_novel_words=2., split_risk_drop=.15,
             minimum_content_words=2, addition_support_cutoff=.9, primary_length_power=.05)
    evidence = {'content_words': 5, 'aligned_content_recall': .6, 'operator_difference': False,
                'role_difference': False, 'explicit_kind': None}
    whole = dict(row(0,249,.95,'number'), precision_evidence=evidence)
    atom = dict(row(20,21,.99,'number'), precision_evidence=evidence)
    table = {'gate_probability': 1., 'rows': [whole,atom], 'atomic_spans': set()}
    result = multispan.decode(table,p)
    assert [(s['start'],s['end']) for s in result] == [(0,249)]
    assert result[0]['risk'] == .95  # selection priority is NOT a fabricated probability
    p['primary_length_power'] = 0.
    assert multispan.decode(table,p)[0]['start'] == 20
