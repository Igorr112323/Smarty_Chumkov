# SPDX-License-Identifier: MIT
"""Authored counts/strings/temp artifacts only. No campaign data/model/VAL IO.

Local regression tests, not another scientific verification/auxiliary launch.
The three C budgets never become a T-based threshold-budget search.
"""
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest

from spanver import v7_budget_selection as s
from spanver.v7_decoding import BASE_DECODER, word_offsets
from tools import v7_wave3 as v3, v7_wave3_budget40 as b, v7_wave4 as v4, v7_frozen_val as val
from tools.protocol_common import write_json
from tools.v7_learning_recipes import recipe_for, SEED


def primary_spec():
    return {'source': 'stack_token_inner_OOF', 'objective': 'fpr_budget', 'geometry': 'token',
            'eligible_for_final_ensemble': True, 'calibration_budget': .40}


def point(f1=.39, fpr=.39, **spec):
    return {'SpanF1': f1, 'tokenFPR': fpr, 'specification': {**primary_spec(), **spec},
            'metrics': {'span_level': {'tp': 4, 'fp': 7, 'fn': 8}}}


def test_three_budget_names_are_distinct_and_unrestricted_is_never_tripled():
    specs = s.expand_specs({'a': primary_spec(), 'u': {**primary_spec(), 'objective': 'max_span_f1'}})
    assert set(specs) == {'a__C0_35', 'a__C0_38', 'a', 'u'}
    assert {p['calibration_budget'] for p in specs.values()} == {.35, .38, .40, None}
    assert specs['a']['selection_role'] == 'primary'
    assert specs['a__C0_38']['selection_role'] == 'budget_sensitivity_only'
    assert specs['u']['selection_role'] == 'unrestricted_diagnostic'


@pytest.mark.parametrize('budget,expected', [(.35, 0), (.38, 1), (.40, 2), (None, 3)])
def test_C_counts_axis_and_actual_budget_limits(budget, expected):
    candidates = [{'threshold': t, 'decoder': dict(BASE_DECODER)} for t in (.9, .8, .7, .6, None)]
    totals = np.asarray([[2, 0, 8, 5, 35, 0, 65], [3, 0, 7, 5, 38, 0, 62],
                         [4, 0, 6, 5, 40, 0, 60], [10, 0, 0, 5, 41, 0, 59], [0, 0, 10, 0, 0, 5, 100]])
    policy = s.select_policy(candidates, totals, geometry='token', budget=budget)
    assert policy['grid_index'] == expected
    assert policy['calibration_budget'] == budget
    assert not policy['target_labels_used_for_policy']


def test_safety38_is_only_an_F1_tie_preference_not_a_hard_cap():
    candidates = [{'threshold': t, 'decoder': dict(BASE_DECODER)} for t in (.6, .7, None)]
    equal = np.asarray([[5, 5, 5, 0, 39, 0, 61], [5, 5, 5, 0, 38, 0, 62], [0, 0, 10, 0, 0, 0, 100]])
    assert s.select_policy(candidates, equal, geometry='token')['grid_index'] == 1
    equal[0, 0] += 1
    assert s.select_policy(candidates, equal, geometry='token')['grid_index'] == 0


def test_T_cannot_choose_smaller_C_budget_as_fallback_or_unrestricted_winner():
    report = {'lane': 'authored', 'complete_five_fold_OOF': True, 'arms': {
        'primary': point(.39), 'sensitivity': point(.9, calibration_budget=.38),
        'overshoot': point(.95, .41), 'unrestricted': point(.99, .3, objective='max_span_f1'),
        'DL_control': point(.98, .3, eligible_for_final_ensemble=False)}}
    assert [x['arm'] for x in s.bounded_candidates([report])] == ['primary']
    report['complete_five_fold_OOF'] = False
    assert s.bounded_candidates([report]) == []
    report['complete_five_fold_OOF'] = True; report['control_only'] = True
    assert s.bounded_candidates([report]) == []


@pytest.mark.parametrize('f1,branch,authorized', [
    (.371999, 'analysis_below_0_372', False), (.372, 'combine_0_372_through_0_40', False),
    (.40, 'combine_0_372_through_0_40', True), (.400001, 'scale_above_0_40', True)])
