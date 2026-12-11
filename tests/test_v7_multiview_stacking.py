# SPDX-License-Identifier: MIT
"""Authored probabilities/rows/fake CI ZIPs only; no campaign or VAL payloads."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np
import pytest

from spanver import v7_multiview_stacking as m, v7_candidate_stacking as single
from tools import v7_wave4_fusion as runner, v7_wave3 as v3, v7_frozen_val as val
from test_v7_wave2 import records_fixture, scores


def excluded_fixture(variant):
    rows, chain, records = records_fixture()
    by_id = {r['pair_id']: r for r in rows}
    fitting = [by_id[pid] for pid in chain['A_fit_ids']]
    views = {view: deepcopy(records) for view in m.VIEWS[variant]}
    for j, own in enumerate(views.values()):
        for record in own:
            for score in record['scores']['encoder'].values():
                score['probabilities'] = [min(.99, max(.01, p + .02*j)) for p in score['probabilities']]
    return fitting, views


@pytest.mark.parametrize('variant,width', [('fusion2', 28), ('fusion4', 44)])
def test_feature_geometry_and_names_keep_lexical_once_without_labels(variant, width):
    fitting, views = excluded_fixture(variant)
    row = fitting[0]; pid = row['pair_id']
    own = {view: next(r for r in records if pid in r['scores']['encoder']) for view, records in views.items()}
    encoders = {view: r['scores']['encoder'][pid] for view, r in own.items()}
    lexical = own['gold-e6-tv0']['native_lexical'][pid]
    features = m.candidate_features(row, encoders, lexical, variant)
    assert features.shape[1] == width == len(m.feature_names(variant))
    np.testing.assert_array_equal(features[:, :8], single.candidate_features(row, encoders['gold-e6-tv0'], lexical)[:, :8])
    np.testing.assert_array_equal(features, m.candidate_features({**row, 'spans': []}, encoders, lexical, variant))
    assert m.PARAMETERS == v3.STRONGER  # New lever is views, not extra GBM capacity.


@pytest.mark.parametrize('variant', ['fusion2', 'fusion4'])
def test_actual_authored_meta_fit_and_portable_application(variant):
    fitting, records = excluded_fixture(variant)
    head, matrix = m.fit_meta(fitting, records, variant)
    assert head['iterations_completed'] == m.PARAMETERS['max_iter']
    assert head['fit_A_pairs'] == len(fitting) and head['new_encoder_fits'] == 0
    assert not head['C_or_T_used_for_fit'] and head['meta_fitted_on_A_inner_OOF_only']
    assert matrix['vectors'].shape[1] == len(head['features'])
    assert matrix['weights'].sum() == pytest.approx(len(fitting))
    encoders = {view: {r['pair_id']: scores(r)[0] for r in fitting} for view in m.VIEWS[variant]}
    lexical = {r['pair_id']: scores(r)[1] for r in fitting}
    emitted = m.apply_meta(fitting, encoders, lexical, head)
    assert set(emitted) == {r['pair_id'] for r in fitting}
    assert all(0 <= p <= 1 for row in emitted.values() for p in row['probabilities'])
    with pytest.raises(ValueError, match='matched multiview'):
        m.apply_meta(fitting, {}, lexical, head)


def test_C_T_or_nonexcluded_A_cannot_fit_fusion():
    fitting, records = excluded_fixture('fusion2')
    with pytest.raises(ValueError, match='complete same A'):
        m.fit_meta(fitting + [{**fitting[0], 'pair_id': 'authored-C'}], records, 'fusion2')
    with pytest.raises(ValueError, match='TRAIN'):
        m.fit_meta([{**fitting[0], 'split': 'val'}], records, 'fusion2')
    bad = deepcopy(records)
    node = bad['gold-e6'][0]['node']; node['fit_gold_ids'].append(node['predict_ids'][0])
    with pytest.raises(ValueError, match='exclude its own targets'):
        m.fit_meta(fitting, bad, 'fusion2')


def test_original_first_and_last_commits_are_read_without_tensor_or_corpus_member(tmp_path, monkeypatch):
    from tools import v7_wave2_handoff_diagnostic as archive_tool
    monkeypatch.setattr(runner, 'OUT', tmp_path)
    fit = {'optimizer_updates': 2, 'complete_schedule': True, 'section_start_batch': 0,
           'committed_counts': {'optimizer_updates': 2}, 'final_model_sha256': 'f'*64,
           'completed_epochs_by_phase': {'authored': 1},
           'provenance': {'run_id': str(runner.PARENT), 'sha': runner.SOURCE_SHAS[runner.PARENT]}}
    fit_raw = (json.dumps(fit) + '\n').encode()
    events = []; parent = '0'*64
    for i in (1, 2):
        event = {'phase': 'batch_committed', 'committed_counts': {'optimizer_updates': i},
                 'increments': {'optimizer_updates': 1}, 'completed_batch': i-1, 'parent_history_sha256': parent}
        parent = v3.digest(event); events.append({**event, 'created_utc': 'authored', 'history_sha256': parent})
    artifact = {'id': 123, 'name': 'v7-wave3-gold-e8-base-0-refit-A', 'digest': 'sha256:' + '0'*64}
    def fake_fetch(spec, directory):
        directory.mkdir(parents=True); path = directory / 'source.zip'
        with zipfile.ZipFile(path, 'w') as packet:
            packet.writestr('fit/fit-journal.jsonl', ''.join(json.dumps(e)+'\n' for e in events))
            packet.writestr('fit/fit.json', fit_raw)
            packet.writestr('base-result.json', json.dumps({'summary': {**fit, 'fit_file_sha256': hashlib.sha256(fit_raw).hexdigest()}}))
            packet.writestr('refit-model.safetensors', b'AUTHORED-NEVER-OPEN')
            packet.writestr('actual-replay-rows.json', b'AUTHORED-NEVER-OPEN')
        return path
    monkeypatch.setattr(archive_tool, 'fetch_archive', fake_fetch)
    original = zipfile.ZipFile.read
    def only_logs(self, name, *args, **kwargs):
        assert name in {'fit/fit-journal.jsonl', 'fit/fit.json', 'base-result.json'}
        return original(self, name, *args, **kwargs)
    monkeypatch.setattr(zipfile.ZipFile, 'read', only_logs)
    evidence = runner.first_last_journal(artifact)
    assert evidence['first_durable_batch_committed']['committed_counts']['optimizer_updates'] == 1
    assert evidence['last_durable_batch_committed']['committed_counts']['optimizer_updates'] == 2
    assert evidence['complete_schedule'] and evidence['committed_log_records'] == 2
    assert not (tmp_path / 'journal-inputs/123').exists()
    events[1]['increments']['optimizer_updates'] = 0
    with pytest.raises(ValueError, match='hash-chained durable journal'):
        runner.first_last_journal(artifact)


def test_actual_authored_outer_runner_calibrates_only_C_and_preserves_controls(tmp_path, monkeypatch):
    from tools.auto_v6_evidence import no_plaintext
    rows, chain, records = records_fixture(); by_id = {r['pair_id']: r for r in rows}
    node = chain['refit_A']; encoded = {}; lexical = {}; native = {}
    for pid in node['predict_ids']:
        encoded[pid], native[pid] = scores(by_id[pid]); lexical[pid] = deepcopy(encoded[pid])
    refit = {'node': node, 'fit_gold_ids': {base: chain['A_fit_ids'] for base in ('encoder', 'lexical', 'idf')},
             'shared_pretrain_gold_labels_used': False, 'scores': {'encoder': encoded, 'lexical': lexical}, 'native_lexical': native}
    def bases(view, outer, directory):
        assert view in m.VIEWS['fusion2'] and outer == 0
        return {'refit-A': deepcopy(refit), **{f'inner-{i}': deepcopy(record) for i, record in enumerate(records)}}
    def load(directory):
        directory.mkdir(); (directory / 'gold-access.jsonl').write_text('{"authored":true}\n')
        return rows, {}
    old = tmp_path / 'authored-control'; old.mkdir()
    (old / 'fold-result.json').write_text(json.dumps({'outer_fold': 0, 'lane': 'gold-e6-tv0', 'all_pass': True,
        'provenance': {'run_id': str(runner.BUDGET_RUN), 'sha': runner.SOURCE_SHAS[runner.BUDGET_RUN]}}))
    (old / 'T-predictions.json').write_text(json.dumps({arm: {pid: [] for pid in chain['outer_target_ids']} for arm in runner.CONTROLS.values()}))
    reports = []
    monkeypatch.setattr(runner, 'OUT', tmp_path)
    monkeypatch.setattr(runner, 'plan_source', lambda: {})
    monkeypatch.setattr(runner, 'base_records', bases)
    monkeypatch.setattr(runner.l, 'load_gold', load)
    monkeypatch.setattr(runner.b, 'download', lambda *a, **kw: old)
    monkeypatch.setattr(runner, 'public', lambda report, name: (no_plaintext(report), reports.append(report)))
    runner.fold('fusion2', 0)
    directory = tmp_path / 'folds/fusion2/0'
    policies = json.loads((directory / 'C-selected-policies.json').read_text())
    assert {policy['calibration_budget'] for policy in policies.values()} == {.35, .38, .40, None}
    assert json.loads((directory / 'calibration/fusion2_native_A_inner_OOF/C-row-order.json').read_text()) == chain['C_calibration_ids']
    predicted = json.loads((directory / 'T-predictions.json').read_text())
    assert set(predicted) == set(runner.specs('fusion2')) | set(runner.CONTROLS)
    assert all(set(p) == set(chain['outer_target_ids']) for p in predicted.values())
    assert reports[-1]['actual_meta_fit']['iterations_completed'] == 240
    assert all(not v['outer_T_or_C_in_base_or_meta_fit'] for v in reports[-1]['graph_validations_by_view'].values())


def test_two_complete5fold_arms_are_ten_jobs_and_VAL_gate_is_unchanged(tmp_path, monkeypatch):
    import yaml
    root = Path(__file__).resolve().parent.parent
    workflow = yaml.safe_load((root / '.github/workflows/v7-wave4-fusion.yml').read_text())
    strategy = workflow['jobs']['outer']['strategy']
    assert strategy['max-parallel'] == 10 and len(strategy['matrix']['variant'])*len(strategy['matrix']['fold']) == 10
    assert 'always()' in workflow['jobs']['VAL']['if'] and "VAL_authorized == 'true'" in workflow['jobs']['VAL']['if']
    commands = '\n'.join(step.get('run', '') for job in workflow['jobs'].values() for step in job['steps'])
    assert 'pytest' not in commands and '--stage base' not in commands and '--stage pretrain' not in commands
    freeze = {'complete_wave3': True, 'VAL_authorized': False,
        'winner': {'SpanF1': .372, 'tokenFPR': .3, 'specification': {'objective': 'fpr_budget'}}, 'held_authorized': False}
    (tmp_path / 'VAL-freeze.json').write_text(json.dumps(freeze))
    names = []
    def download(name, directory, **kwargs):
        names.append(name); return tmp_path
    monkeypatch.setattr(runner.b, 'download', download)
    with pytest.raises(ValueError, match='VAL remains closed'):
        val.frozen('wave4-fusion')
    assert names == ['v7-wave4-fusion-VAL-freeze']


@pytest.mark.parametrize('changed', [[], ['CPU']])
def test_added_phase_reuses_frozen_runtime_history_bridge_not_false_direct_equality(changed):
    prefix = {'checkpoint_manifest_sha256': 'a'*64, 'last_durable_batch_committed': {'history_sha256': 'b'*64},
              'committed_log_records': 1251}
    handoff = {'schema': 'v7-explicit-stateful-runtime-handoff-v1', 'parent_manifest_sha256': 'a'*64,
        'parent_history_sha256': 'b'*64, 'child_signature_sha256': 'c'*64, 'restored_next_batch': 1251,
        'changed_runtime_fields': changed, 'explicit_source_only_transition': None,
        'all_numerical_state_unchanged': True, 'handoff_has_no_optimizer_step': True,
        'stateful_continuation_NOT_optimizer_restart': True}
    child = v3.digest(['v7-explicit-stateful-runtime-handoff-v1', 'a'*64, 'b'*64, 'c'*64, 1251]) if changed else 'b'*64
    handoff['child_history_sha256'] = child
    final = {'cross_job_continuations': [handoff], 'optimizer_updates': 2502, 'complete_schedule': True,
             'committed_log_records': 1251, 'first_durable_batch_committed': {'parent_history_sha256': child}}
    assert runner.validate_added_phase(prefix, final) == handoff
    assert (child != prefix['last_durable_batch_committed']['history_sha256']) == bool(changed)
    final['first_durable_batch_committed']['parent_history_sha256'] = 'd'*64
    with pytest.raises(ValueError, match='original stateful runtime-adapter bridge'):
        runner.validate_added_phase(prefix, final)
