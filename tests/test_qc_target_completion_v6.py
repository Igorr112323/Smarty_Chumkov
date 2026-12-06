"""Authored-only target oracle/no-op/refusal/predicate-only/receipt/history tests."""
import copy
import json
from pathlib import Path
import shutil

import pytest

from spanver.claims import candidate_spans
from tools import complete_qc_targets_v6 as c, qc_target_audit_v6 as a
from tools import qc_ablation_inputs_v6 as inputs, label_qc_auto_v6 as qc
from tools.levers_learning_v6 import Pool, target_arrays
from tools.protocol_common import write_json, sha256
from tools.synthetic_front_v6 import generate, SOURCE


def pools():
    np = pytest.importorskip('numpy')
    rows, _ = generate(128); fixed = [qc.repair_controlled(p)[0] for p in rows]
    offsets, coords = [], []
    for p in rows:
        left = len(coords); coords.extend((s, e) for s, e, _ in candidate_spans(p['model_output']))
        offsets.append((left, len(coords)))
    coords = np.asarray(coords, dtype=np.int32)
    y, q, w = target_arrays(rows, offsets, coords)
    before = Pool(rows, offsets, np.zeros((len(y), 57)), np.zeros((len(y), 0)), coords, q, y, w, np.zeros(len(y)))
    after = inputs.matched_target_relabel(before, fixed)
    changed = sum(qc.label_signature(x) != qc.label_signature(y) for x, y in zip(rows, fixed))
    assert changed > 0
    return before, after, changed


def test_independent_oracles_recheck_every_fixture_pair_without_mutating_inputs_and_archive_raw(tmp_path):
    before, after, changed = pools()
    original = [inputs.matrix_fingerprint(a.matrix(p)) for p in (before, after)]
    result = a.audit_synthetic_targets(before, after, expected_pairs=128, expected_changes=changed, private_out=tmp_path/'PRIVATE')
    assert result['all_pass'] and result['proof_bound_span_changed_pairs'] == changed
    assert result['nonidentical_binary_labels_required'] is False
    assert result['effective_pretraining_interface_identical'] == (result['binary_label_changed_candidate_rows'] == 0)
    assert result['OOF_effect_measured'] is False and result['input_pools_mutated'] is False
    assert len(result['raw_private_evidence']) == 5
    assert original == [inputs.matrix_fingerprint(a.matrix(p)) for p in (before, after)]
    c.transport.no_plaintext(result)


def test_boundary_change_can_change_quality_without_changing_whole_candidate_binary_target():
    np = pytest.importorskip('numpy')
    answer = 'Код 12 указан в документе.'
    old = {'pair_id':'AUTHORED', 'split':'train','source_dataset':SOURCE,'model_output':answer,
           'spans':[{'start':0,'end':len(answer)-1}]}
    new = copy.deepcopy(old); new['spans'][0]['end'] -= 1
    coords = np.asarray([(s,e) for s,e,_ in candidate_spans(answer)],dtype=np.int32)
    p = Pool([old],[(0,len(coords))],None,None,coords,None,None,None,None)
    q = copy.copy(p);q.pairs=[new]
    x, y = a.derive_targets(p),a.derive_targets(q)
    whole = next(i for i,v in enumerate(coords) if tuple(v)==(0,len(answer)-1))
    assert x['labels'][whole] == y['labels'][whole] == 1 and x['quality'][whole] != y['quality'][whole]


@pytest.mark.parametrize('field', ['labels','quality','weights'])
def test_mutated_actual_targets_or_weights_cannot_pass_independent_oracle(field):
    before, after, changed = pools()
    value = getattr(after,field).copy();value[0] = 1-value[0] if field=='labels' else value[0]+.125
    setattr(after,field,value)
    with pytest.raises(ValueError):a.audit_synthetic_targets(before,after,expected_pairs=128,expected_changes=changed)


