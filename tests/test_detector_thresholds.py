"""Exact sweep plumbing uses synthetic data only, never the semantic oracle."""
from copy import deepcopy

from spanver import ranker
from spanver.evaluate import metrics
from tools.sweep_detector import sweep


def table(text, risk):
    return {'rows': [{'start': 0, 'end': len(text)-1, 'text': text, 'risk': risk, 'features': [1.0]*37}],
            'gate_probability': .9, 'gate': .5, 'config': {'max_spans': 1, 'nms_iou': .1}, 'local_mode': False}


def test_sweep_visits_every_exact_score_not_a_coarse_grid_and_keeps_raw_counts():
    good, clean = 'Лист медный.', 'Брус серый.'
    pairs = [{'pair_id': 'positive', 'model_output': good, 'spans': [{'start': 0, 'end': len(good)-1}]},
             {'pair_id': 'negative', 'model_output': clean, 'spans': []}]
    tables = {'positive': table(good, .43127), 'negative': table(clean, .41359)}
    config, result, curve, summaries = sweep(pairs, tables, families=('ranker',), policies=('fitted',))
    assert {row['threshold'] for row in curve} == {0.0, .41359, .43127, 1.0}
    assert config['threshold'] == .43127 and result['span_level']['f1'] == 1.0
    assert result['token_level']['fpr'] == 0.0
    assert summaries[0]['points'] == 4
    for row in curve:
        for matrix in row['raw'].values():
            assert {'tp', 'fp', 'fn', 'tn', 'f1', 'fpr'} == matrix.keys()
    rechecked = metrics(pairs, lambda pair: ranker.decode_candidates(tables[pair['pair_id']], threshold=config['threshold']))
    assert rechecked == result


def test_shared_model_lexical_signal_is_explicit_and_does_not_mutate_gates_or_rows():
    original = table('Синтетический предмет.', .3)
    before = deepcopy(original)
    rescored = ranker.rescore_table(original, 'shared_lexical')
    assert original == before
    assert rescored['gate_probability'] == original['gate_probability']
    assert rescored['gate'] == original['gate']
    assert 0 <= rescored['rows'][0]['risk'] <= 1


def test_default_operating_point_does_not_accidentally_disable_mode_or_silently_bypass_gate(monkeypatch):
    seen = []
    monkeypatch.setattr(ranker, 'decoder_config', lambda: {'threshold': .43127, 'mode_policy': 'global', 'gate_policy': 'fitted'})
    def scorer(answer, document, **kwargs):
        seen.append(kwargs['use_mode'])
        return table(answer, .45)
    monkeypatch.setattr(ranker, 'score_candidates', scorer)
    assert ranker.select_spans('Лист медный.', '')
    assert seen == [False]
    monkeypatch.setattr(ranker, 'decoder_config', lambda: {'threshold': .43127, 'mode_policy': 'fitted', 'gate_policy': 'fitted'})
    assert ranker.select_spans('Лист медный.', '')
    assert seen == [False, True]
