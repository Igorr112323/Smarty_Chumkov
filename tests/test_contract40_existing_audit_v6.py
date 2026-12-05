"""Synthetic files only: audit mechanics must not fit, score or reveal rows."""
import copy
import json
from pathlib import Path

import pytest

from tools import audit_contract40_failure_v6 as a


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def matrix(path, width):
    np = pytest.importorskip('numpy')
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, vectors=np.zeros((2, width)), labels=np.asarray([0, 1]),
                        quality=np.asarray([0., 1.]), weights=np.ones(2))


def bundle(folder):
    models, specs = {}, {}
    for name, width in (('lexical', 2), ('gate', 1), ('head', 23)):
        matrix(folder / (name + '.npz'), width)
        specs[name] = {'kind': name, 'matrix': name + '.npz', 'sha256': a.digest(folder / (name + '.npz')), 'parameters': {}}
        models[name] = {'n_features': width, 'fixture': True}
    for prefix in (folder, folder / 'independent-repeat'):
        write(prefix / 'models.json', models)
        write(prefix / 'trace.json', {})
    proof = {'schema': 'v6-contract40-exact-refit-v1', 'source_sha': 'AUTHORED-SOURCE',
             'plan_sha256': 'AUTHORED-PLAN', 'components': specs}
    write(folder / 'refit-proof.json', proof)
    write(folder / 'matrix-row-identities.json', {'NEVER-PUBLISH-SENTINEL': 'private authored row identity'})
    write(folder / 'idf.json', None)
    fit = {'refit': {'proof_sha256': a.digest(folder / 'refit-proof.json'), 'components': specs,
                     'independent_process_exact_match': True},
           'model_sha256': a.digest(folder / 'models.json'), 'idf_sha256': a.digest(folder / 'idf.json')}
    write(folder / 'fit-result.json', fit)
    return fit


def incomplete(folder):
    for name, width in (('lexical', 5), ('gate', 1), ('head', 26)):
        matrix(folder / (name + '.npz'), width)


def archive(tmp_path):
    root = tmp_path / 'original'
    recipe = {'AUTHORED': True}
    runs = []
    for f in range(3):
        policy = {'AUTHORED-policy': f}
        r = {'outer_fold': f, 'inner_calibration_fold': (f + 1) % 3, 'outer_labels_used_for_fit_or_policy': False,
             'policy_sha256': __import__('hashlib').sha256(a.canonical(policy)).hexdigest()}
        for suffix, key in (('-inner', 'inner_fit'), ('', 'outer_fit')):
            r[key] = bundle(root / f'fits/common_control/outer-{f}{suffix}')
        write(root / f'policies/common_control/outer-{f}.json', policy)
        write(root / f'policies/common_control/outer-{f}-TRAIN-calibration-search.json', {'AUTHORED': True})
        runs.append(r)
    incomplete(root / f'fits/{a.MISSING_ARM}/outer-0-inner')
    write(root / 'predictions/common_control.json', {'NEVER-PUBLISH-SENTINEL': 'private authored predictions'})
    write(root / 'gold-folds.json', {'assignment': {'authored-id': 0}, 'groups': [[0]]})
    report = {'provenance': {'sha': 'AUTHORED-SOURCE', 'run_id': '123'}, 'plan_sha256': 'AUTHORED-PLAN',
              'all_pass': False, 'VAL_inference_performed': False, 'held_opened': False,
              'OOF_arms': {'common_control': {'recipe': recipe, 'fits': runs}}, 'gold_pairs': 1,
              'folds': {'gold_document_source_components': 1}}
    write(root / 'v6-contract40-selection.json', report)
    write(root / 'v6-contract40-failure.json', {'error': 'exact forest feature index out of bounds'})
    receipt = {'report_sha256': a.digest(root / 'v6-contract40-selection.json'),
               'failure_report_sha256': a.digest(root / 'v6-contract40-failure.json'),
               'plan_sha256': 'AUTHORED-PLAN', 'head_sha': 'AUTHORED-SOURCE', 'run_id': 123,
               'completed_arms': ['common_control'], 'not_completed_arms': [a.MISSING_ARM],
               'artifact_id': 'AUTHORED-ARTIFACT', 'artifact_digest_from_GitHub': 'AUTHORED-DIGEST'}
    plan = {'arms': ['common_control', a.MISSING_ARM], 'recipes': {'common_control': recipe}}
    return root, receipt, plan


def test_read_only_bundle_verifies_original_matrix_model_IDF_and_exact_refit_hashes(tmp_path):
    folder = tmp_path / 'fit'
    fit = bundle(folder)
    assert a.audit_bundle(folder, fit, 'AUTHORED-SOURCE', 'AUTHORED-PLAN') == {'lexical': 2, 'gate': 1, 'head': 23}
    write(folder / 'independent-repeat/models.json', {'unexpected': 'not an independent refit'})
    with pytest.raises(ValueError, match='refit model'):
        a.audit_bundle(folder, fit, 'AUTHORED-SOURCE', 'AUTHORED-PLAN')


