"""Authored source inventories/bytes only; never real model/corpus IO."""
from copy import deepcopy
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

import pytest
import yaml

from tools import v7_wave5_mechanical_close as c, v7_next_common_wave as t


def test_second_close_workflow_can_only_fit_one_meta_and_never_dispatch_VAL_or_encoders():
    root = Path(__file__).resolve().parent.parent
    workflow = yaml.safe_load((root / c.WORKFLOW).read_text())
    assert list(workflow['jobs']) == ['close']
    commands = '\n'.join(s.get('run', '') for s in workflow['jobs']['close']['steps'])
    assert '--stage prepare' in commands and '--stage fold' in commands and '--stage collect' in commands
    assert not any(s in commands for s in ('base-pretrain', '--lane', '--node', '--stage base', 'v7_frozen_val', 'provision('))
    source = (root / 'tools/v7_wave5_mechanical_close.py').read_text()
    calls = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)]
    actual = [n for n in calls if isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
              and n.func.value.id == 'w' and n.func.attr == 'fold']
    assert len(actual) == 1 and [n.value for n in actual[0].args] == ['base', 4]
    assert 'os.environ[' not in '\n'.join(line for line in source.splitlines() if ' = ' in line and 'os.environ[' in line.split(' = ')[0])


def test_original_execution_and_verification_inventories_are_not_repinned():
    root = Path(__file__).resolve().parent.parent
    old = json.loads((root / 'data/v7_learning_wave5_close_plan.json').read_text())
    assert len(old['files_sha256']) == 146 and len(old['frozen_verification_files_sha256']) == 7
    for name, sha in {**old['files_sha256'], **old['frozen_verification_files_sha256']}.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == sha, name


def test_scope_outside_real_CI_fails_before_any_source_or_task_IO(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(c, 'registration', lambda: {'branch': 'arena/a09b0669-smarty-chumkov'})
    with pytest.raises(ValueError, match='missing-only'):
        c.scope()


def test_existing_new_base4_head_is_not_fitted_again(monkeypatch):
    monkeypatch.setattr(c, 'scope', lambda: {})
    monkeypatch.setenv('GITHUB_RUN_ID', '102')
    monkeypatch.setattr(c, 'immutable_artifacts', lambda _: {'v7-wave5-base-outer-4': {'id': 51}})
    monkeypatch.setattr(c.w, 'fold', lambda *_: pytest.fail('completed meta refitted'))
    with pytest.raises(ValueError, match='already exists'): c.fold()


@pytest.mark.parametrize('role,expected', [('new', 102), ('first', c.SOURCE), ('cached', c.close.CACHED), ('original', c.close.ORIGINAL)])
def test_immutable_priority_chooses_source_not_a_new_fit(monkeypatch, role, expected):
    monkeypatch.setattr(c, 'registration', lambda: {'source_artifacts': {'artifact': {'id': 2}} if role in ('first', 'new') else {}})
    monkeypatch.setattr(c, 'immutable_artifacts', lambda _: {'artifact': {'id': 3}} if role == 'new' else {})
    monkeypatch.setattr(c.close, 'registration', lambda: {'cached_artifacts': {'artifact': {'id': 4}} if role == 'cached' else {}})
    monkeypatch.setattr(c.l, 'read', lambda _: {'parent_artifacts': {'artifact': {'id': 5}}})
    assert c.resolve('artifact', current=102) == (expected, 'artifact')


def test_unknown_input_is_not_permission_to_repeat_training(monkeypatch):
    monkeypatch.setattr(c, 'registration', lambda: {'source_artifacts': {}})
    monkeypatch.setattr(c, 'immutable_artifacts', lambda _: {})
    monkeypatch.setattr(c.close, 'registration', lambda: {'cached_artifacts': {}})
    monkeypatch.setattr(c.l, 'read', lambda _: {'parent_artifacts': {}})
    with pytest.raises(ValueError, match='not permission to refit'): c.resolve('absent', current=102)


def authored_zip():
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, 'w') as z: z.writestr('authored.txt', 'UNIT-ONLY')
    return raw.getvalue()


