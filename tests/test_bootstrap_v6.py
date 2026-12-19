"""Authored numerical/pair fixtures only, not corpus quality observations."""
import json

import pytest

from tools import bootstrap_v6 as b
from tools.noise_v6 import check_plan, components, pair_counts


def test_resampling_unit_is_whole_pair_and_seed_is_reproducible():
    np = pytest.importorskip('numpy')
    w = b.weights(5, 1000, 73)
    assert w.shape == (1000, 5) and (w.sum(axis=1) == 5).all()
    assert np.array_equal(w, b.weights(5, 1000, 73))
    with pytest.raises(ValueError): b.weights(5, 999, 73)


def test_micro_ratio_of_summed_counts_is_not_mean_of_pair_ratios():
    np = pytest.importorskip('numpy')
    counts = np.array([[1, 0, 0, 1, 1, 0, 2], [0, 8, 2, 0, 8, 2, 1]])
    r = b.rates(counts.sum(axis=0))
    assert r[0] == pytest.approx(2 / 12)
    assert r[1] == pytest.approx(9 / 12)
    assert r[0] != b.rates(counts)[:, 0].mean()


def test_identical_predictions_have_zero_paired_delta_not_universal_zero_MDE():
    np = pytest.importorskip('numpy')
    a = np.array([[1, 0, 1, 8, 2, 4, 16], [0, 2, 0, 0, 5, 0, 18], [2, 1, 0, 5, 1, 0, 7]])
    w = b.weights(3, 1000, 1)
    result = b.paired_summary(a, a, w, family_size=11)
    for level in b.LEVELS:
        assert result[level]['paired_delta_CI95_percentile'] == [0., 0.]
        assert result[level]['centered_bootstrap_p_two_sided'] == 1.
        assert result[level]['approx_MDE_alpha05_power80'] is None
    assert b.control_summary(a, w)['SpanF1']['approx_MDE_two_independent_equal_precision_alpha05_power80'] > 0


def test_Holm_adjustment_is_monotone_and_not_uncorrected_p():
    adjusted = b.holm({'c': .03, 'a': .001, 'b': .02})
    assert adjusted == {'a': .003, 'b': .04, 'c': .04}
    with pytest.raises(ValueError): b.holm({'bad': float('nan')})


def test_zero_denominator_follows_frozen_zero_convention():
    np = pytest.importorskip('numpy')
    assert np.array_equal(b.rates(np.zeros((2, 7))), np.zeros((2, 2)))
    with pytest.raises(ValueError): b.rates([1, -1, 2, 3, 4, 5, 6])


def test_pair_membership_cannot_be_silently_changed():
    np = pytest.importorskip('numpy')
    with pytest.raises(ValueError, match='same frozen pair'):
        b.paired_summary(np.ones((2, 7)), np.ones((3, 7)), b.weights(2, 1000, 1), family_size=1)


def test_closed_noise_receipt_rejects_even_dangling_symlink_before_plan(tmp_path, monkeypatch):
    import tools.noise_v6 as noise
    p = tmp_path / 'data/v6_next_noise_receipt.json'
    p.parent.mkdir(); p.symlink_to(tmp_path / 'absent')
    monkeypatch.setattr(noise, '_object', lambda *a: pytest.fail('receipt must precede plan open'))
    with pytest.raises(ValueError, match='cannot be repeated'): check_plan(tmp_path)


def test_grouping_preserves_shared_document_but_does_not_open_corpus():
    pairs = [{'pair_id': str(i), 'document_text': d, 'doc_ids': []} for i, d in enumerate(('Ёж и сплав.', 'Другой учебный текст.', 'Ёж и сплав.'))]
    assert components(pairs) == [[0, 2], [1]]


def test_count_vectors_come_from_unchanged_pair_evaluator():
    pytest.importorskip('numpy')
    pairs = [{'pair_id': 'authored', 'model_output': 'Медный сплав.', 'spans': [{'start': 0, 'end': 11, 'type': 'number'}]}]
    assert pair_counts(pairs, {'authored': [{'start': 0, 'end': 11, 'type': 'number'}]}).tolist() == [[1, 0, 0, 2, 0, 0, 0]]
    with pytest.raises(ValueError, match='cohort'): pair_counts(pairs, {})
