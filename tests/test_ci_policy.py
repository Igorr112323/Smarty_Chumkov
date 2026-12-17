"""Authored governance fixtures; no scientific dispatch, corpus or model IO."""
import ast
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import pytest
import yaml

from tools import ci_policy as c

ROOT = Path(__file__).resolve().parent.parent


def workflow():
    return yaml.load((ROOT / '.github/workflows/ci.yml').read_text(), Loader=yaml.BaseLoader)


def fake_registry(tmp_path, data=None):
    data = deepcopy(data or c.load_registry())
    for row in data['tests']:
        path = tmp_path / row['path']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# invented registry fixture, no real test execution\n')
    c.write_json(tmp_path / c.REGISTRY, data)
    return data


def xml(tmp_path, states, **declared):
    path = tmp_path / 'authored.xml'
    root = ET.Element('testsuites')
    totals = {'tests': len(states), 'failures': states.count('failure'),
              'errors': states.count('error'), 'skipped': states.count('skipped')}
    suite = ET.SubElement(root, 'testsuite', **{k: str(v) for k, v in {**totals, **declared}.items()})
    for i, state in enumerate(states):
        case = ET.SubElement(suite, 'testcase', name=f'authored-{i}')
        if state:
            ET.SubElement(case, state)
    ET.ElementTree(root).write(path)
    return path


def test_original202_and_new_tests_have_exhaustive_single_primary_whole_file_owners():
    data = c.load_registry()
    old = [row for row in data['tests'] if row['baseline_202']]
    assert len(old) == 202 and data['unresolved'] == []
    assert Counter(row['class'] for row in old) == {'A': 157, 'B': 12, 'C': 6, 'D': 27}
    assert Counter(row['environment'] for row in old if row['class'] == 'A') == {'clean': 123, 'full': 34}
    for row in data['tests']:
        owner = data['owners'][row['primary_owner']]
        assert row['path'] in owner['files']
        if owner.get('type') == 'sealed-evidence':
            assert owner['pytest_argv'] == [] and owner['guard_command'] == 'v6-sealed-evidence'
        else:
            assert row['path'] in owner['pytest_argv']
        assert not any('::' in arg for arg in owner['pytest_argv'])
        assert owner['environment'] and owner['reason']
    assert 'tests/test_semantic_acceptance.py' not in c.selected_files(data, 'full')
    assert 'tests/test_new_human_v6_browser.py' not in c.selected_files(data, 'clean')


def test_unknown_new_test_is_fatal_before_collection(tmp_path):
    fake_registry(tmp_path)
    (tmp_path / 'tests/test_unowned_authored.py').write_text('def test_invented(): pass\n')
    with pytest.raises(ValueError, match='every discovered'):
        c.load_registry(tmp_path)


@pytest.mark.parametrize('fault', ['duplicate', 'unresolved', 'helper-owner', 'directory', 'deselect'])
def test_registry_cannot_hide_unknown_or_unowned_tests(tmp_path, fault):
    data = fake_registry(tmp_path)
    if fault == 'duplicate':
        data['tests'].append(deepcopy(data['tests'][0]))
    elif fault == 'unresolved':
        data['unresolved'] = ['AUTHORED-unresolved']
    elif fault == 'helper-owner':
        data['owners'][data['tests'][0]['primary_owner']]['files'].remove(data['tests'][0]['path'])
    elif fault == 'directory':
        data['tests'][0]['path'] = 'tests/'
    else:
        data['owners'][data['tests'][0]['primary_owner']]['pytest_argv'] += ['--deselect=tests/never.py::x']
    c.write_json(tmp_path / c.REGISTRY, data)
    with pytest.raises(ValueError):
        c.load_registry(tmp_path)


