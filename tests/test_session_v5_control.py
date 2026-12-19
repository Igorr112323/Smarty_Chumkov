"""Authored post-freeze guard mechanics; never imports/reads blind fixtures."""
import json
import math
from pathlib import Path
import pytest
from tools import control_session_v5 as control


def test_payload_checks_are_general_coordinate_probability_type_constraints():
    result = {'spans': [{'start': 0, 'end': 2, 'risk': .7, 'confidence': .6, 'type': 'number'}], 'ai_share': .4}
    assert control.validate_payload(result, 'abc') is result
    for key, bad in (('start', True), ('end', 3), ('risk', math.nan), ('confidence', -1.), ('type', 'invented')):
        damaged = dict(result, spans=[dict(result['spans'][0], **{key: bad})])
        with pytest.raises(ValueError): control.validate_payload(damaged, 'abc')


@pytest.mark.parametrize('path', ['../escape', '/tmp/escape', 'a/../../escape', 'a\\escape', '', 1])
def test_artifact_head_and_weights_cannot_escape_download_folder(tmp_path, path):
    with pytest.raises(ValueError): control.artifact_path(tmp_path, path)


def test_artifact_parent_symlink_is_rejected(tmp_path):
    (tmp_path/'actual').mkdir(); (tmp_path/'alias').symlink_to(tmp_path/'actual', target_is_directory=True)
    with pytest.raises(ValueError): control.artifact_path(tmp_path, 'alias/head.json')


def test_existing_candidate_control_attempt_blocks_another_blind_read(monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '2'); monkeypatch.setenv('GITHUB_SHA', 'authored-sha')
    def output(command, **_):
        if '/workflows/train.yml/runs?' in command[-1]:
            return json.dumps({'workflow_runs': [{'id': 1, 'head_sha': 'authored-sha'}, {'id': 2, 'head_sha': 'authored-sha'}]})
        return json.dumps({'jobs': [{'name': 'session-v5-control / control', 'conclusion': 'success'}]})
    monkeypatch.setattr(control.subprocess, 'check_output', output)
    with pytest.raises(ValueError, match='already'): control.refuse_duplicate_control()


def test_only_skipped_control_job_in_an_unrelated_experiment_is_not_a_prior_attempt(monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '2'); monkeypatch.setenv('GITHUB_SHA', 'authored-sha')
    def output(command, **_):
        if '/workflows/train.yml/runs?' in command[-1]:
            return json.dumps({'workflow_runs': [{'id': 1, 'head_sha': 'authored-sha'}, {'id': 2, 'head_sha': 'authored-sha'}]})
        return json.dumps({'jobs': [{'name': 'session-v5-control / control', 'conclusion': 'skipped'}]})
    monkeypatch.setattr(control.subprocess, 'check_output', output)
    control.refuse_duplicate_control()


@pytest.mark.parametrize('context', ['local', 'protected', 'rerun'])
def test_control_refuses_disallowed_context_before_manifest_or_blind_io(monkeypatch, context):
    monkeypatch.setenv('GITHUB_ACTIONS', 'false' if context == 'local' else 'true')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '2' if context == 'rerun' else '1')
    if context == 'protected': monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    else: monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    monkeypatch.setattr(control, 'run', lambda _: pytest.fail('forbidden manifest or blind IO'))
    with pytest.raises(SystemExit) as error:
        control.main(['--freeze', 'unopened', '--artifact-directory', 'unopened', '--artifact-run', 'authored'])
    assert error.value.code == 2


@pytest.fixture
def authored_origin(tmp_path, monkeypatch):
    """Local synthetic receipt, not a downloaded CI artifact or real model."""
    candidate = {'artifact_run': 1, 'artifact_id': 3, 'artifact_name': 'authored',
                 'head_sha256': 'authored-head', 'weights_sha256': 'authored-bundle'}
    receipt = {'provenance': {'run_id': '1', 'sha': 'authored-source'}, 'all_pass': True,
               'blind_read': False, 'held_read': False,
               'bases': {'retained-ensemble': {'variants': {'combined': {
                   'head_sha256': 'authored-head', 'bundle_sha256': 'authored-bundle', 'actual_val_exact': True,
                   'proof': {'feature_byte_exact': True, 'scored_table_byte_exact': True,
                             'every_unique_original_neural_input_present': True}}}}}}
    path = tmp_path/'runtime-repair.json'; path.write_text(json.dumps(receipt))
    freeze = {'candidate': candidate, 'runtime_measurement_source_sha': 'authored-source',
              'runtime_repair_receipt_sha256': control.sha256(path)}
    run = {'id': 1, 'status': 'completed', 'conclusion': 'success', 'head_sha': 'authored-source'}
    artifact = {'id': 3, 'name': 'authored', 'expired': False, 'workflow_run': {'id': 1}}
    def output(command, **_):
        return json.dumps(artifact if '/artifacts/' in command[-1] else run)
    monkeypatch.setattr(control.subprocess, 'check_output', output)
    return freeze, path, receipt, run, artifact


