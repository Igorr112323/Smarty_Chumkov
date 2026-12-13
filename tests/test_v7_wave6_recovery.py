"""Authored recovery/manifest/activation guards; no task corpus or real model IO."""
from copy import deepcopy
import json
import os
from pathlib import Path
import pytest
import yaml
from tools import v7_wave6_recovery as r, v7_common_artifacts as h
from tools.protocol_common import sha256,write_json
from spanver.v7_inputs import digest

ROOT=Path(__file__).resolve().parent.parent


def plan():return json.loads((ROOT/r.PLAN).read_text())


def test_recovery_keeps_all_executed202_and_original146_plus7_exact():
    p=plan();base,authority=r.validate_registration(p)
    assert len(base['files_sha256'])==202
    assert p['files_sha256']==base['files_sha256']
    assert p['recipe']==base['recipe'] and p['self_training']==base['self_training']
    assert p['legal_generation_parameters']==base['legal_generation_parameters']
    assert authority['targeted_self_label_retry_shards']==[6]
    assert all(x['status']=='complete_fold' for x in p['mixed_sources'].values())


@pytest.mark.parametrize('key,value',[
 ('allowed_self_label_retry_shards',[5,6]),('schema','wrong'),
 ('recipe',{}),('self_training',{}),('legal_generation_parameters',{}),
 ('VAL_authorized',True),('held_authorized',True),('adopted_current_artifacts',{}),
 ('recovery_files_sha256',{}),('source_runs',{})])
def test_no_silent_extra_retry_source_recipe_quota_or_VAL_waiver(key,value):
    p=plan();p[key]=value
    with pytest.raises(ValueError):r.validate_registration(p)


def test_complete_mixed_fold_may_not_be_declared_missing_or_retrained():
    p=plan();p['mixed_sources'][next(iter(p['mixed_sources']))]={'status':'missing'}
    with pytest.raises(ValueError,match='all10 already completed'):r.validate_registration(p)


def test_original_saved_initializer_may_not_be_substituted():
    p=plan();p['external_artifacts']['initializer']['artifact']['id']+=1
    with pytest.raises(ValueError,match='cannot be replaced'):r.validate_registration(p)


def ci(monkeypatch,run,head):
    for key,value in {'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1',
      'GITHUB_REPOSITORY':'Igorr112323/Smarty_Chumkov','GITHUB_REF':'refs/heads/arena/a09b0669-smarty-chumkov',
      'GITHUB_RUN_ID':str(run),'GITHUB_SHA':head,'SPANVER_SOURCE_SHA':head,'SPANVER_ACCEPTANCE':'1'}.items():monkeypatch.setenv(key,value)


def packet(tmp_path,monkeypatch):
    run=101;head='a'*40;plan_sha='b'*64;name='authored-parent-pool'
    ci(monkeypatch,run,head);source=tmp_path/'source';source.mkdir()
    report={'schema':'authored-parent-proof','provenance':{'run_id':str(run),'sha':head,'run_attempt':'1'},'all_pass':True}
    write_json(source/'result.json',report);(source/'authored-not-corpus.bin').write_bytes(b'RAW SYNTHETIC FIXTURE')
    staged=tmp_path/'staged';h.stage_directory(source,staged,context={'run_id':run,'head_sha':head,'plan_sha256':plan_sha,'name':name})
    spec={'run_id':run,'head_sha':head,'plan_sha256':plan_sha,'artifact':{'id':123,'name':name}}
    ci(monkeypatch,102,'c'*40);monkeypatch.setattr(r.c,'OUT',tmp_path/'out');monkeypatch.setattr(r,'_ADOPTED_PROOFS',set())
    return staged,spec,name,report


