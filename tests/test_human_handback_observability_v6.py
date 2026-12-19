"""Readiness fixtures are authored, NOT received labels or real identities."""
import copy
import json
from pathlib import Path

import pytest

from tools import new_human_v6 as h, new_human_v6_followup as f
from tools import human_handback_observability_v6 as obs
from tools.protocol_common import write_json,sha256


def fixture(n=250):
    items={}; sources=[]; left={}
    for i in range(n):
        pid=f'authored-observability-{i:03d}'
        item={'annotation_id':pid,'document_text':f'Отдельный вымышленный источник {i}. Выпущено 12 деталей.',
              'model_output':f'Ответ {i}: выпущена 21 деталь.','question_text':''}
        item['input_sha256']=h.input_sha(item);items[pid]=item
        if i<n//2:
            sources.append({'pair_id':pid+'-weak','split':'train','document_text':item['document_text'],
                'model_output':item['model_output'],'spans':[], 'source_dataset':'ragtruth_ru_silver_v6',
                'supervision_role':'MT_weak_TRAIN_only_never_evaluation_gold'})
        left[pid]={'annotation_id':pid,'input_sha256':item['input_sha256'],'status':'complete',
                   'spans':[], 'rationale':'Только authored fixture, не настоящая разметка','evidence':[]}
    meta=[{'reviewer_id':'AUTHORED-NOT-real-A','pass_sha256':'a'*64},{'reviewer_id':'AUTHORED-NOT-real-B','pass_sha256':'b'*64}]
    snapshot=f.reference_snapshot(items,sources,{'authored_fixture':True})
    return items,left,copy.deepcopy(left),meta,snapshot


def label(item):
    pos=item['model_output'].index('21')
    return [{'start':pos,'end':pos+1,'text':'21','type':'number'}]


def sealed_bundle(monkeypatch,tmp_path,items,snapshot):
    packet={'cohort_sha256':'c'*64,'guide_sha256':'d'*64,'source_lock':{'fixture':True}}
    proposal={'cohort_sha256':packet['cohort_sha256'],'guide_sha256':packet['guide_sha256'],'source_lock':packet['source_lock']}
    base=tmp_path/'bundle';base.mkdir();write_json(base/'reference.json',snapshot);write_json(base/'allocation.json',proposal)
    root=tmp_path/'root';(root/'tools').mkdir(parents=True)
    monkeypatch.setattr(f,'__file__',str(root/'tools/authored.py'))
    receipt={'conclusion':'success','run_attempt':1,'applied':False,'cohort_sha256':packet['cohort_sha256'],
        'guide_sha256':packet['guide_sha256'],'reference_source_lock':snapshot['source_lock'],
        'reference_snapshot_sha256':sha256(base/'reference.json'),'allocation_proposal_file_sha256':sha256(base/'allocation.json')}
    write_json(root/'data/v6_human_proposal_receipt.json',receipt)
    manifest={'followup':{'reference_snapshot':{'file':'reference.json','sha256':sha256(base/'reference.json')},
                           'allocation_proposal':{'file':'allocation.json','sha256':sha256(base/'allocation.json')}}}
    return manifest,base,packet


def test_125_weak_and125_no_reference_are_separate_and_not_gold551_noise():
    items,a,b,meta,snapshot=fixture()
    for pid in sorted(items)[:125]: a[pid]['spans']=b[pid]['spans']=label(items[pid])
    result=obs.audit(items,[a,b],meta,snapshot,[])
    assert result['agreement']['agreement']['pair_binary']['cohen_kappa']==1.
    diff=result['reference_diff'];coverage=diff['reference_coverage']
    assert coverage=={'MT_weak_NOT_human_gold':125,'new_input_NO_exact_reference':125}
    assert sum(r['reference_label']=='нет эталона' for r in diff['records'])==125
    assert all(r['A_vs_reference_changed'] is None for r in diff['records'] if r['reference_label']=='нет эталона')
    for side in ('A_NOT_adjudicated','B_NOT_adjudicated'):
        assert diff[side]['by_reference_kind']['MT_weak_NOT_human_gold']['compared_pairs']==125
        assert diff[side]['by_reference_kind']['MT_weak_NOT_human_gold']['changed_pairs']==125
        assert diff[side]['by_reference_kind']['existing_human_origin_gold']['compared_pairs']==0
        assert diff[side]['old_human_gold_error_rate_identifiable'] is False
    assert diff['adjudicated_comparison_available'] is False