def test_exact_branch_boundaries_and_strict_VAL(f1, branch, authorized):
    outcome = s.next_wave(point(f1, .40), complete=True)
    assert outcome['branch'] == branch and outcome['VAL_authorized'] is authorized
    assert outcome['wave4_training'] is (f1 >= .372)
    assert not s.next_wave(point(f1, .40), complete=False)['wave4_training']
    assert not s.next_wave(point(f1, .400001), complete=True)['VAL_authorized']
    assert not s.next_wave(point(f1, .400001), complete=True)['wave4_training']


def authored(pid):
    answer = 'Верная опора. Ошибка в длинной проверяемой части ответа.'
    start = answer.index('Ошибка')
    return {'pair_id': pid, 'doc_id': pid + '-doc', 'split': 'train',
            'document_text': 'Независимый авторский контекст ' + pid, 'model_output': answer,
            'spans': [{'start': start, 'end': len(answer)-1, 'text': answer[start:], 'type': 'unsupported_addition'}]}


def test_real_token_and_native_cache_schemas_reselect_without_any_refit(tmp_path, monkeypatch):
    from spanver.claims import candidate_spans
    A, C, T = [authored(pid) for pid in ('authored-A', 'authored-C', 'authored-T')]
    answer = C['model_output']; start = answer.index('Ошибка')
    encoder = {r['pair_id']: {'offsets': list(word_offsets(answer)), 'probabilities': [
        .1 if a < start else .8 for a, z in word_offsets(answer)]} for r in (C, T)}
    candidates = [[a, z] for a, z, _ in candidate_spans(answer)]
    native = {r['pair_id']: {'coordinates': candidates, 'probabilities': [
        .8 if z >= start else .1 for a, z in candidates]} for r in (C, T)}
    monkeypatch.setattr(v3, 'STRONG', True)
    sources = {spec['source']: encoder if spec['geometry'] == 'token' else native for spec in v3.specs().values()}
    baseline, _ = v3.calibrate([A], [C], [T], sources, encoder, tmp_path)
    assert len(baseline) == 40
    specs, policies, predictions, receipts = b.reselect_frozen(tmp_path, [T], sources, v3.specs(), ['authored-C'])
    assert len(specs) == len(policies) == len(predictions) == 80
    assert all(p['policy']['calibration_budget'] == .40 for p in baseline.values() if p['specification']['objective'] == 'fpr_budget')
    assert all(not p['target_labels_used_for_policy'] for p in policies.values())
    assert {name.rsplit('-', 1)[-1] for item in receipts.values() for name in item} >= {'counts.npz', 'grid.json'}
    mutated = {**T, 'spans': []}
    # Target labels do not affect either cached-C policy or the emitted prediction.
    again = b.reselect_frozen(tmp_path, [mutated], sources, v3.specs(), ['authored-C'])
    assert again[1] == policies and again[2] == predictions
    with pytest.raises(ValueError, match='exactly this excluded C'):
        b.reselect_frozen(tmp_path, [T], sources, v3.specs(), ['authored-T'])


def test_existing_bootstrap_parity_and_raw_matrices_are_preserved(tmp_path):
    rows = [authored(f'authored-{i}') for i in range(2)]
    predictions = {'authored': {r['pair_id']: deepcopy(r['spans']) for r in rows}}
    points = b.measure(rows, predictions, {'authored': primary_spec()}, tmp_path, bootstrap=True)
    assert points['authored']['SpanF1'] == 1 and points['authored']['tokenFPR'] == 0
    assert 'conditional_CI95' in points['authored']
    with np.load(tmp_path / 'seven-counts.npz', allow_pickle=False) as packet:
        assert packet['authored'].shape == (2, 7)
    with np.load(tmp_path / 'bootstrap-weights.npz', allow_pickle=False) as packet:
        assert packet['weights'].shape == (20000, 2)


def original_plan():
    return {'lanes': {'gold-e8': {'recipe': recipe_for('wave2-ce-w2-e6-goldstyle')}},
            'shared_recipe': recipe_for('wave2-shared-20k-ce2')}


