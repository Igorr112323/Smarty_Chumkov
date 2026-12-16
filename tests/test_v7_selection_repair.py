# SPDX-License-Identifier: MIT
"""Authored excluded emissions / gradients / crash packets, no corpus IO."""
from copy import deepcopy
import json

import numpy as np
import pytest

from spanver import v7_selection_repair as r
from tools import v7_selection_calibration as c
from tools.protocol_common import write_json
from test_v7_wave2 import records_fixture,scores


def fixture():
    rows,chain,records=records_fixture();by_id={row['pair_id']:row for row in rows}
    own=[by_id[pid] for pid in chain['A_fit_ids']]
    # Actual authored clean answers are retained, not manufactured negatives
    # among true positive candidates. Base features intentionally unchanged.
    for row in own[::2]:row['spans']=[]
    for j,row in enumerate(own):
        pid=row['pair_id'];record=next(record for record in records if pid in record['native_lexical'])
        if j%2==0:
            record['native_lexical'][pid]['probabilities']=[.05]*len(record['native_lexical'][pid]['probabilities'])
            record['scores']['encoder'][pid]['probabilities']=[.1]*len(record['scores']['encoder'][pid]['probabilities'])
    return own,records,chain


def small_config():
    value=deepcopy(r.CONFIG)
    for kind in ('ranker','gate'):value[kind]['updates']=4
    return value


def binding():return {'kind':'AUTHORED','C_or_T_used_for_fit':False,'encoder_updated':False,'matrix':'authored-explicit-input'}


def test_all_own_A_rows_original_candidates_and_pair_normalized_weights():
    rows,records,_=fixture();matrix,anchors=r.design(rows,records)
    assert len(matrix['answer_labels'])==len(rows) and set(matrix['answer_labels'])=={0,1}
    assert matrix['vectors'].shape[1]==16==len(r.FEATURES)
    assert len(anchors)==len(rows) and sum(len(a) for a in anchors)>0
    assert any(a['exact'] for row in anchors for a in row)
    assert len(matrix['coordinates'])==len(matrix['labels'])==len(matrix['weights'])
    for a,b in zip(matrix['pair_offsets'],matrix['pair_offsets'][1:]):assert matrix['weights'][a:b].sum()==pytest.approx(1.)
    assert matrix['weights'].sum()==pytest.approx(len(rows))


@pytest.mark.parametrize('mutation',['duplicate','missing_record','fit_target_overlap','foreign_T','closed_split'])
def test_no_outer_pool_in_sample_IDF_feature_or_missing_own_A_example(mutation):
    rows,records,_=fixture()
    if mutation=='duplicate':rows.append(deepcopy(rows[0]))
    if mutation=='missing_record':records=records[1:]
    if mutation=='fit_target_overlap':records[0]['fit_gold_ids']['idf'].append(records[0]['node']['predict_ids'][0])
    if mutation=='foreign_T':rows.append({**rows[0],'pair_id':'AUTHORED-foreign-T'})
    if mutation=='closed_split':rows[0]['split']='val'
    with pytest.raises(ValueError):r.design(rows,records)


def test_gate_features_never_depend_on_gold_or_fitted_ranker_in_sample_outputs():
    rows,records,_=fixture();matrix,_=r.design(rows,records)
    changed=deepcopy(rows)
    for row in changed:row['spans']=[]
    other,_=r.design(changed,records)
    np.testing.assert_array_equal(r.gate_features(matrix),r.gate_features(other))
    assert not r.CONFIG['gate']['fitted_ranker_output_used_as_gate_training_feature']
    assert not np.array_equal(matrix['answer_labels'],other['answer_labels'])
    encoded={pid:value for record in records for pid,value in record['scores']['encoder'].items()}
    lexical={pid:value for record in records for pid,value in record['native_lexical'].items()}
    test=r.prediction_design(rows,encoded,lexical);altered=r.prediction_design(changed,encoded,lexical)
    for key in test:np.testing.assert_array_equal(test[key],altered[key])
    np.testing.assert_array_equal(matrix['vectors'],test['vectors'])
    assert set(test)=={'vectors','pair_offsets','coordinates','answer_lengths'}


def test_hard_mining_uses_current_highest_same_answer_competitors_exact_bonus_and_clean_negatives():
    rows,records,_=fixture();matrix,anchors=r.design(rows,records);z=np.arange(len(matrix['labels']),dtype=float)
    pairs,local,clean=r.mined_pairs(z,matrix,anchors)
    assert pairs and local and clean
    offsets=matrix['pair_offsets']
    for values in (pairs,local):
        for p,q,w in values:
            row=int(np.searchsorted(offsets,p,side='right')-1)
            assert offsets[row]<=q<offsets[row+1] and w>0
    for p,q,_ in local:assert matrix['exact'][p]==1 and matrix['qualities'][p]>matrix['qualities'][q]
    for index,_ in clean:assert matrix['answer_labels'][int(np.searchsorted(offsets,index,side='right')-1)]==0
    assert r.mined_pairs(z,matrix,anchors)==(pairs,local,clean)