@pytest.mark.parametrize('changed', ['matrix', 'model', 'proof', 'idf', 'expected'])
def test_tampering_is_not_a_recovery_permission(tmp_path, changed):
    folder = tmp_path / 'fit'
    fit = bundle(folder)
    if changed == 'matrix':
        matrix(folder / 'head.npz', 24)
    elif changed == 'model':
        write(folder / 'models.json', {'AUTHORED-tamper': True})
    elif changed == 'proof':
        write(folder / 'refit-proof.json', {'AUTHORED-tamper': True})
    elif changed == 'idf':
        write(folder / 'idf.json', {'AUTHORED-tamper': True})
    else:
        fit = copy.deepcopy(fit)
        fit['AUTHORED-tamper'] = True
    with pytest.raises(ValueError):
        a.audit_bundle(folder, fit, 'AUTHORED-SOURCE', 'AUTHORED-PLAN')


def test_incomplete_bundle_cannot_masquerade_as_retained_models_or_completed_fit(tmp_path):
    folder = tmp_path / 'incomplete'
    incomplete(folder)
    result = a.audit_incomplete(folder, 23)
    assert result['completed_bundle'] is False and result['serialized_models_present'] is False
    assert result['matrices']['head']['features'] == 26
    write(folder / 'models.json', {'AUTHORED': 'not actually sealed'})
    with pytest.raises(ValueError, match='layout'):
        a.audit_incomplete(folder, 23)


def test_shapes_are_not_estimator_invocation_or_model_quality_counts(tmp_path):
    folder = tmp_path / 'incomplete'
    incomplete(folder)
    result = a.audit_incomplete(folder, 23)
    assert result['estimator_invocation_count_not_recoverable_from_matrices_alone'] is True
    # Inspect schema keys, not arbitrary SHA hex values (which may contain f1).
    assert not {'f1', 'SpanF1', 'OOF', 'metrics'} & set(result)
    assert all(set(shape) == {'rows', 'features', 'sha256'} for shape in result['matrices'].values())
    with pytest.raises(ValueError, match='width mismatch'):
        a.audit_incomplete(folder, 27)


def test_whole_archive_audit_publishes_no_rows_or_predictions_and_does_no_quality_calculation(tmp_path):
    root, receipt, plan = archive(tmp_path)
    result = a.audit_archive(root, receipt, plan)
    assert result['complete_fresh_bundles_retained'] == result['complete_independent_exact_refit_bundles_retained'] == 6
    assert result['model_operations_performed_in_audit'] is result['quality_metrics_recomputed_in_audit'] is False
    assert result['winner'] is None and result['retry_authorized'] is False and result['all_pass'] is True
    assert 'NEVER-PUBLISH-SENTINEL' not in json.dumps(result)
    assert 'authored-id' not in json.dumps(result)
    assert not (root / 'full').exists()


@pytest.mark.parametrize('change', ['full', 'extra_fit', 'missing_prediction', 'changed_report'])
def test_unknown_layout_or_report_stops_before_any_technical_recovery(tmp_path, change):
    root, receipt, plan = archive(tmp_path)
    if change == 'full':
        (root / 'full').mkdir()
    elif change == 'extra_fit':
        matrix(root / 'fits/UNREGISTERED/outer-0/head.npz', 3)
    elif change == 'missing_prediction':
        (root / 'predictions/common_control.json').unlink()
    else:
        with (root / 'v6-contract40-selection.json').open('a') as f:
            f.write(' ')
    with pytest.raises((ValueError, FileNotFoundError)):
        a.audit_archive(root, receipt, plan)


def test_linked_artifact_cannot_escape_containment(tmp_path):
    target = tmp_path / 'authored.json'
    write(target, {})
    path = tmp_path / 'link.json'
    path.symlink_to(target)
    with pytest.raises(ValueError, match='linked'):
        a.load(path)


def test_duplicate_JSON_keys_and_nonfinite_values_refused(tmp_path):
    path = tmp_path / 'fixture.json'
    for bad in ('{"a":1,"a":2}', '{"a":NaN}'):
        path.write_text(bad)
        with pytest.raises(ValueError):
            a.load(path)


def test_main_refuses_local_before_any_source_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='first-attempt CI'):
        a.main(['--source', 'ABSENT', '--junit', 'ABSENT'])


def test_original_select_is_terminal_failed_and_numerical_plan_unchanged():
    receipt, plan = a.check_pins()
    assert receipt['conclusion'] == 'failure' and receipt['repeat_authorized'] is False
    assert len(plan['arms']) == 19 and plan['arms'][-1] == a.MISSING_ARM
    assert len(receipt['completed_arms']) == 18
