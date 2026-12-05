"""Authored-only declaration/parity/TRAIN-only/no-repeat completion regressions."""
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import complete_contract40_select_v6 as r
from tools import contract40_completion_inputs_v6 as inputs
from tools.protocol_common import write_json, sha256


def numpy():
    return pytest.importorskip('numpy')


def forest(width=78, split=None):
    tree = ([{'leaf': True, 'v': .25}] if split is None else
            [{'leaf': False, 'f': split, 't': .5, 'l': 1, 'r': 2},
             {'leaf': True, 'v': 0.}, {'leaf': True, 'v': 1.}])
    return {'kind': 'hgb', 'n_features': width, 'baseline': 0., 'link': 'identity', 'trees': [tree]}


def matrix(width):
    np = numpy()
    x = np.zeros((4, width))
    x[2:, -1] = 1.
    return {'vectors': x, 'labels': np.asarray([0, 0, 1, 1]),
            'weights': np.ones(4), 'quality': np.asarray([0., 0., 1., 1.])}


def valid_parity():
    return {'all_pass': True, 'fitting_performed': False, 'source_bundle': r.PARITY_BUNDLE,
            'whole_bundle_semantically_and_numerically_identical': True,
            'all_head_predictions_exactly_equal_before_after_and_original_interpreter': True,
            'maximum_absolute_prediction_difference': 0.}


def saved_ready_bundle(source):
    folder = source / r.PARITY_BUNDLE
    folder.mkdir(parents=True)
    m = matrix(78)
    spec = r.original.old.spec_matrix(folder, 'head', m, 'head', {})
    models = {'lexical': forest(57), 'gate': {'AUTHORED-gate': True}, 'head': forest(78, 77)}
    write_json(folder / 'models.json', models)
    write_json(folder / 'refit-proof.json', {'components': {'head': spec}})
    return folder


def test_only_header_changes_and_legacy_index_guard_is_not_weakened():
    numpy()
    old = forest(78, 122)
    before = copy.deepcopy(old)
    with pytest.raises(ValueError, match='feature index out of bounds'):
        r.original.gbt.predictor(old)
    fixed = r.declare_head_width(old, 123)
    assert old == before and fixed['n_features'] == 123
    assert {k: v for k, v in old.items() if k != 'n_features'} == {k: v for k, v in fixed.items() if k != 'n_features'}
    x = [0.] * 123
    assert r.original.gbt.predictor(fixed)(x) == 0.
    x[-1] = 1.
    assert r.original.gbt.predictor(fixed)(x) == 1.
    with pytest.raises(ValueError, match='feature index out of bounds'):
        r.declare_head_width(old, 122)


@pytest.mark.parametrize('width', [True, 0, -1, 4097, 78., None])
def test_width_fix_is_not_padding_coercion_or_unbounded_schema(width):
    with pytest.raises(ValueError):
        r.declare_head_width(forest(), width)


@pytest.mark.parametrize('field,value', [('kind', 'linear'), ('link', 'logit'), ('n_features', 123)])
def test_only_original_legacy_quality_head_may_use_declaration_fix(field, value):
    model = forest()
    model[field] = value
    with pytest.raises(ValueError, match='legacy quality-head'):
        r.declare_head_width(model, 123)


def test_reexport_of_saved_ready_bundle_is_exact_semantic_parity_without_any_refit(tmp_path, monkeypatch):
    source = tmp_path / 'source'
    folder = saved_ready_bundle(source)
    before = {p.relative_to(source).as_posix(): sha256(p) for p in source.rglob('*') if p.is_file()}
    def no_fit(*a, **k):
        pytest.fail('ready-bundle re-export MUST NOT fit/refit any existing component')
    monkeypatch.setattr(r.original.old, 'fit_one', no_fit)
    monkeypatch.setattr(r, 'execute', no_fit)
    proof = r.reexport_ready_bundle(source, tmp_path / 'parity')
    r.require_parity(proof)
    assert proof['rows_compared'] == 4 and proof['actual_head_width'] == 78
    assert proof['source_model_sha256'] == proof['reexported_model_sha256'] == sha256(folder / 'models.json')
    assert before == {p.relative_to(source).as_posix(): sha256(p) for p in source.rglob('*') if p.is_file()}


def test_existing_bundle_semantic_parity_failure_is_not_ignored(tmp_path, monkeypatch):
    source = tmp_path / 'source'
    saved_ready_bundle(source)
    declare = r.declare_head_width
    def tamper(model, width):
        result = declare(model, width)
        result['baseline'] += .1
        return result
    monkeypatch.setattr(r, 'declare_head_width', tamper)
    with pytest.raises(ValueError, match='semantic predictions'):
        r.reexport_ready_bundle(source, tmp_path / 'parity')