def test_pending_arbitration_status_and_pass_kappa_are_available_even_if_proposal_fails(monkeypatch,tmp_path):
    items,a,b,meta,snapshot=fixture(4);pid=sorted(items)[0];a[pid]['spans']=label(items[pid])
    manifest,base,packet=sealed_bundle(monkeypatch,tmp_path,items,snapshot)
    out=tmp_path/'result'
    with pytest.raises(ValueError,match='arbitration'):
        f.process_handback(out,manifest,base,items,packet,[a,b],meta,[],None)
    status=json.loads((out/'arbitration-status.json').read_text())
    assert status['missing_required_annotation_ids']==[pid]
    assert status['status']=='awaiting_post_seal_arbitration'
    assert not status['post_seal_arbitration_validated'] and not status['retrain_authorized']
    assert (out/'agreement.json').is_file() and (out/'reference-diff-A-B.json').is_file()
    assert not (out/'human-retrain-proposal.json').exists()
    assert not (out/'all_new_human_quarantined.jsonl').exists()


def test_compare_mode_never_demands_arbitration_or_writes_candidate_train(monkeypatch,tmp_path):
    items,a,b,meta,snapshot=fixture(4);a[sorted(items)[0]]['spans']=label(items[sorted(items)[0]])
    manifest,base,packet=sealed_bundle(monkeypatch,tmp_path,items,snapshot)
    monkeypatch.setattr(f,'rebuild',lambda *a,**k:pytest.fail('compare is not adjudication/rebuild'))
    out=tmp_path/'compare'
    f.process_handback(out,manifest,base,items,packet,[a,b],meta,[],None,propose_candidates=False)
    assert sorted(p.name for p in out.iterdir())==['agreement.json','arbitration-status.json','reference-diff-A-B.json']


def test_completed_handback_builds_human_priority_honest_retrain_PROPOSAL_not_admission(monkeypatch,tmp_path):
    items,a,b,meta,snapshot=fixture(4);pid=sorted(items)[0];a[pid]['spans']=label(items[pid])
    manifest,base,packet=sealed_bundle(monkeypatch,tmp_path,items,snapshot)
    arb={'method':'human','after_independent_passes':True,'used_model_predictions':False,
        'sealed_passes_sha256':[m['pass_sha256'] for m in meta],'arbiter_id':'AUTHORED-NOT-real-C',
        'attestation_reference':'Authored fixture only, not genuine arbitration'}
    decisions=[{'annotation_id':pid,'input_sha256':items[pid]['input_sha256'],'before_A_sha256':h.digest(a[pid]['spans']),
       'before_B_sha256':h.digest(b[pid]['spans']),'spans':a[pid]['spans'],'reason_code':'semantic','reason':'Authored fixture explicit reason'}]
    out=tmp_path/'result';result=f.process_handback(out,manifest,base,items,packet,[a,b],meta,decisions,arb)
    status=json.loads((out/'arbitration-status.json').read_text())
    assert status['post_seal_arbitration_validated'] is True and status['status']=='validated_all_disagreements_resolved'
    proposal=json.loads((out/'human-retrain-proposal.json').read_text())
    assert proposal['arbitration_completed'] and proposal['allocation_still_required']
    assert proposal['TRAIN_candidate_pairs']==0 and proposal['quarantined_pairs']==4
    assert 'ABOVE existing gold' in proposal['priority']
    assert proposal['TRAIN_admission_authorized'] is proposal['automatic_training'] is False
    assert proposal['fits_performed']==0 and proposal['held_opened'] is False
    assert proposal['evaluation_plan']['new_research_candidate_minimum_OOF_gain']==.01
    change=json.loads((out/'before-after-reason.json').read_text())['records'][0]
    assert change['before_A']==a[pid]['spans'] and change['before_B']==[] and change['after']==a[pid]['spans']
    assert change['reason']==decisions[0]['reason'] and not result['manifest']['TRAIN_changed']


def test_fake_incomplete_passes_or_same_person_and_duplicate_decisions_rejected():
    items,a,b,meta,snapshot=fixture(2)
    with pytest.raises(ValueError,match='sealed'):
        obs.audit(items,[a,b],[meta[0],meta[0]],snapshot,[])
    a[sorted(a)[0]]['status']='pending'
    with pytest.raises(ValueError,match='sealed'): obs.audit(items,[a,b],meta,snapshot,[])
    a[sorted(a)[0]]['status']='complete'
    with pytest.raises(ValueError,match='unique'):
        obs.audit(items,[a,b],meta,snapshot,[{'annotation_id':sorted(items)[0]}]*2)
