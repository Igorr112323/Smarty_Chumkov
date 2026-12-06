"""Authored, corpus-free fixtures. Run through the consolidation CI only."""
import copy
from pathlib import Path
import pytest
from tools import stage1_tradeoff as c


def fake_policy():
    return {'thresholds': {'number': .5, 'entity': .6, 'unsupported_addition': .55, 'contradiction': .4, 'scope': .7},
            'margin': .01, 'gate': .2, 'nms_iou': .1, 'max_spans': 3, 'secondary_threshold': 0.}


def cohort():
    rows = [{'pair_id': f'authored-{i}', 'split': 'train', 'document_text': 'Число 10.',
             'model_output': 'Число 20.', 'spans': ([{'start': 0, 'end': 8, 'type': 'number', 'text': 'Число 20.'}] if i == 0 else [])}
            for i in range(2)]
    tables = {q['pair_id']: {'gate_probability': .8, 'rows': [{'start': 0, 'end': 8, 'risk': .7 if i == 0 else .6,
               'precision_type': 'number'}]} for i, q in enumerate(rows)}
    return rows, tables


def test_axis_complete_fixed_path():
    p = {'axis': {'minimum': -1.000001, 'maximum': 1.000001,
                 'integer_grid_min': -1000, 'integer_grid_max': 1000, 'divisor': 1000}}
    values = c.axis(p)
    assert len(values) == 2003 and values == sorted(set(values))
    assert values[0] == -1.000001 and values[-1] == 1.000001 and values[1001] == 0.


def test_shift_preserves_every_other_knob_and_source():
    base = fake_policy(); before = copy.deepcopy(base)
    own = c.shifted(base, .125)
    assert base == before
    assert {k:v for k,v in own.items() if k != 'thresholds'} == {k:v for k,v in base.items() if k != 'thresholds'}
    assert own['thresholds'] == {k:v+.125 for k,v in base['thresholds'].items()}


@pytest.mark.parametrize('bad', [float('nan'), float('inf'), -float('inf'), '0'])
def test_shift_refuses_bad_values(bad):
    with pytest.raises(ValueError): c.shifted(fake_policy(), bad)


def test_decoder_counts_equal_frozen_evaluator_at_every_point():
    import numpy as np
    from spanver.ensemble import decode
    from tools.noise_v6 import pair_counts
    rows, tables = cohort(); values = [-1.000001, 0., .1, .2, 1.000001]
    own = c.decode_counts(rows, tables, fake_policy(), values)
    for i, v in enumerate(values):
        predictions = {q['pair_id']: decode(tables[q['pair_id']], c.shifted(fake_policy(), v)) for q in rows}
        assert np.array_equal(own[i], pair_counts(rows, predictions))
    assert own[-1, :, :2].sum() == 0


@pytest.mark.parametrize('role', ['val', 'held', 'test', None])
def test_no_non_train_rows(role):
    rows, tables = cohort(); rows[0]['split'] = role
    with pytest.raises(ValueError, match='TRAIN-only'): c.decode_counts(rows, tables, fake_policy(), [0.])


def test_missing_or_extra_scores_rejected():
    rows, tables = cohort(); del tables[rows[0]['pair_id']]
    with pytest.raises(ValueError): c.decode_counts(rows, tables, fake_policy(), [0.])


def test_best_uses_realized_budget_not_interpolation():
    import numpy as np
    m = np.asarray([[[2, 0, 0, 2, 2, 0, 8]], [[1, 0, 1, 1, 1, 1, 9]], [[0, 0, 2, 0, 0, 2, 10]]])
    assert c.best_index(m, [-.1, 0., 1.], .2) == 0
    assert c.best_index(m, [-.1, 0., 1.], .1) == 1
    assert c.best_index(m, [-.1, 0., 1.], .0) == 2