@pytest.mark.parametrize('f1,combine', [(.372, True), (.40, True), (.400001, False)])
def test_wave4_plans_keep_attribution_and_one_global3epoch_stream(f1, combine):
    best = {'lane': 'gold-e8', 'arm': 'stack', **point(f1)}
    result = {'next_wave': s.next_wave(best, complete=True), 'best_bounded_arm': best,
              'depth_comparison': {'worse': True}}
    plan = b.wave4_plan(result, original_plan())
    assert plan['full_pretrain_schedule']['updates'] == 7506
    assert plan['full_pretrain_schedule']['presentations'] == 60048
    assert not plan['full_pretrain_schedule']['optimizer_restart_after_epoch2']
    assert plan['shared_recipe']['synthetic_epochs'] == plan['recipe']['synthetic_epochs'] == 3
    if combine:
        assert plan['recipe']['gold_replay_epochs'] == 10
        assert plan['TV0_replay'] and plan['primary_source'] == 'stack_native_stronger_inner_OOF'
        assert plan['primary_decoder_family'] == 'clause_scale_merge'
    else:
        assert plan['primary_source'] == best['specification']['source']
        assert plan['full3_reason'] == '2plus1_worse_than_matched2epoch_parent'
    assert plan['VAL_does_not_select_wave4_recipe'] and not plan['held_opened']


def test_full_schedule_has_no_epoch2_reset_or_dropped_rows():
    from spanver.v7_fit_engine import build_schedule
    phases = [{'phase': 'synthetic', 'epochs': 3, 'members': [
        {'pair_id': f'authored-{i}', 'source': 'synthetic', 'weight': 1.} for i in range(20016)]}]
    batches, schedule = build_schedule(phases, effective_batch_size=8, seed=SEED)
    assert len(batches) == 7506 and schedule['total_pair_presentations'] == 60048
    assert [batches[i].epoch for i in (0, 2502, 5004, 7505)] == [0, 1, 2, 2]
    assert schedule['phases'][0]['epochs'] == 3 and len(schedule['phases']) == 1


@pytest.mark.parametrize('f1,fpr,complete', [(.372, .3, True), (.9, .400001, True), (.9, .3, False)])
def test_VAL_gate_denies_before_payload_or_model_read(tmp_path, monkeypatch, f1, fpr, complete):
    freeze = {'complete_wave3': complete, 'VAL_authorized': f1 > .372 and fpr <= .40,
              'winner': point(f1, fpr), 'held_authorized': False}
    write_json(tmp_path / 'VAL-freeze.json', freeze)
    monkeypatch.setattr(b, 'download', lambda *args, **kwargs: tmp_path)
    monkeypatch.setattr(val, 'val_rows', lambda *args: pytest.fail('VAL payload opened before strict gate'))
    monkeypatch.setattr(val.l, 'provision_small', lambda: pytest.fail('model opened before strict gate'))
    with pytest.raises(ValueError, match='VAL remains closed'):
        val.frozen('wave3')


def test_frozen_VAL_model_paths_match_existing_writers(tmp_path, monkeypatch):
    calls = []
    def download(name, directory, *, run=None):
        calls.append((name, run)); return Path(directory)
    monkeypatch.setattr(b, 'download', download)
    freeze = {'source_run_id': b.SOURCE_RUN, 'winner': {'lane': 'gold-e6', **point()}}
    base, meta, head = val.model_sources('wave3', freeze, 1, tmp_path)
    assert calls[0] == ('v7-wave2-wave2-ce-w2-e6-goldstyle-outer-1', v3.WAVE2_RUN)
    assert base.name == 'refit-A' and head == 'token-meta-head.json'
    freeze['winner']['specification']['source'] = 'stack_native_inner_OOF_GBM'
    assert val.model_sources('wave3', freeze, 0, tmp_path)[2] == 'stack_native_inner_OOF_GBM-meta-head.json'
    freeze['winner']['lane'] = 'gold-e10'
    assert val.model_sources('wave3', freeze, 0, tmp_path)[2] == 'stack_native_inner_OOF_GBM-head.json'
    freeze['winner']['specification']['source'] = 'stack_native_stronger_inner_OOF'
    assert val.model_sources('wave3', freeze, 0, tmp_path)[2] == 'stronger-native-head.json'
    assert val.model_sources('wave4', freeze, 0, tmp_path)[2] == 'stack_native_stronger_inner_OOF-head.json'
    assert val.route({'document_text': 'Авторский документ', 'spans': []}) == val.route({
        'document_text': 'Авторский документ', 'spans': [{'ignored': 'label'}]})


