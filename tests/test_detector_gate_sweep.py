"""Exact joint sweep must agree with full frozen evaluator at EVERY toy point."""
import itertools

import pytest

from spanver import ranker
from spanver.evaluate import metrics
from tools.sweep_detector import compact, objective, sweep_gated


def test_joint_sweep_additive_counts_equal_full_evaluator_for_all_threshold_pairs(tmp_path):
    np = pytest.importorskip('numpy')
    texts = ['Лист медный.', 'Брус серый.', 'Круг синий.']
    pairs = [{'pair_id': str(i), 'model_output': text, 'spans': [{'start': 0, 'end': len(text)-1}] if i == 0 else []}
             for i, text in enumerate(texts)]
    tables = {str(i): {'rows': [{'start': 0, 'end': len(text)-1, 'text': text, 'features': [1.0]*17, 'risk': risk}],
                       'config': {'max_spans': 1, 'nms_iou': .1}, 'gate_probability': probability, 'gate': .5}
              for i, (text, risk, probability) in enumerate(zip(texts, (.43127, .6, .3), (.8, .4, .7)))}
    output = tmp_path / 'grid.npz'
    config, result, curve, details = sweep_gated(pairs, tables, full_grid_path=output)
    full = np.load(output)
    all_feasible = []
    for i, threshold in enumerate(full['thresholds']):
        for j, gate in enumerate(full['gates']):
            measured = metrics(pairs, lambda pair: ranker.decode_candidates(tables[pair['pair_id']], threshold=threshold, gate=gate))
            expected = [[measured[level][key] or 0 for key in ('tp', 'fp', 'fn', 'tn')]
                        for level in ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level')]
            assert full['counts'][i, j].tolist() == expected
            if measured['token_level']['fpr'] <= .35:
                all_feasible.append((objective({'raw': compact(measured), 'threshold': float(threshold)})+(float(gate),), measured))
    best = max(all_feasible, key=lambda row: row[0])[1]
    assert compact(best) == compact(result)
    assert result['span_level']['f1'] == 1.0
    assert config['threshold'] == .43127 and config['gate'] == .8
    assert details['total_points'] == len(full['thresholds'])*len(full['gates'])
    assert curve