def test_clean_and_full_are_precollection_file_lists_with_real_transitive_dependency_split():
    data = c.load_registry()
    clean, full = map(set, (c.selected_files(data, 'clean'), c.selected_files(data, 'full')))
    assert clean < full
    assert {'tests/test_v7_inputs.py', 'tests/test_v7_train_inputs.py', 'tests/test_ci_policy.py'} <= clean
    assert {'tests/test_exact_runtime_accelerators.py', 'tests/test_fast_features.py',
            'tests/test_v7_diagnostics.py'} <= full - clean
    assert 'tests/test_v7_checkpoint.py' not in full
    checkpoint = next(row for row in data['tests'] if row['path'] == 'tests/test_v7_checkpoint.py')
    assert checkpoint['primary_owner'] == 'v7-training-current'  # Actual Torch2.6 MIL API dependency.
    # exact_runtime has no direct import torch; it calls a torch-dependent
    # helper in test_fast_features. Never classify by filename/direct import.
    assert 'tests/test_exact_runtime_accelerators.py' not in clean
    modern = set(data['profiles']['v7-modern-current']['files'])
    assert not (modern & full)
    assert 'tests/test_v7_wave5_boundary.py' in modern  # Torch 2.6 autocast API.
    assert not any('v7_' in line for line in (ROOT / 'requirements-ci-product.txt').read_text().splitlines())


@pytest.mark.parametrize('bad_profile', ['missing', 'glob', 'node', 'omit', 'duplicate'])
def test_selector_rejects_globs_nodes_deduplication_and_silent_omission(bad_profile):
    data = deepcopy(c.load_registry())
    if bad_profile == 'missing':
        with pytest.raises(ValueError, match='unknown CI profile'):
            c.selected_files(data, 'not-registered')
        return
    values = data['profiles']['clean']['files']
    if bad_profile == 'glob': values[0] = 'tests/test_*.py'
    elif bad_profile == 'node': values[0] += '::test_authored'
    elif bad_profile == 'omit': values.pop()
    else: values.append(values[0])
    with pytest.raises(ValueError):
        c.selected_files(data, 'clean')


def test_selection_emits_readable_exact_files_before_importing_pytest(tmp_path):
    data = c.load_registry()
    result = c.record_selection(data, 'clean', tmp_path / 'selection.json', root=ROOT)
    assert result['selected_file_count'] == len(result['selected_files'])
    assert result['selected_file_sha256'] == {p: c.file_sha(ROOT / p) for p in result['selected_files']}
    assert result['selection_phase'].startswith('before pytest') and not result['deselection_authorized']
    assert not any(arg in {'-k', '-m', '--ignore'} for arg in result['pytest_argv'])


def test_actual_junit_counters_and_collection_agree(tmp_path):
    path = xml(tmp_path, ['', '', ''])
    assert c.validate_results(path, expected_tests=3,
                             collection={'collected': 3, 'deselected': 0, 'collection_errors': 0}) == {
        'tests': 3, 'passed': 3, 'failures': 0, 'errors': 0, 'skipped': 0}
    with pytest.raises(ValueError, match='expected 180'):
        c.validate_results(path, expected_tests=180)
    with pytest.raises(ValueError, match='collected count'):
        c.validate_results(path, collection={'collected': 4, 'deselected': 0, 'collection_errors': 0})


@pytest.mark.parametrize('state', ['failure', 'error', 'skipped'])
def test_fail_error_or_skip_is_never_green(tmp_path, state):
    with pytest.raises(ValueError, match='not a green'):
        c.validate_results(xml(tmp_path, ['', state]))


@pytest.mark.parametrize('mode', ['missing', 'empty', 'declared-totals', 'deselected', 'collection-error'])
def test_missing_junit_false_zero_and_collection_failures_are_fail_closed(tmp_path, mode):
    path = tmp_path / 'authored.xml'
    if mode == 'empty': xml(tmp_path, [])
    elif mode == 'declared-totals': xml(tmp_path, [''], tests=180)
    elif mode in {'deselected', 'collection-error'}: xml(tmp_path, [''])
    collection = {'collected': 1, 'deselected': int(mode == 'deselected'),
                  'collection_errors': int(mode == 'collection-error')}
    with pytest.raises(ValueError):
        c.validate_results(path, collection=collection)