def test_grid_need_not_be_monotone_and_no_feasible_is_error():
    import numpy as np
    m = np.asarray([[[1, 3, 1, 2, 3, 1, 7]], [[2, 1, 0, 2, 4, 1, 6]], [[1, 0, 1, 1, 2, 2, 8]]])
    assert c.best_index(m, [-1., 0., 1.], .3) == 2
    with pytest.raises(ValueError, match='endpoint'): c.best_index(m, [-1., 0., 1.], .1)


def test_incremental_bootstrap_matches_direct_at_all_points():
    import numpy as np
    from tools.bootstrap_v6 import weights, rates
    rng = np.random.default_rng(81)
    m = rng.integers(0, 8, size=(7, 5, 7)); m[3] = m[2]
    w = weights(5, 1000, 5)
    actual = c.incremental_intervals(m, w)
    expected = [np.quantile(rates(w @ cell), [.025, .975], axis=0, method='linear').T.tolist() for cell in m]
    assert actual == expected


def test_component_bootstrap_resamples_whole_components():
    import numpy as np
    from tools.bootstrap_v6 import weights
    m = np.arange(3*4*7).reshape(3,4,7)
    groups = [[0, 2], [1, 3]]; p = {'resamples': 1000, 'seed': 15}
    actual = c.curve_intervals(m, groups, p)
    gm = np.stack([m[:,g,:].sum(axis=1) for g in groups], axis=1)
    assert actual['document_source_components'] == c.incremental_intervals(gm, weights(2,1000,16))
    assert actual['whole_pair_sensitivity'] == c.incremental_intervals(m, weights(4,1000,15))


def test_zero_denominators_finite():
    import numpy as np
    actual = c.incremental_intervals(np.zeros((2, 3, 7), dtype=int), np.ones((1000, 3), dtype=int))
    assert actual == [[[0.,0.],[0.,0.]], [[0.,0.],[0.,0.]]]


def test_no_models_really_blocks_old_fits_and_inference():
    from tools import final_numeric_v6 as n
    from spanver import model_runtime
    before = n.fit_base
    with c.no_models():
        with pytest.raises(AssertionError): n.fit_base(None)
        with pytest.raises(AssertionError): n.score_base(None)
        with pytest.raises(AssertionError): n.select_policy(None)
        with pytest.raises(AssertionError): model_runtime.load_bundle(None)
    assert n.fit_base is before


@pytest.mark.parametrize('stage', ['curve', 'curve-fixtures'])
def test_context_refuses_workspace(stage, monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='manual CI'): c.context(stage)


def test_raw_manifest_rejects_path_escape(tmp_path):
    from tools.protocol_common import write_json, sha256
    write_json(tmp_path/'numerical-files.json', [{'path':'../escape','bytes':0,'sha256':'0'*64}])
    write_json(tmp_path/'receipt.json', {'raw_manifest_sha256':sha256(tmp_path/'numerical-files.json')})
    with pytest.raises(ValueError, match='contained'): c.verify_raw(tmp_path, tmp_path/'receipt.json')


def test_csv_and_svg_complete_from_existing_values(tmp_path):
    import numpy as np
    m = np.asarray([[[1,0,0,1,0,0,1],[0,1,0,0,1,0,0]], [[0,0,1,0,0,1,1],[0,0,0,0,0,0,1]]])
    ci = c.curve_intervals(m, [[0],[1]], {'resamples':1000,'seed':4})
    pts = [c.table_point(i,m,[-1.,1.],ci) for i in range(2)]
    c.write_csv(tmp_path/'curve.csv', pts); c.svg(pts, {'0.4':pts[1]}, tmp_path/'curve.svg')
    assert len((tmp_path/'curve.csv').read_text().splitlines()) == 3
    assert 'pointwise' in (tmp_path/'curve.svg').read_text()
    assert 'document_source_SpanF1_low' in (tmp_path/'curve.csv').read_text()


def test_limitations_are_not_laundered():
    for fragment in ['selection-optimistic','NOT unbiased','not simultaneous','not the optimum','model/annotation']:
        assert fragment in c.LIMITS
