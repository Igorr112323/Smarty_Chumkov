import copy
import json
from pathlib import Path

import pytest

from spanver import ensemble, fresh_ranker, lexical_v6
from tools.levers_learning_v6 import (assign_folds, build_pool, candidate_matrix,
    contribution, fit_one, gate_matrix, head_matrix, mine_candidates, relabel,
    score_validation, take, weak_targets)


def pair(n, *, answer=None, document=None, positive=False, split='train'):
    answer = answer or f'Проект Альфа {n} получил 18 медных деталей.'
    return {'pair_id': f'authored-{n}', 'split': split, 'document_text': document or answer,
            'model_output': answer, 'spans': [{'start': 0, 'end': len(answer) - 1, 'text': answer, 'type': 'number'}] if positive else [],
            'clean': not positive, 'source_dataset': 'authored_fixture'}


def weak(n=1, *, label=1):
    p = pair(n, answer='В цехе произвели 18 деталей.')
    start = p['model_output'].index('18')
    p.update(weak_pair_label=label, weak_fact_units=[{'start': start, 'end': start + 1, 'text': '18'}],
             boundary_gold_available=False, supervision_role='weak_candidate_classification_only_NOT_boundary_gold')
    return p


def feature_values(answer, document):
    idf = lexical_v6.fit_idf([pair(1, document=document)])
    ctx = lexical_v6.Context(answer, document, idf)
    return dict(zip(lexical_v6.FEATURE_NAMES, ctx.vector(answer, 0, len(answer) - 1)))


def test_contextual_number_is_not_licensed_by_same_digits_in_unrelated_fact():
    answer = 'Проект Альфа закупил 12 станков.'
    supported = feature_values(answer, answer)
    unrelated = feature_values(answer, 'Проект Альфа закупил 17 станков. Проект Бета купил 12 книг.')
    assert supported['context_compatibility:number_context_min'] > unrelated['context_compatibility:number_context_min']
    assert unrelated['context_compatibility:number_global_missing'] == 0.
    assert unrelated['context_compatibility:number_present_wrong_context'] > 0.


def test_fuzzy_abbreviations_are_within_document_not_fact_tables():
    features = feature_values('НИЦ выпустил отчёт.', 'Научный Исследовательский Центр выпустил отчёт.')
    assert features['fuzzy_entities:name_alias_fraction'] > 0.
    unknown = feature_values('НИЦ выпустил отчёт.', 'Компания Альфа выпустила отчёт.')
    assert unknown['fuzzy_entities:name_alias_fraction'] == 0.


def test_phrase_coverage_catches_one_unsupported_clause_and_preserves_raw_offsets():
    document = 'Фабрика изготовила медные скобы; лаборатория проверила качество.'
    clean = feature_values(document, document)
    changed = feature_values('Фабрика изготовила медные скобы; оркестр подарил миллионы.', document)
    assert clean['phrase_coverage:clause_content_min'] > changed['phrase_coverage:clause_content_min']


def test_idf_is_train_document_frequency_not_validation_or_label_statistics():
    a, b = pair(1, document='Редкий сплав. Общий металл.'), pair(2, document='Общий металл.')
    state = lexical_v6.fit_idf([a, b, copy.deepcopy(a)])
    assert state['documents'] == 2
    assert state['idf'][lexical_v6.canonical('редкий')] > state['idf'][lexical_v6.canonical('общий')]
    stripped = [{'split': 'train', 'document_text': p['document_text']} for p in (a, b)]
    assert lexical_v6.fit_idf(stripped) == state
    with pytest.raises(ValueError, match='TRAIN'):
        lexical_v6.fit_idf([dict(a, split='val')])


def test_all_feature_families_fixed_width_local_bounded_cache_and_unicode_slices():
    answer = 'Ёж получил 12 деталей. Ёж получил 12 деталей.'
    idf = lexical_v6.fit_idf([pair(1, document=answer)])
    ctx = lexical_v6.Context(answer, answer, idf)
    first = ctx.vector(answer[:21], 0, 20)
    assert len(first) == len(lexical_v6.FEATURE_NAMES) == 32
    assert sum(len(lexical_v6.columns((family,))) for family in lexical_v6.FAMILIES) == 32
    assert ctx.vector(answer[:21], 0, 20) == first
    assert len(ctx.cache) == 1
    assert not lexical_v6.Context(answer, answer, idf).cache
    with pytest.raises(ValueError):
        lexical_v6.columns(('unknown',))
    with pytest.raises(ValueError):
        lexical_v6.columns(('idf_overlap', 'idf_overlap'))


