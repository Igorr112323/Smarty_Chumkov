import copy
import json
from pathlib import Path

import pytest

from tools.prepare_levers_v6 import dual_audit, endpoint_case, repair_endpoint
from tools.span_coordinates import EXCLUSIVE, INCLUSIVE, to_inclusive
from tools.synthetic_front_v6 import DOMAINS, FAMILIES, STYLES, generate


def toy(end, text='ёж', answer='А ёж Б'):
    return {'pair_id': 'authored', 'split': 'train', 'clean': False,
            'document_text': 'Искусственный документ.', 'model_output': answer,
            'spans': [{'start': 2, 'end': end, 'text': text, 'type': 'entity'}]}


@pytest.mark.parametrize('end,case,after', [(3, 'inclusive_exact', 3),
    (4, 'exclusive_only_needs_one_minus_one', 3),
    (2, 'inclusive_truncated_by_one_needs_plus_one', 3)])
def test_coordinate_endpoint_correction_is_uniform_exact_and_idempotent(end, case, after):
    p = toy(end)
    saved = copy.deepcopy(p)
    assert endpoint_case(p['model_output'], p['spans'][0]) == case
    fixed, log = repair_endpoint(p)
    assert p == saved and fixed['spans'][0]['end'] == after
    assert fixed['model_output'][2:after + 1] == p['spans'][0]['text']
    again, changes = repair_endpoint(fixed)
    assert again == fixed and not changes
    assert bool(log) == (case != 'inclusive_exact')
    if log:
        assert len(log[0]['independent_annotation_text_sha256']) == 64
        assert 'text' not in log[0]['before']
        assert not log[0]['semantic_label_changed']


def test_inclusive_last_character_is_not_double_decremented_and_exclusive_stop_is_converted_once():
    answer = '🔬Ёж'
    inclusive = to_inclusive(answer, 1, 2, source_convention=INCLUSIVE, annotated_text='Ёж')
    exclusive = to_inclusive(answer, 1, 3, source_convention=EXCLUSIVE, annotated_text='Ёж')
    assert inclusive == exclusive
    p = toy(2, text='Ёж', answer=answer)
    p['spans'][0]['start'] = 1
    assert repair_endpoint(p) == (p, [])


@pytest.mark.parametrize('text', [None, '', 'другое', 'ЁЖ'])
def test_arithmetic_or_similar_text_is_not_independent_evidence(text):
    p = toy(4, text=text)
    fixed, log = repair_endpoint(p)
    assert fixed == p and not log
    assert endpoint_case(p['model_output'], p['spans'][0]) in {
        'missing_independent_text', 'neither_exact_one_character_convention'}


def test_one_character_exclusive_and_truncated_last_character_bounds():
    p = toy(3, text='ж')
    p['spans'][0]['start'] = 3
    assert endpoint_case(p['model_output'], p['spans'][0]) == 'inclusive_exact'
    p['spans'][0]['end'] = 4
    assert repair_endpoint(p)[0]['spans'][0]['end'] == 3
    p['spans'][0]['start'], p['spans'][0]['end'], p['spans'][0]['text'] = 5, 4, 'Б'
    assert repair_endpoint(p)[0]['spans'][0]['end'] == 5


def test_lineage_audit_does_not_erase_original_fields_or_invent_original_independence():
    p = toy(4)
    p['spans'][0].update(original_start=2, original_end=3, original_text='ёж')
    r = dual_audit([p], 'authored', lineage='independent fixture', minus_one='none yet')
    assert r['actual_slice_evidence'] == {'exclusive_only_needs_one_minus_one': 1}
    assert r['original_pre_C1_supplied_fields'] == {'inclusive_exact': 1}
    assert r['off_by_one_with_independent_supplied_text']


def test_authored_synthesis_has_four_domains_five_styles_all_error_types_and_combinations():
    rows, manifest = generate(400)
    assert len(rows) == 400
    assert set(manifest['domains']) == set(DOMAINS)
    assert set(manifest['styles']) == set(STYLES)
    assert set(manifest['types']) == set(FAMILIES)
    assert manifest['qc']['deduplicated_admission_ok']
    assert not manifest['VAL_or_held_or_model_predictions_read']
    assert all(p['split'] == 'train' and p['synthetic'] and 'NOT human' in p['label_origin'] for p in rows)
    assert all(p['clean'] == (not p['spans']) for p in rows)
    for p in rows:
        assert all(p['model_output'][s['start']:s['end'] + 1] == s['text'] for s in p['spans'])
        assert len(p['spans']) >= 2 if p['synthetic_regime'] == 'multi_error' else True
        if p['synthetic_regime'] == 'clean':
            assert not p['spans']
    assert generate(400) == (rows, manifest)


@pytest.mark.parametrize('size', [0, 3, 5, True, '6000'])
def test_synthetic_size_requires_explicit_integer_quartets(size):
    with pytest.raises(ValueError):
        generate(size)


def test_preparation_closed_receipt_blocks_even_plan_open(tmp_path, monkeypatch):
    import tools.prepare_levers_v6 as prepare
    monkeypatch.setattr(prepare, 'ROOT', tmp_path)
    receipt = tmp_path / 'data/levers_v6_preparation_receipt.json'
    receipt.parent.mkdir(parents=True)
    receipt.symlink_to(tmp_path / 'missing')
    with pytest.raises(ValueError, match='cannot be repeated'):
        prepare.pinned_plan()


@pytest.mark.parametrize('bad', ['local', 'retry', 'acceptance', 'pull_request'])
def test_real_preparation_rejects_unauthorized_context_before_corpus_access(monkeypatch, bad):
    import tools.prepare_levers_v6 as prepare
    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '1')
    monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    if bad == 'local':
        monkeypatch.delenv('GITHUB_ACTIONS')
    elif bad == 'retry':
        monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '2')
    elif bad == 'acceptance':
        monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    else:
        monkeypatch.setenv('GITHUB_EVENT_NAME', 'pull_request')
    monkeypatch.setattr(prepare, 'deny_protected_opens', lambda: pytest.fail('guard must reject first'))
    with pytest.raises(ValueError, match='first-attempt manual CI'):
        prepare.ci_only()