def test_real_native_old_manifest_adoption_does_not_spoof_context_or_rewrite_provenance(tmp_path,monkeypatch):
    staged,spec,name,report=packet(tmp_path,monkeypatch);before=dict(os.environ)
    expected_hash=sha256(staged/'result.json')
    result=r.open_registered_parent(staged,tmp_path/'opened',spec=spec,name=name)
    assert json.loads((result/'result.json').read_text())==report and sha256(result/'result.json')==expected_hash
    assert dict(os.environ)==before and digest(report) in r._ADOPTED_PROOFS
    assert not (result/h.MANIFEST).exists() # no forged current-run handoff


@pytest.mark.parametrize('field,value',[('run_id',999),('head_sha','d'*40),('plan_sha256','e'*64)])
def test_adopted_original_manifest_rejects_run_head_plan_tamper(tmp_path,monkeypatch,field,value):
    staged,spec,name,_=packet(tmp_path,monkeypatch);spec[field]=value
    with pytest.raises(ValueError,match='unchanged registered parent'):r.open_registered_parent(staged,tmp_path/'opened',spec=spec,name=name)


def test_adopted_original_file_tamper_is_not_repinned(tmp_path,monkeypatch):
    staged,spec,name,_=packet(tmp_path,monkeypatch);(staged/'authored-not-corpus.bin').write_bytes(b'WRONG')
    with pytest.raises(ValueError,match='unchanged registered parent'):r.open_registered_parent(staged,tmp_path/'opened',spec=spec,name=name)


def test_foreign_old_report_not_opened_through_exact_manifest_is_rejected(monkeypatch):
    ci(monkeypatch,102,'c'*40);monkeypatch.setattr(r,'_ADOPTED_PROOFS',set())
    with pytest.raises(ValueError,match='exact actual scientific'):
        r.provenance_check({'provenance':{'run_id':'101','sha':'a'*40,'run_attempt':'1'}})


def test_activation_only_changes_new_process_dispatch_not_frozen_transport_bytes(monkeypatch):
    from tools import v7_legal_transport as t,v7_wave6_legal_metadata as fix
    p=plan();before=sha256(ROOT/'tools/v7_legal_transport.py')
    monkeypatch.setattr(r.parent,'activate',lambda _:None)
    for obj,name in [(r,'_ACTIVE'),(r.c,'PLAN'),(r.a,'COMMON_PLAN'),(r.a,'approved_scope'),
                     (r.c,'current_artifact'),(r.c,'artifacts'),(r.c,'provenance_check'),(r.c,'seal'),(t,'volume_contract')]:
        monkeypatch.setattr(obj,name,getattr(obj,name))
    r.activate(p)
    assert t.volume_contract is fix.volume_contract
    assert sha256(ROOT/'tools/v7_legal_transport.py')==before
    assert r.c.PLAN==r.PLAN and r.c.provenance_check is r.provenance_check


def test_workflow_retries_only6_and_never_replays_combinations_or_diagnostics():
    w=yaml.safe_load((ROOT/'.github/workflows/v7-wave6-recovery.yml').read_text())
    assert not w['concurrency']['cancel-in-progress']
    assert not {'self_pool','self_labels','diagnostics','combinations'}&set(w['jobs'])
    job=w['jobs']['self_label6'];assert 'strategy' not in job
    assert any(s.get('run')=='python tools/v7_wave6_recovery.py --stage self-label --shard 6' for s in job['steps'])
    assert w['jobs']['legal_source']['needs']==['admit']
    assert w['jobs']['admit']['if']=="github.event_name == 'workflow_dispatch'"
    assert w['jobs']['collect']['if']=="always() && needs.admit.result == 'success'"


def test_recovery_stateful19_sections_are_same_frozen_fit_chain_with_new_entry_only():
    w=yaml.safe_load((ROOT/'.github/workflows/v7-wave6-recovery-fit-node.yml').read_text())
    assert len(w['jobs'])==19
    for index in range(19):
        job=w['jobs'][f's{index:02}']
        if index:assert job['needs']==[f's{index-1:02}']
        command=next(s['run'] for s in job['steps'] if s.get('id')=='fit')
        assert 'tools/v7_wave6_recovery.py --stage fit' in command and command.endswith(f'--section {index}')
        assert job['timeout-minutes']==330
