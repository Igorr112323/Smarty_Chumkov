"""Authored-only followup fixtures; never real labels, people or annotation data."""
import copy
import json
from pathlib import Path

import pytest

from tools import new_human_v6 as h
from tools import new_human_v6_followup as f
from tools.protocol_common import write_json,sha256


def fixture(n=250):
    items={}; ledger=[]; strata=('exact_clean','number','entity','negation','scope')
    for i in range(n):
        pid=f'fixture-new-{i:03d}'
        item={'annotation_id':pid,'document_text':f'Самостоятельный авторский документ номер {i}. Ёж нашёл 12 деталей.',
              'model_output':f'Ответ номер {i}. Ёж нашёл 21 деталь.','question_text':''}
        item['input_sha256']=h.input_sha(item); items[pid]=item
        if i<125:
            ledger.append({'annotation_id':pid,'origin':'controlled_new_answer','intended_mechanical_stratum_NOT_human_gold':strata[i//25],
                'known_parent_TRAIN_document_exposure':True,'independent_evaluation_allowed':False})
        else:
            ledger.append({'annotation_id':pid,'origin':'natural_upstream_generated_RAG_answer_after_MT',
                'known_prior_weak_TRAIN_exposure':True,'independent_evaluation_allowed':False})
    packet={'cohort_sha256':h.digest(sorted([{'annotation_id':p,'input_sha256':r['input_sha256']} for p,r in items.items()],key=lambda r:r['annotation_id'])),
        'guide_sha256':'a'*64,'source_lock':{'fixture':True},'TRAIN_only_NOT_independent_evaluation':True}
    return items,ledger,packet


def decision(proposal):
    return {'schema':'v6-human-allocation-curator-decision-v1','cohort_sha256':proposal['cohort_sha256'],
        'guide_sha256':proposal['guide_sha256'],'proposal_sha256':h.digest(proposal),'method':'human',
        'curator_id':'authored-fixture-curator-NOT-a-real-person','attestation_reference':'authored fixture, not a genuine attestation',
        'chosen_before_label_inspection':True,'uses_model_predictions':False,'independent_evaluation_claimed':False,
        'reserved_never_TRAIN_ids':proposal['reserved_never_TRAIN_ids'],
        'TRAIN_after_QC_candidate_ids':proposal['TRAIN_after_QC_candidate_ids']}


def source(item,kind='human',spans=None):
    return {'pair_id':item['annotation_id']+'-source','document_text':item['document_text'],'model_output':item['model_output'],
        'query_text':item['question_text'],'split':'train','spans':spans or [],
        'source_dataset':'gold_v3' if kind=='human' else 'authored_synthetic',
        **({'supervision_role':'MT_weak_TRAIN_only_never_evaluation_gold'} if kind=='weak' else {})}


def label(item):
    answer=item['model_output']; pos=answer.index('21')
    return [{'start':pos,'end':pos+1,'text':'21','type':'number'}]


def passes(items):
    rows={pid:{'annotation_id':pid,'input_sha256':item['input_sha256'],'status':'complete','spans':[],
               'rationale':'Авторское тестовое обоснование, не настоящий handback','evidence':[]} for pid,item in items.items()}
    metadata=[{'reviewer_id':'authored-fixture-A','pass_sha256':'a'*64},{'reviewer_id':'authored-fixture-B','pass_sha256':'b'*64}]
    return rows,copy.deepcopy(rows),metadata


def test_allocation_is_only_a_reproducible_label_blind100_150_proposal():
    items,lineage,packet=fixture(); original=copy.deepcopy((items,lineage,packet))
    p=f.allocation_proposal(items,lineage,packet)
    assert p==f.allocation_proposal(dict(reversed(list(items.items()))),list(reversed(lineage)),packet)
    assert len(p['reserved_never_TRAIN_ids'])==100 and len(p['TRAIN_after_QC_candidate_ids'])==150
    assert not set(p['reserved_never_TRAIN_ids'])&set(p['TRAIN_after_QC_candidate_ids'])
    assert len([pid for pid in p['reserved_never_TRAIN_ids'] if int(pid.rsplit('-',1)[1])>=125])==50
    assert p['currently_independent_eval_eligible_pairs']==0 and p['curator_decision'] is None
    assert p['applied'] is p['TRAIN_admission_authorized'] is False
    assert (items,lineage,packet)==original


def group_fixture_documents(items, groups, packet):
    """Shared source IDs/components but distinct full documents, like the incident."""
    for i,group in enumerate(groups):
        for pid in group:
            item=items[pid]
            item['document_text']=f'## authored-shared-component-{i}\nРазный полный документ {pid}. Только authored fixture.'
            item['input_sha256']=h.input_sha(item)
    packet['cohort_sha256']=h.digest(sorted(
        [{'annotation_id':pid,'input_sha256':item['input_sha256']} for pid,item in items.items()],key=lambda r:r['annotation_id']))


def test_joint_strata_allocation_preserves_mixed_components_and_all_original_quotas():
    items,lineage,packet=fixture()
    # Each controlled component spans all five mechanical strata. None can be
    # solved by the old separate-per-stratum algorithm, yet exact quotas exist.
    groups=[[f'fixture-new-{i+25*j:03d}' for j in range(5)] for i in range(25)]
    group_fixture_documents(items,groups,packet)
    before=copy.deepcopy((items,lineage,packet))
    p=f.allocation_proposal(items,lineage,packet)
    assert p['allocation_status']=='feasible_exact_quota'
    assert len(p['mixed_stratum_document_components'])==25 and p['document_components']==150
    assert p['proposed_reserved_strata']==f.ALLOCATION_QUOTA
    assert p['reserved_pairs']==100 and p['TRAIN_candidate_pairs']==150 and not p['unassigned_ids']
    reserved=set(p['reserved_never_TRAIN_ids'])
    assert all(not set(g)&reserved or set(g)<=reserved for g in groups)
    assert p==f.allocation_proposal(dict(reversed(list(items.items()))),list(reversed(lineage)),packet)
    assert f.curator_allocation(None,p,items) is None
    assert len(f.curator_allocation(decision(p),p,items)['reserved'])==100
    assert (items,lineage,packet)==before and p['applied'] is False


def test_infeasible_quota_is_a_curator_issue_not_a_silent_split_or_quota_relaxation():
    items,lineage,packet=fixture()
    group_fixture_documents(items,[[f'fixture-new-{i:03d}' for i in range(125)]],packet)
    p=f.allocation_proposal(items,lineage,packet)
    assert p['allocation_status']=='exact_quota_infeasible'
    assert p['reserved_never_TRAIN_ids']==p['TRAIN_after_QC_candidate_ids']==[]
    assert p['unassigned_ids']==sorted(items) and p['currently_independent_eval_eligible_pairs']==0
    assert p['allocation_search']['quota_relaxation_authorized'] is False
    assert p['allocation_search']['component_split_authorized'] is False
    a,b,meta=passes(items)
    result=f.rebuild(items,a,b,meta,[],None,f.reference_snapshot(items,[],{}),p)
    assert len(result['all_quarantined'])==250 and result['TRAIN_candidate']==[]
    assert result['manifest']['curator_allocation_received'] is False


def test_joint_search_matches_small_exhaustive_authored_cases_and_budget_is_unknown():
    from itertools import product
    groups=[['a'],['b','c'],['d'],['e','f'],['g']]
    strata={'a':'x','b':'x','c':'y','d':'y','e':'x','f':'y','g':'x'}
    for x,y in product(range(5),range(4)):
        quota={'x':x,'y':y}
        solutions=[]
        for mask in product((False,True),repeat=len(groups)):
            ids=[pid for g,keep in zip(groups,mask) if keep for pid in g]
            if {k:sum(strata[pid]==k for pid in ids) for k in quota}==quota: solutions.append(ids)
        r=f.whole_component_quota(groups,strata,quota)
        assert (r['status']=='feasible_exact_quota')==bool(solutions)
        if solutions: assert r['reserved_ids'] in [sorted(ids) for ids in solutions]
        assert r==f.whole_component_quota(list(reversed(groups)),strata,quota)
    limited=f.whole_component_quota(groups,strata,{'x':2,'y':2},max_states=0)
    assert limited['status']=='search_limit_UNKNOWN_feasibility' and limited['reserved_ids']==[]


def test_allocation_cannot_rewrite_exposure_or_cohort_guide_locks():
    items,lineage,packet=fixture()
    for changed in (dict(packet,TRAIN_only_NOT_independent_evaluation=False),):
        with pytest.raises(ValueError,match='sealed'): f.allocation_proposal(items,lineage,changed)
    bad=copy.deepcopy(lineage); bad[0]['independent_evaluation_allowed']=True
    with pytest.raises(ValueError,match='independent'): f.allocation_proposal(items,bad,packet)
    with pytest.raises(ValueError,match='locked250'): f.allocation_proposal(items,lineage[:-1],packet)


def test_only_an_explicit_prelabel_curator_decision_can_partition_candidates():
    items,lineage,packet=fixture(); p=f.allocation_proposal(items,lineage,packet); d=decision(p)
    assert f.curator_allocation(None,p,items) is None
    result=f.curator_allocation(d,p,items)
    assert len(result['reserved'])==100 and len(result['train'])==150
    for key,value in [('chosen_before_label_inspection',False),('independent_evaluation_claimed',True),
                      ('uses_model_predictions',True),('method','automated'),('proposal_sha256','0'*64),('curator_id','')]:
        with pytest.raises(ValueError): f.curator_allocation(dict(d,**{key:value}),p,items)
    bad=copy.deepcopy(d); bad['TRAIN_after_QC_candidate_ids'][0]=bad['reserved_never_TRAIN_ids'][0]
    with pytest.raises(ValueError,match='disjoint'): f.curator_allocation(bad,p,items)


def test_curator_can_choose_a_different100_150_but_not_split_document_components():
    items,lineage,packet=fixture(); p=f.allocation_proposal(items,lineage,packet); d=copy.deepcopy(decision(p))
    a=d['reserved_never_TRAIN_ids'][0]; b=d['TRAIN_after_QC_candidate_ids'][0]
    d['reserved_never_TRAIN_ids'][0]=b; d['TRAIN_after_QC_candidate_ids'][0]=a
    assert b in f.curator_allocation(d,p,items)['reserved']
    items[a]['document_text']=items[b]['document_text']
    with pytest.raises(ValueError,match='component'): f.curator_allocation(d,p,items)


def test_reference_snapshot_separates_exact_human_weak_and_new_inputs():
    items,_,_=fixture(3); a,b,c=items.values()
    sources=[source(a),source(b,'weak')]
    snapshot=f.reference_snapshot(items,sources,{'fixture':'locked'})
    statuses={r['annotation_id']:(r['status'],r['reference_kind']) for r in snapshot['records']}
    assert statuses[a['annotation_id']]==('exact_input_reference','existing_human_origin_gold')
    assert statuses[b['annotation_id']]==('exact_input_reference','MT_weak_NOT_human_gold')
    assert statuses[c['annotation_id']]==('new_input_NO_exact_reference',None)
    # Parent input labels must not be transferred to a different new answer.
    changed=source(c); changed['model_output']+=' Другой ответ.'
    assert f.reference_snapshot({c['annotation_id']:c},[changed],{})['records'][0]['reference_spans'] is None


def test_conflicting_references_or_different_questions_are_not_cherry_picked():
    items,_,_=fixture(1); item=next(iter(items.values()))
    a=source(item); b=source(item,spans=label(item)); b['pair_id']+='-different'
    snap=f.reference_snapshot(items,[a,b],{})['records'][0]
    assert snap['status']=='ambiguous_exact_references' and snap['reference_spans'] is None
    a['query_text']='Совсем другой вопрос'
    assert f.reference_snapshot(items,[a],{})['records'][0]['status']=='new_input_NO_exact_reference'
    a['split']='val'
    with pytest.raises(ValueError,match='TRAIN'): f.reference_snapshot(items,[a],{})


def test_observed_discrepancy_denominators_do_not_turn_new_or_weak_labels_into_gold_noise():
    items,_,_=fixture(3); a,b,c=items.values()
    snapshot=f.reference_snapshot(items,[source(a),source(b,'weak',label(b))],{})
    final={a['annotation_id']:label(a),b['annotation_id']:[],c['annotation_id']:label(c)}
    result=f.discrepancy(items,final,snapshot)
    assert result['total_locked_pairs']==3 and result['comparable_pairs']==2
    assert result['not_comparable_by_reason']=={'new_input_NO_exact_reference':1}
    for kind in ('existing_human_origin_gold','MT_weak_NOT_human_gold'):
        r=result['by_reference_kind'][kind]
        assert r['compared_pairs']==1 and r['changed_pairs']==1 and r['pair_discrepancy_fraction']==1.
        assert r['token_disagreements']==1 and r['compared_tokens']>1
        assert 0<=r['pair_discrepancy_Wilson_CI95'][0]<=1<=r['pair_discrepancy_Wilson_CI95'][1]
    missing=result['by_reference_kind']['programmatic_NOT_human_gold']
    assert missing['compared_pairs']==0 and missing['pair_discrepancy_fraction'] is None and missing['pair_discrepancy_Wilson_CI95'] is None
    assert result['old_human_gold_error_rate_identifiable'] is False and result['universal_annotation_noise_rate'] is None
    assert result['irreducible_noise_floor'] is None


def test_discrepancy_uses_inclusive_intersection_for_one_character_inside_a_token():
    items,_,_=fixture(1); pid,item=next(iter(items.items())); pos=item['model_output'].index('деталь')+2
    tiny=[{'start':pos,'end':pos,'text':item['model_output'][pos],'type':'number'}]
    snapshot=f.reference_snapshot(items,[source(item)],{})
    r=f.discrepancy(items,{pid:tiny},snapshot)['by_reference_kind']['existing_human_origin_gold']
    assert r['token_disagreements']==1


def test_bad_reference_input_duplicate_or_invented_kind_fails_closed():
    items,_,_=fixture(1); pid,item=next(iter(items.items()))
    snapshot=f.reference_snapshot(items,[source(item)],{}); final={pid:[]}
    for field,value in [('input_sha256','0'*64),('reference_kind','invented_true_human_noise'),('comparison_document_answer_sha256','0'*64)]:
        bad=copy.deepcopy(snapshot); bad['records'][0][field]=value
        with pytest.raises(ValueError): f.discrepancy(items,final,bad)
    bad=copy.deepcopy(snapshot); bad['records']*=2
    with pytest.raises(ValueError,match='cohorts'): f.discrepancy(items,final,bad)


def test_actual_cohen_kappa_fixture_and_degenerate_kappa_are_explicit():
    items,_,_=fixture(4); left,right,_=passes(items)
    pids=sorted(items)
    for pid in pids[:2]: left[pid]['spans']=label(items[pid])
    for pid in (pids[0],pids[2]): right[pid]['spans']=label(items[pid])
    result=h.compare(items,left,right)
    assert result['pair_binary']['cohen_kappa']==pytest.approx(0.)
    assert result['pair_binary']['observed_agreement']==.5
    assert sum(result['pair_binary']['matrix_A_by_B'].values())==4
    clean,other,_=passes(items)
    assert h.compare(items,clean,other)['pair_binary']['cohen_kappa'] is None


def test_no_curator_decision_quarantines_all250_and_never_defaults_them_to_TRAIN():
    items,lineage,packet=fixture(); proposal=f.allocation_proposal(items,lineage,packet)
    a,b,meta=passes(items); snapshot=f.reference_snapshot(items,[],{})
    result=f.rebuild(items,a,b,meta,[],None,snapshot,proposal)
    assert len(result['all_quarantined'])==250
    assert result['TRAIN_candidate']==result['reserved_audit_candidate']==[]
    assert all(r['split']=='unassigned' and r['TRAIN_admitted'] is False for r in result['all_quarantined'])
    assert result['manifest']['curator_allocation_received'] is False and result['manifest']['admitted'] is False


def test_curator_partition_still_only_builds150_TRAIN_proposal_and100_reserved_audit():
    items,lineage,packet=fixture(); proposal=f.allocation_proposal(items,lineage,packet)
    a,b,meta=passes(items); snapshot=f.reference_snapshot(items,[],{})
    result=f.rebuild(items,a,b,meta,[],None,snapshot,proposal,decision(proposal))
    assert len(result['TRAIN_candidate'])==150 and len(result['reserved_audit_candidate'])==100
    assert all(r['split']=='reserved_audit' and r['never_TRAIN'] and not r['independent_evaluation_eligible'] for r in result['reserved_audit_candidate'])
    assert not {r['pair_id'] for r in result['TRAIN_candidate']}&{r['pair_id'] for r in result['reserved_audit_candidate']}
    assert result['manifest']['TRAIN_changed'] is False and result['manifest']['model_retrain_or_inference_performed'] is False


def test_arbitration_remains_postseal_and_full_before_after_reason_is_preserved():
    items,_,packet=fixture(2); a,b,meta=passes(items); pid=sorted(items)[0]
    a[pid]['spans']=label(items[pid]); snapshot=f.reference_snapshot(items,[source(items[pid])],{})
    proposal={'cohort_sha256':packet['cohort_sha256']}
    with pytest.raises(ValueError,match='arbitration'): f.rebuild(items,a,b,meta,[],None,snapshot,proposal)
    arb={'method':'human','after_independent_passes':True,'used_model_predictions':False,
        'sealed_passes_sha256':[m['pass_sha256'] for m in meta],'arbiter_id':'authored-fixture-C',
        'attestation_reference':'authored fixture, not real arbitration'}
    d={'annotation_id':pid,'input_sha256':items[pid]['input_sha256'],'before_A_sha256':h.digest(a[pid]['spans']),
       'before_B_sha256':h.digest(b[pid]['spans']),'spans':a[pid]['spans'],'reason_code':'semantic','reason':'authored explicit arbitration reason'}
    result=f.rebuild(items,a,b,meta,[d],arb,snapshot,proposal)
    audit=next(r for r in result['before_after_reason'] if r['annotation_id']==pid)
    assert audit['before_A']==a[pid]['spans'] and audit['before_B']==[] and audit['after']==a[pid]['spans']
    assert audit['reason']==d['reason'] and audit['after_sha256']==h.digest(audit['after'])


def test_extended_handback_demands_CI_sealed_baselines_before_writing_any_candidate(tmp_path):
    items,_,packet=fixture(2); a,b,meta=passes(items)
    with pytest.raises(ValueError,match='CI-sealed'): f.process_handback(tmp_path,{},tmp_path,items,packet,[a,b],meta,[],None)
    assert not list(tmp_path.iterdir())


def test_end_to_end_postprocess_fixture_verifies_snapshots_and_writes_only_quarantine(monkeypatch,tmp_path):
    items,_,packet=fixture(2); a,b,meta=passes(items); snapshot=f.reference_snapshot(items,[],{'fixture':'locked'})
    proposal={'cohort_sha256':packet['cohort_sha256'],'guide_sha256':packet['guide_sha256'],'source_lock':packet['source_lock']}
    base=tmp_path/'bundle'; base.mkdir(); write_json(base/'reference.json',snapshot); write_json(base/'allocation.json',proposal)
    root=tmp_path/'authored-root'; (root/'tools').mkdir(parents=True)
    monkeypatch.setattr(f,'__file__',str(root/'tools/authored.py'))
    receipt={'conclusion':'success','run_attempt':1,'applied':False,'cohort_sha256':packet['cohort_sha256'],
        'guide_sha256':packet['guide_sha256'],'reference_source_lock':snapshot['source_lock'],
        'reference_snapshot_sha256':sha256(base/'reference.json'),'allocation_proposal_file_sha256':sha256(base/'allocation.json')}
    write_json(root/'data/v6_human_proposal_receipt.json',receipt)
    config={'followup':{'reference_snapshot':{'file':'reference.json','sha256':sha256(base/'reference.json')},
                        'allocation_proposal':{'file':'allocation.json','sha256':sha256(base/'allocation.json')}}}
    out=tmp_path/'result'; out.mkdir()
    result=f.process_handback(out,config,base,items,packet,[a,b],meta,[],None)
    assert len(h.jsonl(out/'all_new_human_quarantined.jsonl'))==2
    assert h.jsonl(out/'candidate_TRAIN150_NOT_admitted.jsonl')==[]
    assert not (out/'candidate_new_human_train.jsonl').exists()
    assert json.loads((out/'candidate-manifest.json').read_text())['admitted'] is False
    assert len(json.loads((out/'before-after-reason.json').read_text())['records'])==2
    changed=copy.deepcopy(receipt); changed['reference_snapshot_sha256']='0'*64
    write_json(root/'data/v6_human_proposal_receipt.json',changed)
    with pytest.raises(ValueError,match='bytes'): f.process_handback(out,config,base,items,packet,[a,b],meta,[],None)
