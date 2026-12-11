"""Authored numerical/evidence fixtures only: never real training/VAL/held."""
import copy
import json
from pathlib import Path

import pytest

from tools import boosting_v6_next as b
from tools import type_scorers_v6_next as t
from tools.levers_learning_v6 import build_pool
from spanver import ensemble, lexical_v6, fresh_ranker

PARAMS = {'l2': 5., 'learning_rate': .08, 'leaf_update_rate': .08, 'max_leaf_delta': 3.,
          'max_depth': 3, 'max_leaf_nodes': 15, 'min_samples_leaf': 2, 'seed': 0}


def numerical(n=48, width=3):
    np = pytest.importorskip('numpy')
    return {'vectors': np.asarray([[i/(n+1), i % 3, -i/(n+1)]+[float((i+j) % 7) for j in range(width-3)] for i in range(n)], dtype=float),
        'labels': np.asarray([i % 2 for i in range(n)]), 'quality': np.asarray([i % 2 for i in range(n)], dtype=float), 'weights': np.ones(n)}


def test_real_gold_only_pass_changes_old_leaves_bias_and_adds_trees_not_mixture():
    np = pytest.importorskip('numpy'); pytest.importorskip('sklearn')
    pre = numerical(); gold = copy.deepcopy(pre)
    pre['labels'] = (pre['vectors'][:, 0] > .5).astype(int)
    gold['labels'] = 1-pre['labels']; gold['weights'] *= 4.
    stages = [('silver', pre, 4, False)] + [(f'gold_only_{i}', gold, 2, True) for i in range(3)]
    model, trace = b.fit_sequence(stages, PARAMS)
    assert len(model['trees']) == 10 and len(trace) == 4
    assert trace[0]['gold_leaf_recalibration'] is False
    assert all(r['old_leaf_values_changed'] > 0 and r['before_model_sha256'] != r['after_existing_leaf_updates_sha256'] for r in trace[1:])
    assert all(r['active_weight'] == 192. and r['active_rows'] == 48 for r in trace[1:])
    assert all(r['stdlib_probability_parity_max_abs'] <= 1e-10 and not r['stage_checkpoint_selected_on_VAL'] for r in trace)
    repeated, repeated_trace = b.fit_sequence(stages, PARAMS)
    assert repeated == model and repeated_trace == trace
    assert model['input_conversion'] == 'IEEE754_float32_then_float64'
    before_probs = [b.predictor(b.fit_sequence([stages[0]], PARAMS)[0])(v) for v in pre['vectors'][:2]]
    after = b.predictor(model)
    assert before_probs != [after(v) for v in pre['vectors'][:2]]


def test_changed_feature_domain_unknown_active_label_nan_or_bad_weights_rejected():
    np = pytest.importorskip('numpy'); pytest.importorskip('sklearn')
    source = numerical()
    for key, value in [('vectors', float('nan')), ('labels', -1.), ('weights', -1.)]:
        bad = copy.deepcopy(source)
        if key == 'vectors': bad[key][0, 0] = value
        else: bad[key][0] = value
        with pytest.raises(ValueError): b.fit_sequence([('bad', bad, 1, False)], PARAMS)
    ignored = copy.deepcopy(source); ignored['labels'][0] = -1; ignored['weights'][0] = 0.
    assert b.fit_sequence([('known_only', ignored, 1, False)], PARAMS)[1][0]['active_rows'] == 47
    with pytest.raises(ValueError, match='width'):
        b.fit_sequence([('pre', source, 1, False), ('gold', numerical(width=4), 1, True)], PARAMS)
    with pytest.raises(ValueError): b.predictor({'input_conversion': 'unregistered', 'n_features': 3, 'baseline': 0., 'trees': [[{'leaf': True, 'v': 0.}]]})


def rows():
    result = []
    for i in range(4):
        answer = f'Завод изготовил {i+80} медных деталей. Иванов разрешил передачу материалов.'
        result.append({'pair_id': f'authored-{i}', 'split': 'train', 'source_dataset': 'authored', 'document_text':
            'Завод изготовил 12 медных деталей. Петров запретил передачу материалов. Некоторые изделия прошли контроль.',
            'model_output': answer, 'spans': [{'start': 0, 'end': answer.index('.'), 'text': answer[:answer.index('.')+1], 'type': 'number'}]})
    return result


def test_routing_and_own_features_do_not_read_pair_ids_gold_labels_or_gold_types():
    np = pytest.importorskip('numpy')
    a = rows(); idf = lexical_v6.fit_idf(a); pool = build_pool(a, idf)
    first = t.extract(pool)
    altered = copy.deepcopy(a)
    for i, p in enumerate(altered): p['pair_id'] = f'different-{i}'; p['spans'] = []
    second = t.extract(build_pool(altered, idf))
    assert np.array_equal(first['vectors'], second['vectors']) and np.array_equal(first['routes'], second['routes'])
    assert first['vectors'].shape[1] == len(t.FEATURE_NAMES) == 102
    assert t.route('scope') == 'contradiction'
    assert len({tuple(t.columns(f)) for f in t.FAMILIES}) == 4
    with pytest.raises(ValueError): t.route('gold_type_only')
    with pytest.raises(ValueError): t.columns('temporal')


