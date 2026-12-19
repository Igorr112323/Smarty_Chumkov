"""Authored curves only; frozen actual profile tests read aggregate metadata, never corpus."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from spanver import v7_product_sweep as s,v7_candidate_stacking as native
from spanver.evaluate import metrics
from tools.protocol_common import sha256


def data(prefix='c'):
    rows=[{'pair_id':prefix+'-error','split':'train','document_text':'AUTHORED source',
           'model_output':'good bad tail','spans':[{'start':5,'end':7,'text':'bad','type':'unsupported_addition'}]},
          {'pair_id':prefix+'-clean','split':'train','document_text':'AUTHORED source',
           'model_output':'clean text','spans':[]}]
    scores={rows[0]['pair_id']:{'coordinates':[[0,3],[5,7],[0,7],[9,12]],'probabilities':[.2,.812345678901,.7,.2]},
            rows[1]['pair_id']:{'coordinates':[[0,4],[0,9],[6,9]],'probabilities':[.812345678901,.4,1.]}}
    return rows,scores


@pytest.mark.parametrize('decoder',native.CONFIGS)
def test_every_exact_breakpoint_parity_with_frozen_full_decoder_evaluator(decoder):
    rows,scores=data();decoders={r['pair_id']:decoder for r in rows}
    result=s.exact_curve(rows,scores,decoders)
    assert len(result['curve'])==len({0.,1.,*[p for x in scores.values() for p in x['probabilities']]})+1
    assert result['curve'][0]['threshold'] is None
    assert .812345678901 in [p['threshold'] for p in result['curve']]
    for point in result['curve']:
        actual=metrics(rows,lambda r:native.decode_policy(r['model_output'],scores[r['pair_id']],{'threshold':point['threshold'],'decoder':decoder}))
        assert point['counts']==s.counts(actual)
        assert point['metrics']['span_level']['tn'] is None and point['metrics']['span_level']['fpr'] is None
        s.recheck(rows,scores,decoders,point)


@pytest.mark.parametrize('boundary_scope', ['none', 'clause', 'sentence'])
@pytest.mark.parametrize('minimum', [1, 3])
def test_already_frozen_extended_postprocessor_uses_full_decoder_not_prefix_assumption(boundary_scope, minimum):
    rows, scores = data()
    decoder = {'max_spans': 3, 'nms_iou': .5, 'min_span_tokens': 1,
               'unit_decoder': {'pooling': 'word_mean', 'min_span_tokens': minimum, 'merge_gap_tokens': 8,
                                'merge_scope': 'clause', 'boundary_scope': boundary_scope, 'max_span_tokens': 32}}
    decoders = {r['pair_id']: decoder for r in rows}
    curve = s.exact_curve(rows, scores, decoders)
    for point in curve['curve']:
        s.recheck(rows, scores, decoders, point)


def test_all_zero_risks_and_explicit_abstain_and_one_endpoints_are_distinct():
    rows, scores = data()
    for scored in scores.values():
        scored['probabilities'] = [0.] * len(scored['probabilities'])
    decoders = {r['pair_id']: native.CONFIGS[0] for r in rows}
    curve = s.exact_curve(rows, scores, decoders)
    assert [p['threshold'] for p in curve['curve']] == [None, 1., 0.]
    for point in curve['curve']:
        s.recheck(rows, scores, decoders, point)
    assert curve['curve'][0]['counts'] == curve['curve'][1]['counts']
    assert curve['curve'][1]['counts'] != curve['curve'][2]['counts']


def test_curve_does_not_mutate_source_scores_decoders_rows_or_gold():
    rows, scores = data()
    decoders = {r['pair_id']: deepcopy(native.CONFIGS[0]) for r in rows}
    before = deepcopy((rows, scores, decoders))
    s.development_profile(rows, scores, decoders)
    assert (rows, scores, decoders) == before


def test_sparse_raw_per_pair_events_reconstruct_all_curve_matrices():
    rows,scores=data();d={r['pair_id']:native.CONFIGS[0] for r in rows};result=s.exact_curve(rows,scores,d);raw=result['raw_matrix']
    for index,threshold in enumerate(raw['curve_thresholds']):
        per_pair=deepcopy(raw['empty_per_pair'])
        for row,tau,delta in zip(raw['event_pair_indices'],raw['event_thresholds'],raw['event_deltas']):
            if threshold is not None and tau>=threshold:per_pair[row]=[a+b for a,b in zip(per_pair[row],delta)]
        assert [sum(x[c] for x in per_pair) for c in range(11)]==raw['curve_totals'][index]


def test_original_C_selection_is_identical_after_all_T_gold_is_changed():
    C,Cscores=data('c');T,Tscores=data('t')
    original=s.honest_fold(C,Cscores,T,Tscores,native.CONFIGS[0])
    for row in T:
        answer=row['model_output'];row['spans']=[{'start':0,'end':len(answer)-1,'text':answer,'type':'unsupported_addition'}]
    changed=s.honest_fold(C,Cscores,T,Tscores,native.CONFIGS[0])
    assert {k:x['C_selected_threshold'] for k,x in original['selected'].items()}=={k:x['C_selected_threshold'] for k,x in changed['selected'].items()}
    assert all(not v['T_used_for_threshold_selection'] for v in original['selected'].values())


def test_failed_durable_C_policy_lock_prevents_new_T_measurement():
    C, Cscores = data('c')
    T, Tscores = data('t')
    T[0]['split'] = 'val'  # Would fail if the later T path were reached.
    recorded = []
    def failed_lock(lock):
        recorded.append(lock)
        raise OSError('authored fsync failure')
    with pytest.raises(OSError, match='fsync failure'):
        s.honest_fold(C, Cscores, T, Tscores, native.CONFIGS[0], policy_lock=failed_lock)
    assert len(recorded) == 1 and not recorded[0]['T_used_for_threshold_selection']
    assert set(recorded[0]['selected_C_points']) == set(s.TARGETS)


def test_honest_C_and_T_overlap_is_not_allowed():
    rows,scores=data()
    with pytest.raises(ValueError,match='disjoint'):s.honest_fold(rows,scores,rows,scores,native.CONFIGS[0])


def test_no_VAL_or_held_in_curve_or_honest_T():
    rows,scores=data('t');d={r['pair_id']:native.CONFIGS[0] for r in rows};rows[0]['split']='val'
    with pytest.raises(ValueError,match='TRAIN-only'):s.exact_curve(rows,scores,d)
    C,Cscores=data('c')
    with pytest.raises(ValueError,match='TRAIN-only'):s.honest_fold(C,Cscores,rows,scores,native.CONFIGS[0])


def test_token_and_pair_existence_targets_are_not_span_or_legacy_pair_metrics():
    # Authored raw aggregate fixtures: separate objectives select different points.
    a={'threshold':.8,'metrics':s.measured([1,1,1,60,20,40,80,1,0,9,10])}
    b={'threshold':.2,'metrics':s.measured([1,1,1,70,45,30,55,8,2,2,8])}
    assert s.select([a,b],'token_level')['threshold']==.8
    assert s.select([a,b],'pair_existence')['threshold']==.2
    assert s.target_met(a,'token_level') and not s.target_met(b,'token_level')
    with pytest.raises(ValueError):s.select([a,b],'span_level')


@pytest.mark.parametrize('mutation',['missing_row','new_decoder','nan','rounded_score_bool'])
def test_no_missing_scores_new_geometry_or_invalid_risk(mutation):
    rows,scores=data();d={r['pair_id']:deepcopy(native.CONFIGS[0]) for r in rows}
    if mutation=='missing_row':scores.pop(rows[0]['pair_id'])
    elif mutation=='new_decoder':d[rows[0]['pair_id']]['min_span_tokens']=99
    elif mutation=='nan':scores[rows[0]['pair_id']]['probabilities'][0]=float('nan')
    else:scores[rows[0]['pair_id']]['probabilities'][0]=True
    with pytest.raises(ValueError):s.exact_curve(rows,scores,d)


def test_product_development_curve_is_legitimate_but_not_blind_or_SpanF1_rescue():
    rows,scores=data();d={r['pair_id']:native.CONFIGS[0] for r in rows}
    result=s.development_profile(rows,scores,d)
    assert not result['changes_primary_wave6_SpanF1_verdict'] and not result['VAL_authorized'] and not result['held_authorized']
    assert all('NOT_blind_confirmation' in p['selection_scope'] for p in result['profiles'].values())


def test_zero_denominator_is_visible_not_faked_as_working_profile():
    point={'metrics':s.measured([0,0,0,10,0,0,0,10,0,0,0])}
    assert point['metrics']['token_level']['fpr']==0.
    assert not s.target_met(point,'token_level')


def test_already_measured_frozen_product_point_matches_authenticated_aggregate_exactly():
    root=Path(__file__).resolve().parent.parent
    profile=json.loads((root/'data/v7_working_token_product_profile.json').read_text())
    source=root/profile['source_report_path'];assert sha256(source)==profile['authenticated_decoded_report_sha256']
    result=json.loads(source.read_text());summary=next(x for x in result['summaries'] if x['lane']==profile['report_source_lane'])
    point=summary['arms'][profile['report_control_arm']]
    assert summary['complete_five_fold_OOF'] and summary['OOF_pairs']==551 and summary['OOF_spans']==213
    assert profile['metrics']['token_level']==point['metrics']['token_level']
    assert profile['metrics']['pair_existence']==point['metrics']['pair_existence']
    assert profile['metrics']['token_level']['f1']==0.5525626636737748
    assert profile['metrics']['token_level']['fpr']==0.3133184523809524
    assert not profile['VAL_authorized'] and not profile['held_authorized']
    assert profile['next_wave_full_token_and_pair_curves_still_required']