def test_equal_but_incorrect_weights_in_BOTH_arms_are_rejected():
    before,after,changed=pools();wrong=before.weights.copy()*2;before.weights=wrong;after.weights=wrong
    with pytest.raises(ValueError,match='before weights'):
        a.audit_synthetic_targets(before,after,expected_pairs=128,expected_changes=changed)


def test_missing_span_correction_is_not_excused_by_equal_binary_targets():
    before,after,changed=pools();after.pairs=copy.deepcopy(after.pairs)
    i=next(i for i,(x,y) in enumerate(zip(before.pairs,after.pairs)) if qc.label_signature(x)!=qc.label_signature(y))
    after.pairs[i]=copy.deepcopy(before.pairs[i])
    with pytest.raises(ValueError,match='all1300'):
        a.audit_synthetic_targets(before,after,expected_pairs=128,expected_changes=changed)


def test_wrong_but_geometrically_valid_correction_fails_source_oracle():
    before,after,changed=pools();after.pairs=copy.deepcopy(after.pairs)
    i=next(i for i,(x,y) in enumerate(zip(before.pairs,after.pairs)) if qc.label_signature(x)!=qc.label_signature(y))
    s=next(s for s in after.pairs[i]['spans'] if s['type']=='entity');s['end']-=1
    s['text']=after.pairs[i]['model_output'][s['start']:s['end']+1]
    with pytest.raises(ValueError,match='R4b proof'):
        a.audit_synthetic_targets(before,after,expected_pairs=128,expected_changes=changed)


def test_no_quality_consumption_is_inferred_from_real_frozen_learner_source_not_guessed():
    result=a.consumed_channels()
    assert result['pretraining_consumed_channels']==['vectors','labels','weights']
    assert result['synthetic_IoU_quality_consumed_by_sequential_learner'] is False


def fake_signature(arm):
    stable={'shape':[3,57],'dtype':'float64','sha256':'a'*64}
    return {'matrices':{'pretraining':{'vectors':stable,'weights':stable,'labels':{'sha256':'b'*64},
            'quality':{'sha256':('c' if arm==inputs.BEFORE else 'd')*64}}},
            'fit_pair_order_sha256':'e'*64,'head_pair_order_sha256':'f'*64,'fit_local_IDF_sha256':'a'*64}


def test_only_old_binary_inequality_predicate_is_removed_no_fit_inference_or_forced_effect(monkeypatch):
    for module,name in [(c,'fit_bundle'),(c,'metrics'),(c.numeric,'score')]:
        monkeypatch.setattr(module,name,lambda *a,**kw:pytest.fail('no study operation in preflight'))
    monkeypatch.setattr(c.numeric.old,'summarize_comparisons',lambda *a,**kw:pytest.fail('no bootstrap'))
    calls=[]
    def pool(pop,excluded,arm):
        assert excluded;calls.append(arm);return {'ARM':arm},{},None
    for module in (c,c.frozen):
        monkeypatch.setattr(module,'pools_for',pool)
        monkeypatch.setattr(module,'signature',lambda p,*args:fake_signature(p['ARM']))
    args=(None,{}, {'AUTHORED0':0,'AUTHORED1':1,'AUTHORED2':2}, {'recipes':{n:{} for n in inputs.NEW_ARMS}}, {})
    result=c.preflight(*args);assert len(calls)==18 and set(result)==set(inputs.NEW_ARMS)
    with pytest.raises(ValueError,match='all6000 R4b changed labels'):c.frozen.preflight(*args)


@pytest.mark.parametrize('field', ['vectors','weights'])
def test_no_other_preflight_matrix_guard_is_weakened(field,monkeypatch):
    monkeypatch.setattr(c,'pools_for',lambda pop,excluded,arm:({'ARM':arm},{},None))
    def signature(p,*args):
        result=fake_signature(p['ARM'])
        if p['ARM']==inputs.AFTER:result['matrices']['pretraining'][field]={'sha256':'f'*64}
        return result
    monkeypatch.setattr(c,'signature',signature)
    with pytest.raises(ValueError,match='inputs/weights'):
        c.preflight(None,{}, {'AUTHORED0':0,'AUTHORED1':1,'AUTHORED2':2},{'recipes':{n:{} for n in inputs.NEW_ARMS}}, {})