def test_per_route_matrices_are_disjoint_not_one_common_forest_with_four_cuts():
    np = pytest.importorskip('numpy')
    a = rows(); pool = build_pool(a, lexical_v6.fit_idf(a)); typed = t.extract(pool)
    # Numerical fixture routing independent of semantic correctness; every
    # candidate occurs exactly once in one of four separately fitted matrices.
    typed['routes'] = np.asarray([t.FAMILIES[i % 4] for i in range(len(pool.base))])
    sizes = []
    for f in t.FAMILIES:
        matrix, meta = t.lexical_matrix(pool, typed, f)
        sizes.append(len(matrix['labels']))
        assert matrix['vectors'].shape[1] == len(t.columns(f))
        assert meta['routing_uses_gold_types'] is False
    assert sum(sizes) == len(pool.base)


def test_five_real_cached_channels_unchanged_with_projected_head_and_refreshed_risk():
    np = pytest.importorskip('numpy')
    a = rows(); pool = build_pool(a, lexical_v6.fit_idf(a)); typed = t.extract(pool)
    cache = {}
    for p, (left, right) in zip(pool.pairs, pool.offsets):
        cache[p['pair_id']] = {'rows': [{'start': int(pool.coords[j,0]), 'end': int(pool.coords[j,1]),
            'head_vector': list(pool.base[j])+[i/100. for i in range(20)]+[.876]} for j in range(left,right)]}
    forest = {'n_features': 102, 'baseline': 0., 'trees': [[{'leaf': True, 'v': 0.}]]}
    matrix = t.head_matrix(pool, typed, cache, {'common': forest}, architecture='common_union')
    assert matrix['vectors'].shape[1] == 123
    assert list(matrix['vectors'][0,102:122]) == [i/100. for i in range(20)]
    assert np.all(matrix['vectors'][:,-1] == .5)
    # The same five channels, but own feature projection and actual separate
    # head matrix, not fabricated 0s for unavailable auxiliary channels.
    for f in set(typed['routes']):
        ff = {'n_features': len(t.columns(str(f))), 'baseline': 0., 'trees': [[{'leaf': True, 'v': 0.}]]}
    heads = {f: {'n_features': len(t.columns(f)), 'baseline': 0., 'trees': [[{'leaf': True, 'v': 0.}]]} for f in t.FAMILIES}
    f = str(typed['routes'][0]); own = t.head_matrix(pool, typed, cache, heads, architecture='separate_type', family=f)
    assert own['vectors'].shape[1] == len(t.columns(f))+21
    assert list(own['vectors'][0,-21:-1]) == [i/100. for i in range(20)]


def test_projected_quality_head_export_width_and_stdlib_probabilities(tmp_path):
    np = pytest.importorskip('numpy'); pytest.importorskip('sklearn')
    from tools.run_v6_next import execute_spec, matrix_spec
    from spanver.exact_forests import compile_forest
    params = {'kind': 'quality_regression', 'max_iter': 3, 'max_leaf_nodes': 3, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 2}
    m = numerical(width=123); spec = matrix_spec(tmp_path, 'authored', m, 'head', params)
    estimator, exported, _ = execute_spec(tmp_path, spec, {'head_parameters': params})
    assert exported['n_features'] == 123
    actual = np.asarray([compile_forest(exported)(v) for v in m['vectors']])
    assert np.max(np.abs(np.clip(estimator.predict(m['vectors']),0,1)-actual)) <= 1e-10


def test_per_type_report_keeps_same_pairs_and_does_not_change_overall_matcher():
    from spanver.evaluate import metrics
    p = rows()[0]; p['split'] = 'val'
    pred = {p['pair_id']: [{'start': p['spans'][0]['start'], 'end': p['spans'][0]['end'], 'type': 'entity'}]}
    overall = metrics([p], lambda own: pred[own['pair_id']])
    typed = t.per_type_metrics([p], pred)
    assert overall['span_level']['tp'] == 1  # original untyped matcher unchanged
    assert typed['number']['val']['span_level']['fn'] == 1
    assert typed['entity']['val']['span_level']['fp'] == 1
    assert all(r['val']['n_pairs'] == 1 for r in typed.values())


def test_context_and_terminal_receipt_refuse_before_any_data_or_plan(monkeypatch, tmp_path):
    import tools.run_v6_next as run
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='first-attempt'): run.context()
    file = tmp_path / 'data/v6_next_experiment_receipt.json'; file.parent.mkdir(); file.symlink_to(tmp_path / 'missing')
    with pytest.raises(ValueError, match='cannot be repeated'): run.check_plan(tmp_path)


def test_actual_successful_preparation_closed_guard_and_prediction_free_aggregate():
    from tools.prepare_v6_next import check_plan
    root = Path(__file__).resolve().parent.parent
    a = json.loads((root / 'data/v6_next_preparation_approval.json').read_text())
    assert a['conclusion'] == 'success' and a['run_id'] == 47520037661 and a['cohort_pairs'] == 250
    assert a['new_human_labels_received'] == 0 and a['human_AB_agreement'] is None
    with pytest.raises(ValueError, match='cannot be repeated'): check_plan()
