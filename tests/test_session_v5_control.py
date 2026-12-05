"""Authored post-freeze guard mechanics; never imports/reads blind fixtures."""
import json
import math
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
        if command[1:3] == ['run', 'list']: return json.dumps([{'databaseId': 1}, {'databaseId': 2}])
        return json.dumps({'jobs': [{'name': 'session-v5-control / control', 'conclusion': 'success'}]})
    monkeypatch.setattr(control.subprocess, 'check_output', output)
    with pytest.raises(ValueError, match='already'): control.refuse_duplicate_control()


def test_only_skipped_control_job_in_an_unrelated_experiment_is_not_a_prior_attempt(monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '2'); monkeypatch.setenv('GITHUB_SHA', 'authored-sha')
    def output(command, **_):
        if command[1:3] == ['run', 'list']: return json.dumps([{'databaseId': 1}, {'databaseId': 2}])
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