def test_original_plans_all_transitive_source_pins_and_frozen_numerical_AST_stay_exact():
    registration,numerical=c.check_plan('fixtures');c.numerical_identity()
    assert sha256(c.ROOT/c.PLAN)==c.ORIGINAL_PLAN_SHA
    assert registration['synthetic_pairs']==6000 and registration['synthetic_label_changed_pairs']==1300
    assert registration['new_fresh_bundles']==registration['new_independent_refit_bundles']==18
    assert numerical['selector']['FPR_limit']==.40 and numerical['selector']['soft_preference']==.35
    assert inputs.BEFORE not in registration['selection_candidates']
    for name in ('pools_for','signature','replay','seal_private'):assert getattr(c,name) is getattr(c.frozen,name)


def plan_root(tmp_path,monkeypatch):
    root=tmp_path/'AUTHORED-target-plan';p=json.loads((c.ROOT/c.TECH_PLAN).read_text())
    for name in p['files_sha256']:
        target=root/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(c.ROOT/name,target)
    write_json(root/c.TECH_PLAN,p)
    monkeypatch.setattr(c.prior,'check_plan',lambda *a,**kw:({'AUTHORED':True},{}))
    return root,p


def prerequisite(root,*,preflight=False):
    path=c.PREFLIGHT if preflight else c.FIXTURES
    report='docs/reports/v6-qc-evidence/AUTHORED-target-'+('preflight' if preflight else 'fixtures')+'.json'
    audit={'all_pass':True,'controlled_pairs':6000,'proof_bound_span_changed_pairs':1300,
        'independent_binary_and_quality_oracles_match_both_arms':True,'exact_pre_QC_numerical_weight_oracle_matches_both_arms':True,
        'feature_weight_coordinate_order_identity_preserved':True,'input_pools_mutated':False,
        'nonidentical_binary_labels_required':False,'raw_private_evidence':{'AUTHORED.npz':'a'*64}}
    body={'all_pass':True,'plan_sha256':sha256(root/c.PLAN),'target_completion_plan_sha256':sha256(root/c.TECH_PLAN),
        'verified_QC_reader_root':c.QC_ROOT,'both_previous_preflight_FAILURES_preserved':True,
        'binary_label_inequality_predicate_waived':True,'synthetic_target_audit':audit,
        'encrypted_numerical_evidence':{'AUTHORED':True},'provenance':{'sha':'AUTHORED-source','run_id':'AUTHORED-run'}}
    write_json(root/report,body)
    r={'conclusion':'success','run_attempt':1,'plan_sha256':sha256(root/c.PLAN),
        'target_completion_plan_sha256':sha256(root/c.TECH_PLAN),'all_pass':True,'repeat_authorized':False,
        'model_fits_performed':False,'VAL_inference_performed':False,'held_opened':False,'skipped':0,
        'report_path':report,'report_sha256':sha256(root/report),'head_sha':'AUTHORED-source','run_id':'AUTHORED-run',
        'event':'workflow_dispatch' if preflight else 'push','corpus_opened':False,'tests':7,'failures':0,'errors':0,
        'model_inference_performed':False,'OOF_metrics_or_bootstrap_performed':False,'all_input_pools_validated':True}
    write_json(root/path,r);return r,body


def test_new_authored_and_independent_no_fit_success_receipt_are_mandatory(tmp_path,monkeypatch):
    root,_=plan_root(tmp_path,monkeypatch)
    with pytest.raises(ValueError,match='regular non-symlink.*target_fixtures'):c.check_plan('preflight',root=root)
    prerequisite(root);c.check_plan('preflight',root=root)
    with pytest.raises(ValueError,match='regular non-symlink.*target_preflight'):c.check_plan('select',root=root)
    prerequisite(root,preflight=True);c.check_plan('select',root=root)
    shutil.copyfile(root/c.prior.PREFLIGHT,root/c.PREFLIGHT)
    with pytest.raises(ValueError,match='successful zero-skip'):c.check_plan('select',root=root)