def test_only_the_four_recorded_strict_xfails_are_accepted(tmp_path):
    path = tmp_path / 'xfails.xml'
    root = ET.Element('testsuite', tests='4', failures='0', errors='0', skipped='4')
    for node in sorted(c.P28_XFAILS):
        cls, name = node.rsplit('.', 1)
        case = ET.SubElement(root, 'testcase', classname=cls, name=name)
        ET.SubElement(case, 'skipped', type='pytest.xfail', message='P28-CLOSE quarantine: authored fixture')
    ET.ElementTree(root).write(path)
    got = c.validate_results(path, allow_p28_xfails=True)
    assert got == {'tests': 4, 'passed': 0, 'failures': 0, 'errors': 0, 'skipped': 0, 'xfailed': 4}
    with pytest.raises(ValueError, match='not a green'):
        c.validate_results(path)  # ordinary profiles remain fail-closed
    root.find('testcase/skipped').set('type', 'pytest.skip')
    ET.ElementTree(root).write(path)
    with pytest.raises(ValueError, match='unexpected skip'):
        c.validate_results(path, allow_p28_xfails=True)


def test_training_five_and_thirteen_are_a_whole_file_partition_not_skips():
    data = c.load_registry()
    current = data['profiles']['v7-training-current']
    historical = data['profiles']['v7-training-historical']
    controller = 'tests/test_v7_training_infrastructure.py'
    assert len(current['files']) == 5 and len(historical['files']) == 6
    assert set(current['files']) | {controller} == set(historical['files'])
    assert not (set(current['files']) & {controller})
    assert 'tests/test_v7_streaming_mil.py' in current['files']
    assert current['expected_tests'] == 167 and historical['expected_tests'] == 180
    tree = ast.parse((ROOT / controller).read_text())
    per_function = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            cases = 1
            for deco in node.decorator_list:
                if isinstance(deco, ast.Call) and isinstance(deco.func, ast.Attribute) and deco.func.attr == 'parametrize':
                    values = deco.args[1]
                    cases *= len(values.elts) if isinstance(values, (ast.List, ast.Tuple)) else len(ast.literal_eval(values))
            per_function.append(cases)
    assert per_function == [1, 7, 1, 3, 1] and sum(per_function) + current['expected_tests'] == 180
    entry = ast.get_source_segment((ROOT / 'tools/ci_policy.py').read_text(), next(
        n for n in ast.parse((ROOT / 'tools/ci_policy.py').read_text()).body
        if isinstance(n, ast.FunctionDef) and n.name == '_training_entry'))
    assert 'm.load_plan()' in entry and 'm.install_io_guard(root=root)' in entry
    assert 'context(' not in entry and '.guard(' not in entry and 'publish(' not in entry


def test_historical_jobs_have_separate_source_trigger_and_no_identity_spoof_or_payload_stage():
    jobs = workflow()['jobs']
    assert 'TORCHINDUCTOR_COMPILE_THREADS' not in workflow()['env']
    data = c.load_registry()
    names = {'v7-integrity-historical-fixtures': 'v7-integrity-historical',
             'v7-training-infrastructure-historical-fixtures': 'v7-training-historical',
             'v6-historical-fixtures': 'v6-historical',
             'v7-sealed-source-historical-fixtures': 'v7-sealed-historical',
             'v7-wave2-historical-code-gate': 'v7-wave2-historical-code-gate'}
    for job_id, profile in names.items():
        job = jobs[job_id]
        assert job['runs-on'] == 'ubuntu-22.04' and int(job['timeout-minutes']) <= 25
        checkouts = [s for s in job['steps'] if s.get('uses', '').startswith('actions/checkout@')]
        assert len(checkouts) == (3 if job_id == 'v6-historical-fixtures' else 2)
        if job_id == 'v6-historical-fixtures':
            assert checkouts[2]['with']['ref'] == c.V6_NUMERIC_SOURCE
            assert checkouts[2]['with']['path'] == 'sealed-owner'
        assert checkouts[0]['with']['path'] == 'ci-control'
        assert checkouts[1]['with']['ref'] == data['profiles'][profile]['tested_source_sha']
        for step in checkouts:
            assert step['with']['lfs'] == step['with']['persist-credentials'] == 'false'
        expected_env = {'SPANVER_SOURCE_SHA', 'SPANVER_V7_CYCLE'}
        if job_id != 'v6-historical-fixtures':
            expected_env.add('TORCHINDUCTOR_COMPILE_THREADS')
            assert job['env']['TORCHINDUCTOR_COMPILE_THREADS'] == '1'
        assert set(job['env']) == expected_env
        commands = '\n'.join(s.get('run', '') for s in job['steps'])
        assert 'tested_source=' in commands and '$P0B_TRIGGER_SHA' in commands
        assert 'GITHUB_EVENT_NAME=' not in commands and 'GITHUB_SHA=' not in commands
        assert not re.search(r'(?<![-\w])--(?:guard|run-fixtures|junit)(?:\s|$)', commands)
        assert 'transport.publish' not in commands and '--stage' not in commands
        assert all('set -euo pipefail' in s['run'] and '| tee ' in s['run']
                   for s in job['steps'] if 'run' in s)
    for job_id in ('v7-integrity-historical-fixtures', 'v7-training-infrastructure-historical-fixtures'):
        commands = [s.get('run', '') for s in jobs[job_id]['steps']]
        before = next(i for i, text in enumerate(commands) if 'm.load_plan()' in text)
        deps = next(i for i, text in enumerate(commands) if 'pip install' in text)
        assert before < deps
    integral = '\n'.join(s.get('run', '') for s in jobs['v7-integrity-historical-fixtures']['steps'])
    assert 'python -m pytest' in integral and '--expected-tests 53' in integral