def test_localization_and_pairwise_terms_have_real_finite_gradients():
    torch=pytest.importorskip('torch');rows,records,_=fixture();matrix,anchors=r.design(rows,records)
    z=torch.zeros(len(matrix['labels']),dtype=torch.float64,requires_grad=True)
    loss,terms=r.rank_loss(z,matrix,anchors);loss.backward()
    assert torch.isfinite(loss) and torch.isfinite(z.grad).all() and (z.grad!=0).any()
    assert all(terms[k]>0 for k in ('candidate_BCE','pairwise','exact_localization','clean_hard_negative'))
    assert terms['actual_mined_localization_comparisons']>0


@pytest.mark.parametrize('kind',['ranker','gate'])
def test_new_actual_fit_portable_parity_and_no_completed_fit_replay(tmp_path,kind):
    pytest.importorskip('torch');from tools import v7_selection_fit as fit
    rows,records,_=fixture();matrix,anchors=r.design(rows,records);config=small_config()
    head,report=fit.fit(matrix,anchors,kind,tmp_path/'fit',binding=binding(),config=config)
    assert report['actual_updates']==4 and report['complete_schedule']
    assert report['initial_tensor_sha256']!=report['final_tensor_sha256'] and report['portable_score_parity_max_abs']<1e-12
    assert report['new_encoder_lexical_IDF_teacher_or_old_meta_fits']==0 and not report['C_or_T_used_for_fit']
    assert fit.audit(tmp_path/'fit')[0]==report
    p=r.probabilities(matrix,json.loads(json.dumps(head)),config=config)
    assert np.isfinite(p).all() and np.all((p>=0)&(p<=1))
    with pytest.raises(ValueError,match='completed new head'):fit.fit(matrix,anchors,kind,tmp_path/'fit',binding=binding(),config=config)


@pytest.mark.parametrize('kind',['ranker','gate'])
def test_crash_recovery_adopts_exact_optimizer_prefix_without_completed_step_replay(tmp_path,kind):
    pytest.importorskip('torch');from tools import v7_selection_fit as fit
    rows,records,_=fixture();matrix,anchors=r.design(rows,records);config=small_config()
    expected,_=fit.fit(matrix,anchors,kind,tmp_path/'uninterrupted',binding=binding(),config=config)
    _,partial=fit.fit(matrix,anchors,kind,tmp_path/'resumed',binding=binding(),config=config,stop_after=2)
    assert partial['actual_updates']==2 and not partial['complete_schedule']
    prefix=(tmp_path/'resumed/updates/000002/state.pt').read_bytes()
    actual,complete=fit.fit(matrix,anchors,kind,tmp_path/'resumed',binding=binding(),config=config)
    assert actual==expected and complete['actual_updates']==4
    assert (tmp_path/'resumed/updates/000002/state.pt').read_bytes()==prefix
    journal=(tmp_path/'resumed/recovery.jsonl').read_text();assert 'no_completed_step_replay' in journal and 'new_optimizer' in journal


def test_crash_after_final_committed_step_finalizes_without_another_optimizer_step(tmp_path):
    pytest.importorskip('torch');from tools import v7_selection_fit as fit
    rows,records,_=fixture();matrix,anchors=r.design(rows,records);config=small_config()
    expected,report=fit.fit(matrix,anchors,'ranker',tmp_path/'fit',binding=binding(),config=config)
    (tmp_path/'fit/fit.json').unlink();(tmp_path/'fit/head.json').unlink()
    actual,recovered=fit.fit(matrix,anchors,'ranker',tmp_path/'fit',binding=binding(),config=config)
    assert actual==expected and recovered['final_tensor_sha256']==report['final_tensor_sha256']
    assert len(list((tmp_path/'fit/updates').iterdir()))==4


def test_tampered_portable_head_or_optimizer_commit_cannot_be_adopted(tmp_path):
    pytest.importorskip('torch');from tools import v7_selection_fit as fit
    rows,records,_=fixture();matrix,anchors=r.design(rows,records);config=small_config()
    fit.fit(matrix,anchors,'gate',tmp_path/'fit',binding=binding(),config=config)
    path=tmp_path/'fit/head.json';before=path.read_bytes();path.write_bytes(before+b' ')
    with pytest.raises(ValueError,match='head file'):fit.audit(tmp_path/'fit')
    path.write_bytes(before);state=tmp_path/'fit/updates/000002/state.pt';state.write_bytes(state.read_bytes()+b'changed')
    with pytest.raises(ValueError,match='commit chain'):fit.audit(tmp_path/'fit')


@pytest.mark.parametrize('weights',[[-1.,2.],[0.,1.],[float('nan'),1.],[1.]])
def test_feature_normalization_never_uses_invalid_or_unaligned_weights(weights):
    with pytest.raises(ValueError):r.standardize([[1.,2.],[2.,3.]],weights)