@pytest.mark.parametrize('field,value',[('independent_binary_and_quality_oracles_match_both_arms',False),
    ('exact_pre_QC_numerical_weight_oracle_matches_both_arms',False),('controlled_pairs',800),
    ('proof_bound_span_changed_pairs',200),('input_pools_mutated',True),('raw_private_evidence',None),
    ('nonidentical_binary_labels_required',True)])
def test_no_target_oracle_or_raw_evidence_waiver_in_success_receipt(tmp_path,monkeypatch,field,value):
    root,_=plan_root(tmp_path,monkeypatch);prerequisite(root);r,body=prerequisite(root,preflight=True)
    body['synthetic_target_audit'][field]=value;write_json(root/r['report_path'],body)
    r['report_sha256']=sha256(root/r['report_path']);write_json(root/c.PREFLIGHT,r)
    with pytest.raises(ValueError,match='target-aware no-fit'):c.check_plan('select',root=root)


@pytest.mark.parametrize('stage,path,linked',[
    ('preflight','data/v6_qc_ablation_target_preflight_execution.json',False),('preflight',c.PREFLIGHT,True),
    ('select','data/v6_qc_ablation_execution.json',False),('select',c.frozen.TERMINAL,True)])
def test_new_and_shared_OOF_markers_block_repeat_even_when_failed_or_dangling(tmp_path,monkeypatch,stage,path,linked):
    root,_=plan_root(tmp_path,monkeypatch);target=root/path
    if linked:target.symlink_to(root/'AUTHORED-missing')
    else:write_json(target,{'status':'in_progress'})
    with pytest.raises(ValueError,match='already dispatched or terminal'):c.check_plan(stage,root=root)


@pytest.mark.parametrize('field,value',[('authority','OTHER'),('genuine_classifier_interface_noop_allowed',False),
    ('data_targets_weights_or_learner_change_authorized',True),('numerical_rules_change_authorized',True),
    ('VAL_reference_read_authorized',True),('held_authorized',True),('silver_or_stacking_authorized',True)])
def test_predicate_only_authority_cannot_expand_or_demand_nonzero_effect(tmp_path,monkeypatch,field,value):
    root,p=plan_root(tmp_path,monkeypatch);p[field]=value;write_json(root/c.TECH_PLAN,p)
    with pytest.raises(ValueError,match='predicate-only target-aware authority'):c.check_plan('fixtures',root=root)


def test_refreshing_own_hash_does_not_allow_other_preflight_or_model_changes(tmp_path,monkeypatch):
    root,p=plan_root(tmp_path,monkeypatch);path=root/'tools/complete_qc_targets_v6.py';src=path.read_text()
    assert src.count("for field in ('vectors', 'weights')")==1
    path.write_text(src.replace("for field in ('vectors', 'weights')","for field in ('vectors',)"))
    p['files_sha256']['tools/complete_qc_targets_v6.py']=sha256(path);write_json(root/c.TECH_PLAN,p)
    with pytest.raises(ValueError,match='ONLY nonidentical-binary-label'):c.check_plan('fixtures',root=root)


def test_target_transport_has_separate_workflow_plan_but_same_crypto_and_global_actor_route():
    engine=c.scoped_transport()
    assert engine.WORKFLOW=='.github/workflows/v6-qc-target-completion.yml' and engine.PLAN==c.TECH_PLAN
    assert engine.NAMES==c.frozen.keys.NAMES and 'val-qc' not in engine.NAMES
    for name in ('check_run','binding','forward','forward_payload','opened_packets','serve'):
        assert getattr(engine,name).__code__.co_code==getattr(c.frozen.keys,name).__code__.co_code
    assert c.routing.route_api.__module__=='tools.qc_forward_global_actor_v6'


