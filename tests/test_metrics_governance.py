"""Pure routing/structure fixtures. NEVER run metrics or open TRAIN/VAL/held."""
import json
from pathlib import Path

import pytest
import yaml

from tools import ci_metrics_policy as p

ROOT = Path(__file__).resolve().parent.parent


def workflow():
    return yaml.load((ROOT / '.github/workflows/metrics.yml').read_text(), Loader=yaml.BaseLoader)


@pytest.mark.xfail(strict=True, reason='P28-CLOSE quarantine: historical automatic metrics triggers replaced by closed VAL/held workflow')
def test_no_schedule_and_both_automatic_events_use_the_actual_reviewed_input_import_closure():
    doc = workflow()
    assert set(doc['on']) == {'pull_request', 'push', 'workflow_dispatch', 'workflow_call'}
    assert doc['on']['push']['branches'] == ['main']
    expected = p.expected_paths()
    assert doc['on']['pull_request']['paths'] == expected == doc['on']['push']['paths']
    assert len(expected) == len(set(expected))
    assert not any('*' in name or name.startswith(('tests/', 'docs/')) or '/v7_' in name for name in expected)
    assert {'development', 'data-freeze', 'quality'} == set(doc['on']['workflow_dispatch']['inputs']['mode']['options'])
    assert doc['on']['workflow_call']['inputs']['mode']['required'] == 'true'
    assert doc['on']['workflow_call']['inputs']['reason']['required'] == 'true'


@pytest.mark.parametrize('path', [
    'spanver/module.py', 'spanver/detector.py', 'spanver/ranker_weights.json',
    'spanver/decoder_config.json', 'spanver/precision_config.json',
    'spanver/multispan_config.json', 'tools/train_detector_ranker.py',
    'tools/freeze_data.py', 'tools/data_quality.py', 'tools/training_registry.py',
    'tools/evaluate_protocol.py', 'requirements-train-lexical.txt',
    'data/frozen_manifest.json', 'data/protected_fingerprints.json',
    'artifacts/gold_v3.jsonl', '.github/workflows/metrics.yml',
])
def test_real_production_and_development_input_change_can_run_routine_development(path):
    assert p.affects_development([path])


@pytest.mark.parametrize('path', [
    'README.md', 'docs/protocol.md', 'docs/reports/p0b-ownership-blocked.md',
    'tests/test_ci_policy.py', 'tests/test_metrics_governance.py', 'tests/test_detector.py',
    'tests/test_v7_wave2.py', 'tools/v7_wave2.py', 'spanver/v7_fit_engine.py',
    'data/v7_learning_wave2_004_plan.json', '.github/workflows/v7-wave2.yml',
    'artifacts/gold1200.jsonl', 'artifacts/gold1200_v3.jsonl',
    'out/data/held351_v4.jsonl', 'data/held351_v4.jsonl',
])
def test_docs_tests_research_and_protected_raw_files_cannot_open_VAL_or_held(path):
    assert not p.affects_development([path])


@pytest.mark.parametrize('event', ['pull_request', 'push', 'schedule', 'workflow_call'])
@pytest.mark.parametrize('mode', ['quality', 'data-freeze'])
def test_protected_modes_are_never_automatic_or_nonmanual_reusable_calls(event, mode):
    assert not p.held_requested(event, mode, 'AUTHORED reason')


@pytest.mark.parametrize('mode', ['quality', 'data-freeze'])
@pytest.mark.parametrize('reason', ['', ' ', '\t\n', None])
def test_empty_or_whitespace_manual_reason_is_rejected_before_protected_IO(mode, reason):
    with pytest.raises(ValueError, match='explicit reason'):
        p.held_requested('workflow_dispatch', mode, reason)


@pytest.mark.parametrize('mode', ['quality', 'data-freeze'])
def test_explicit_manual_mode_including_reusable_manual_caller_requires_a_real_reason(mode):
    assert p.held_requested('workflow_dispatch', mode, 'AUTHORED manual authorization fixture')
    assert not p.held_requested('workflow_dispatch', 'development', '')