@pytest.mark.parametrize('bad', ['missing', 'fit', 'difference', 'wrong_bundle'])
def test_no_new_fit_before_ready_bundle_parity(tmp_path, monkeypatch, bad):
    p = valid_parity()
    if bad == 'missing':
        p = {}
    elif bad == 'fit':
        p['fitting_performed'] = True
    elif bad == 'difference':
        p['maximum_absolute_prediction_difference'] = 1e-15
    else:
        p['source_bundle'] = 'full/ANYTHING'
    monkeypatch.setattr(r.original, 'training_matrices', lambda *a, **k: pytest.fail('no fit preparation before parity'))
    with pytest.raises(ValueError, match='parity must pass'):
        r.fit_bundle(tmp_path / 'fit', 'outer-0-inner', {}, {}, {}, {}, None, p)
    assert not (tmp_path / 'fit').exists()


@pytest.mark.parametrize('key', ['full', 'common_control/outer-0', 'outer-3', '../outer-0', 'outer-0/independent-repeat'])
def test_cannot_repeat_existing_bundles_add_full_fit_or_extra_fold(tmp_path, key):
    plan = {'recipes': {r.ARM: {'AUTHORED-missing': True}}}
    with pytest.raises(ValueError, match='only the six missing'):
        r.fit_bundle(tmp_path / 'fit', key, plan['recipes'][r.ARM], {}, {}, plan, None, valid_parity())
    assert not (tmp_path / 'fit').exists()


def test_fixed_head_execution_checks_actual_sklearn_semantics_and_tree_parameters(tmp_path, monkeypatch):
    np = numpy()
    m = matrix(123)
    spec = r.original.old.spec_matrix(tmp_path, 'head', m, 'head', {'AUTHORED-head-params': True})
    legacy = forest(78, 122)
    calls = []
    class Estimator:
        def predict(self, x):
            return (x[:, -1] > .5).astype(float)
    def fake_fit(kind, observed, params):
        calls.append((kind, params))
        assert np.array_equal(observed['vectors'], m['vectors'])
        return Estimator(), copy.deepcopy(legacy)
    monkeypatch.setattr(r.original.old, 'fit_one', fake_fit)
    model, trace = r.execute(tmp_path, spec, {'head_parameters': spec['parameters']})
    assert model['n_features'] == 123 and model['trees'] == legacy['trees'] and trace == []
    assert calls == [('head', spec['parameters'])]
    record = json.loads((tmp_path / 'head-width-declaration.json').read_text())
    assert record['only_model_key_changed'] == 'n_features' and record['sklearn_export_parity_max_abs'] == 0.


def test_head_parameter_or_parity_change_is_not_a_declaration_fix(tmp_path, monkeypatch):
    np = numpy()
    m = matrix(123)
    spec = r.original.old.spec_matrix(tmp_path, 'head', m, 'head', {'AUTHORED': True})
    with pytest.raises(ValueError, match='parameters cannot change'):
        r.execute(tmp_path, spec, {'head_parameters': {}})
    class WrongEstimator:
        def predict(self, x):
            return np.full(len(x), .8)
    monkeypatch.setattr(r.original.old, 'fit_one', lambda *a: (WrongEstimator(), forest(78, 122)))
    with pytest.raises(ValueError, match='head parity failed'):
        r.execute(tmp_path, spec, {'head_parameters': spec['parameters']})


def test_nonhead_execution_delegates_to_unchanged_helper_but_no_new_curriculum(monkeypatch):
    sentinel = ({'AUTHORED': True}, [])
    monkeypatch.setattr(r.original, 'execute', lambda *a: sentinel)
    assert r.execute(None, {'kind': 'lexical'}, {}) is sentinel
    assert r.execute(None, {'kind': 'gate'}, {}) is sentinel
    with pytest.raises(ValueError, match='original union'):
        r.execute(None, {'kind': 'sequential'}, {})


def test_abandoned_arrays_must_match_not_just_shape_or_text_identity(tmp_path):
    m = matrix(102)
    spec = r.original.old.spec_matrix(tmp_path, 'lexical', m, 'lexical', {})
    path = tmp_path / spec['matrix']
    assert r.assert_same_matrix(path, m)['all_arrays_exactly_equal'] is True
    for key in ('vectors', 'labels', 'weights', 'quality'):
        changed = {k: v.copy() for k, v in m.items()}
        changed[key].flat[0] += 1
        with pytest.raises(ValueError, match='not reproduced exactly'):
            r.assert_same_matrix(path, changed)


