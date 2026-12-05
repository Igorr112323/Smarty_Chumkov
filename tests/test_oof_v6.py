"""Authored-only OOF isolation/numerical/selection mechanics; no real corpus."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import oof_v6 as o


def row(i, **extra):
    answer=f'Завод {i} изготовил тридцать медных деталей.'
    return dict({'pair_id':f'fixture-{i}','split':'train','document_text':f'Самостоятельный источник {i}: завод изготовил десять деталей.',
        'model_output':answer,'spans':[{'start':0,'end':len(answer)-1,'text':answer,'type':'number'}],
        'source_dataset':'gold_v3'},**extra)


def test_fold_assignment_is_label_blind_grouped_complete_and_deterministic():
    rows=[row(i) for i in range(9)]
    rows[1]['document_text']=rows[0]['document_text'].upper()
    folds,groups,info=o.fold_assignment(rows)
    assert set(folds)=={p['pair_id'] for p in rows} and sum(info['fold_sizes'])==9
    assert folds[rows[0]['pair_id']]==folds[rows[1]['pair_id']]
    assert sorted(i for g in groups for i in g)==list(range(9))
    changed=copy.deepcopy(rows)
    for p in changed: p['spans']=[]
    assert o.fold_assignment(changed)==(folds,groups,info)
    assert o.fold_assignment(list(reversed(rows)))[0]==folds
    assert info['assignment_uses_labels_or_predictions'] is False


def test_fragment_source_and_donor_exclusion_is_transitive_not_only_document_hash():
    gold=[row(i) for i in range(4)]
    child=row(8,document_text='Только короткий фрагмент исходного большого документа.',derived_from_pair_id=gold[0]['pair_id'])
    grand=row(9,derived_from_pair_id=child['pair_id'])
    donor=row(10,donor_document_sha256=next(k[4:] for k in o.input_keys(gold[1]) if k.startswith('raw:')))
    all_rows=gold+[child,grand,donor]; lineage=o.lineage_index(all_rows)
    kept,ledger=o.isolated(all_rows,[gold[0],gold[1]],lineage)
    assert {p['pair_id'] for p in kept}=={gold[2]['pair_id'],gold[3]['pair_id']}
    assert ledger['known_parent_document_donor_overlap_after_exclusion']==0
    assert ledger['excluded_source_lineage']==5


def test_unknown_or_cyclic_parents_are_not_assumed_independent():
    with pytest.raises(ValueError,match='unresolved'): o.lineage_index([row(1,derived_from_pair_id='missing')])
    with pytest.raises(ValueError,match='cyclic'): o.lineage_index([row(1,source_pair='fixture-2'),row(2,source_pair='fixture-1')])
    with pytest.raises(ValueError,match='unique'): o.lineage_index([row(1),row(1)])


def test_incomplete_v19_donor_corpus_names_are_excluded_even_in_control():
    rows=[row(1),row(2,source_dataset='ru_clause_gen_v19',donor_corpora=['authored']),
          row(3,source_dataset='rushallu_style_v26_regenerated',source_pair='fixture-1',donor_document_sha256='a'*64),
          row(4,source_dataset='rushallu_style_v26_regenerated',source_pair='unknown',donor_document_sha256='b'*64)]
    kept,excluded=o.eligible_parent(rows)
    assert [p['pair_id'] for p in kept]==['fixture-1','fixture-3']
    assert sum(excluded.values())==2


def test_nontrain_or_too_few_components_cannot_be_called_oof():
    with pytest.raises(ValueError): o.fold_assignment([row(1,split='val'),row(2),row(3)])
    with pytest.raises(ValueError): o.fold_assignment([row(1),row(2,document_text=row(1)['document_text'])])
    with pytest.raises(ValueError): o.fold_assignment([row(i) for i in range(9)],n=5)


def test_sanitization_discards_cached_supervised_outputs_not_real_input_channels():
    from spanver import fresh_ranker
    n=len(fresh_ranker.FEATURE_NAMES); base=[.1]*n
    raw={'p':{'gate_probability':.99,'config':{'leaked':True},'old_head':True,'rows':[
        {'start':0,'end':2,'text':'Ёж!','vector':base,'features':[.2]*37,'risk':.91,
         'model_risk':.93,'precision_type':'entity','head_vector':base+[i/100 for i in range(20)]+[.91]}]}}
    original=copy.deepcopy(raw); clean=o.sanitized_cache(raw)
    assert raw==original and set(clean['p'])=={'rows'}
    r=clean['p']['rows'][0]
    assert not {'risk','model_risk','precision_type'}&set(r)
    assert r['head_vector'][n:-1]==[i/100 for i in range(20)] and r['head_vector'][-1]==0.
    assert r['features'][16]==.2
    broken=copy.deepcopy(raw); broken['p']['rows'][0]['head_vector'][0]=.3
    with pytest.raises(ValueError,match='prefix'): o.sanitized_cache(broken)


def test_layer_retention_strict_point_budget_and_tie_rule():
    previous=o.recipe(corrected=True); proposed=dict(previous,filtered800_in_pretraining=True)
    def m(f1,fpr=.2): return {'span_level':{'f1':f1},'token_level':{'fpr':fpr}}
    assert o.retain(previous,proposed,m(.4),m(.41))[1] is True
    for measured in (m(.4),m(.39),m(.5,.35000001)):
        result,keep=o.retain(previous,proposed,m(.4),measured)
        assert not keep and result==previous
    assert previous['filtered800_in_pretraining'] is False
    for kwargs in ({'weight':2.},{'synthetic':1},{'corrected':None}):
        with pytest.raises(ValueError): o.recipe(**kwargs)


def test_policy_selection_rejects_VAL_before_any_selector(monkeypatch):
    from tools import operating_point
    monkeypatch.setattr(operating_point,'search',lambda *a,**k:pytest.fail('VAL must not reach selector'))
    with pytest.raises(ValueError,match='TRAIN'): o.select_policy([row(1,split='val')],{}, {})


def test_fit_bundle_keeps_all_silver_before_gold_only_and_records_weight4(monkeypatch,tmp_path):
    np=pytest.importorskip('numpy')
    from spanver import fresh_ranker
    from tools import run_oof_v6 as r
    from tools.levers_learning_v6 import build_pool
    gold=[row(1),row(2,spans=[])]; weak=[row(10),row(11,spans=[])]
    synthetic=[row(20,source_dataset='v6_front_authored_synthetic_6000'),row(21,spans=[],source_dataset='v6_front_authored_synthetic_6000')]
    pools={name:build_pool(rows,None,extended=False) for name,rows in (
        ('gold_corrected',gold),('gold_before',gold),('weak',weak),('filtered',synthetic))}
    cache={}
    gp=pools['gold_corrected']; n=len(fresh_ranker.FEATURE_NAMES)
    for p,(left,right) in zip(gp.pairs,gp.offsets):
        cache[p['pair_id']]={'rows':[{'start':int(gp.coords[j,0]),'end':int(gp.coords[j,1]),
            'head_vector':list(gp.base[j])+[.25]*20+[.99]} for j in range(left,right)]}
    captured={}
    def execute(folder,spec,plan):
        captured[spec['kind']]=copy.deepcopy(spec)
        width=n+21 if spec['kind']=='head' else n
        return {'n_features':width,'baseline':0.,'trees':[[{'leaf':True,'v':0.}]]}, []
    monkeypatch.setattr(r,'execute_spec',execute)
    monkeypatch.setattr(r,'exact_refit',lambda *a:{'independent_process_exact_match':True})
    plan={'sequential_parameters':{'fixture':True},'head_parameters':{'fixture':True}}
    folder=tmp_path/'fresh'; recipe=o.recipe(corrected=True,synthetic=True,weight=4.)
    _,result=r.fit_bundle(folder,recipe,pools,cache,plan)
    stages=captured['sequential']['stages']
    assert [s['trees'] for s in stages]==[120,40,40,40]
    assert [s['update_existing'] for s in stages]==[False,True,True,True]
    assert len({s['matrix'] for s in stages[1:]})==1
    pre=r.read_matrix(folder,stages[0]); final=r.read_matrix(folder,stages[1])
    assert len(final['labels'])==len(gp.base) and len(pre['labels'])==len(pools['weak'].base)+len(pools['filtered'].base)
    assert np.array_equal(final['weights'],gp.weights*4.)
    assert result['final_silver_or_synthetic_pairs']==0 and result['gold_pairs']==2
    assert result['pretraining_pairs']==4 and result['head_matrix']['features']==n+21
    assert sum(final['weights'])==pytest.approx(result['gold_matrix']['effective_weight'])
    assert sum(pre['weights'][len(pools['weak'].base):])==pytest.approx(.25*sum(pre['weights'][:len(pools['weak'].base)]))


def test_terminal_guards_precede_plan_or_corpus_reads(tmp_path):
    from tools.run_oof_v6 import check_plan
    data=tmp_path/'data'; data.mkdir()
    for mode,name in (('select','v6_oof_selection_receipt.json'),('confirm','v6_oof_confirmation_receipt.json')):
        p=data/name; p.symlink_to(tmp_path/'missing')
        with pytest.raises(ValueError,match='cannot be repeated'): check_plan(mode,tmp_path)
        p.unlink()


def test_context_refuses_local_and_retry_before_any_data(monkeypatch):
    from tools import run_oof_v6 as r
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    with pytest.raises(ValueError,match='first-attempt'): r.context()
    monkeypatch.setenv('GITHUB_ACTIONS','true'); monkeypatch.setenv('GITHUB_EVENT_NAME','workflow_dispatch')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT','2')
    with pytest.raises(ValueError): r.context()


def test_confirmation_does_not_fit_or_select_any_policy(monkeypatch,tmp_path):
    from tools import run_oof_v6 as r
    from tools.protocol_common import sha256,write_json
    root=tmp_path/'root'; (root/'data').mkdir(parents=True)
    write_json(root/r.SELECTION,{'run_id':123,'report_sha256':'fixture'})
    write_json(root/r.PLAN,{'fixture':True})
    source=tmp_path/'source'; frozen={}
    for role in ('control','selected'):
        folder=source/'full'/role
        write_json(folder/'fit/models.json',{'fixture':True}); write_json(folder/'policy.json',{'fixture':True})
        frozen[role]={'arm':role,'recipe':{},'model_sha256':sha256(folder/'fit/models.json'),
            'policy_sha256':sha256(folder/'policy.json'),'policy':{'fixture':True}}
    d={'frozen_for_single_VAL':frozen,'OOF_gain_at_least_01':True,'selected_arm':'selected',
       'selected_recipe':{},'selected_OOF_delta_vs_control':.02}
    val=[row(1,split='val'),row(2,split='val',spans=[])]
    monkeypatch.setattr(r,'ROOT',root); monkeypatch.setattr(r,'confirmation_source',lambda *a:d)
    monkeypatch.setattr(r,'load_inputs',lambda *a:(None,{'val.jsonl':val},None,{'val':{}},{}))
    monkeypatch.setattr(r,'build_pool',lambda *a,**k:object())
    calls=[]
    monkeypatch.setattr(r.shared,'score',lambda *a,**k:calls.append('score') or {})
    monkeypatch.setattr(r,'predictions',lambda pairs,*a:{p['pair_id']:[] for p in pairs})
    monkeypatch.setattr(r,'summarize_comparisons',lambda *a:{'fixture':True})
    monkeypatch.setattr(r,'fit_bundle',lambda *a,**k:pytest.fail('VAL confirmation must not fit'))
    monkeypatch.setattr(r.oof,'select_policy',lambda *a,**k:pytest.fail('VAL confirmation must not tune'))
    r.confirm(SimpleNamespace(oof_source=str(source),out=str(tmp_path/'result')),{'historical_VAL_control_F1':.4369747899159664})
    result=json.loads((tmp_path/'result/v6-oof-confirmation.json').read_text())
    assert calls==['score','score'] and result['candidate_arms_evaluated_on_VAL']==1
    assert result['VAL_policy_search_or_fits'] is False and result['research_candidate_v2'] is False
    assert result['VAL_not_worse_than_new_control'] is True and result['VAL_not_worse_than_historical_control'] is False


def test_new_protocol_preserves_evaluator_and_historical_no_repeat_receipts():
    root=Path(__file__).resolve().parent.parent
    old=json.loads((root/'data/v6_next_experiment_receipt.json').read_text())
    assert old['run_id']==47521087736 and old['repeat_authorized'] is False
    assert 'gold551-oof-v1' in (root/'docs/protocol.md').read_text()
    assert o.ARMS==('common_control','rufacts_before_endpoints_w1','rufacts_endpoints_w1','plus_filtered800','plus_gold_weight4')


def test_source_input_preflight_never_calls_a_fit_policy_score_or_bootstrap(monkeypatch,tmp_path):
    np=pytest.importorskip('numpy')
    from tools import run_oof_v6 as r
    gold=[row(i) for i in range(9)]
    calls=[]
    class AuthoredPopulation:
        def __init__(self,*args):
            self.gold=gold; self.excluded={'authored fixture':1}
        def fit_pools(self,excluded):
            calls.append(set(excluded))
            pool=SimpleNamespace(pairs=[row(50),row(51,spans=[])],
                base=np.zeros((2,57)),weights=np.ones(2),quality=np.array([1.,0.]),labels=np.array([1,0]))
            return {k:pool for k in ('control','control_head','gold_corrected','gold_before','weak','filtered')},{'fixture':True}
    def forbidden(*a,**k): pytest.fail('read-only preflight cannot fit, infer, select or bootstrap')
    monkeypatch.setattr(r,'Population',AuthoredPopulation)
    monkeypatch.setattr(r,'load_inputs',lambda *a:([],{}, {},{'train':{}}, {'fixture':True}))
    monkeypatch.setattr(r.shared,'token_channels',lambda *a:None)
    for name in ('fit_bundle','execute_spec','summarize_comparisons','predictions'):
        monkeypatch.setattr(r,name,forbidden)
    monkeypatch.setattr(r.shared,'score',forbidden); monkeypatch.setattr(r.oof,'select_policy',forbidden)
    monkeypatch.setattr(r,'ROOT',Path(__file__).resolve().parent.parent)
    r.validate_inputs(SimpleNamespace(out=str(tmp_path/'inputs')), {})
    report=json.loads((tmp_path/'inputs/v6-oof-inputs.json').read_text())
    assert len(calls)==7 and calls[0]==set()
    assert report['all_pass'] is report['all_input_pools_validated'] is True
    for name in ('model_fits_performed','model_inference_performed','OOF_metrics_or_bootstrap_performed','VAL_inference_performed'):
        assert report[name] is False
    assert 'OOF_arms' not in report and len(report['populations'])==7


def test_first_fit_requires_same_plan_successful_preparation_before_any_corpus(tmp_path):
    from tools import run_oof_v6 as r
    from tools.protocol_common import sha256,write_json
    root=Path(__file__).resolve().parent.parent
    initial=json.loads((root/'docs/reports/v6-oof-evidence/initial-preregistration-plan.json').read_text())
    plan=dict(initial,files_sha256={})
    write_json(tmp_path/r.PLAN,plan)
    write_json(tmp_path/'docs/reports/v6-oof-evidence/initial-preregistration-plan.json',initial)
    assert r.check_plan('fixtures',tmp_path)==plan
    assert r.check_plan('prepare-only',tmp_path)==plan
    with pytest.raises(ValueError,match='before first model fit'): r.check_plan('select',tmp_path)
    receipt={'schema':'v6-human-proposal-input-preflight-receipt-v1','conclusion':'success','run_attempt':1,
        'event':'workflow_dispatch','stage':'prepare-only','plan_sha256':sha256(tmp_path/r.PLAN),
        'all_input_pools_validated':True,**{k:False for k in ('model_fits_performed','model_inference_performed',
            'OOF_metrics_or_bootstrap_performed','VAL_inference_performed','held_opened','applied','TRAIN_admission_authorized')}}
    for field in ('inputs_report','human_proposal_report'):
        path='docs/'+field+'.json'; write_json(tmp_path/path,{'authored_fixture_NOT_real_CI':True})
        receipt[field+'_path']=path; receipt[field+'_sha256']=sha256(tmp_path/path)
    write_json(tmp_path/r.PREPARATION,receipt)
    assert r.check_plan('select',tmp_path)==plan
    for key,value in (('conclusion','failure'),('run_attempt',2),('stage','select'),('plan_sha256','0'*64),
                      ('model_fits_performed',True),('all_input_pools_validated',False)):
        write_json(tmp_path/r.PREPARATION,dict(receipt,**{key:value}))
        with pytest.raises(ValueError,match='same-plan'): r.check_plan('select',tmp_path)
    write_json(tmp_path/r.PREPARATION,dict(receipt,inputs_report_sha256='0'*64))
    with pytest.raises(ValueError,match='report bytes'): r.check_plan('select',tmp_path)