@pytest.mark.xfail(strict=True, reason='P28-CLOSE quarantine: held job is fully disabled, stricter than historical manual-trigger expectation')
def test_held_job_requires_authentic_manual_event_and_validates_reason_before_protected_IO():
    doc = workflow()
    held = doc['jobs']['held-acceptance']
    assert "github.event_name == 'workflow_dispatch'" in held['if']
    assert 'github.workflow_ref' not in held['if']  # Keep genuine manual evaluate.yml -> workflow_call support.
    assert "inputs.mode == 'data-freeze'" in held['if'] and "inputs.mode == 'quality'" in held['if']
    assert 'schedule' not in held['if'] and 'pull_request' not in held['if']
    assert held['env']['SPANVER_ACCEPTANCE'] == '1'
    assert held['env']['ACCEPTANCE_REASON'] == '${{ inputs.reason }}'
    first = held['steps'][0]['run']
    assert held['steps'][0]['if'] == "inputs.mode == 'data-freeze'"
    assert '.strip()' in first and 'raise SystemExit' in first
    assert held['steps'][1]['uses'].startswith('actions/checkout@')
    quality_runs = [s['run'] for s in held['steps'] if 'run' in s and s.get('if') != "inputs.mode == 'data-freeze'"]
    # Keep the existing provenance-first quality contract. It opens only public
    # metadata; the explicit reason is then checked before any protected freeze.
    assert quality_runs[0].startswith('python tools/check_model_provenance.py')
    assert '.strip()' in quality_runs[0] and 'raise SystemExit' in quality_runs[0]
    assert quality_runs[1].startswith('python tools/freeze_data.py')
    text = (ROOT / '.github/workflows/metrics.yml').read_text()
    assert 'scheduled immutable held acceptance' not in text and 'cron:' not in text
    assert 'SPANVER_ACCEPTANCE' not in doc['env']
    for name in ('data-quality', 'development'):
        assert 'SPANVER_ACCEPTANCE' not in doc['jobs'][name].get('env', {})
        assert doc['jobs'][name]['if'] == "inputs.mode == '' || inputs.mode == 'development'"


def test_existing_data_quality_development_and_strict_provenance_access_target_gates_are_preserved():
    jobs = workflow()['jobs']
    dq = '\n'.join(s.get('run', '') for s in jobs['data-quality']['steps'])
    assert dq.count('python tools/freeze_data.py --fingerprints data/protected_fingerprints.json') == 2
    assert 'cmp out/data/train.jsonl out/data-repeat/train.jsonl' in dq
    assert 'cmp out/data/val.jsonl out/data-repeat/val.jsonl' in dq
    development = '\n'.join(s.get('run', '') for s in jobs['development']['steps'])
    assert jobs['development']['needs'] == 'data-quality'
    assert '--split val --output out/metrics/val.json --enforce-targets' in development
    for command in p.ENTRYPOINTS[1:8]:
        assert command in development
    held_steps = jobs['held-acceptance']['steps']
    commands = [s.get('run', '') for s in held_steps]
    first_provenance = next(i for i, text in enumerate(commands) if 'check_model_provenance.py' in text)
    first_freeze = next(i for i, text in enumerate(commands) if 'freeze_data.py' in text)
    assert first_provenance < first_freeze
    held = '\n'.join(commands)
    assert held.count('check_model_provenance.py') == 2
    assert '--dataset out/data/held351_v4.jsonl --split held' in held
    assert '--acceptance --reason "$ACCEPTANCE_REASON" --enforce-targets' in held
    assert 'tools/check_access_log.py' in held
    assert all('--expect-dataset ' + name in held for name in (
        'artifacts/gold1200.jsonl', 'artifacts/gold1200_v2.jsonl', 'artifacts/gold1200_v3.jsonl'))
    assert not any('continue-on-error' in s for s in held_steps)


def test_recursive_closure_includes_function_local_and_relative_imports_without_importing_them(tmp_path):
    files = {
        'tools/authored.py': 'from spanver import first\ndef f():\n from tools import helper\n',
        'tools/helper.py': 'from spanver.second import value\n',
        'spanver/first.py': 'from . import second\n',
        'spanver/second.py': 'value = 7\n',
    }
    for name, source in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    assert p.local_import_closure(['tools/authored.py'], root=tmp_path) == sorted(files)


def test_provenance_only_research_inventory_is_not_mistaken_for_development_input():
    data = json.loads((ROOT / p.INPUTS).read_text())
    assert data['schema'] == 'spanver-metrics-development-input-closure-v1'
    assert data['entrypoints'] == list(p.ENTRYPOINTS)
    assert set(data['production_runtime_assets']) <= set(p.expected_paths())
    assert 'tools/protocol_common.py' in data['python_import_closure']
    # source_manifest() inventories research for provenance; that is not a fit
    # input or permission to open VAL on every research/docs/test-only change.
    assert 'tools/v7_wave7_selection_continue.py' not in p.expected_paths()
    assert all(item['read_by'] for item in data['non_python_inputs'])
    assert any(item['path'] == 'data/runtime_provenance.json' and item.get('may_be_absent')
               for item in data['non_python_inputs'])