def test_workflow_no_models_on_push_exact_prefix_and_ciphertext_only_uploads():
    yaml=pytest.importorskip('yaml');d=yaml.safe_load((c.ROOT/'.github/workflows/v6-qc-target-completion.yml').read_text())
    job=d['jobs']['isolated-QC-TRAIN-only'];steps=job['steps']
    assert 'workflow_dispatch' in job['if'] and "!= 'fixtures'" in job['if']
    guard=next(n for n,s in enumerate(steps) if '--mode guard' in s.get('run',''))
    assert all(n>guard for n,s in enumerate(steps) if 'download-artifact' in s.get('uses',''))
    assert [s['with']['path'] for s in steps if 'upload-artifact' in s.get('uses','')]==['out/v6-qc-public/','out/v6-qc-guard-tests/']
    assert any('--qc-source '+c.QC_ROOT in s.get('run','') for s in steps)
    assert d['env']['OMP_NUM_THREADS']=='1' and d['env']['OPENBLAS_CORETYPE']=='Haswell'


@pytest.mark.parametrize('bad',[None,'artifact_digest','old_retry','prior_retry','duplicate','wrong_current'])
def test_all_source_and_two_previous_history_guards_remain_strict(monkeypatch,bad):
    rec={'run_id':9,'conclusion':'success','head_sha':'AUTHORED-source','event':'push',
         'artifact_id':10,'artifact_name':'AUTHORED-artifact','artifact_digest_from_GitHub':'sha256:'+'a'*64}
    monkeypatch.setattr(c,'_object',lambda *a,**kw:rec);monkeypatch.setenv('GITHUB_RUN_ID','41')
    current={'id':41,'path':c.keys.WORKFLOW,'event':'workflow_dispatch','run_attempt':1,
             'status':'in_progress','head_branch':c.keys.BRANCH,'display_title':'V6 QC OOF ablation / preflight'}
    def api(path):
        if path=='actions/runs/9':return {'status':'completed','conclusion':'success','head_sha':'AUTHORED-source','event':'push','run_attempt':1}
        if path=='actions/artifacts/10':return {'expired':False,'workflow_run':{'id':9},'name':rec['artifact_name'],
                                               'digest':'sha256:'+('b' if bad=='artifact_digest' else 'a')*64}
        if path=='actions/runs/47240687476':return {'conclusion':'success','run_attempt':1}
        if path=='actions/runs/41':return current
        for workflow,failed,case in [('v6-qc-ablation.yml',47564905803,'old_retry'),
                                     ('v6-qc-preflight-completion.yml',47568258964,'prior_retry')]:
            if path.startswith('actions/workflows/'+workflow+'/'):
                own=[dict(current,id=failed)]
                if bad==case:own.append(dict(current,id=12))
                return {'total_count':len(own),'workflow_runs':own}
        assert path.startswith('actions/workflows/'+c.WORKFLOW+'/')
        own=[dict(current,id=42 if bad=='wrong_current' else 41)]
        if bad=='duplicate':own.append(dict(current,id=40))
        return {'total_count':len(own),'workflow_runs':own}
    monkeypatch.setattr(c.keys,'api',api)
    if bad is None:c.verify_sources('preflight')
    else:
        with pytest.raises(ValueError):c.verify_sources('preflight')


def test_target_oracle_does_not_call_production_target_relabel_or_iou_implementation():
    import ast
    source=ast.parse((c.ROOT/'tools/qc_target_audit_v6.py').read_text())
    function=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='derive_targets')
    names={n.func.id if isinstance(n.func,ast.Name) else n.func.attr for n in ast.walk(function)
           if isinstance(n,ast.Call) and isinstance(n.func,(ast.Name,ast.Attribute))}
    assert not names & {'target_arrays','relabel','iou'}
