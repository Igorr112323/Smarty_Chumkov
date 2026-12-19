"""Corpus-free exact workflow-environment regression for the failed last close.

The old executed registration is historical and MUST NOT be repinned. This
fix cannot authorize another dispatch; both closing slots are consumed.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml
from tools.v7_learning_recipes import recipe_for

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / '.github/workflows/v7-wave5-last-close.yml'


def test_workflow_bootstrap_cycle_is_an_actual_known_import_recipe():
    cycle = yaml.safe_load(WORKFLOW.read_text())['env']['SPANVER_V7_CYCLE']
    assert cycle == 'small-ce-001'
    assert isinstance(recipe_for(cycle), dict)


def test_failed_executed_bootstrap_value_reproduces_the_collection_error_without_IO():
    with pytest.raises(ValueError, match='explicit known V7 task recipe required'):
        recipe_for('wave2-domain-001')


def test_exact_corrected_workflow_environment_imports_without_a_stage_or_network():
    environment = {**os.environ, **yaml.safe_load(WORKFLOW.read_text())['env'],
                   'SPANVER_SOURCE_SHA': 'a' * 40, 'GH_TOKEN': '',
                   'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1'}
    # Imported only: no main, model, TRAIN read, network or acceptance action.
    result = subprocess.run([sys.executable, '-c',
        'from tools import v7_wave5_last_close; print("AUTHORED_IMPORT_ONLY_NO_STAGE")'],
        env=environment, cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'AUTHORED_IMPORT_ONLY_NO_STAGE'


def test_both_recorded_dispatches_are_terminal_and_no_third_one_is_authorized():
    path = ROOT / 'data/v7_wave5_last_close_execution_receipt.json'
    receipt = json.loads(path.read_text())
    assert receipt['maximum_authorized_closing_dispatches'] == 2
    assert receipt['authorized_closing_dispatches_used'] == 2
    assert receipt['additional_dispatch_authorized'] is False
    assert receipt['wave6_started'] is False
    assert receipt['original_execution_registration_repinned'] is False
    assert receipt['second_dispatch']['id'] == 49154917208
    assert receipt['second_dispatch']['status'] == 'completed'
    assert receipt['second_dispatch']['conclusion'] == 'failure'
    assert receipt['second_dispatch']['scientific_steps_executed'] == 0
    import hashlib
    registration = ROOT / receipt['executed_registration_path']
    assert hashlib.sha256(registration.read_bytes()).hexdigest() == receipt['executed_registration_sha256']


def test_closed_authority_receipt_stops_an_accidental_third_run_before_pin_or_source_IO(monkeypatch):
    from tools import v7_wave5_last_close as close
    for key, value in {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
            'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_REPOSITORY': 'Igorr112323/Smarty_Chumkov',
            'GITHUB_REF': 'refs/heads/arena/a09b0669-smarty-chumkov', 'GITHUB_SHA': 'a' * 40,
            'SPANVER_SOURCE_SHA': 'a' * 40, 'GITHUB_RUN_ID': '102'}.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(close, 'sha256', lambda *_: pytest.fail('new execution admission must already be blocked'))
    monkeypatch.setattr(close.l, 'gh', lambda *_: pytest.fail('no API/corpus request for an unauthorized third run'))
    with pytest.raises(ValueError, match='no third dispatch is registered'):
        close.scope()