def test_rufacts_short_units_are_anchors_not_boundary_iou_targets_or_implicit_clean():
    p = weak()
    full = (0, len(p['model_output']) - 1)
    start = p['weak_fact_units'][0]['start']
    coords = [full, (start, start + 1), (0, 5)]
    assert weak_targets(p, coords) == [1, -1, -1]
    assert weak_targets(dict(p, weak_pair_label=0), coords) == [0, 0, 0]
    assert p['spans'] == []  # must not erase positive classification
    assert weak_targets(dict(p, weak_fact_units=[]), coords) == [1, -1, -1]
    with pytest.raises(ValueError):
        weak_targets(dict(p, split='val'), coords)
    with pytest.raises(ValueError):
        weak_targets(dict(p, boundary_gold_available=True), coords)


def test_training_matrix_rejects_val_and_weights_only_explicit_weak_targets():
    np = pytest.importorskip('numpy')
    rows = [pair(1), pair(2, positive=True)]
    idf = lexical_v6.fit_idf(rows)
    pool = build_pool(rows, idf)
    m, metadata = candidate_matrix([pool], ('phrase_coverage',))
    assert m['vectors'].shape[1] == 57 + 8
    assert metadata['unknown_ignored_rows'] == 0
    with pytest.raises(ValueError, match='VAL'):
        candidate_matrix([relabel(pool, [dict(p, split='val') for p in rows])], ())
    wp = build_pool([weak()], idf)
    wm, _ = candidate_matrix([wp], (), weak_weight=.2)
    assert set(np.unique(wm['labels'])) == {-1, 1}
    assert np.all(wm['weights'][wm['labels'] == -1] == 0.)
    with pytest.raises(ValueError, match='.1-.3'):
        candidate_matrix([wp], (), weak_weight=.5)


def test_mined_weights_double_only_exact_existing_train_candidate_without_new_labels():
    pytest.importorskip('numpy')
    rows = [pair(1, positive=True)]
    pool = build_pool(rows, lexical_v6.fit_idf(rows))
    m, _ = candidate_matrix([pool], ())
    s, e = map(int, pool.coords[0])
    mining = {(rows[0]['pair_id'], s, e): {'target': int(pool.labels[0])}}
    changed, _ = candidate_matrix([pool], (), mining=mining)
    assert changed['weights'][0] == m['weights'][0] * 2.
    assert list(changed['weights'][1:]) == list(m['weights'][1:])
    assert list(changed['labels']) == list(m['labels'])
    mining[(rows[0]['pair_id'], s, e)]['target'] = 1 - int(pool.labels[0])
    with pytest.raises(ValueError, match='target differs'):
        candidate_matrix([pool], (), mining=mining)


def test_oof_groups_document_aliases_and_donors_before_fold_assignment():
    from tools.data_quality import text_hash
    rows = [pair(n) for n in range(9)]
    rows[1]['document_text'] = ' ' + rows[0]['document_text'].lower() + '\n'
    rows[2]['donor_document_sha256'] = text_hash(rows[0]['document_text'])
    folds, r = assign_folds(rows)
    assert folds[rows[0]['pair_id']] == folds[rows[1]['pair_id']] == folds[rows[2]['pair_id']]
    assert sum(r['fold_sizes']) == 9 and r['VAL_examples_consulted'] == 0
    assert assign_folds(rows) == (folds, r)
    with pytest.raises(ValueError, match='never VAL'):
        assign_folds([dict(p, split='val') for p in rows])


def test_mining_uses_oof_probabilities_and_existing_gold_not_score_relabeling():
    p = pair(1, answer='Альфа Бета Гамма', positive=True)
    rows, missing = mine_candidates(p, [(0, 14), (0, 4), (6, 9)], [.1, .9, .8])
    assert {r['kind'] for r in rows} == {'missed_gold_positive', 'FP_like_negative'}
    assert sum(r['target'] for r in rows) == 1
    assert missing['gold_missed_at_fixed_candidate_cut'] == [0]
    assert not missing['gold_without_candidate_at_IoU_half']
    no_candidate, missed = mine_candidates(p, [(0, 1)], [.9])
    assert missed['gold_without_candidate_at_IoU_half'] == [0]
    assert all(r['target'] == 0 for r in no_candidate)
    with pytest.raises(ValueError, match='VAL mining'):
        mine_candidates(dict(p, split='val'), [], [])


def test_fn_recovered_and_fp_added_use_frozen_matching_and_coordinates_not_types():
    p = pair(1, answer='А Б В')
    p['spans'] = [{'start': 0, 'end': 0, 'type': 'entity'}]
    before = {p['pair_id']: [{'start': 4, 'end': 4, 'type': 'number'}]}
    after = {p['pair_id']: [{'start': 0, 'end': 0, 'type': 'entity'}, {'start': 2, 'end': 2, 'type': 'scope'}]}
    c = contribution([p], before, after)
    assert (c['FN_recovered'], c['TP_lost'], c['FP_added'], c['FP_removed']) == (1, 0, 1, 1)


