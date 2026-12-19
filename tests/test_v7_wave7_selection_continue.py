# SPDX-License-Identifier: MIT
"""Authored-only unblock/guard regressions; no native corpus/artifact access."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
import yaml

from tools import v7_wave7_selection_continue as n
from tools.protocol_common import sha256, write_json, provenance

ORIGINAL90 = [
    'tests/test_v7_selection_repair.py', 'tests/test_v7_wave7_selection.py',
    'tests/test_v7_wave7_selection_integration.py', 'tests/test_v7_self_score_qc.py',
    'tests/test_v7_wave7_legal_resources.py', 'tests/test_v7_wave7_input_repairs.py',
]


def plan(): return json.loads((n.ROOT / n.PLAN).read_text())


def test_exactly_two_one_line_fixture_edits_and_no_scientific_change():
    p = plan(); base = n.validate(p)
    assert sha256(n.ROOT / n.BASE_PLAN) == n.BASE_SHA
    assert p['configuration'] == base['configuration']
    assert len(p['inherited_files_sha256']) == 252
    assert set(p['fixture_continuation']['fixture_replacements']) == set(n.EDITS)
    assert all(p[k] == v for k, v in base.items() if k != 'files_sha256')


@pytest.mark.parametrize('inherited_source', ['fe9a5f3b665cd805e4c72913870d09973def1b58', 'a' * 40], ids=['real-inherited-SHA', 'synthetic-inherited-SHA'])
def test_original90_pass_under_both_inherited_source_SHA_modes(tmp_path, inherited_source):
    env = dict(os.environ, SPANVER_SOURCE_SHA=inherited_source, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1',
               TORCHINDUCTOR_COMPILE_THREADS='1', SPANVER_V7_CYCLE='small-ce-001',
               PYTHONPATH=str(n.ROOT / 'tests/isolation') + os.pathsep + str(n.ROOT))
    xml = tmp_path / 'original90.xml'
    command = [sys.executable, '-m', 'pytest', '-q', '-p', 'tools.v7_wave7_selection_test_context',
               *ORIGINAL90, '--basetemp=' + str(tmp_path / 'child'), '--junitxml=' + str(xml)]
    run = subprocess.run(command, cwd=n.ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    cases = list(ET.parse(xml).iter('testcase'))
    assert len(cases) == 90 and not any(c.find(k) is not None for c in cases for k in ('failure', 'error', 'skipped'))


@pytest.mark.parametrize('source', ['b' * 40, 'a' * 40])
def test_authored_context_restores_real_inherited_environment(monkeypatch, source):
    from test_v7_wave7_input_repairs import context
    monkeypatch.setenv('GITHUB_SHA', source); monkeypatch.setenv('SPANVER_SOURCE_SHA', source)
    with monkeypatch.context() as own:
        context(own)
        assert provenance()['sha'] == os.environ['GITHUB_SHA'] == 'a' * 40
    assert os.environ['SPANVER_SOURCE_SHA'] == os.environ['GITHUB_SHA'] == source


def old_packet(tmp_path):
    xml = ET.Element('testsuites'); suite = ET.SubElement(xml, 'testsuite', tests='90', failures='3', errors='0', skipped='0')
    names = sorted(n.FAILED_TESTS)
    for i in range(90):
        case = ET.SubElement(suite, 'testcase', name=names[i] if i < 3 else 'AUTHORED-' + str(i))
        if i < 3: ET.SubElement(case, 'failure', message=n.ERROR)
    path = tmp_path / 'unit.xml'; ET.ElementTree(xml).write(path)
    return path


def test_native_prior_packet_must_prove_no_started_scientific_heads(tmp_path):
    old_packet(tmp_path); result = n.inspect_parent_packet(tmp_path, 0)
    assert result['original_scientific_head_fits_or_updates_to_replay'] == 0
    assert result['fixture_failures'] == 3 and result['all_pass']
    (tmp_path / 'head.json').write_text('{}')
    with pytest.raises(ValueError, match='preserve/adopt'): n.inspect_parent_packet(tmp_path, 0)


@pytest.mark.parametrize('damage', ['unknown_failure', 'missing_case', 'unexpected_error', 'unexpected_skip', 'DTD'])
def test_different_original_failure_or_partial_science_cannot_be_restarted(tmp_path, damage):
    path = old_packet(tmp_path); xml = ET.parse(path); cases = list(xml.iter('testcase'))
    if damage == 'unknown_failure': cases[0].find('failure').set('message', 'AUTHORED different error')
    if damage == 'missing_case': xml.getroot().find('testsuite').remove(cases[-1])
    if damage == 'unexpected_error': ET.SubElement(cases[-1], 'error')
    if damage == 'unexpected_skip': ET.SubElement(cases[-1], 'skipped')
    xml.write(path)
    if damage == 'DTD': path.write_text('<!DOCTYPE AUTHORED>\n' + path.read_text())
    with pytest.raises(ValueError): n.inspect_parent_packet(tmp_path, 0)


def env(monkeypatch):
    values = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_RUN_ATTEMPT': '1',
        'GITHUB_REPOSITORY': n.a.REPOSITORY, 'GITHUB_REF': 'refs/heads/' + n.a.BRANCH, 'GITHUB_RUN_ID': '123',
        'GITHUB_SHA': 'a' * 40, 'SPANVER_SOURCE_SHA': 'a' * 40, 'SPANVER_ACCEPTANCE': '1',
        'SPANVER_WAVE7_SELECTION_CONTINUATION_PLAN_SHA256': sha256(n.ROOT / n.PLAN)}
    for k, v in values.items(): monkeypatch.setenv(k, v)


def api(p):
    e = p['fixture_continuation']
    current = {'id': 123, 'path': n.WORKFLOW, 'display_title': n.TITLE, 'head_sha': 'a' * 40,
               'head_branch': n.a.BRANCH, 'event': 'workflow_dispatch', 'run_attempt': 1}
    artifacts = {x['name']: x for x in [*e['parent_failure_artifacts'].values(), e['parent_input_terminal']]}
    def get(path):
        if path == 'actions/runs/123': return deepcopy(current)
        if '/runs?' in path: return {'total_count': 1, 'workflow_runs': [deepcopy(current)]}
        if path == 'actions/runs/' + str(e['parent_run']['id']): return deepcopy(e['parent_run'])
        if path == 'parent-artifacts': return deepcopy(artifacts)
        raise AssertionError(path)
    return get


def test_new_unique_selection_dispatch_is_not_old_workflow_replay(monkeypatch):
    p = plan(); env(monkeypatch); n.guard(p, api=api(p))


def test_guard_refuses_all_IO_without_context_or_plan_binding(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    forbidden = lambda *_: pytest.fail('API before source guard')
    with pytest.raises(ValueError, match='first-attempt'): n.guard(plan(), api=forbidden)
    env(monkeypatch); monkeypatch.setenv('SPANVER_WAVE7_SELECTION_CONTINUATION_PLAN_SHA256', 'b' * 64)
    with pytest.raises(ValueError, match='plan binding'): n.guard(plan(), api=forbidden)


@pytest.mark.parametrize('damage', ['workflow', 'head', 'attempt', 'duplicate', 'parent', 'completed_original_fold'])
def test_swap_retry_or_already_completed_work_blocks_fits(monkeypatch, damage):
    p = plan(); env(monkeypatch); get = api(p)
    def broken(path):
        result = get(path)
        if path == 'actions/runs/123':
            if damage == 'workflow': result['path'] = n.science.WORKFLOW
            if damage == 'head': result['head_sha'] = 'b' * 40
            if damage == 'attempt': result['run_attempt'] = 2
        if '/runs?' in path and damage == 'duplicate': result['total_count'] = 2; result['workflow_runs'] *= 2
        if path == 'actions/runs/49186112424' and damage == 'parent': result['head_sha'] = 'b' * 40
        if path == 'parent-artifacts' and damage == 'completed_original_fold': result[n.science.fold_name(0)] = {'AUTHORED': True}
        return result
    with pytest.raises(ValueError): n.guard(p, api=broken)


@pytest.mark.parametrize('field', ['configuration', 'primary_C_budget', 'actual_tokenFPR_ceiling', 'saved_mixed_emissions', 'VAL_authorized'])
def test_fixture_authority_cannot_change_science_or_closed_data(field):
    p = plan(); p[field] = {'AUTHORED': 'tamper'}
    with pytest.raises(ValueError, match='scientific descriptor'): n.validate(p)


def test_workflow_starts_five_selection_folds_without_legal_self_dependencies():
    data = yaml.safe_load((n.ROOT / n.WORKFLOW).read_text()); jobs = data['jobs']
    assert set(jobs) == {'registration_only', 'selection_folds', 'selection_collect', 'assemble_selection', 'campaign_terminal'}
    assert 'needs' not in jobs['selection_folds']
    assert jobs['selection_folds']['strategy']['matrix']['outer'] == list(range(5))
    assert jobs['selection_folds']['strategy']['fail-fast'] is False
    assert jobs['selection_collect']['if'].startswith('always()')
    assert jobs['campaign_terminal']['if'].startswith('always()')
    assert data['concurrency']['cancel-in-progress'] is False
    assert jobs['registration_only']['if'] == "github.event_name == 'push'"
    for key, job in jobs.items():
        if key == 'registration_only': continue
        run = [s['run'] for s in job['steps'] if 'run' in s]
        assert '--stage guard' in run[1] and 'pip install' in run[2]
        assert not any(word in '\n'.join(run) for word in ('--stage legal', '--stage self', 'gh run rerun', 'gh workflow run', '--stage val'))
        if key == 'selection_folds': assert '-p tools.v7_wave7_selection_test_context' in run[3]


def test_common_terminal_adopts_null_failures_instead_of_repairing_self_or_legal(tmp_path, monkeypatch):
    from tools import v7_wave6_recovery as recovery
    from test_v7_wave7_selection import points
    p = plan(); env(monkeypatch); monkeypatch.setattr(n, 'OUT', tmp_path)
    parent = tmp_path / 'parent'; parent.mkdir(); selected = tmp_path / 'selection'; selected.mkdir()
    terminal = {'schema': 'v7-wave7-independent-input-amendments-terminal-v1', 'all_pass': True,
        'plan_sha256': n.BASE_SHA, 'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False,
        'branches': {'legal': {'status': 'FAILED', 'failure_kind': 'TECHNICAL_FAIL', 'quality': None},
                     'self_training': {'status': 'FAILED', 'quality': None}}}
    write_json(parent / 'result.json', terminal)
    result = {'provenance': provenance(), 'plan_sha256': sha256(n.ROOT / n.PLAN), 'completed_folds': list(range(5)),
              'arms': points(), **n.science.verdict(points(), complete=True)}
    write_json(selected / 'result.json', result)
    monkeypatch.setattr(n.science.c, 'fetch', lambda *a, **k: tmp_path / 'AUTHORED-transport')
    monkeypatch.setattr(recovery, 'open_registered_parent', lambda *a, **k: parent)
    monkeypatch.setattr(n.science.c, 'artifacts', lambda *_: {n.science.RESULT_NAME: {}})
    monkeypatch.setattr(n.science, 'current', lambda *a, **k: selected)
    monkeypatch.setattr(n.science.c, 'seal', lambda *a, **k: None)
    monkeypatch.setattr(n.science.c, 'publish', lambda *a, **k: None)
    monkeypatch.setattr(n.science, 'retain_access', lambda *_: None)
    actual = n.campaign(p)
    assert actual['selection_complete_FULL5'] and actual['adopted_original_input_terminal'] == terminal
    assert actual['legal_final_TECHNICAL_FAIL_accepted_no_retry'] and not actual['self_retried_or_cancelled']
    assert not actual['VAL_opened'] and not actual['held_opened']
