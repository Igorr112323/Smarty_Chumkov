"""Source/CI/closure metadata only, no actual task inputs/models or network."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import os
import pytest
import yaml
from tools import v7_wave6_common as w
from tools.protocol_common import sha256

ROOT=Path(__file__).resolve().parent.parent


def test_local_or_lookalike_context_fails_before_plan_or_payload(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(w.a,'read',lambda *_:pytest.fail('source opened before real CI guard'))
    with pytest.raises(ValueError,match='before data IO'):w.scope(api=lambda _:pytest.fail('API before guard'))


def test_actual_complete_closure_source_is_mechanical_adoption_not_relabelled_original_run():
    p=ROOT/'docs/reports/v7-evidence/learning-wave5-mechanical-close'
    report=json.loads((p/'result.json').read_text());verdict=json.loads((p/'VERDICT.json').read_text())
    assert report['complete_wave5'] and report['missing']==[]
    assert int(report['provenance']['run_id'])==49159935438
    assert report['missing_only_completion']['source_run_id']==48683635483
    assert report['missing_only_completion']['completed_fits_repeated']==0
    assert not verdict['strictly_above_0_372'] and not verdict['above_0_45']
    assert verdict['collector_sha256']!=sha256(p/'result.json') # canonical framing is not original artifact serialization
    plan={'wave5_closure':{'run_id':49159935438,'head_sha':report['provenance']['sha'],
        'report_path':str(p.relative_to(ROOT)/'result.json'),'report_sha256':sha256(p/'result.json'),
        'table_path':str(p.relative_to(ROOT)/'TABLE.md'),'table_sha256':sha256(p/'TABLE.md'),
        'verdict_path':str(p.relative_to(ROOT)/'VERDICT.json'),'verdict_sha256':sha256(p/'VERDICT.json'),
        'collector_artifact_result_sha256':verdict['collector_sha256']}}
    assert w.validate_closure(plan)==report
    changed=deepcopy(plan);changed['wave5_closure']['collector_artifact_result_sha256']='0'*64
    with pytest.raises(ValueError,match='verdict'):w.validate_closure(changed)


def test_exact_workflows_have_all_three_parallel_branches_no_VAL_and_no_cancel():
    d=yaml.safe_load((ROOT/w.WORKFLOW).read_text());jobs=d['jobs']
    assert set(('legal_source','legal_packets','legal_fits','self_pool','self_labels','self_packets','self_fits','diagnostics','combinations','collect'))<=set(jobs)
    assert jobs['legal_source']['needs']==jobs['self_pool']['needs']==jobs['diagnostics']['needs']==['admit']
    assert jobs['legal_fits']['strategy']['matrix']['lane']==list(w.slots.LANES)
    assert len(jobs['self_labels']['strategy']['matrix']['shard'])==16
    assert not d['concurrency']['cancel-in-progress']
    assert all(j.get('strategy',{}).get('fail-fast',False) is False for j in jobs.values())
    commands='\n'.join(step.get('run','') for j in jobs.values() for step in j.get('steps',[]))
    assert '--stage diagnostics' in commands and '--stage self-label' in commands and '--stage collect' in commands
    assert not any(x in commands for x in ['v7_frozen_val','v7_wave5_val','--stage VAL','--stage held'])
    assert d['env']['SPANVER_V7_CYCLE']=='small-ce-001' and d['env']['TORCHINDUCTOR_COMPILE_THREADS']=='1'
    assert not (ROOT/w.a.COMMON_PLAN).exists() # historical pending amendment stays inert


def test_each_node_skips_every_section_after_actual_completion_never_copies_a_finished_fit():
    d=yaml.safe_load((ROOT/w.FIT_WORKFLOW).read_text());jobs=d['jobs']
    assert len(jobs)==w.c.SECTIONS==19
    for i in range(19):
        job=jobs[f's{i:02d}']
        assert job['timeout-minutes']<=330
        if i:
            assert job['needs']==[f's{i-1:02d}']
            assert job['if']==f"needs.s{i-1:02d}.outputs.complete == 'false'"
        steps=job['steps'];fit=next(s for s in steps if s.get('id')=='fit')
        assert '--section '+str(i) in fit['run']
        assert fit['run'].count('--stage fit')==1
        upload=next(s for s in steps if s.get('uses')=='actions/upload-artifact@v4')
        assert upload['with']['name']=='${{ steps.fit.outputs.artifact }}'
        assert upload['with']['path'].endswith('${{ steps.fit.outputs.artifact }}/')


def test_bootstrap_imports_all_new_stages_without_corpus_model_or_network():
    env={**os.environ,'SPANVER_V7_CYCLE':'small-ce-001','TORCHINDUCTOR_COMPILE_THREADS':'1','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}
    script='from tools import v7_wave6_common,v7_common_collect,v7_common_science,v7_common_fit,v7_wave6_self,v7_wave6_diagnostics; print("IMPORT_ONLY")'
    result=subprocess.run([sys.executable,'-c',script],env=env,cwd=ROOT,capture_output=True,text=True,timeout=40)
    assert result.returncode==0,result.stderr
    assert result.stdout.strip()=='IMPORT_ONLY'


def test_all_original146_execution_and7_frozen_pins_unchanged():
    plan=json.loads((ROOT/'data/v7_learning_wave5_close_plan.json').read_text())
    assert len(plan['files_sha256'])==146 and len(plan['frozen_verification_files_sha256'])==7
    for name,expected in {**plan['files_sha256'],**plan['frozen_verification_files_sha256']}.items():
        assert sha256(ROOT/name)==expected,name


def test_sealed_plan_if_present_contains_exact_three_branch_authority_and_code_bytes():
    if not (ROOT/w.PLAN).is_file():return # engineering before actual seal, not a scientific PASS
    plan=json.loads((ROOT/w.PLAN).read_text())
    assert plan['branches']==w.BRANCHES and plan['three_branch_authorization_sha256']==sha256(ROOT/w.AUTHORIZATION)
    assert plan['new_encoder_fits']=={'legal_and_matched_controls':60,'self_training':20,'combinations':0}
    assert plan['new_lexical_or_IDF_fits']==0 and not plan['VAL_authorized'] and not plan['held_authorized']
    for name,expected in plan['files_sha256'].items():assert sha256(ROOT/name)==expected,name
    w.validate_closure(plan)


def test_legal_catalog_wrapper_requires_manifest_by_default_not_just_the_general_guard(monkeypatch):
    calls=[]
    monkeypatch.setattr(w,'scope',lambda **kw:calls.append(kw) or ({},{}))
    w.approved_legal_scope()
    assert calls[-1]['require_manifest'] is True
    w.approved_legal_scope(require_manifest=False)
    assert calls[-1]['require_manifest'] is False


def test_sealed_guard_authenticates_actual_closure_and_never_uses_green_DAG_alone(monkeypatch):
    if not (ROOT/w.PLAN).is_file():return
    plan=json.loads((ROOT/w.PLAN).read_text());prior=plan['wave5_closure']
    for key,value in {'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1',
        'GITHUB_REPOSITORY':w.a.REPOSITORY,'GITHUB_REF':'refs/heads/'+w.a.BRANCH,'GITHUB_RUN_ID':'101',
        'GITHUB_SHA':'a'*40,'SPANVER_SOURCE_SHA':'a'*40,'SPANVER_ACCEPTANCE':'1'}.items():monkeypatch.setenv(key,value)
    def api(path):
        if path=='actions/runs/'+str(prior['run_id']):
            return {'id':prior['run_id'],'status':'completed','head_sha':prior['head_sha'],'head_branch':w.a.BRANCH,'run_attempt':1}
        if path=='actions/runs/101':
            return {'path':w.LAUNCHER,'head_sha':'a'*40,'head_branch':w.a.BRANCH,'event':'workflow_dispatch','run_attempt':1,'display_title':w.TITLE}
        if path.startswith('actions/workflows/'):
            return {'total_count':1,'workflow_runs':[{'id':101,'head_branch':w.a.BRANCH,'display_title':w.TITLE}]}
        pytest.fail('unexpected API request')
    amendment,actual=w.scope(api=api)
    assert actual==plan and amendment['parameters']['distorted_pairs']==8000
    def bad_api(path):
        result=api(path)
        return {**result,'status':'in_progress'} if path=='actions/runs/'+str(prior['run_id']) else result
    with pytest.raises(ValueError,match='terminal'):w.scope(api=bad_api)


def test_complete_source_inventory_if_sealed_proves_missing_combinations_and_exact_objects():
    if not (ROOT/w.PLAN).is_file():return
    plan=json.loads((ROOT/w.PLAN).read_text())
    inventory=w.validate_predecessor_inventory(plan)
    assert len(plan['mixed_sources'])==10
    assert all(s['status']=='missing' for s in plan['mixed_sources'].values())
    assert not any('mixed-gbm-' in name for r in inventory['runs'].values() for name in r['artifacts'])
    assert len(plan['external_artifacts'])>=90
    changed=deepcopy(plan)
    first=next(iter(changed['external_artifacts']))
    changed['external_artifacts'][first]['artifact']['digest']='sha256:'+'0'*64
    with pytest.raises(ValueError,match='registered predecessor'):w.validate_predecessor_inventory(changed)


def test_successor_manifest_last_seal_is_same_job_run_head_and_plan_before_XML(tmp_path,monkeypatch):
    from tools import v7_legal_transport as transport
    from tools.protocol_common import write_json
    if not (ROOT/w.PLAN).is_file():return
    plan=json.loads((ROOT/w.PLAN).read_text());prior=plan['wave5_closure']
    for key,value in {'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1',
        'GITHUB_REPOSITORY':w.a.REPOSITORY,'GITHUB_REF':'refs/heads/'+w.a.BRANCH,'GITHUB_RUN_ID':'101',
        'GITHUB_SHA':'a'*40,'SPANVER_SOURCE_SHA':'a'*40,'SPANVER_ACCEPTANCE':'1','GITHUB_JOB':'legal_source'}.items():monkeypatch.setenv(key,value)
    def api(path):
        if path=='actions/runs/'+str(prior['run_id']):return {'id':prior['run_id'],'status':'completed','head_sha':prior['head_sha'],'head_branch':w.a.BRANCH,'run_attempt':1}
        if path=='actions/runs/101':return {'path':w.LAUNCHER,'head_sha':'a'*40,'head_branch':w.a.BRANCH,'event':'workflow_dispatch','run_attempt':1,'display_title':w.TITLE}
        if path.startswith('actions/workflows/'):return {'total_count':1,'workflow_runs':[{'id':101,'head_branch':w.a.BRANCH,'display_title':w.TITLE}]}
        pytest.fail('unexpected API path')
    path=tmp_path/'AUTHORED-manifest-seal.json'
    monkeypatch.setattr(transport,'SEAL_SPEC',{**transport.SEAL_SPEC,'path':str(path)})
    seal={'schema':transport.SEAL_SPEC['schema'],'producer_job':'legal_source','XML_parsing_started':False,
        'common_plan_sha256':sha256(ROOT/w.PLAN),'manifest_path':w.a.SOURCE_MANIFEST,'volume_count':5,
        'manifest_sha256':'c'*64,'provenance':{'run_id':'101','sha':'a'*40,'run_attempt':'1'}}
    write_json(path,seal)
    _,actual=w.scope(api=api,require_manifest=True)
    assert actual['legal_source_manifest_sha256']=='c'*64 and actual['runtime_source_seal_sha256']==sha256(path)
    for field,value in [('producer_job','other'),('XML_parsing_started',True),('common_plan_sha256','0'*64),('volume_count',4)]:
        write_json(path,{**seal,field:value})
        with pytest.raises(ValueError,match='BEFORE XML'):w.scope(api=api,require_manifest=True)
    write_json(path,{**seal,'provenance':{**seal['provenance'],'run_id':'102'}})
    with pytest.raises(ValueError,match='provenance'):w.scope(api=api,require_manifest=True)
    write_json(path,seal);monkeypatch.setenv('GITHUB_JOB','legal_packet')
    with pytest.raises(ValueError,match='BEFORE XML'):w.scope(api=api,require_manifest=True)