def test_exact_integrity_v6_and_training_drift_contracts_do_not_expand():
    data = c.load_registry()
    exact = {
        'integrity': {'.github/workflows/v7-pilot-log-diagnostic.yml', 'docs/protocol.md'},
        'v6': {'docs/protocol.md', '.github/workflows/v6-final-campaign.yml', 'tools/build_package.py'},
        'training': {'.github/workflows/v7-pilot-log-diagnostic.yml', 'tools/v7_checkpoint.py', 'tools/v7_train_inputs.py'},
    }
    for name, paths in exact.items():
        contract = data['historical_drift_contracts'][name]
        assert {item['path'] for item in contract['paths']} == paths
        for item in contract['paths']:
            assert c.file_sha(ROOT / item.get('current_path', item['path'])) == item['current_sha256']
    assert data['profiles']['v7-training-historical']['tested_source_sha'] != data['profiles']['v7-integrity-historical']['tested_source_sha']


def test_wave2_historical242_and_current243_are_not_the_same_source_qualification():
    data = c.load_registry()
    row = next(r for r in data['tests'] if r['path'] == 'tests/test_v7_wave2.py')
    amendment = row['authorized_amendment']
    assert amendment['before_sha256'] == '77613d5e6f79ba406ac91140c52d11cdea8b7e8a82a529e26ae9af6a0da7eecf'
    assert amendment['after_sha256'] == c.file_sha(ROOT / row['path']) != amendment['before_sha256']
    assert amendment['historical_242_source'] == '1587a233253b034291441882539b5f770e825c2a'
    assert data['profiles']['v7-wave2-current']['tested_source_sha'] is None
    assert len(data['profiles']['v7-wave2-current']['files']) == 14
    assert data['profiles']['v7-wave2-current']['expected_tests'] == 243
    assert data['profiles']['v7-wave2-historical-code-gate']['expected_tests'] == 242
    assert amendment['new_test_sha256'] == c.V7_NEW_TEST_SHA256
    jobs = yaml.safe_load((ROOT / '.github/workflows/v7-wave2.yml').read_text())['jobs']
    assert [jobs[f'shared_{i}']['needs'] for i in range(4)] == [
        'wave2_code_tests', ['wave2_code_tests', 'shared_0', 'style_preflight'],
        ['shared_1', 'style_preflight'], 'shared_2']
    assert c.file_sha(ROOT / '.github/workflows/v7-wave2.yml') == '31084b140a4577260ca6293e1cff94938c770f0cd5aef6b736b0b5fe175b75e5'
    assert c.file_sha(ROOT / 'tools/v7_wave2.py') == 'fb096fa6e8b7fa70cbfcc29a51fbc4244cf761b4cab740b10c0f1358975e9c27'


