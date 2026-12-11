"""Authored-only contract40 mechanics. Real numerical studies run ONLY in CI."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import contract40_v6 as c


def m(f1, fpr):
    return {'span_level':{'f1':f1,'recall':f1,'precision':f1,'fp':1}, 'token_level':{'fpr':fpr}}


def row(i, **extra):
    answer=f'Завод {i} изготовил тридцать медных деталей.'
    return dict({'pair_id':f'contract-fixture-{i}', 'split':'train', 'document_text':f'Независимый авторский источник {i}: завод изготовил десять деталей.',
        'model_output':answer, 'spans':[{'start':0,'end':len(answer)-1,'text':answer,'type':'number'}],
        'source_dataset':'gold_v3'}, **extra)


def test_complete_factorial_separates800_and_weight4_and_both_with_without_RuFacts():
    r=c.recipes()
    assert tuple(r)==c.ARMS and len(r)==19
    factorial=[(tuple(r[n]['pretraining_sources']),r[n]['gold_weight']) for n in c.FACTORIAL]
    assert len(set(factorial))==8
    assert set(factorial)=={(s,w) for s in ((),('RuFacts',),('filtered800',),('RuFacts','filtered800')) for w in (1.,4.)}
    assert len(c.comparisons())==30 and len(set(c.comparisons()))==30
    assert all(r[n]['training']=='gold_gbt' for n in c.FACTORIAL)
    assert 'separate_type_scorers' not in r and all('6000' not in n for n in r)


def test_max_F1_under_contract40_NOT_hard35_and_no_required_F1_50_to_report_a_winner():
    order=('control','under35','between35and40','over40')
    measured=dict(zip(order,(m(.34,.31),m(.39,.34),m(.48,.39),m(.90,.4000000001))))
    result=c.choose_arm(measured,order)
    assert result['winner']=='between35and40'
    assert result['winner_meets_contract_point_targets'] is False
    assert result['over_budget_arms']==['over40']
    measured['between35and40']=m(.50,.40)
    assert c.choose_arm(measured,order)['winner_meets_contract_point_targets'] is True
    measured['between35and40']=m(.39,.39)
    assert c.choose_arm(measured,order)['winner']=='under35'
    measured['under35']=m(.39,.40)
    assert c.choose_arm(measured,order)['winner']=='under35'  # registered simplicity breaks exact F1 tie


def test_no_feasible_arm_means_no_rescue_and_no_VAL():
    result=c.choose_arm({'a':m(.60,.41),'b':m(.59,.80)},('a','b'))
    assert result['winner'] is None and result['feasible_arms']==[]
    assert 'no VAL' in result['no_feasible_arm_action']
    for bad in (float('nan'),float('inf'),None,True,-.1,1.1):
        with pytest.raises(ValueError): c.choose_arm({'a':m(.5,bad)},('a',))
    with pytest.raises(ValueError,match='complete'): c.choose_arm({'a':m(.5,.3)},('a','b'))


def test_new_selector_does_not_change_or_monkeypatch_closed35_helpers():
    from tools import operating_point as old, operating_point_contract40_v6 as new
    assert old.FPR_LIMIT==.35 and new.FPR_LIMIT==.40 and new.SOFT_PREFERENCE==.35
    assert new.budget_key(m(.48,.39)) > new.budget_key(m(.47,.34))
    assert new.budget_key(m(.48,.34)) > new.budget_key(m(.48,.39))
    from tools import oof_v6
    assert oof_v6.retain({}, {'new':True},m(.4,.3),m(.5,.39))[1] is False


def test_VAL_rejected_before_search_and_no_inherited_cuts(monkeypatch):
    from tools import operating_point_contract40_v6 as op
    with pytest.raises(ValueError,match='TRAIN'): op.search([row(1,split='val')],[],{}, {})
    with pytest.raises(ValueError,match='TRAIN'): op.search([row(1)],[row(2)],{}, {})
    monkeypatch.setattr(op,'search',lambda *a,**k:pytest.fail('VAL may not reach search'))
    with pytest.raises(ValueError,match='TRAIN'): c.select_policy([row(1,split='val')],{}, {})
    plan={'selector':{'FPR_limit':.40,'soft_preference':.35},'base_policy':{'gate':.1,'thresholds':{'number':.5}}}
    with pytest.raises(ValueError,match='label-independent'): c.select_policy([row(1)],{},plan)


def test_actual_search_selects_measured40_feasible_max_and_records_soft_preference(monkeypatch):
    from tools import operating_point_contract40_v6 as op, campaign_fnfp
    families=('number','entity','unsupported_addition','contradiction','scope')
    def raw(f1,fpr):
        return {'val':{'span_level':{'f1':f1,'recall':f1,'precision':f1,'tp':1,'fp':1,'fn':1},'token_level':{'fpr':fpr}},'dev':{}}
    class AuthoredEvaluator:
        def __init__(self,*a): pass
        def measure(self,p):
            cut=p['thresholds']['number']+p['margin']
            return raw(.49,.41) if cut<.2 else raw(.48,.39) if cut<.7 else raw(.47,.30)
    monkeypatch.setattr(campaign_fnfp,'Evaluator',AuthoredEvaluator)
    base={'gate':0.,'margin':.01,'thresholds':dict.fromkeys(families,.5)}
    tables={row(1)['pair_id']:{'rows':[{'risk':.2,'precision_type':f} for f in families]+
                            [{'risk':.7,'precision_type':f} for f in families]}}
    policy,result,curve=op.search([row(1)],[],tables,base,cap=4,passes=1,global_cap=4)
    assert result['val']['span_level']['f1']==.48 and result['val']['token_level']['fpr']==.39
    assert curve['final_token_fpr_budget']==.40 and curve['soft_FPR_preference']==.35
    assert curve['preference_only_breaks_exact_F1_ties'] and not curve['VAL_used']
    feasible=[r['f1'] for r in curve['observed_curve'] if r['token_fpr']<=.40]
    assert result['val']['span_level']['f1']==max(feasible)


def test_new_stage_terminal_guards_before_any_plan_or_corpus(tmp_path):
    from tools import run_contract40_v6 as r
    for stage,path in (('preflight',r.PREFLIGHT),('select',r.SELECTION),('confirm',r.CONFIRMATION)):
        target=tmp_path/path; target.parent.mkdir(exist_ok=True)
        target.symlink_to(tmp_path/'absent')
        with pytest.raises(ValueError,match='cannot be repeated'): r.check_plan(stage,tmp_path)
        target.unlink()


def test_new_context_refuses_local_and_favorable_retries(monkeypatch):
    from tools import run_contract40_v6 as r
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    with pytest.raises(ValueError,match='first-attempt'): r.context()
    monkeypatch.setenv('GITHUB_ACTIONS','true');monkeypatch.setenv('GITHUB_EVENT_NAME','workflow_dispatch');monkeypatch.setenv('GITHUB_RUN_ATTEMPT','2')
    with pytest.raises(ValueError): r.context()


def test_all_sequential_sources_end_in_gold_only_independent_weight_and_source_ledgers(monkeypatch,tmp_path):
    np=pytest.importorskip('numpy')
    from tools import run_contract40_v6 as r
    from tools.levers_learning_v6 import build_pool
    gold=[row(1),row(2,spans=[])]
    weak=[row(10),row(11,spans=[])]
    synth=[row(20,source_dataset='v6_front_authored_synthetic_6000'),row(21,spans=[],source_dataset='v6_front_authored_synthetic_6000')]
    pools={name:build_pool(rows,None,extended=False) for name,rows in (('gold_corrected',gold),('weak',weak),('filtered',synth))}
    cache={};pool=pools['gold_corrected'];n=len(fresh_ranker_names())
    for p,(left,right) in zip(pool.pairs,pool.offsets):
        cache[p['pair_id']]={'rows':[{'start':int(pool.coords[j,0]),'end':int(pool.coords[j,1]),
            'head_vector':list(pool.base[j])+[.25]*20+[0.]} for j in range(left,right)]}
    calls=[]
    def execute(folder,spec,plan):
        calls.append(spec)
        matrix=r.old.read_matrix(folder,spec['stages'][0] if spec['kind']=='sequential' else spec)
        return {'n_features':matrix['vectors'].shape[1], 'baseline':0.,'trees':[[{'leaf':True,'v':0.}]]},[]
    monkeypatch.setattr(r,'execute',execute)
    monkeypatch.setattr(r,'exact_refit',lambda *a:{'independent_process_exact_match':True})
    plan={'sequential_parameters':{},'head_parameters':{}}
    models,result=r.fit_bundle(tmp_path/'fit',c.recipes()['rufacts_synthetic800_gold_w4'],pools,cache,plan)
    stages=calls[0]['stages']
    assert [s['trees'] for s in stages]==[120,40,40,40]
    assert [s['update_existing'] for s in stages]==[False,True,True,True]
    initial=r.old.read_matrix(tmp_path/'fit',stages[0])
    for spec in stages[1:]:
        final=r.old.read_matrix(tmp_path/'fit',spec)
        assert len(final['labels'])==len(pool.base)
        assert np.array_equal(final['weights'],4.*pool.weights)
    assert len(initial['labels'])==len(pools['weak'].base)+len(pools['filtered'].base)
    assert result['training_ledger']['final_silver_or_synthetic_pairs']==0
    assert result['training_ledger']['checkpoint_selection'] is False
    assert result['refit']['independent_process_exact_match'] is True
    assert set(models)=={'lexical','gate','head'}


def fresh_ranker_names():
    from spanver.fresh_ranker import FEATURE_NAMES
    return FEATURE_NAMES


def test_common_score_is_same_pure_architecture_and_native_alpha_is_really_zero(monkeypatch):
    pytest.importorskip('numpy')
    from tools import run_contract40_v6 as r
    from tools.levers_learning_v6 import build_pool
    pool=build_pool([row(1)],None,extended=False)
    cache={};n=len(fresh_ranker_names())
    for p,(left,right) in zip(pool.pairs,pool.offsets):
        cache[p['pair_id']]={'rows':[{'start':int(pool.coords[j,0]),'end':int(pool.coords[j,1]),
            'text':p['model_output'][pool.coords[j,0]:pool.coords[j,1]+1], 'vector':list(pool.base[j]),
            'features':[0.]*17,'head_vector':list(pool.base[j])+[.25]*20+[0.]} for j in range(left,right)]}
    forest={'n_features':n,'baseline':0.,'trees':[[{'leaf':True,'v':0.}]]}
    head=dict(forest,n_features=n+21)
    from spanver.fresh_ranker import PAIR_FEATURE_NAMES
    # A zero linear gate has the exact portable pair-feature width.
    gate={'kind':'logistic','weights':[0.]*len(PAIR_FEATURE_NAMES),'bias':0.}
    # Pure scoring need not depend on a particular linear-gate storage schema.
    monkeypatch.setattr(r,'logistic',lambda *a:.5)
    monkeypatch.setattr(r.shared,'logistic',lambda *a:.5)
    models={'lexical':forest,'head':head,'gate':gate}
    expected=r.shared.score(pool,{},cache,{'lexical':{'common':forest},'head':{'common':head},'gate':gate},architecture='common_base')
    assert r.score(pool,c.recipes()['common_control'],cache,models)==expected
    monkeypatch.setattr(r.precision,'apply',lambda table,*a:table)
    monkeypatch.setattr(r.multispan,'with_units',lambda table,*a:table)
    models['head']=dict(head,baseline=2.)
    table=r.score(pool,c.recipes()['native_lexical'],cache,models)[row(1)['pair_id']]
    assert all(x['risk']==x['lexical_risk']==.5 and x['model_risk']>.8 for x in table['rows'])


def test_once_only_confirmation_cannot_fit_select_or_use_non_frozen_IDF(monkeypatch,tmp_path):
    from tools import run_contract40_v6 as r
    from tools.protocol_common import write_json,sha256
    root=tmp_path/'root';write_json(root/r.PLAN,{'fixture':True});write_json(root/r.SELECTION,{'run_id':123,'report_sha256':'authored-fixture-NOT-real-CI'})
    source=tmp_path/'source';frozen={}
    for name in ('common_control','gold_gbt_w1'):
        folder=source/'full'/name
        write_json(folder/'policy.json',{'fixture':True});write_json(folder/'fit/models.json',{'fixture':True});write_json(folder/'fit/idf.json',None)
        frozen[name]={'arm':name,'recipe':c.recipes()[name],'policy':{'fixture':True},'model_sha256':sha256(folder/'fit/models.json'),
            'policy_sha256':sha256(folder/'policy.json'),'idf_sha256':sha256(folder/'fit/idf.json')}
    d={'winner':'gold_gbt_w1','frozen_for_single_VAL':frozen,'OOF_gain_at_least_01':True,'OOF_selected_delta_vs_control':.02}
    monkeypatch.setattr(r,'ROOT',root);monkeypatch.setattr(r,'confirmation_source',lambda *a:d)
    val=[row(1,split='val'),row(2,split='val',spans=[])]
    monkeypatch.setattr(r.old,'load_inputs',lambda *a:(None,{'val.jsonl':val},None,{'val':{}},{}))
    monkeypatch.setattr(r,'evaluation_pool',lambda *a:object())
    calls=[];monkeypatch.setattr(r,'score',lambda *a:calls.append('score') or {})
    monkeypatch.setattr(r,'predictions',lambda pairs,*a:{p['pair_id']:[] for p in pairs})
    monkeypatch.setattr(r.old,'summarize_comparisons',lambda *a:{'fixture':True})
    for name in ('fit_bundle','training_matrices','inputs'):
        monkeypatch.setattr(r,name,lambda *a,**k:pytest.fail('confirmation cannot fit/read TRAIN matrices'))
    monkeypatch.setattr(c,'select_policy',lambda *a,**k:pytest.fail('VAL cannot tune'))
    args=SimpleNamespace(oof_source=str(source),out=str(tmp_path/'result'))
    r.confirm(args,{'historical_VAL_control_F1':.4369747899159664})
    result=json.loads((tmp_path/'result'/r.REPORTS['confirm']).read_text())
    assert calls==['score','score'] and result['distinct_VAL_models']==2
    assert result['VAL_policy_search_or_fits'] is result['held_opened'] is result['product_acceptance'] is False
    (source/'full/gold_gbt_w1/fit/idf.json').write_text('{}')
    with pytest.raises(ValueError,match='changed'): r.confirm(SimpleNamespace(oof_source=str(source),out=str(tmp_path/'tampered')),{'historical_VAL_control_F1':.4})


def test_historical_table_cannot_turn_missing_architectures_into_zero_or_exact_bias():
    from tools.historical_rebaseline_v6 import join,markdown
    inv={'schema':'v6-historical-rebaseline-inventory-v1','rows':[]}
    for name,arm in (('reconstructable','common_control'),('joint-blocked',None)):
        inv['rows'].append({'historical_id':name,'reconstruction_arm':arm,'historical_SpanF1':.437,'historical_CI':None,
            'honest_rebaseline_result':None,'comparability_limit':'not a matched threshold-only experiment'})
    stats={level:{'point':point,'CI95_percentile':[.2,.5]} for level,point in (('SpanF1',.34),('tokenFPR',.3))}
    report={'schema':'v6-contract40-selection-v1','VAL_used_for_selection':False,'provenance':{'run_id':'AUTHORED'},
        'OOF_arms':{'common_control':{'OOF':m(.34,.3)}},'uncertainty':{'primary_document_source_components':{'arms':{'common_control':stats}}}}
    result=join(inv,report)
    assert result['rows'][1]['honest_rebaseline_result'] is None
    assert result['all_requested_historical_candidates_honestly_rebaselined'] is False
    assert result['rows'][0]['honest_rebaseline_result']['threshold_only_bias_estimate'] is None
    text=markdown(result)
    assert 'selection-inflated' in text and '**не измерено**' in text and 'не измеряет причинный' in text


def test_historical_inventory_rows_match_pinned_public_evidence_and_old_studies_remain_closed():
    import hashlib
    root=Path(__file__).resolve().parent.parent
    inv=json.loads((root/'data/v6_historical_rebaseline_inventory.json').read_text())
    assert len(inv['rows'])==42 and not inv['matched_threshold_only_bias_estimate_available']
    for path,digest in inv['source_reports_sha256'].items():
        assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest
    for row in inv['rows']:
        value=json.loads((root/row['source_path']).read_text())
        for key in row['source_json_path'].lstrip('/').split('/'):
            value=value[int(key)] if isinstance(value,list) else value[key]
        assert value['span_level']['f1']==row['historical_SpanF1']
        assert value['token_level']['fpr']==row['historical_tokenFPR']
        assert row['historical_selection_label'].startswith('selection-inflated')
    for name in ('v6_oof_selection_receipt.json','v6_oof_confirmation_receipt.json','v6_next_experiment_receipt.json'):
        assert json.loads((root/'data'/name).read_text())['repeat_authorized'] is False


def test_source_preflight_cannot_fit_infer_tune_or_bootstrap(monkeypatch,tmp_path):
    np=pytest.importorskip('numpy')
    from tools import run_contract40_v6 as r
    gold=[row(i) for i in range(9)];calls=[]
    pool=SimpleNamespace(pairs=[row(50),row(51,spans=[])])
    matrix={'vectors':np.zeros((2,57)),'labels':np.asarray([0,1]),'weights':np.ones(2),'quality':np.asarray([0.,1.])}
    class AuthoredPopulation:
        def __init__(self): self.gold=gold
        def fit_pools(self,excluded,extended):
            assert extended is True;calls.append(set(excluded))
            return {},{'fixture':True},{'fixture_IDF':True}
    monkeypatch.setattr(r,'inputs',lambda *a:(AuthoredPopulation(),{}, {'train':{}},{'fixture':True}))
    monkeypatch.setattr(r,'training_matrices',lambda *a:(pool,pool,{},matrix,[],{}))
    monkeypatch.setattr(r.shared,'token_channels',lambda *a:None)
    def forbidden(*a,**k): pytest.fail('no-fit preflight cannot fit, infer, select or bootstrap')
    for name in ('fit_bundle','execute','score','predictions'):
        monkeypatch.setattr(r,name,forbidden)
    monkeypatch.setattr(c,'select_policy',forbidden);monkeypatch.setattr(r.old,'summarize_comparisons',forbidden)
    r.preflight(SimpleNamespace(out=str(tmp_path/'preflight')),{'recipes':c.recipes()})
    report=json.loads((tmp_path/'preflight'/r.REPORTS['preflight']).read_text())
    assert len(calls)==7 and len(report['populations'])==7
    assert all(len(v['arms'])==19 for v in report['populations'].values())
    for key in ('model_fits_performed','model_inference_performed','OOF_metrics_or_bootstrap_performed','VAL_inference_performed','held_opened'):
        assert report[key] is False


def test_new_source_metadata_reports_fit_local_IDF_not_old_helper_no_IDF(monkeypatch):
    from tools import run_contract40_v6 as r
    monkeypatch.setattr(r.old,'load_inputs',lambda *a:([],{}, {}, {'train':{}},{'IDF_fitted_or_used':False}))
    monkeypatch.setattr(r,'load_auxiliary_registry',lambda *a,**k:({'silver_train.jsonl':[]},{'auxiliary_manifest_sha256':'AUTHORED'}))
    monkeypatch.setattr(r,'Population',lambda *a:'AUTHORED-population-NOT-data')
    _,_,_,sources=r.inputs(SimpleNamespace(auxiliary_registry='AUTHORED-no-read'),{})
    assert sources['IDF_fitted_or_used'] is True and sources['full_TRAIN_IDF_used_for_fold_models'] is False
    assert 'fit-local' in sources['IDF_scope']


def test_authored_JUnit_diagnostic_never_calls_an_empty_suite_a_pass(tmp_path):
    from tools.authored_failure_v6 import summarize
    path=tmp_path/'authored.xml';path.write_text('<testsuites><testsuite/></testsuites>')
    assert summarize(path)['all_pass'] is False
    path.write_text('<testsuites><testsuite><testcase name="AUTHORED" classname="fixture"/></testsuite></testsuites>')
    result=summarize(path)
    assert result['all_pass'] is True and result['test_or_corpus_execution_performed_by_this_tool'] is False
