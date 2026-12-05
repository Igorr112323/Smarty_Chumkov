"""Authored ordering/accounting checks, no real val or model inference."""
import copy
import pytest
from tools import selective_recall


def receipt():
    return {'provenance': {'run_id': 'authored-run'}, 'all_pass': True,
            'independent_repeat_exact_match': True, 'actual_runtime_matches_selection': True,
            'fit': {'last_block_changed': True, 'learned_tensors_sha256': 'authored-digest'},
            'repeat': {'learned_tensors_sha256': 'authored-digest'}}


def test_part3_cannot_run_before_a_real_task_fit_and_exact_repeat():
    source = receipt(); selective_recall.completed_pair(source, 'authored-run')
    for field in ('all_pass', 'independent_repeat_exact_match', 'actual_runtime_matches_selection'):
        damaged = copy.deepcopy(source); damaged[field] = False
        with pytest.raises(ValueError, match='Part3 requires'): selective_recall.completed_pair(damaged, 'authored-run')
    damaged = copy.deepcopy(source); damaged['fit']['last_block_changed'] = False
    with pytest.raises(ValueError): selective_recall.completed_pair(damaged, 'authored-run')
    damaged = copy.deepcopy(source); damaged['repeat']['learned_tensors_sha256'] = 'different'
    with pytest.raises(ValueError): selective_recall.completed_pair(damaged, 'authored-run')
    with pytest.raises(ValueError): selective_recall.completed_pair(source, 'wrong-source-run')


def test_accounting_distinguishes_recovered_fn_lost_tp_and_new_fp():
    gold = [{'start': 0, 'end': 3, 'type': 'number'}, {'start': 10, 'end': 13, 'type': 'entity'}]
    pairs = [{'pair_id': 'authored', 'spans': gold}]
    baseline = {'authored': [{'start': 0, 'end': 3}, {'start': 20, 'end': 23}]}
    candidate = {'authored': [{'start': 10, 'end': 13}, {'start': 30, 'end': 33}]}
    stages = {('authored', 10, 13): 'below_type_cut'}
    counts = selective_recall.transitions(pairs, baseline, candidate, stages)
    assert {k: counts[k] for k in ('FN_recovered', 'TP_lost', 'FP_added', 'FP_removed')} == {
        'FN_recovered': 1, 'TP_lost': 1, 'FP_added': 1, 'FP_removed': 1}
    assert counts['FN_recovered_from_baseline_stage'] == {'below_type_cut': 1}
    assert counts['by_gold_type'] == {'entity': {'FN_recovered': 1}, 'number': {'TP_lost': 1}}


@pytest.mark.parametrize('protected', [False, True])
def test_selector_refuses_local_or_protected_before_prerequisite_or_data_io(monkeypatch, protected):
    monkeypatch.setenv('GITHUB_ACTIONS', 'true' if protected else 'false')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    if protected: monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    else: monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    monkeypatch.setattr(selective_recall, 'run', lambda _: pytest.fail('forbidden IO'))
    with pytest.raises(SystemExit) as error:
        selective_recall.main(['--feature-cache', 'unopened', '--paired-receipt', 'unopened',
                               '--paired-head', 'unopened', '--paired-run', 'authored'])
    assert error.value.code == 2