def artifact(raw):
    return {'id': 51, 'name': 'unit-artifact', 'size_in_bytes': len(raw), 'expired': False,
            'digest': 'sha256:' + hashlib.sha256(raw).hexdigest(),
            'workflow_run': {'id': 101, 'head_sha': 'a' * 40, 'head_branch': 'arena/a09b0669-smarty-chumkov'}}


def test_only_identical_authenticated_download_bytes_can_be_retried(tmp_path, monkeypatch):
    raw = authored_zip(); actual = artifact(raw); calls = []; events = []
    monkeypatch.setattr(t, 'journal', lambda phase, **fields: events.append((phase, fields)))
    def download(argv, *, stdout, check, timeout):
        calls.append(argv)
        if len(calls) == 1:
            stdout.write(b'PARTIAL'); raise subprocess.CalledProcessError(1, argv)
        stdout.write(raw)
    monkeypatch.setattr(t.subprocess, 'run', download)
    path = t.fetch(actual, tmp_path / 'download', run_id=101, source_sha='a' * 40)
    assert (path / 'authored.txt').read_text() == 'UNIT-ONLY'
    assert len(calls) == 2 and calls[0] == calls[1]
    assert events[-1][0] == 'immutable_artifact_transport_failure_before_parse'
    assert not events[-1][1]['scientific_work_repeated']
    assert path.with_name(path.name + '.downloaded-identity.json').exists()
    assert not (path / 'downloaded-identity.json').exists()


def test_download_digest_mismatch_is_not_retried_or_parsed(tmp_path, monkeypatch):
    raw = authored_zip(); calls = []
    monkeypatch.setattr(t, 'journal', lambda *_a, **_k: None)
    def download(argv, *, stdout, **_k): calls.append(argv); stdout.write(b'UNAUTHENTICATED')
    monkeypatch.setattr(t.subprocess, 'run', download)
    with pytest.raises(ValueError, match='ZIP bytes differ'):
        t.fetch(artifact(raw), tmp_path / 'download', run_id=101, source_sha='a' * 40)
    assert len(calls) == 1 and not (tmp_path / 'download').exists()


def test_transport_retries_are_bounded_and_leave_no_parseable_partial(tmp_path, monkeypatch):
    raw = authored_zip(); calls = []
    monkeypatch.setattr(t, 'journal', lambda *_a, **_k: None)
    def download(argv, *, stdout, **_k):
        calls.append(argv); stdout.write(b'PARTIAL'); raise subprocess.CalledProcessError(1, argv)
    monkeypatch.setattr(t.subprocess, 'run', download)
    with pytest.raises(subprocess.CalledProcessError):
        t.fetch(artifact(raw), tmp_path / 'download', run_id=101, source_sha='a' * 40)
    assert len(calls) == 3 and not (tmp_path / 'download').exists()
    assert not (tmp_path / 'download.download.zip').exists()


def test_mechanical_workflow_uses_known_bootstrap_and_explicit_latest_authority():
    from tools.v7_learning_recipes import recipe_for
    root = Path(__file__).resolve().parent.parent
    config = yaml.safe_load((root / c.WORKFLOW).read_text())
    assert config['env']['SPANVER_V7_CYCLE'] == 'small-ce-001'
    assert recipe_for(config['env']['SPANVER_V7_CYCLE'])
    authority = json.loads((root / c.AUTHORIZATION).read_text())
    assert authority['supersedes_previous_two_dispatch_limit_for_mechanical_completion']
    assert not authority['new_experiments_in_closing_dispatches_authorized']
    assert not authority['VAL_authorized'] and not authority['held_authorized']

def test_exact_mechanical_bootstrap_import_is_corpus_free():
    import os, sys
    root = Path(__file__).resolve().parent.parent
    env = {**os.environ, **yaml.safe_load((root / c.WORKFLOW).read_text())['env'],
           'SPANVER_SOURCE_SHA':'a'*40, 'GH_TOKEN':'', 'HF_HUB_OFFLINE':'1', 'TRANSFORMERS_OFFLINE':'1'}
    result = subprocess.run([sys.executable, '-c', 'from tools import v7_wave5_mechanical_close; print("IMPORT_ONLY")'],
        env=env, cwd=root, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'IMPORT_ONLY'
