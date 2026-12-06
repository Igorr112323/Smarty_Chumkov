import json

import pytest

from spanver import ensemble, fresh_ranker, lexical_v6
from spanver import levers_runtime_v6 as runtime
from tools.levers_learning_v6 import build_pool, score_validation


def forest(width, value=0., *, identity=False):
    return {'n_features': width, 'baseline': value, 'trees': [[{'leaf': True, 'v': 0.}]],
            **({'link': 'identity'} if identity else {})}


def test_full_research_runtime_table_matches_offline_route_with_real_five_channel_slots(monkeypatch):
    pytest.importorskip('numpy')
    from spanver import precision, multispan
    monkeypatch.setattr(precision, 'apply', lambda table, *a: table)
    monkeypatch.setattr(multispan, 'with_units', lambda table, *a: table)
    answer = 'Лаборатория Альфа проверила 12 медных деталей.'
    pair = {'pair_id': 'authored', 'split': 'train', 'document_text': answer, 'model_output': answer, 'spans': []}
    idf = lexical_v6.fit_idf([pair])
    pool = build_pool([pair], idf)
    rows = []
    for i, (start, end) in enumerate(pool.coords):
        stats = [float(j) / 50. for j in range(20)]
        rows.append({'start': int(start), 'end': int(end), 'text': answer[start:end + 1],
            'vector': list(pool.base[i]), 'features': [0.] * 17,
            'head_vector': list(pool.base[i]) + stats + [.9], 'risk': .9})
    table = {'rows': rows, 'gate_probability': .1}
    families = ('context_compatibility', 'phrase_coverage')
    width = len(fresh_ranker.FEATURE_NAMES) + len(lexical_v6.columns(families))
    size = len(fresh_ranker.PAIR_FEATURE_NAMES)
    models = {'lexical': forest(width), 'head': forest(len(ensemble.FEATURE_NAMES), .2, identity=True),
              'gate': {'w': [0.] * size, 'mu': [0.] * size, 'sd': [1.] * size, 'b': 0.}}
    _, offline = score_validation(pool, {'authored': table}, models['lexical'], models['gate'], models['head'], families)
    online = runtime.score_table(table, answer, answer, idf, families, models)
    assert online == offline['authored']
    assert all(r['risk'] == pytest.approx(.47) for r in online['rows'])
    assert all(r['head_vector'][57:-1] == [float(j) / 50. for j in range(20)] for r in online['rows'])
    assert all(r['head_vector'][-1] == .5 for r in online['rows'])
    assert table['rows'][0]['head_vector'][-1] == .9  # no source/cache mutation


def test_unbound_or_product_promotion_manifest_fails_before_encoder_or_models(tmp_path, monkeypatch):
    manifest = {'schema': runtime.SCHEMA, 'runtime_promoted': True, 'held_opened': False}
    (tmp_path / 'candidate.json').write_text(json.dumps(manifest))
    monkeypatch.setattr(runtime.model_runtime, 'load_bundle', lambda *a: pytest.fail('must fail before model open'))
    with pytest.raises(ValueError, match='scope/schema'):
        runtime.Predictor(tmp_path, 'missing-encoder')


def test_frozen_model_and_parent_symlinks_are_not_accepted(tmp_path):
    target = tmp_path / 'real'; target.write_text('authored fixture')
    alias = tmp_path / 'alias'; alias.symlink_to(target)
    with pytest.raises(ValueError, match='nonlinked'):
        runtime.digest(alias)
