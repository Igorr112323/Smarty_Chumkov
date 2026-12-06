"""Authored Part4 ordering/gate attribution tests only, no real timings."""
import copy
import pytest
from tools import repair_compiled_runtime


def test_runtime_repair_requires_completed_part3_not_only_a_fit_assertion():
    source = {'provenance': {'run_id': 'authored'}, 'all_pass': True, 'backends': {
        name: {'actual_runtime_matches_selection': True} for name in ('retained-ensemble', 'paired-positive')}}
    repair_compiled_runtime.completed_selection(source, 'authored')
    with pytest.raises(ValueError): repair_compiled_runtime.completed_selection(source, 'different')
    for name in source['backends']:
        damaged = copy.deepcopy(source); damaged['backends'][name]['actual_runtime_matches_selection'] = False
        with pytest.raises(ValueError): repair_compiled_runtime.completed_selection(damaged, 'authored')


def test_session_speed_and_original_frozen_gates_are_distinct_and_missing_never_passes():
    data = {'all_pass': False, 'session_all_pass': True, 'scenarios': [
        {'scenario': 'answer-1000', 'status': 'measured', 'session_passed': True, 'max_seconds': .029},
        {'scenario': 'answer-50000', 'status': 'measured', 'cold_seconds': .99}]}
    checks = repair_compiled_runtime.speed_checks(data)
    assert checks == {'warm1k_session_le_003': True, 'cold50k_le_1': True,
                      'all_original_warm_gates': False, 'all_session_warm_gates': True}
    checks = repair_compiled_runtime.speed_checks({})
    assert not any(checks.values())
    data['scenarios'][1]['cold_seconds'] = 1.01
    assert not repair_compiled_runtime.speed_checks(data)['cold50k_le_1']


@pytest.mark.parametrize('protected', [False, True])
def test_repair_refuses_local_or_protected_before_export_or_any_prior_receipt_io(monkeypatch, protected):
    monkeypatch.setenv('GITHUB_ACTIONS', 'true' if protected else 'false')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    if protected: monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    else: monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    monkeypatch.setattr(repair_compiled_runtime, 'run', lambda _: pytest.fail('forbidden IO/export'))
    with pytest.raises(SystemExit) as error:
        repair_compiled_runtime.main(['--selective-directory', 'unopened', '--selective-run', 'authored'])
    assert error.value.code == 2