def test_all_six_preflight_identities_checked_without_estimating(monkeypatch):
    m = matrix(102)
    pool = SimpleNamespace(pairs=[{'pair_id': 'AUTHORED-TRAIN'}])
    ledger, idf = {'AUTHORED-ledger': True}, {'AUTHORED-idf': 1.}
    monkeypatch.setattr(r.original, 'training_matrices', lambda *a: (pool, pool, {}, m, [], ledger))
    monkeypatch.setattr(r.original.shared, 'token_channels', lambda *a: None)
    expected = {'arms': {r.ARM: {'lexical_matrix': r.original.old.matrix_stats(m), 'head_pairs': 1,
                                 'training_ledger': ledger, 'fit_pair_order_sha256': r.digest(['AUTHORED-TRAIN'])}},
                'fit_local_IDF_sha256': r.digest(idf)}
    pre = {'populations': {key: copy.deepcopy(expected) for key in r.BUNDLES}}
    for key in r.BUNDLES:
        r.preflight_pool(key, {}, {}, {}, idf, pre)
    pre['populations']['outer-2']['fit_local_IDF_sha256'] = 'WRONG'
    with pytest.raises(ValueError, match='pre-fit registration'):
        r.preflight_pool('outer-2', {}, {}, {}, idf, pre)


@pytest.mark.parametrize('closed', [r.TERMINAL, r.EXECUTION])
def test_terminal_or_dispatched_receipt_stops_before_plan_or_data(tmp_path, closed):
    path = tmp_path / closed
    path.parent.mkdir(parents=True)
    path.symlink_to(tmp_path / 'ABSENT')
    with pytest.raises(ValueError, match='no repeat'):
        r.check_plan('complete', tmp_path)


def test_context_refuses_local_before_any_plan_or_data(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='first-attempt'):
        r.main(['--mode', 'complete', '--source', 'ABSENT'])


@pytest.mark.parametrize('name', ['val.jsonl', 'held351_v4.jsonl'])
def test_completion_reader_refuses_evaluation_files_before_even_hashing(tmp_path, name):
    with pytest.raises(ValueError, match='refuses evaluation files'):
        inputs.train_jsonl(tmp_path / name, {}, 'ABSENT')


def test_cache_VAL_payload_is_not_deserialized_and_cannot_enter_TRAIN(tmp_path):
    cache = tmp_path / 'features.jsonl'
    val = '{"pair_id":"VAL-NOT-PARSED","split":"val","table":INTENTIONALLY_INVALID_PAYLOAD}\n'
    train = json.dumps({'pair_id': 'AUTHORED-TRAIN', 'split': 'train', 'table': {'AUTHORED-input': [0.]}}) + '\n'
    cache.write_text(val + train)
    assert inputs.read_train_cache(cache, {'AUTHORED-TRAIN'}) == {'AUTHORED-TRAIN': {'AUTHORED-input': [0.]}}
    with pytest.raises(ValueError, match='all original approved TRAIN'):
        inputs.read_train_cache(cache, {'VAL-NOT-PARSED'})


def test_duplicate_or_unknown_cache_role_is_not_silently_admitted(tmp_path):
    cache = tmp_path / 'features.jsonl'
    train = json.dumps({'pair_id': 'AUTHORED', 'split': 'train', 'table': {}}) + '\n'
    cache.write_text(train * 2)
    with pytest.raises(ValueError, match='duplicate approved TRAIN'):
        inputs.read_train_cache(cache, {'AUTHORED'})
    cache.write_text(json.dumps({'pair_id': 'AUTHORED', 'split': 'held', 'table': {}}))
    with pytest.raises(ValueError, match='routing schema'):
        inputs.read_train_cache(cache, {'AUTHORED'})


@pytest.mark.parametrize('line', ['{}', '{"table":0}', '{"pair_id":"x","split":"train","split":"val","table":{}}'])
def test_bounded_unique_routing_header_required(line):
    with pytest.raises(ValueError):
        inputs.cached_record_header(line)


def test_train_rows_bound_to_same_CI_bytes_and_train_role(tmp_path):
    answer = 'Это авторский учебный пример.'
    row = {'pair_id': 'AUTHORED-only', 'split': 'train', 'document_text': 'Авторский учебный источник.',
           'model_output': answer, 'spans': [], 'clean': True, 'source_dataset': 'gold_v3'}
    path = tmp_path / 'train.jsonl'
    path.write_text(json.dumps(row, ensure_ascii=False) + '\n')
    entry = {'sha256': sha256(path), 'bytes': path.stat().st_size, 'pairs': 1}
    assert inputs.train_jsonl(path, entry, entry['sha256']) == [row]
    with pytest.raises(ValueError, match='byte identity'):
        inputs.train_jsonl(path, entry, '0' * 64)
    row['clean'] = False
    path.write_text(json.dumps(row, ensure_ascii=False) + '\n')
    entry.update(sha256=sha256(path), bytes=path.stat().st_size)
    with pytest.raises(ValueError, match='geometry/QC failed'):
        inputs.train_jsonl(path, entry, entry['sha256'])
    row['clean'] = True
    row['split'] = 'val'
    path.write_text(json.dumps(row, ensure_ascii=False) + '\n')
    entry.update(sha256=sha256(path), bytes=path.stat().st_size)
    with pytest.raises(ValueError, match='TRAIN-only'):
        inputs.train_jsonl(path, entry, entry['sha256'])