def test_diagnostics_do_not_dump_tokens_and_do_not_spoof_github_identity(monkeypatch):
    monkeypatch.setenv('GH_TOKEN', 'AUTHORED-SECRET-DO-NOT-RECORD')
    monkeypatch.setenv('GITHUB_SHA', 'b' * 40)
    monkeypatch.setenv('P0B_TRIGGER_SHA', 'c' * 40)
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'pull_request')
    actual = c.identity('a' * 40)
    assert actual['tested_source_sha'] == 'a' * 40 and actual['trigger_source_sha'] == 'c' * 40
    assert actual['github_sha_unmodified'] == 'b' * 40 and actual['github_event_unmodified'] == 'pull_request'
    text = json.dumps(c.prove_environment('not-clean'))
    assert 'AUTHORED-SECRET' not in text and 'GH_TOKEN' not in text


def test_corpus_guard_is_inherited_and_never_changed_by_the_new_selector():
    tree = ast.parse((ROOT / 'tools/ci_policy.py').read_text())
    calls = [ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)]
    assert 'pytest.main' in calls
    assert not any(x.endswith(('pytest_ignore_collect', 'pytest_collection_modifyitems')) for x in calls)
    assert 'pytest_collection_modifyitems' not in (ROOT / 'tools/ci_policy.py').read_text()
    assert (ROOT / 'tests/isolation/sitecustomize.py').is_file()


def test_numeric_whole_file_has_executable_sealed_disposition_not_skip_or_orphan():
    data = c.load_registry()
    row = next(r for r in data['tests'] if r['path'] == c.V6_NUMERIC_FILE)
    owner = data['owners'][row['primary_owner']]
    assert owner['type'] == row['disposition'] == 'sealed-evidence'
    assert owner['tested_source_sha'] == c.V6_NUMERIC_SOURCE
    assert owner['guard_command'] == 'v6-sealed-evidence' and owner['pytest_argv'] == []
    for name in data['profiles']:
        assert c.V6_NUMERIC_FILE not in c.selected_files(data, name)
    commands = '\n'.join(step.get('run', '') for step in workflow()['jobs']['v6-historical-fixtures']['steps'])
    assert 'ci_policy.py v6-sealed-evidence --owner-root sealed-owner --historical-root source' in commands
    assert 'python -m pytest' in commands and 'tests/test_final_campaign_v6.py --junitxml' in commands
    assert c.V6_NUMERIC_FILE not in commands and '--expected-tests 27' in commands
    broken = deepcopy(data)
    broken['profiles']['v6-historical']['files'].append(c.V6_NUMERIC_FILE)
    with pytest.raises(ValueError, match='sealed numeric whole file'):
        c.selected_files(broken, 'v6-historical')


def v6_documents():
    manifest = json.loads((ROOT / c.V6_SEALED_MANIFEST).read_text())
    return [json.loads((ROOT / p).read_text()) for p in [manifest['receipt'], c.V6_REPORT,
            manifest['historical_run_metadata'], manifest['historical_artifact_metadata']]]


def test_v6_terminal74_is_existing_fixture_evidence_not_VAL_or_new_numeric_execution():
    documents = v6_documents()
    assert c.validate_v6_terminal_documents(*documents) == {
        'tests': 74, 'passed': 74, 'failures': 0, 'errors': 0, 'skipped': 0}
    assert documents[0]['run_id'] == 47654571802 and documents[0]['authored_tests'] == 74
    assert documents[1]['corpus_opened'] is False and documents[1]['VAL_or_held_opened'] is False
    assert c.file_sha(ROOT / c.V6_REPORT) == c.V6_REPORT_SHA256


@pytest.mark.parametrize('fault', ['receipt-source', 'receipt-count', 'receipt-artifact', 'report-VAL',
    'report-failures', 'metadata-event', 'metadata-attempt', 'artifact-digest', 'artifact-run'])
def test_v6_sealed_evidence_rejects_changed_terminal_identity_or_scope(fault):
    r, b, m, a = v6_documents()
    if fault == 'receipt-source': r['head_sha'] = 'a' * 40
    elif fault == 'receipt-count': r['authored_tests'] = 69
    elif fault == 'receipt-artifact': r['artifact_id'] += 1
    elif fault == 'report-VAL': b['VAL_or_held_opened'] = True
    elif fault == 'report-failures': b['failures'] = 1
    elif fault == 'metadata-event': m['event'] = 'pull_request'
    elif fault == 'metadata-attempt': m['run_attempt'] = 2
    elif fault == 'artifact-digest': a['digest'] = 'sha256:' + '0' * 64
    else: a['workflow_run']['id'] += 1
    with pytest.raises(ValueError, match='sealed V6'):
        c.validate_v6_terminal_documents(r, b, m, a)