def test_gate_whole_answer_suppression_and_none_ablation_do_not_move_boundaries():
    row=fixture()[0][1];_,native=scores(row)
    policy={'threshold':.1,'decoder':dict(r.native.CONFIGS[0]),'gate_threshold':.5}
    assert r.decode(row['model_output'],native,.1,policy)==[]
    ungated=r.native.decode_policy(row['model_output'],native,policy)
    assert r.decode(row['model_output'],native,.5,policy)==ungated
    assert r.decode(row['model_output'],native,.1,{**policy,'gate_threshold':None})==ungated
    with pytest.raises(ValueError):r.decode(row['model_output'],native,float('nan'),policy)


def test_fixed_C_grid_and_gate_factorization_match_every_frozen_decoder_on_authored_inputs(tmp_path):
    from tools.v7_diagnostics import fast_counts
    rows,chain,_=records_fixture();by_id={r['pair_id']:r for r in rows};C=[by_id[i] for i in chain['C_calibration_ids']]
    source={r['pair_id']:scores(r)[1] for r in C};gate={r['pair_id']:i/max(1,len(C)-1) for i,r in enumerate(C)}
    specs,policies,receipts=c.calibrate(C,{'ranker':source,'frozen':source},gate,chain,tmp_path)
    assert len(specs)==12 and set(policies)==set(specs)
    assert set(s['calibration_budget'] for s in specs.values())=={None,.35,.38,.40}
    assert receipts['pairwise-localization']['grid_size']==1213
    assert receipts['frozen-plus-clean-gate']['grid_size']==12130
    for source_name in r.SOURCES:
        data=np.load(tmp_path/source_name/'C-expanded-totals-and-masks.npz',allow_pickle=False)
        candidates=json.loads((tmp_path/source_name/'C-grid.json').read_text())
        # Full grids use the same factorization; sample every37th point plus abstain.
        for i in [*range(0,len(candidates),37),len(candidates)-1]:
            actual=np.asarray([fast_counts(row,r.decode(row['model_output'],source[row['pair_id']],gate[row['pair_id']],candidates[i])) for row in C]).sum(axis=0)
            np.testing.assert_array_equal(actual,data['totals'][i])
    with pytest.raises(ValueError,match='own-C ONLY'):c.calibrate(list(reversed(C)),{'ranker':source,'frozen':source},gate,chain,tmp_path/'forbidden')


def test_rehashed_portable_head_still_cannot_substitute_for_actual_committed_parameters(tmp_path):
    pytest.importorskip('torch');from tools import v7_selection_fit as fit
    from tools.protocol_common import sha256
    rows,records,_=fixture();matrix,anchors=r.design(rows,records)
    head,report=fit.fit(matrix,anchors,'gate',tmp_path/'fit',binding=binding(),config=small_config())
    head['state']['bias'][0]+=.1;write_json(tmp_path/'fit/head.json',head)
    report['head_file_sha256']=sha256(tmp_path/'fit/head.json');write_json(tmp_path/'fit/fit.json',report)
    with pytest.raises(ValueError,match='actual committed tensors'):fit.audit(tmp_path/'fit')


@pytest.mark.parametrize('changed',['configuration','seed','matrix_binding'])
def test_partial_recovery_cannot_change_recipe_seed_or_A_binding(tmp_path,changed):
    pytest.importorskip('torch');from tools import v7_selection_fit as fit
    rows,records,_=fixture();matrix,anchors=r.design(rows,records);config=small_config();bound=binding()
    fit.fit(matrix,anchors,'ranker',tmp_path/'fit',binding=bound,config=config,stop_after=2)
    if changed=='configuration':config['ranker']['learning_rate']*=2
    elif changed=='seed':config['seed']+=1
    else:bound['matrix']='AUTHORED-different-A'
    with pytest.raises(ValueError,match='committed head prefix'):fit.fit(matrix,anchors,'ranker',tmp_path/'fit',binding=bound,config=config)


def test_p5_twohead_authored_fixed_schedule_determinism_and_quality_gate():
    import numpy as np
    from tools.v7_selection_fit import p5_twohead_fit, p5_twohead_score
    x=np.arange(96,dtype=np.float64).reshape(6,16)/100
    m={'vectors':x,'labels':np.array([1,0,0,1,0,0]),
       'qualities':np.array([.9,.2,0.,1.,.1,.3]),
       'weights':np.array([.5,.25,.25,.5,.25,.25]),
       'pair_offsets':np.array([0,3,6])}
    a=p5_twohead_fit(m,outer=0); b=p5_twohead_fit(m,outer=0)
    assert a==b and a['updates']==400 and not a['C_T_used_for_fit']
    s=p5_twohead_score(x,a)
    assert s.shape==(6,) and np.isfinite(s).all() and ((s>=0)&(s<=1)).all()
    bad=dict(m, qualities=np.array([.2,.2,0.,1.,.1,.3]))
    with pytest.raises(ValueError,match='own-A'):
        p5_twohead_fit(bad,outer=0)
