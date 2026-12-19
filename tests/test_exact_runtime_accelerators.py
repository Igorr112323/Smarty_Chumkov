"""Authored exactness/security/coverage only; never real weights or latency."""
import copy
import math
import random

import pytest
from spanver import batched_features, exact_forests, fast_features, model_features
from spanver.local_ranker import predict_trees


def forest():
    return {'kind': 'hgb', 'baseline': .35, 'n_features': 3,
            'trees': [[{'leaf': False, 'f': 1, 't': .5, 'l': 1, 'r': 2},
                       {'leaf': True, 'v': -.2}, {'leaf': True, 'v': .3}],
                      [{'leaf': True, 'v': -.04}]]}


def test_specialization_keeps_original_order_threshold_equality_and_nan_route_exactly():
    model = forest(); predict = exact_forests.compile_forest(model)
    randomizer = random.Random(17)
    vectors = [[0., v, 0.] for v in (.5, math.nextafter(.5, -math.inf), math.nextafter(.5, math.inf), float('nan'))]
    vectors += [[randomizer.uniform(-100., 100.) for _ in range(3)] for _ in range(1000)]
    assert [predict(v) for v in vectors] == [predict_trees(model, v) for v in vectors]
    with pytest.raises(ValueError, match='width'): predict([1.])


def test_identity_link_preserves_sequential_cancellation_and_clipping():
    model = forest(); model.update(link='identity', baseline=1e12)
    model['trees'] = [[{'leaf': True, 'v': v}] for v in (-1e12, .1, -.3, .25)]
    total = float(model['baseline'])
    for tree in model['trees']: total += tree[0]['v']
    assert exact_forests.compile_forest(model)([0., 0., 0.]) == min(1., max(0., total))


@pytest.mark.parametrize('attack', ['source', 'nan', 'feature', 'cycle', 'alias', 'unreachable', 'baseline'])
def test_only_bounded_numeric_tree_templates_can_be_compiled(attack):
    model = forest()
    if attack == 'source': model['trees'][0][1]['v'] = '__import__("os").system("false")'
    elif attack == 'nan': model['trees'][0][0]['t'] = float('nan')
    elif attack == 'feature': model['trees'][0][0]['f'] = '1] or eval("bad")'
    elif attack == 'cycle': model['trees'][0][0]['l'] = 0
    elif attack == 'alias': model['trees'][0][0]['r'] = 1
    elif attack == 'unreachable': model['trees'][0].append({'leaf': True, 'v': 1.})
    elif attack == 'baseline': model['baseline'] = '0.35'
    with pytest.raises(ValueError): exact_forests.compile_forest(model)


def test_input_model_is_never_mutated_by_specialization():
    model = forest(); saved = copy.deepcopy(model)
    exact_forests.compile_forest(model)([1., 2., 3.])
    assert model == saved


@pytest.mark.parametrize('document', ['', 'учебный документ. другой документ.'])
def test_equal_length_batches_keep_all_original_windows_and_no_cross_request_reuse(document, monkeypatch):
    from tests.test_fast_features import fake_bundle
    bundle, calls = fake_bundle(); batches = []
    def forward_batch(items):
        batches.append(tuple(map(len, items)))
        assert len(items) <= 2 and len(set(map(len, items))) == 1
        return [bundle['forward'](list(ids)) for ids in items]
    monkeypatch.setattr(batched_features, 'BATCH', 2)
    monkeypatch.setattr(batched_features, 'WINDOW_BLOCK', 2)
    monkeypatch.setattr(batched_features, 'CACHE_LIMIT', 1)
    text = ''.join(c*128 for c in 'абвгабвг')+'хвост'
    expected = model_features.answer_token_features(bundle, text, document)
    candidate = dict(bundle, forward_batch=forward_batch)
    for _ in range(2):
        before = len(calls)
        assert fast_features.answer_token_features(candidate, text, document) == expected
        if document: assert len(calls) > before
    if document: assert batches
