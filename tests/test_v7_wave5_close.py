# SPDX-License-Identifier: MIT
"""Authored recovery/QC events only; no real corpus, task model or network IO."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest
import yaml

from tools import v7_wave5_close as close
from tools import v7_wave5_qc_recovery as qc
from tools import v7_wave5 as w
from spanver.v7_inputs import digest
from tools.data_quality import inspect_strict, pair_key
from test_v7_wave5_augmentation import parent as authored_parent, children


def parent(*args, **kwargs):
    row = authored_parent(*args, **kwargs)
    return dict(row, clean=not row['spans'])


@pytest.mark.parametrize('cursor,repeated,physical', [(834,0,1222),(835,1,1223),(1112,278,1500),(1222,388,1610),(1390,388,1778),(5004,388,5392)])
def test_crash_recovery_discloses_physical_work_without_double_counting_schedule(cursor,repeated,physical):
    r=close.recovery_disclosure(cursor)
    assert r['logical_schedule_cursor']==cursor and r['logical_target_updates']==5004
    assert r['repeated_updates_actually_recommitted_so_far']==repeated
    assert r['physical_optimizer_commits_including_abandoned_branch']==physical
    assert r['authorized_repeated_updates']==388 and r['abandoned_committed_update_interval']==[835,1222]
    assert not r['selection_by_metric_or_seed_retry']


@pytest.mark.parametrize('cursor',[0,833,5005,True,834.])
def test_only_explicit_recovery_interval_is_authorized(cursor):
    with pytest.raises(ValueError):close.recovery_disclosure(cursor)


def test_artifact_routing_prefers_completed_corrected_endpoint_and_preserves_checkpoint834():
    old={'v7-wave5-start-end-outer-4':{},'v7-wave5-base-shared-2':{},'v7-wave5-base-shared-1':{},'historical':{}}
    cached={'v7-wave5-start-end-outer-4':{},'v7-wave5-paraphrase-shard-0':{}}
    def source(name,available=None):
        return close.artifact_source(name,current=999,available=available or {},cached=cached,original=old)
    assert source('v7-wave5-start-end-outer-4')==(close.CACHED,'v7-wave5-start-end-outer-4')
    assert source('v7-wave5-base-shared-2')==(close.ORIGINAL,'v7-wave5-base-shared-1')
    assert source('v7-wave5-base-shared-3',{'v7-wave5-base-shared-3':{}})==(999,'v7-wave5-base-shared-3')
    assert source('historical')==(close.ORIGINAL,'historical')
    with pytest.raises(ValueError,match='not permission'):source('absent-completed-fit')


def test_original_numerical_binding_and_current_execution_source_are_both_explicit():
    p=json.loads(Path(close.REGISTRATION).read_text())
    old=close.original_numerical_inventory()
    assert old==p['original_pretrain_numerical_inventory']
    assert digest(old)==p['original_pretrain_numerical_inventory_digest']
    assert len(old)==136 and len(p['original_executed_registration_inventory'])==132
    assert p['crash_recovery']=={'authorized':True,'checkpoint_update':834,'abandoned_actual_update':1222,'repeated_updates':388,'target_update':5004}
    assert p['max_new_scientific_dispatches']==2 and not p['favorable_retries_authorized']
    assert not p['VAL_authorized'] and not p['held_authorized']
    for name,expected in p['files_sha256'].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected,name


def test_smaller_common_sections_do_not_change_global5004_schedule_or_persist_a_monkeypatch():
    before=w.BASE_SECTION_UPDATES,w.BASE_SECTIONS,w.inventory
    with close.common_schedule():
        assert w.BASE_SECTION_UPDATES==278 and w.BASE_SECTIONS==18
        assert w.BASE_SECTION_UPDATES*w.BASE_SECTIONS==5004
        assert close.SECTIONS==tuple(range(3,18))
        assert close.SECTIONS[0]*278==834 and (close.SECTIONS[-1]+1)*278==5004
        assert w.inventory is close.original_numerical_inventory
    assert (w.BASE_SECTION_UPDATES,w.BASE_SECTIONS,w.inventory)==before
    with pytest.raises(RuntimeError):
        with close.common_schedule():raise RuntimeError('AUTHORED interruption')
    assert (w.BASE_SECTION_UPDATES,w.BASE_SECTIONS,w.inventory)==before


def summary(lane,value=.37,fpr=.39,*,full=True):
    return {'lane':lane,'complete_five_fold_OOF':full,'arms':{lane+'__fpr_budget':{
        'SpanF1':value,'tokenFPR':fpr,'specification':{'objective':'fpr_budget','calibration_budget':.40,
        'eligible_for_final_ensemble':lane!='gold-repeat-control','source':lane}}}}


@pytest.mark.parametrize('value,fpr,full,base,passed,nextwave',[
    (.372,.40,True,True,False,True),(.37200001,.40,True,True,True,False),(.46,.400001,True,True,False,True),
    (.46,.3,False,True,False,False),(.46,.3,True,False,False,False),(.36,.3,True,True,False,True)])
def test_full5_actual_fpr_and_strict_anchor_gate_next_step_never_automatically_open_VAL(value,fpr,full,base,passed,nextwave):
    rows=[summary(lane,value,fpr,full=full) for lane in close.fusion.VARIANTS]
    r=close.closing_decision(rows,base_complete=base)
    assert r['passed_strict_anchor']==passed and r['run_mixed']==nextwave
    assert not r['VAL_authorized'] and not r['held_authorized']
    assert r['complete']==(full and base)


def test_C35_or_unrestricted_high_score_cannot_rescue_C40_overshoot():
    rows=[summary(lane,.37,.41) for lane in close.fusion.VARIANTS]
    for row in rows:
        point=deepcopy(next(iter(row['arms'].values())));point.update(SpanF1=.9,tokenFPR=.3)
        point['specification']['calibration_budget']=.35
        row['arms']['sensitivity']=point
        other=deepcopy(point);other['specification'].update(objective='max_span_f1',calibration_budget=None)
        row['arms']['unrestricted']=other
    r=close.closing_decision(rows,base_complete=True)
    assert r['best'] is None and not r['passed_strict_anchor'] and r['run_mixed']


def test_experimental_augmentation_warning_is_mandatory_and_matched_control_cannot_win():
    for spec in close.arm_specs('gold-augmentation').values():
        assert spec['experimental_arm'] and spec['human_review_pending']
        assert spec['mandatory_configuration_warning']=='HUMAN_REVIEW_NOT_PERFORMED__EXPERIMENTAL_AUGMENTATION'
        assert spec['eligible_for_final_ensemble']==(spec['objective']=='fpr_budget')
    assert all(not s['eligible_for_final_ensemble'] for s in close.arm_specs('gold-repeat-control').values())


def normalized_duplicates():
    p=parent(); rows=children([p])
    # Distinct raw generated strings but NOT distinct strict TRAIN examples.
    rows[1]=qc.g.descendant(p,document_edits=[{'start':p['document_text'].index('дан'),
        'end':p['document_text'].index('дан')+3,'before':'дан','after':'ИЗЛОЖЕН'}],
        answer_edits=rows[0]['augmentation']['answer_edits'],variant=1)
    return p,rows


def test_actual_strict_QC_detects_normalized_duplicate_missed_by_raw_generator_quota_audit():
    p,rows=normalized_duplicates(); snapshot=deepcopy(rows)
    assert qc.g.audit_collection([p],rows)['children_per_parent']==3
    assert inspect_strict(rows)['errors']=={'duplicate_document_answer':1}
    accepted,rejected=qc.admit_cached([p],rows)
    assert len(accepted[p['pair_id']])==2 and len(rejected)==1
    assert rejected[0]['codes']==['duplicate_document_answer']
    assert rows==snapshot and accepted[p['pair_id']][0]==rows[0]
    assert not inspect_strict(rows)['ok'] and inspect_strict(accepted[p['pair_id']])['ok']


def test_fill_only_QC_rejected_variant_without_relaxation_repair_or_regenerating_good_children():
    p,rows=normalized_duplicates(); accepted,rejected=qc.admit_cached([p],rows)
    saved=deepcopy(accepted[p['pair_id']]);reserved={pair_key(r) for r in saved}
    def rewrite(text):return [text.replace('дан','ПРИВЕДЁН'),text.replace('дан','изложен'),text.replace('дан','описан')]
    filled,calls=qc.complete_parent(p,saved,rewrite,reserved=reserved)
    assert calls>0 and len(filled)==3 and inspect_strict(filled)['ok']
    assert all(next(r for r in filled if r['pair_id']==old['pair_id'])==old for old in saved)
    assert {r['augmentation']['variant'] for r in filled}=={0,1,2}
    assert qc.g.audit_collection([p],filled)['span_style_comparison']['histogram_total_variation']==0
    assert all(not r['augmentation']['human_review_completed'] for r in filled)
    assert accepted[p['pair_id']]==saved


def test_valid_three_cached_children_never_invoke_frozen_generator_again():
    p=parent();rows=children([p]);accepted,rejected=qc.admit_cached([p],rows)
    assert not rejected
    result,calls=qc.complete_parent(p,accepted[p['pair_id']],lambda *_:pytest.fail('valid cached parent regenerated'),reserved={pair_key(r) for r in rows})
    assert result==rows and calls==0


def test_quota_permission_is_not_permission_to_repair_gold_geometry():
    p=parent();rows=children([p]);rows[0]['spans'][0]['text']='AUTHORED CORRUPTION'
    with pytest.raises(ValueError):qc.admit_cached([p],rows)
    assert rows[0]['spans'][0]['text']=='AUTHORED CORRUPTION'


def test_normalized_identity_is_not_an_admissible_paraphrase():
    p=parent();rows=children([p]);a=p['document_text'].index('дан')
    rows[2]=qc.g.descendant(p,document_edits=[{'start':a,'end':a+3,'before':'дан','after':'ДАН'}],answer_edits=[],variant=2)
    accepted,rejected=qc.admit_cached([p],rows)
    assert len(accepted[p['pair_id']])==2
    assert rejected[0]['codes']==['normalized_identity_to_original_parent']


def test_public_QC_report_does_not_expose_texts_or_example_identities():
    p,rows=normalized_duplicates();result=qc.aggregate_qc(inspect_strict(rows))
    assert result['errors']=={'duplicate_document_answer':1} and not result['ok']
    assert 'examples' not in result and 'repeated_pair_ids' not in result
    from tools.auto_v6_evidence import no_plaintext
    no_plaintext(result)
    assert p['document_text'] not in json.dumps(result,ensure_ascii=False)


def test_one_closing_workflow_has_all_missing_folds_without_completed_fit_eval_VAL_or_auxiliary_jobs():
    workflow=yaml.safe_load(Path('.github/workflows/v7-wave5-close.yml').read_text());jobs=workflow['jobs']
    assert len([n for n in jobs if n.startswith('base_shared_')])==15
    for section in close.SECTIONS:
        job=jobs[f'base_shared_{section}']
        assert job['timeout-minutes']==350
        assert job['needs']==('prepare' if section==3 else f'base_shared_{section-1}')
    assert jobs['augmentation_QC']['strategy']['matrix']['shard']==list(range(8))
    assert jobs['paired_prefix']['strategy']['matrix']['lane']==['aug','repeat']
    assert jobs['base_meta']['strategy']['matrix']['variant']==['base','gbm-small-base']
    assert jobs['paired_meta']['strategy']['matrix']['variant']==['gold-augmentation','gold-repeat-control']
    assert jobs['base_meta']['strategy']['matrix']['fold']==list(range(5))
    assert jobs['paired_finish']['if'].startswith('always()') and "'failure'" in jobs['paired_finish']['if']
    assert jobs['base_finish']['if'].startswith('always()') and "'failure'" in jobs['base_finish']['if']
    commands='\n'.join(step.get('run','') for job in jobs.values() for step in job['steps'])
    for forbidden in ['--stage historical','--lane boundary','endpoint-fold4','val-fold','val-collect','gh workflow run','run rerun']:
        assert forbidden not in commands
    assert 'endpoint4' not in jobs and 'historical' not in jobs and 'val' not in jobs
    assert "needs.collect.outputs.run_mixed == 'true'" in jobs['wave6_mixed']['if']
    assert not any(step.get('uses','').endswith('v7-wave5.yml') for job in jobs.values() for step in job.get('steps',[]))
    launcher=yaml.safe_load(Path('.github/workflows/v7-pilot-log-diagnostic.yml').read_text())
    assert launcher['jobs']['wave5_close']['uses']=='./.github/workflows/v7-wave5-close.yml'


def test_completed_variants_cannot_be_evaluated_or_fit_by_new_close_driver():
    for variant in ['gbm-small','start-end']:
        with pytest.raises(ValueError,match='must never run again'):close.fold(variant,4)


def test_frozen_numerical_files_are_not_replaced_by_recovery_adapter():
    p=json.loads(Path(close.REGISTRATION).read_text())
    assert len(p['frozen_verification_files_sha256'])==7
    for name,expected in p['frozen_verification_files_sha256'].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected


def test_cached_shard_happy_path_reuses_plan_once_and_invokes_no_generator_for_valid_children(tmp_path,monkeypatch):
    from tools import v7_engineering_pilot as engineering
    from tools.protocol_common import sha256
    p=parent();rows=children([p]);calls=[];published=[]
    plan={'recipes':{'aug':{'CPU':{'AUTHORED':True}}}}
    def plan_source():
        calls.append(1)
        assert len(calls)==1,'duplicate plan artifact download'
        return plan
    monkeypatch.setattr(w,'OUT',tmp_path)
    monkeypatch.setattr(w,'plan_source',plan_source)
    monkeypatch.setattr(qc,'cached_candidates',lambda actual:(rows,{'AUTHORED_SOURCE':True},[]) if actual is plan else pytest.fail('plan lost'))
    monkeypatch.setattr(w.l,'load_gold',lambda *_:([p],{}))
    monkeypatch.setattr(engineering,'configure_cpu',lambda *_:None)
    monkeypatch.setattr(qc,'frozen_generator',lambda *_:pytest.fail('valid cached children regenerated'))
    monkeypatch.setattr(w,'public',lambda report,name:published.append((report,name)))
    shard=int(digest(['wave5-paraphrase-shard',p['pair_id']]),16)%8
    qc.shard(shard)
    path=tmp_path/f'qc-recovery-shards/{shard}'
    result=json.loads((path/'result.json').read_text())
    assert result['own_children']==3 and result['own_valid_cached_children_preserved']==3
    assert result['new_accepted_replacements_for_rejected_variants']==0
    assert result['new_frozen_generator_inference_calls']==0 and result['all_pass']
    assert json.loads((path/'children.json').read_text())==rows
    assert result['children_file_sha256']==sha256(path/'children.json')
    assert len(published)==2 and all(not r['VAL_opened'] for r,_ in published)


def test_closing_prepare_adopts_actual_raw_audit_without_any_historical_or_endpoint_replay(tmp_path,monkeypatch):
    from tools.protocol_common import write_json
    p=json.loads(Path(close.REGISTRATION).read_text())
    audit=json.loads(Path('docs/reports/v7-evidence/learning-wave5-finish/dc16471-actual-journal-audit.json').read_text())
    original=tmp_path/'original';cached=tmp_path/'cached'
    write_json(original/'result.json',{'registration':{'files_sha256':p['original_executed_registration_inventory']},
        'recipes':{'base':{'require_completed_diagnostics':True}}})
    write_json(cached/'result.json',{'audit':audit,'provenance':{'sha':close.CACHED_SHA,'run_id':str(close.CACHED)}})
    monkeypatch.setenv('GITHUB_RUN_ID','999999');monkeypatch.setenv('GITHUB_SHA','a'*40)
    monkeypatch.setattr(w,'OUT',tmp_path/'output')
    monkeypatch.setattr(w,'ci_scope',lambda:p)
    current={'id':999999,'head_sha':'a'*40,'head_branch':p['branch'],'run_attempt':1,
        'display_title':'V7 learning / wave5-close / wave2-domain-001'}
    def api(path):
        if path.startswith('actions/workflows/'):
            return {'workflow_runs':[current]}
        run=int(path.rsplit('/',1)[1])
        return {'id':run,'head_sha':close.CACHED_SHA if run==close.CACHED else close.prior.PARENT_SHA,
            'status':'completed','conclusion':'failure','event':'workflow_dispatch','run_attempt':1,'head_branch':p['branch']}
    monkeypatch.setattr(close.l,'gh',api)
    downloaded=[]
    def download(name,directory,*,run):
        assert name=='v7-wave5-plan'
        downloaded.append(run)
        return original if run==close.ORIGINAL else cached
    monkeypatch.setattr(close,'download',download)
    monkeypatch.setattr(close,'public',lambda *_:None)
    close.prepare()
    result=json.loads((w.OUT/'plan/result.json').read_text())
    assert downloaded==[close.ORIGINAL,close.CACHED]
    assert result['start_end_FULL5_already_complete'] and not result['start_end_repeated_fit_or_eval']
    assert result['audit']==audit and result['new_missing_encoder_fits']=={'base':20,'aug':20,'repeat':20}
    assert result['crash_recovery']['authorized_repeated_updates']==388
    assert not result['VAL_opened'] and not result['held_opened']


def test_no_VAL_reader_or_fit_is_called_during_real_configuration_assembly():
    import ast
    tree=ast.parse(Path('tools/v7_wave5_close.py').read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='assemble')
    forbidden={'fit','fit_meta','val_rows','frozen','train','backward'}
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in forbidden for n in ast.walk(fn))
    assert 'refit-model.safetensors' in ast.unparse(fn) and 'load_state_dict' in ast.unparse(fn)
    jobs=yaml.safe_load(Path('.github/workflows/v7-wave5-close.yml').read_text())['jobs']
    assert jobs['assemble']['strategy']['matrix']['fold']==list(range(5))
    assert "outputs.assemble == 'true'" in jobs['assemble']['if']
    launcher=yaml.safe_load(Path('.github/workflows/v7-pilot-log-diagnostic.yml').read_text())
    trigger=launcher.get('on',launcher.get(True))
    assert 'wave5-close' in trigger['workflow_dispatch']['inputs']['stage']['options']


def test_recovery_disclosure_is_durable_inside_actual_fit_journal_without_mutating_batch_hashes(tmp_path,monkeypatch):
    from tools.protocol_common import write_json
    from test_v7_wave5_finish import journal
    monkeypatch.setattr(w,'OUT',tmp_path)
    path=tmp_path/'base-shared/4/fit/fit-journal.jsonl'
    original_append=close.l.append_fit_event
    batch_events=[json.loads(line) for line in journal(start=1112,count=278).splitlines()]
    with close.recovery_journal(4):
        for event in batch_events:close.l.append_fit_event(path,event)
    assert close.l.append_fit_event is original_append
    actual=[json.loads(line) for line in path.read_text().splitlines()]
    assert actual[0]['phase']=='explicit_user_authorized_checkpoint_crash_recovery'
    assert actual[0]['recovery']['repeated_updates_actually_recommitted_so_far']==278
    notices=[e for e in actual if e['phase']=='crash_recovery_388_repeated_updates_completed']
    assert len(notices)==1 and notices[0]['recovery']['repeated_updates_actually_recommitted_so_far']==388
    assert [e for e in actual if e['phase']=='batch_committed']==batch_events
    proof=close.prior.commits(path.read_bytes(),start=1112)
    assert proof['commits']==278 and proof['last_update']==1390
    assert proof['last']['history_sha256']==batch_events[-1]['history_sha256']


@pytest.mark.parametrize('complete_base',[True,False])
def test_full_collector_joins_original_corrected_and_new_folds_without_remeasuring_completed_lanes(tmp_path,monkeypatch,complete_base):
    from tools.protocol_common import write_json,sha256
    from tools.auto_v6_evidence import no_plaintext
    rows=[{'pair_id':f'AUTHORED-NOT-CAMPAIGN-{i}','model_output':'a','document_text':f'AUTHORED {i}',
        'split':'train','spans':[{'start':0,'end':0,'text':'a','type':'number'}] if i<213 else [],'clean':i>=213} for i in range(551)]
    graph={'chains':[{'outer_target_ids':[r['pair_id'] for i,r in enumerate(rows) if i%5==fold]} for fold in range(5)]}
    current_id=999999;current_sha='f'*40
    monkeypatch.setenv('GITHUB_RUN_ID',str(current_id));monkeypatch.setenv('GITHUB_SHA',current_sha)
    monkeypatch.delenv('GITHUB_STEP_SUMMARY',raising=False)
    monkeypatch.setitem(w.SOURCE_SHAS,close.ORIGINAL,close.prior.PARENT_SHA)
    monkeypatch.setitem(w.SOURCE_SHAS,close.CACHED,close.CACHED_SHA)
    monkeypatch.setattr(w,'OUT',tmp_path/'out')
    monkeypatch.setattr(w,'ci_scope',lambda:{})
    monkeypatch.setattr(w.l,'load_gold',lambda *_:(rows,{}))
    monkeypatch.setattr(close,'nested_graph',lambda _rows:graph)
    values={'gbm-small':(70,99,143),'start-end':(67,115,146),'base':(76,111,137),
        'gbm-small-base':(80,107,133),'gold-augmentation':(72,115,141),'gold-repeat-control':(70,117,143)}
    points={}
    for lane,(tp,fp,fn) in values.items():
        arm=lane+'__fpr_budget';spec=close.arm_specs(lane)[arm]
        points[lane]={arm:{'SpanF1':2*tp/(2*tp+fp+fn),'tokenFPR':.3,'specification':spec,
            'metrics':{'span_level':{'tp':tp,'fp':fp,'fn':fn}}}}
    artifacts={};available={};old_summaries=[];previous=tmp_path/'previous'
    for lane in close.fusion.VARIANTS:
        all_predictions={lane+'__fpr_budget':{r['pair_id']:[] for r in rows}}
        write_json(previous/lane/'predictions.json',all_predictions)
        old_summaries.append({'lane':lane,'completed_folds':list(range(5)) if lane in ('gbm-small','start-end') else [],
            'complete_five_fold_OOF':lane in ('gbm-small','start-end'),'OOF_pairs':551 if lane in ('gbm-small','start-end') else 0,
            'arms':points[lane] if lane in ('gbm-small','start-end') else {}})
        for fold in range(5):
            name=f'v7-wave5-{lane}-outer-{fold}';path=tmp_path/'folds'/lane/str(fold)
            source=close.ORIGINAL if lane in ('gbm-small','start-end') else current_id
            if lane=='start-end' and fold==4:source=close.CACHED
            source_sha=w.SOURCE_SHAS[source] if source!=current_id else current_sha
            write_json(path/'head.json',{'AUTHORED_HEAD':True,'variant':lane})
            (path/'A-inner-matrix.npz').write_bytes(b'AUTHORED-NOT-REAL-MATRIX')
            fit={'phase':'actual_meta_fit_completed','iterations_completed':240,'C_or_T_used_for_fit':False,
                'head_sha256':sha256(path/'head.json'),'matrix_sha256':sha256(path/'A-inner-matrix.npz'),
                'provenance':{'run_id':str(source),'sha':source_sha}}
            write_json(path/'actual-meta-fit.json',fit)
            write_json(path/'fold-result.json',{'all_pass':True,'lane':lane,'outer_fold':fold,'actual_meta_fit':fit,
                'provenance':{'run_id':str(source),'sha':source_sha},'arms':points[lane]})
            write_json(path/'executed-DAG.json',graph['chains'][fold])
            write_json(path/'T-predictions.json',{lane+'__fpr_budget':{pid:[] for pid in graph['chains'][fold]['outer_target_ids']}})
            write_json(path/'C-selected-policies.json',{lane+'__fpr_budget':{'calibration_budget':.40,'AUTHORED':True}})
            artifacts[name]=path
            if source==current_id:available[name]={}
    old={'summaries':old_summaries};write_json(previous/'result.json',old)
    base=tmp_path/'base';base.mkdir();(base/'model.safetensors').write_bytes(b'AUTHORED-NOT-REAL-WEIGHTS')
    write_json(base/'pretrain.json',{'fit':{'complete_schedule':complete_base,'optimizer_updates':5004,
        'committed_counts':{'synthetic_pairs':40032,'gold_pairs':0}},'model_file':{'sha256':sha256(base/'model.safetensors')},
        'crash_recovery':close.recovery_disclosure(5004)})
    available['v7-wave5-base-common']={};artifacts['v7-wave5-base-common']=base
    artifacts['v7-wave5-finish-OOF']=previous
    registry={'cached_final_OOF_digest':digest(old),'cached_artifacts':{'v7-wave5-start-end-outer-4':{}}}
    monkeypatch.setattr(close,'registration',lambda:registry)
    monkeypatch.setattr(close,'download',lambda name,*args,**kwargs:artifacts[name])
    monkeypatch.setattr(w.b,'artifacts',lambda _:available)
    # Existing-head byte binding is tested separately; these authored heads are
    # deliberately NOT allowed to masquerade as the actual campaign witnesses.
    monkeypatch.setattr(close.prior,'verify_meta',lambda *_args,**_kwargs:None)
    plan={'historical_GBM_reference':{'SpanF1':.37155963302752293,'tokenFPR':.3763392857142857,'span_TP_FP_FN':[81,142,132]},
        'controls':{},'recipes':{'AUTHORED':True}}
    monkeypatch.setattr(w,'plan_source',lambda:plan)
    measured=[]
    def measure(actual,predictions,specs,*args,**kwargs):
        assert len(actual)==551
        lane=next(iter(specs.values()))['source'];measured.append(lane)
        assert lane not in ('gbm-small','start-end')
        return points[lane]
    monkeypatch.setattr(w.b,'measure',measure)
    published=[];monkeypatch.setattr(close,'public',lambda report,*_:published.append(report))
    monkeypatch.setattr(w.v3.w,'output',lambda *_:None)
    if complete_base:close.collect()
    else:
        with pytest.raises(ValueError,match='not complete'):close.collect()
    result=json.loads((w.OUT/'OOF/result.json').read_text());no_plaintext(result)
    assert measured==['base','gbm-small-base','gold-augmentation','gold-repeat-control']
    assert result['complete_wave5']==complete_base
    assert result['best_bounded_arm']['lane']=='gbm-small-base'
    assert not result['VAL_authorized'] and not result['VAL_opened'] and not result['held_opened']
    freeze=w.OUT/'OOF/BEST-CONFIGURATION-VAL-PENDING.json'
    assert freeze.exists()==complete_base
    if complete_base:
        actual=json.loads(freeze.read_text())
        assert len(actual['policies'])==5 and len(actual['meta_head_sha256_by_fold'])==5
        assert actual['threshold_passed_NOT_permission_to_open_VAL']
    assert (w.OUT/'OOF/RESULTS.md').is_file() and len(published)==1


def test_exact_cross_parent_candidate_duplicate_is_rejected_not_silently_admitted_or_relabelled():
    a=parent();b=dict(deepcopy(a),pair_id='AUTHORED-SAME-INPUT-DIFFERENT-PARENT')
    candidates=children([a,b]);snapshot=deepcopy(candidates)
    assert inspect_strict(candidates)['errors']=={'duplicate_document_answer':3}
    accepted,rejected=qc.admit_cached([a,b],candidates)
    assert len(accepted[a['pair_id']])==3 and accepted[b['pair_id']]==[] and len(rejected)==3
    assert candidates==snapshot
    def rewrite(text):return [text.replace('дан',word) for word in ('показан','отмечен','представлен')]
    filled,_=qc.complete_parent(b,[],rewrite,reserved={pair_key(r) for r in accepted[a['pair_id']]})
    all_children=accepted[a['pair_id']]+filled
    assert len(filled)==3 and inspect_strict(all_children)['ok']
    assert qc.g.audit_collection([a,b],all_children)['children_per_parent']==3