def test_actual_durable_first_committed_record_is_published(tmp_path, monkeypatch):
    event = {'phase': 'batch_committed', 'completed_batch': 0, 'committed_counts': {'optimizer_updates': 1}}
    journal = tmp_path / 'authored-fit-journal.jsonl'
    journal.write_text(json.dumps(event) + '\n')
    emitted = []
    monkeypatch.setattr(v4, 'public', lambda report, name: emitted.append(report))
    v4.progress('authored-base', journal=journal)({'optimizer_updates': 1, 'section_start_batch': 0})
    assert emitted[0]['first_new_durable_batch_committed'] == event
    assert emitted[0]['fit_journal_sha256_at_witness']


def test_scientific_workflow_has_no_auxiliary_code_gate_or_training_rerun():
    import yaml
    root = Path(__file__).resolve().parent.parent
    document = yaml.safe_load((root / '.github/workflows/v7-wave3-budget40.yml').read_text())
    jobs = document['jobs']
    assert jobs['calibrate']['strategy']['max-parallel'] == jobs['wave4_base']['strategy']['max-parallel'] == 10
    commands = '\n'.join(step.get('run', '') for job in jobs.values() for step in job['steps'])
    assert 'pytest' not in commands and 'sleep ' not in commands and 'watch' not in commands
    assert 'v7_wave3.py --stage base' not in commands
    assert 'v7_wave3.py --stage pretrain' not in commands
    assert jobs['wave4_shared_0']['if'] == "always() && needs.bounded_OOF.result == 'success' && needs.bounded_OOF.outputs.wave4_training == 'true'"
    assert jobs['wave4_VAL']['if'].startswith('always() &&')  # A legitimately skipped wave3 VAL must not poison this branch.
    assert 'wave3_VAL_result' in jobs['wave4_base']['needs']  # Keep concurrent work<=10, irrespective of VAL outcome.
    launcher = yaml.safe_load((root / '.github/workflows/v7-pilot-log-diagnostic.yml').read_text())
    assert 'wave3-budget40' in launcher['concurrency']['group']
    assert launcher['concurrency']['cancel-in-progress'] is False


@pytest.mark.parametrize('wrong_sha', [False, True])
def test_VAL_reader_opens_only_approved_VAL_member_on_authored_zip(tmp_path, monkeypatch, wrong_sha):
    import hashlib
    import io
    import zipfile
    rows = [{**authored(f'authored-VAL-{i}'), 'split': 'val'} for i in range(150)]
    for row in rows[49:]:
        row['spans'] = []
    raw = b''.join((json.dumps(r, ensure_ascii=False) + '\n').encode('utf-8') for r in rows)
    approval = {'run_id': 1, 'artifact_id': 2, 'head_sha': '3'*40,
                'outputs_sha256': {'val.jsonl': '0'*64 if wrong_sha else hashlib.sha256(raw).hexdigest()}}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as packet:
        packet.writestr('registry/val.jsonl', raw)
        packet.writestr('registry/held.jsonl', b'AUTHORED-NEVER-OPEN')
        packet.writestr('registry/train.jsonl', b'AUTHORED-NEVER-OPEN')
    def transport(args, *, stdout, check):
        assert 'actions/artifacts/2/zip' in args[-1]
        stdout.write(stream.getvalue())
    def metadata(endpoint):
        return {'conclusion': 'success', 'head_sha': '3'*40} if endpoint == 'actions/runs/1' else {
            'expired': False, 'workflow_run': {'id': 1}}
    opened = []; original_open = zipfile.ZipFile.open
    def only_VAL_member(self, name, *args, **kwargs):
        member = name.filename if isinstance(name, zipfile.ZipInfo) else name
        opened.append(member)
        assert member == 'registry/val.jsonl', 'sibling/held payload reader invoked'
        return original_open(self, name, *args, **kwargs)
    monkeypatch.setattr(val, 'require_acceptance', lambda reason: None)
    monkeypatch.setattr(val.l, 'read', lambda path: approval)
    monkeypatch.setattr(val.l, 'gh', metadata)
    monkeypatch.setattr(val.subprocess, 'run', transport)
    monkeypatch.setattr(zipfile.ZipFile, 'open', only_VAL_member)
    if wrong_sha:
        with pytest.raises(ValueError, match='unchanged VAL bytes'):
            val.val_rows(tmp_path, '4'*64)
    else:
        loaded = val.val_rows(tmp_path, '4'*64)
        assert len(loaded) == 150 and sum(len(r['spans']) for r in loaded) == 49
    assert opened == ['registry/val.jsonl']
