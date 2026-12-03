"""Synthetic feature/augmentation/export regressions, separate from acceptance."""
import math

import pytest

from spanver import claim_evidence as evidence, fresh_ranker
from spanver.claims import candidate_spans
from spanver.local_ranker import predict_trees
from tools.detector_augmentation import generate


def test_alignment_preserves_number_and_negation_signals_even_at_full_word_overlap():
    numbers = dict(zip(evidence.FEATURE_NAMES, evidence.EvidenceContext('Цех собрал 38 насосов.').features('Цех собрал 64 насоса.')))
    assert numbers['aligned_number_missing'] == 1
    assert numbers['aligned_number_changed'] == 1
    negation = dict(zip(evidence.FEATURE_NAMES, evidence.EvidenceContext('Трамвай не прибыл к остановке.').features('Трамвай прибыл к остановке.')))
    assert negation['aligned_content_recall'] == 1
    assert negation['aligned_negation_changed'] == 1
    assert negation['exact_normalized_fragment'] == 0


def test_feature_schema_is_position_independent_and_does_not_claim_model_channels():
    fragment = 'Цех собрал 64 насоса.'
    answer = fragment + ' ' + fragment
    context = fresh_ranker.Context(answer, 'Цех собрал 38 насосов.')
    first, support = context.vector(fragment, 0, len(fragment)-1)
    # A fresh context prevents a cache from hiding a position-dependent bug.
    second, other_support = fresh_ranker.Context(answer, 'Цех собрал 38 насосов.').vector(fragment, len(fragment)+1, len(answer)-1)
    assert first == second and support == other_support
    assert len(first) == len(fresh_ranker.FEATURE_NAMES) == 57
    assert all(math.isfinite(value) for value in first)
    assert not any('attention' in name or 'cosine' in name for name in fresh_ranker.FEATURE_NAMES)


def test_train_derived_microclaims_are_reproducible_and_have_exact_local_labels():
    train = [{'pair_id': 'synthetic-train', 'split': 'train', 'document_text':
              'Мастерская изготовила 38 медных насосов для городской станции. Уровень воды оказался выше безопасной отметки.'}]
    first, report = generate(train, limit=10)
    second, repeat = generate(train, limit=10)
    assert first == second and report == repeat
    assert first and report['val_or_semantic_or_held_used'] is False
    assert any(pair['synthetic_label_rule'].startswith('local_') for pair in first)
    assert len({pair['pair_id'] for pair in first}) == len(first)
    for pair in first:
        assert pair['split'] == 'train' and pair['derived_from_pair_id'] == 'synthetic-train'
        for gold in pair['spans']:
            assert pair['model_output'][gold['start']:gold['end']+1] == gold['text']
            assert any(start == gold['start'] and end == gold['end'] for start, end, _ in candidate_spans(pair['model_output']))


def test_stdlib_forest_export_matches_a_fresh_synthetic_fit():
    np = pytest.importorskip('numpy')
    pytest.importorskip('sklearn')
    from tools.train_detector_ranker import fit, export
    width = len(fresh_ranker.FEATURE_NAMES)
    X = np.asarray([[float((i+j) % 7) for j in range(width)] for i in range(100)])
    y = np.asarray([int(row[0] > 3) for row in X])
    model = fit(X, y, np.ones(100), {'max_iter': 5, 'max_leaf_nodes': 3, 'min_samples_leaf': 5})
    forest = export(model)
    expected = model.predict_proba(X)[:, 1]
    assert np.max(np.abs(expected-np.asarray([predict_trees(forest, row) for row in X]))) < 1e-12