def test_authored_numerical_forest_export_and_raw_npz_round_trip_are_exact(tmp_path):
    np = pytest.importorskip('numpy')
    pytest.importorskip('sklearn')
    from spanver.exact_forests import compile_forest
    from tools.run_levers_v6 import load_matrix, parity, save_matrix
    matrix = {'vectors': np.asarray([[i, i % 3] for i in range(40)], dtype=float),
              'labels': np.asarray([i % 2 for i in range(40)]), 'weights': np.ones(40),
              'quality': np.asarray([i % 2 for i in range(40)], dtype=float)}
    params = {'max_iter': 3, 'max_leaf_nodes': 3, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 2}
    estimator, forest = fit_one('lexical', matrix, params)
    assert forest['n_features'] == 2
    assert parity(estimator, forest, matrix['vectors']) <= 1e-10
    path = tmp_path / 'authored.npz'
    assert len(save_matrix(path, matrix)) == 64
    loaded = load_matrix(path)
    assert all(np.array_equal(loaded[k], matrix[k]) for k in matrix)
    _, again = fit_one('lexical', loaded, params)
    assert again == forest


def test_head_preserves_five_real_cached_channels_and_refreshes_only_lexical_score():
    pytest.importorskip('numpy')
    rows = [pair(1), pair(2, positive=True)]
    pool = build_pool(rows, lexical_v6.fit_idf(rows))
    cache = {}
    for p, (left, right) in zip(pool.pairs, pool.offsets):
        cache[p['pair_id']] = {'rows': [dict(start=int(pool.coords[j, 0]), end=int(pool.coords[j, 1]),
            head_vector=list(pool.base[j]) + [float(i) / 100. for i in range(20)] + [.876]) for j in range(left, right)]}
    forest = {'n_features': 57, 'baseline': 0., 'trees': [[{'leaf': True, 'v': 0.}]]}
    hm = head_matrix(pool, cache, forest, ())
    assert hm['vectors'].shape[1] == len(ensemble.FEATURE_NAMES) == 78
    assert list(hm['vectors'][0, 57:-1]) == [float(i) / 100. for i in range(20)]
    assert all(v == .5 for v in hm['vectors'][:, -1])


@pytest.mark.parametrize('bad', ['local', 'retry', 'held'])
def test_study_refuses_context_before_plan_or_corpus_open(monkeypatch, bad):
    import tools.run_levers_v6 as run
    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '1')
    monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    if bad == 'local':
        monkeypatch.delenv('GITHUB_ACTIONS')
    elif bad == 'retry':
        monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '2')
    else:
        monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    monkeypatch.setattr(run, 'check_plan', lambda: pytest.fail('context must reject before plan'))
    with pytest.raises(ValueError, match='first-attempt'):
        run.main([])


def test_study_completed_dangling_receipt_blocks_plan_open(tmp_path, monkeypatch):
    import tools.run_levers_v6 as run
    monkeypatch.setattr(run, 'ROOT', tmp_path)
    p = tmp_path / 'data/levers_v6_study_receipt.json'
    p.parent.mkdir()
    p.symlink_to(tmp_path / 'missing')
    with pytest.raises(ValueError, match='cannot be repeated'):
        run.check_plan()


def test_baseline_matrix_and_pair_gate_are_bit_identical_to_original_training_helpers():
    np = pytest.importorskip('numpy')
    pytest.importorskip('sklearn')
    from tools.train_detector_ranker import train_rows, fit_pair
    from tools.detector_augmentation import generate
    rows = [pair(i, positive=bool(i % 2)) for i in range(8)]
    augmented, _ = generate(rows, limit=4)
    training = rows + augmented
    x, y, w, _, groups = train_rows(training)
    pool = build_pool(training, None, extended=False)
    matrix, _ = candidate_matrix([pool], ())
    assert np.array_equal(matrix['vectors'], np.asarray(x))
    assert np.array_equal(matrix['labels'], np.asarray(y))
    assert np.array_equal(matrix['weights'], np.asarray(w))
    params = {'max_iter': 3, 'max_leaf_nodes': 3, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 2}
    fitted, _ = fit_one('lexical', matrix, params)
    expected, (gx, gy, gw) = fit_pair(fitted, matrix['vectors'], groups)
    gate = gate_matrix([pool], fitted.predict_proba(matrix['vectors'])[:, 1])
    assert all(np.array_equal(gate[k], a) for k, a in [('vectors', gx), ('labels', gy), ('weights', gw)])
    assert fit_one('gate', gate, {})[1] == expected