def test_v6_current_full_python_closure_and_protected_functions_are_immutable():
    config = json.loads((ROOT / c.V6_SEALED_MANIFEST).read_text())
    closure = c.python_import_closure(config['python_import_roots'], root=ROOT)
    assert len(closure) == 111 and closure == config['python_import_closure_sha256']
    assert c.mapping_sha256(closure) == c.V6_CLOSURE_SHA256
    code = (ROOT / 'tools/final_numeric_v6.py').read_text()
    import hashlib
    functions = {n.name: hashlib.sha256(ast.get_source_segment(code, n).encode()).hexdigest()
        for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)
        and n.name in {'require_numeric_ci', 'exact_fit', 'repeat'}}
    assert len(functions) == 3 and functions == config['protected_function_source_sha256']


def test_import_closure_includes_function_local_relative_child_snippet_and_package_init(tmp_path):
    for path, text in {
        'tools/entry.py': 'from spanver import first\ndef invoke():\n import tools.second\ncode = "import tools.child\\n"\n',
        'tools/second.py': 'from spanver.first import constant\n',
        'tools/child.py': 'from spanver import last\n',
        'spanver/__init__.py': '', 'spanver/first.py': 'from . import last\nconstant = 1\n',
        'spanver/last.py': ''}.items():
        target = tmp_path / path; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(text)
    assert set(c.python_import_closure(['tools/entry.py'], root=tmp_path)) == {
        'tools/entry.py', 'tools/second.py', 'tools/child.py', 'spanver/__init__.py', 'spanver/first.py', 'spanver/last.py'}


def test_fourth_v6_source_drift_fails_without_expanding_the_three_path_contract(tmp_path):
    current, historical = tmp_path / 'now', tmp_path / 'old'
    data = fake_registry(current)
    contract = data['historical_drift_contracts']['v6']
    pins = {}
    for item in contract['paths']:
        old = historical / item['path']; new = current / item.get('current_path', item['path'])
        old.parent.mkdir(parents=True, exist_ok=True); new.parent.mkdir(parents=True, exist_ok=True)
        old.write_text('authored historical fixture'); new.write_text('authored current fixture')
        item['historical_sha256'] = c.file_sha(old); item['current_sha256'] = c.file_sha(new)
        pins[item['path']] = c.file_sha(old)
    extra = 'tools/unapproved_fourth.py'
    (historical / extra).parent.mkdir(parents=True, exist_ok=True)
    (current / extra).parent.mkdir(parents=True, exist_ok=True)
    (historical / extra).write_text('authored before'); (current / extra).write_text('authored after')
    pins[extra] = c.file_sha(historical / extra)
    c.write_json(historical / contract['plan'], {'files_sha256': pins})
    c.write_json(current / c.REGISTRY, data)
    with pytest.raises(ValueError, match='drift set must be exact'):
        c.validate_historical_contract('v6', current_root=current, historical_root=historical)


def test_final_test_only_supersession_has_twelve_real_historical_whole_file_owners():
    config = json.loads((ROOT / c.V7_SUPERSESSION_MANIFEST).read_text())
    data = c.load_registry()
    assert len(config['files']) == 12 and config['new_test_sha256'] == c.V7_NEW_TEST_SHA256
    assert config['old_test_sha256'] == c.V7_OLD_TEST_SHA256
    assert c.file_sha(ROOT / 'tests/test_v7_wave2.py') == config['new_test_sha256']
    assert config['node_id_delta'] == ['tests/test_v7_wave2.py::test_finish_existing_without_manual_ci_refuses_before_campaign_io']
    for path in config['files']:
        row = next(r for r in data['tests'] if r['path'] == path)
        assert row['class'] == 'D' and row['primary_owner'] == 'v7-sealed-historical'
        assert row['classification_reason']['code'] == 'GO4_FINAL_TEST_ONLY_PIN_SUPERSESSION'
    commands = '\n'.join(step.get('run', '') for step in workflow()['jobs']['v7-sealed-source-historical-fixtures']['steps'])
    assert 'ci_policy.py v7-test-supersession --historical-root source' in commands