def test_completed_source_receipt_and_every_exactness_guard_are_required(authored_origin):
    freeze, path, _, _, _ = authored_origin
    control.verify_origin(freeze, path.parent)


@pytest.mark.parametrize('damage', ['pending-run', 'failed-run', 'wrong-source', 'wrong-artifact', 'expired',
                                  'artifact-run', 'receipt-sha', 'receipt-blind', 'receipt-held',
                                  'different-head', 'different-bundle', 'approximate-features', 'lost-inputs', 'val-drift'])
def test_origin_refuses_every_prerequisite_drift_without_blind_io(authored_origin, damage):
    freeze, path, receipt, run, artifact = authored_origin
    variant = receipt['bases']['retained-ensemble']['variants']['combined']
    if damage == 'pending-run': run['status'] = 'in_progress'
    elif damage == 'failed-run': run['conclusion'] = 'failure'
    elif damage == 'wrong-source': run['head_sha'] = 'different-source'
    elif damage == 'wrong-artifact': artifact['name'] = 'different-artifact'
    elif damage == 'expired': artifact['expired'] = True
    elif damage == 'artifact-run': artifact['workflow_run']['id'] = 2
    elif damage == 'receipt-sha': freeze['runtime_repair_receipt_sha256'] = 'different-receipt'
    elif damage == 'receipt-blind': receipt['blind_read'] = True
    elif damage == 'receipt-held': receipt['held_read'] = True
    elif damage == 'different-head': variant['head_sha256'] = 'different-head'
    elif damage == 'different-bundle': variant['bundle_sha256'] = 'different-bundle'
    elif damage == 'approximate-features': variant['proof']['feature_byte_exact'] = False
    elif damage == 'lost-inputs': variant['proof']['every_unique_original_neural_input_present'] = False
    elif damage == 'val-drift': variant['actual_val_exact'] = False
    path.write_text(json.dumps(receipt))
    if damage != 'receipt-sha': freeze['runtime_repair_receipt_sha256'] = control.sha256(path)
    with pytest.raises(ValueError): control.verify_origin(freeze, path.parent)


@pytest.fixture
def authored_control(tmp_path, monkeypatch):
    """Whole pipeline with authored dependency stubs; never imports real blind data."""
    from argparse import Namespace
    monkeypatch.setattr(control, 'ROOT', tmp_path)
    (tmp_path/'docs').mkdir(); (tmp_path/'docs/protocol.md').write_text('authored protocol')
    artifact = tmp_path/'artifact'; artifact.mkdir()
    (artifact/'head.json').write_text('{}'); (artifact/'weights').mkdir()
    package = tmp_path/'authored.zip'; package.write_bytes(b'authored package bytes')
    (tmp_path/'package.sha256').write_text(control.sha256(package)+'  authored.zip\n')
    fixture = tmp_path/'tests/fixtures/semantic_acceptance.json'; fixture.parent.mkdir(parents=True)
    fixture.write_text('{"authored": true}')
    freeze = {'schema': control.SCHEMA, 'held_read': False, 'candidate_blind_read': False,
              'runtime_sources_sha256': {'authored.py': 'authored-pin'},
              'protocol_sha256': control.sha256(tmp_path/'docs/protocol.md'),
              'candidate': {'artifact_run': 1, 'head_relative_path': 'head.json', 'head_sha256': control.sha256(artifact/'head.json'),
                            'weights_relative_path': 'weights', 'weights_sha256': 'authored-weights-pin'},
              'training_data_sha256': {'authored': 'data-pin'}, 'expected_val': {'authored-matrix': 1},
              'package_sha256': control.sha256(package), 'semantic_fixture_sha256': control.sha256(fixture)}
    freeze_path = tmp_path/'freeze.json'
    events = []
    def origin(*_): events.append('origin')
    monkeypatch.setattr(control, 'verify_origin', origin)
    monkeypatch.setattr(control, 'runtime_sources', lambda: {'authored.py': 'authored-pin'})
    monkeypatch.setattr(control.model_features, 'weights_sha', lambda _: 'authored-weights-pin')
    def registry(*_, **__):
        events.append('registry')
        return [], [{'model_output': 'Учебный ответ.', 'document_text': 'Учебный документ.'}], {'training_data_sha256': {'authored': 'data-pin'}}
    monkeypatch.setattr(control, 'load_registry', registry)
    def verify(answer, document, weights, head):
        assert weights == artifact/'weights' and head == artifact/'head.json'
        events.append('public-runtime')
        return {'spans': [], 'ai_share': 0.}
    monkeypatch.setattr(control, 'verify_model', verify)
    def metric(pairs, predict):
        for pair in pairs: predict(pair)
        events.append('val-matrices')
        return {'authored-matrix': 1}
    monkeypatch.setattr(control, 'metrics', metric)
    def build(_): events.append('package'); return package
    monkeypatch.setattr(control, 'build', build)
    def offline(*_): events.append('offline'); return {'all_pass': True}
    monkeypatch.setattr(control, 'offline_smoke', offline)
    def duplicate(): events.append('duplicate-guard')
    monkeypatch.setattr(control, 'refuse_duplicate_control', duplicate)
    def semantic(predict, path):
        assert path == fixture
        assert predict('Учебный ответ.', 'Учебный документ.') == {'spans': [], 'ai_share': 0.}
        events.append('semantic-aggregate')
        return {'passed': 32, 'total': 32, 'clean_passed': 8, 'errors_caught': 24,
                'cases': [{'SECRET_AUTHORED_CASE': 'must never be serialized'}]}
    monkeypatch.setattr(control, 'semantic', semantic)
    monkeypatch.setattr(control, 'provenance', lambda: {'scope': 'authored-unit-test'})
    a = Namespace(freeze=str(freeze_path), artifact_directory=str(artifact), artifact_run='1',
                  registry='authored-registry', out=str(tmp_path/'control-out'))
    return a, freeze_path, freeze, events


