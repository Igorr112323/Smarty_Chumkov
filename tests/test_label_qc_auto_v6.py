"""Authored examples only. Every automatic rule has positive and refusal tests."""
import copy

import pytest

from tools import label_qc_auto_v6 as q
from tools.synthetic_front_v6 import generate


def row(answer='Цех выпустил 19 деталей.', spans=None):
    if spans is None: spans = [{'start': 0, 'end': len(answer)-1, 'text': answer, 'type': 'number'}]
    return {'pair_id': 'invented-QC-only', 'split': 'train', 'document_text': 'Цех выпустил 12 деталей.',
            'model_output': answer, 'spans': spans, 'clean': not spans}


@pytest.mark.parametrize('delta', [-2, -1, 1, 4])
def test_R1_independent_text_exact_original_start_proves_endpoint_not_semantics(delta):
    p = row(); p['spans'][0]['end'] += delta; before = copy.deepcopy(p)
    fixed, log, unresolved = q.repair_supplied(p)
    assert p == before
    assert fixed['spans'][0]['end'] == len(p['model_output'])-1
    assert log[0]['before']['end'] == before['spans'][0]['end']
    assert log[0]['after']['text'] == p['model_output']
    assert log[0]['reason_codes'] == ['R1_exact_independent_text_at_original_start']
    assert log[0]['human_semantics_certified'] is False and not unresolved
    assert q.repair_supplied(fixed) == (fixed, [], [])


def test_R1_unicode_codepoints_not_bytes_or_utf16():
    p = row('🦔 Ёж сделал 19 деталей.', [{'start': 2, 'end': 21, 'text': 'Ёж сделал 19 деталей.', 'type': 'number'}])
    fixed, log, _ = q.repair_supplied(p)
    s = fixed['spans'][0]
    assert s['start'] == 2 and s['end'] == len(p['model_output'])-1
    assert s['text'] == p['model_output'][s['start']:s['end']+1]
    assert len(log) == 1


@pytest.mark.parametrize('span', [
    {'start': 1, 'end': 10, 'text': 'Цех выпустил 19 деталей.', 'type': 'number'},
    {'start': 0, 'end': 10, 'text': 'ЦЕХ выпустил 19 деталей.', 'type': 'number'},
    {'start': 0, 'end': 10, 'text': '', 'type': 'number'},
    {'start': 0, 'end': 10, 'type': 'number'},
    {'start': False, 'end': 10, 'text': 'Цех', 'type': 'number'},
    {'start': 0, 'end': 1.0, 'text': 'Цех', 'type': 'number'},
])
def test_R1_no_find_relocation_case_folding_or_coordinate_type_guess(span):
    p = row(spans=[span]); before = copy.deepcopy(p)
    fixed, log, unresolved = q.repair_supplied(p)
    assert fixed == before == p and not log and len(unresolved) == 1


def test_repeated_text_does_not_allow_relocation_to_a_first_match():
    p = row('нет. Да. Да.', [{'start': 0, 'end': 2, 'text': 'Да.', 'type': 'contradiction'}])
    assert q.repair_supplied(p)[0] == p
    assert q.repair_supplied(p)[1] == []


def test_R2_only_outer_unicode_whitespace_on_already_exact_slice():
    answer = 'истина\t\u00a0ложное утверждение.\u2003\nистина'
    text = '\t\u00a0ложное утверждение.\u2003\n'; start = len('истина')
    p = row(answer, [{'start': start, 'end': start+len(text)-1, 'text': text, 'type': 'contradiction'}])
    fixed, log, unresolved = q.repair_supplied(p)
    assert fixed['spans'] == [{'start': start+2, 'end': start+len(text)-3, 'text': 'ложное утверждение.', 'type': 'contradiction'}]
    assert log[0]['reason_codes'] == ['R2_outer_whitespace_only_exact_slice'] and not unresolved
    assert fixed['document_text'] == p['document_text'] and fixed['model_output'] == answer


def test_all_whitespace_annotation_is_unresolved_not_automatically_clean():
    p = row('А.   Б.', [{'start': 2, 'end': 4, 'text': '   ', 'type': 'number'}])
    fixed, log, unresolved = q.repair_supplied(p)
    assert fixed == p and not log and fixed['clean'] is False
    assert unresolved[0]['reason'] == 'all_whitespace_target_UNCHANGED_not_clean'


def test_punctuation_partial_words_and_internal_spaces_are_not_guessed():
    p = row('До: ложное   слово, потом верное.', [{'start': 6, 'end': 16, 'text': 'жное   слов', 'type': 'number'}])
    fixed, log, _ = q.repair_supplied(p)
    assert fixed == p and not log


def test_R3_exact_typed_duplicates_removed_with_before_after_ledger():
    p = row(); p['spans'] *= 2
    fixed, log, unresolved = q.repair_supplied(p)
    assert len(fixed['spans']) == 1 and fixed['clean'] is False
    assert log[0]['after'] is None and log[0]['reason_codes'] == ['R3_exact_typed_duplicate_removed']
    assert len(p['spans']) == 2 and not unresolved