def test_prospective_plan_preserves_original_FAIL_and_all_numerical_rules():
    p, old, failed, audited = r.check_plan('fixtures')
    assert failed['conclusion'] == 'failure' and failed['repeat_authorized'] is False
    assert audited['complete_fresh_bundles_retained'] == 108
    assert p['new_fresh_bundles_authorized'] == len(r.BUNDLES) == 6
    assert p['original_selector'] == old['selector']
    assert old['selector']['FPR_limit'] == .40 and old['selector']['soft_preference'] == .35
    assert p['full_TRAIN_fit_authorized'] is p['VAL_inference_authorized'] is p['held_authorized'] is False


def test_source_verification_binds_original_failure_and_rejects_second_completion_dispatch(tmp_path, monkeypatch):
    names = [r.audit.RECEIPT, r.AUDIT, r.FIXTURES, r.original.PREFLIGHT,
             'data/levers_v6_registry_approval.json', 'data/v6_next_preparation_approval.json',
             'data/auxiliary_registry_v6_approval.json']
    runs, artifacts = {}, {}
    for i, name in enumerate(names):
        source = 'AUTHORED-source-' + str(i)
        art = 'AUTHORED-artifact-' + str(i)
        conclusion = 'failure' if i == 0 else 'success'
        receipt = {'run_id': source, 'head_sha': 'AUTHORED-SHA', 'conclusion': conclusion,
                   'event': 'push', 'artifact_id': art, 'artifact_name': art,
                   'artifact_digest_from_GitHub': 'AUTHORED-DIGEST'}
        write_json(tmp_path / name, receipt)
        runs[source] = {'id': source, 'head_sha': 'AUTHORED-SHA', 'status': 'completed',
                        'conclusion': conclusion, 'run_attempt': 1, 'event': 'push'}
        artifacts[art] = {'expired': False, 'workflow_run': {'id': source}, 'name': art, 'digest': 'AUTHORED-DIGEST'}
    dispatches = [{'id': 'AUTHORED-CURRENT', 'head_branch': 'arena/a09b0669-smarty-chumkov',
                   'display_title': 'Technical completion SELECT47545219874 / complete'}]
    monkeypatch.setenv('GITHUB_RUN_ID', 'AUTHORED-CURRENT')
    def response(command):
        endpoint = command[-1]
        if 'actions/workflows/' in endpoint:
            value = {'workflow_runs': dispatches}
        elif 'actions/artifacts/' in endpoint:
            value = artifacts[endpoint.rsplit('/', 1)[-1]]
        else:
            value = runs[endpoint.rsplit('/', 1)[-1]]
        return json.dumps(value).encode()
    monkeypatch.setattr(r.subprocess, 'check_output', response)
    r.verify_source_metadata(tmp_path)
    dispatches.append(dict(dispatches[0], id='AUTHORED-SECOND'))
    with pytest.raises(ValueError, match='no numerical retry'):
        r.verify_source_metadata(tmp_path)
    dispatches.pop()
    runs['AUTHORED-source-0']['conclusion'] = 'success'
    with pytest.raises(ValueError, match='run identity differs'):
        r.verify_source_metadata(tmp_path)


def test_preserve_entire_original_TRAIN_cache_not_only_parent_ID_subset(tmp_path):
    cache = tmp_path / 'features.jsonl'
    rows = [dict(pair_id='AUTHORED-PARENT', split='train', table={'input': 1}),
            dict(pair_id='AUTHORED-OLD-AUGMENTATION', split='train', table={'input': 2}),
            dict(pair_id='VAL-NOT-ADMITTED', split='val', table={'input': 3})]
    cache.write_text(''.join(json.dumps(row) + '\n' for row in rows))
    result = inputs.read_train_cache(cache, {'AUTHORED-PARENT'})
    assert set(result) == {'AUTHORED-PARENT', 'AUTHORED-OLD-AUGMENTATION'}
    assert result['AUTHORED-OLD-AUGMENTATION'] == {'input': 2}