def test_entire_authored_pipeline_uses_public_runtime_and_serializes_only_aggregate(authored_control, capsys):
    a, path, freeze, events = authored_control; path.write_text(json.dumps(freeze))
    assert control.run(a) == 0
    assert events == ['origin', 'registry', 'public-runtime', 'val-matrices', 'package', 'offline',
                      'duplicate-guard', 'public-runtime', 'semantic-aggregate']
    report = json.loads((path.parent/'control-out/session-v5-control.json').read_text())
    assert report['candidate_blind_read'] is True and report['held_read'] is False
    assert report['all_pass'] is True and 'cases' not in report['semantic']
    assert 'SECRET_AUTHORED_CASE' not in json.dumps(report)+capsys.readouterr().out


@pytest.mark.parametrize('damage', ['runtime', 'protocol', 'artifact-run', 'head', 'bundle', 'registry',
                                  'val', 'package', 'offline', 'duplicate'])
def test_all_preblind_failures_prevent_even_fixture_checksum(authored_control, monkeypatch, damage):
    a, path, freeze, events = authored_control
    if damage == 'runtime': freeze['runtime_sources_sha256'] = {}
    elif damage == 'protocol': freeze['protocol_sha256'] = 'changed-protocol'
    elif damage == 'artifact-run': a.artifact_run = 'different-run'
    elif damage == 'head': freeze['candidate']['head_sha256'] = 'changed-head'
    elif damage == 'bundle': freeze['candidate']['weights_sha256'] = 'changed-bundle'
    elif damage == 'registry': freeze['training_data_sha256'] = {'authored': 'changed-data'}
    elif damage == 'val': freeze['expected_val'] = {'authored-matrix': 2}
    elif damage == 'package': freeze['package_sha256'] = 'changed-package'
    elif damage == 'offline': monkeypatch.setattr(control, 'offline_smoke', lambda *_: {'all_pass': False})
    elif damage == 'duplicate':
        def duplicate(): raise ValueError('authored duplicate')
        monkeypatch.setattr(control, 'refuse_duplicate_control', duplicate)
    path.write_text(json.dumps(freeze))
    original = control.sha256
    def no_blind_sha(file):
        assert Path(file).name != 'semantic_acceptance.json', 'blind fixture touched before all guards'
        return original(file)
    monkeypatch.setattr(control, 'sha256', no_blind_sha)
    with pytest.raises(ValueError): control.run(a)
    assert 'semantic-aggregate' not in events


def test_blind_error_is_aggregate_failure_not_exception_text_or_case_leak(authored_control, monkeypatch, capsys):
    a, path, freeze, _ = authored_control; path.write_text(json.dumps(freeze))
    def fail(*_): raise ValueError('SECRET_AUTHORED_CASE must never reach logs')
    monkeypatch.setattr(control, 'semantic', fail)
    assert control.run(a) == 1
    text = (path.parent/'control-out/session-v5-control.json').read_text()+capsys.readouterr().out
    assert 'SECRET_AUTHORED_CASE' not in text
    report = json.loads((path.parent/'control-out/session-v5-control.json').read_text())
    assert report['candidate_blind_read'] is True and report['all_pass'] is False
    assert report['semantic_schema_or_inference_error_type'] == 'ValueError'