def test_R3_different_types_and_overlaps_are_not_voted_or_merged():
    p = row(); p['spans'].append(dict(p['spans'][0], type='scope'))
    fixed, log, unresolved = q.repair_supplied(p)
    assert fixed == p and not log
    assert unresolved[0]['reason'] == 'overlap_or_type_conflict_NOT_resolved_by_vote'
    p['clean'] = True
    with pytest.raises(ValueError, match='conflict'): q.repair_supplied(p)


@pytest.fixture(scope='module')
def worlds(): return generate(400)[0]


def test_R4b_all_authored_styles_domains_regimes_entity_narrows_only_false_conjunct(worlds):
    found = set()
    for p in worlds:
        fixed, ledger = q.repair_controlled(p)
        expected_entity = [s for s in p['spans'] if s['type'] == 'entity']
        assert fixed['document_text'] == p['document_text'] and fixed['model_output'] == p['model_output']
        for before, after in zip(p['spans'], fixed['spans']):
            if before['type'] == 'entity':
                first, second = before['text'].split(', а проект ')
                assert after['text'] == first and after['end'] == after['start']+len(first)-1
                assert second in p['document_text']
                assert ', а проект ' not in after['text']
                found.add((p['synthetic_domain'], p['synthetic_style']))
            else: assert q.minimal(before) == q.minimal(after)
        assert bool(ledger) == bool(expected_entity)
        if ledger: assert ledger[0]['reason_codes'] == ['R4b_controlled_entity_false_first_conjunct_only']
        assert q.repair_controlled(fixed) == (fixed, [])
    assert len(found) == 20


def test_R4a_known_world_recovers_missing_extra_wrong_type_and_clean_from_immutable_facts(worlds):
    p = copy.deepcopy(next(p for p in worlds if p['synthetic_regime'] == 'multi_error'))
    expected = q.controlled_world_truth(p)
    p['spans'] = []; p['clean'] = True
    fixed, log = q.repair_controlled(p)
    assert fixed['spans'] == expected and fixed['clean'] is False
    assert 'R4a_registered_closed_world_label_reconstruction' in log[0]['reason_codes']
    clean = copy.deepcopy(next(p for p in worlds if p['synthetic_regime'] == 'clean'))
    clean['spans'] = [p['spans'][0]] if p['spans'] else [{'start': 0, 'end': 0, 'text': clean['model_output'][0], 'type': 'number'}]
    clean['clean'] = False
    assert q.repair_controlled(clean)[0]['spans'] == []


@pytest.mark.parametrize('field,value', [('source_dataset','natural_MT'), ('synthetic_world_id','-2'),
    ('synthetic_domain','unknown'), ('synthetic_style','unknown'), ('synthetic_regime','unknown'),
    ('pair_id','forged'), ('document_text','mutated input'), ('model_output','mutated answer'), ('split','val')])
def test_R4_refuses_unregistered_or_changed_inputs_even_when_offsets_look_valid(worlds, field, value):
    p = dict(worlds[0]); p[field] = value
    with pytest.raises(ValueError): q.repair_controlled(p)


def test_R4_independent_alignment_never_calls_generator_offset_join(worlds, monkeypatch):
    import tools.synthetic_front_v6 as generator
    p = next(p for p in worlds if any(s['type'] == 'entity' for s in p['spans']))
    monkeypatch.setattr(generator, 'join_facts', lambda *a: (_ for _ in ()).throw(AssertionError('shared offset routine used')))
    expected = q.controlled_world_truth(p)
    assert any(s['type'] == 'entity' for s in expected)


def test_all_arm_disagreement_only_queues_never_changes_truth():
    p = row(); original = copy.deepcopy(p)
    pred = {'invented-base': {p['pair_id']: []}, 'invented-curriculum': {p['pair_id']: []}}
    queue = q.review_disagreement([p], pred, tuple(pred))
    assert queue['labels_changed'] == 0 and queue['model_consensus_is_truth'] is False
    assert queue['candidate_counts'] == {'all_arms_miss_existing_label': 1}
    assert queue['records'][0]['action'] == 'review_candidate_only_NO_label_change' and p == original
    clean = row(spans=[])
    positive = {a: {p['pair_id']: [{'start': 0, 'end': 2}]} for a in pred}
    queue = q.review_disagreement([clean], positive, tuple(pred))
    assert queue['candidate_counts'] == {'all_arms_flag_a_clean_pair': 1, 'all_arms_same_unmatched_interval': 1}
    assert clean['spans'] == []


def test_disagreement_rejects_partial_arms_cohorts_and_invalid_predicted_geometry():
    p = row(); preds = {'a': {p['pair_id']: []}}
    with pytest.raises(ValueError): q.review_disagreement([p], preds, ['a','b'])
    with pytest.raises(ValueError): q.review_disagreement([p], {'a': {}}, ['a'])
    with pytest.raises(ValueError): q.review_disagreement([p], {'a': {p['pair_id']: [{'start': -1, 'end': 2}]}}, ['a'])
