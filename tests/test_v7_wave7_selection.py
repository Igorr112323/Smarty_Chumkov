# SPDX-License-Identifier: MIT
"""Authored guards, exact committed aggregate/control and DAG regressions only."""
from copy import deepcopy
import json
from pathlib import Path

import pytest
import yaml

from tools import v7_wave7_selection as w,v7_selection_calibration as c,v7_wave7_input_repairs as inputs
from tools.protocol_common import sha256
from tools.auto_v6_evidence import no_plaintext


def plan():return json.loads((w.ROOT/w.PLAN).read_text())


def test_new_sealed_scope_preserves_all_executed_science_and_does_not_relabel_audit_as_fit():
    p=plan();old,product=w.validate(p)
    inherited=w.a.read(w.ROOT/w.audit.PLAN)
    assert p['inherited_files_sha256']=={**inherited['inherited_files_sha256'],**inherited['files_sha256']}
    assert len(p['inherited_files_sha256'])==252
    assert p['new_selection_head_fits']=={'ranker':5,'clean_answer_gate':5}
    assert not p['outer_T_error_ids_used_as_same_fold_fit_examples'] and not p['gate_uses_fitted_ranker_outputs']
    assert sha256(w.ROOT/w.final.PLAN)=='5664ba527940c53e8bb4aed2bd96fcf714257923d961cb9884a06bef9df296cf'
    assert sha256(w.ROOT/w.audit.PLAN)=='82c73fd4f1bd475d84f701e740bd1773dcba3403733e69081a119e57f9f43402'
    assert not p['VAL_authorized'] and not p['held_authorized']


@pytest.mark.parametrize('field',['VAL_authorized','held_authorized','outer_T_error_ids_used_as_same_fold_fit_examples','gate_uses_fitted_ranker_outputs'])
def test_no_leakage_or_closed_data_scope_upgrade(field):
    p=plan();p[field]=True
    with pytest.raises(ValueError):w.validate(p)


@pytest.mark.parametrize('field',['files_sha256','inherited_files_sha256','configuration','saved_mixed_emissions','saved_wave5_closure','saved_original_self_pool','saved_final_self_input_QC','saved_small_refits','actual_error_audit_run'])
def test_missing_pins_or_swapped_saved_sources_cannot_authorize_fits(field):
    p=plan();p[field]={}
    with pytest.raises((ValueError,KeyError)):w.validate(p)


def test_no_CI_context_or_unbound_plan_means_no_API_or_payload_IO(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    forbidden=lambda *_:pytest.fail('API access before guard')
    with pytest.raises(ValueError,match='first-attempt'):w.guard(plan(),api=forbidden)
    env(monkeypatch);monkeypatch.setenv('SPANVER_WAVE7_SELECTION_PLAN_SHA256','b'*64)
    with pytest.raises(ValueError,match='plan binding'):w.guard(plan(),api=forbidden)


def env(monkeypatch):
    values={'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1','GITHUB_REPOSITORY':w.a.REPOSITORY,
        'GITHUB_REF':'refs/heads/'+w.a.BRANCH,'GITHUB_RUN_ID':'111','GITHUB_SHA':'a'*40,'SPANVER_SOURCE_SHA':'a'*40,'SPANVER_ACCEPTANCE':'1',
        'SPANVER_WAVE7_SELECTION_PLAN_SHA256':sha256(w.ROOT/w.PLAN)}
    for k,v in values.items():monkeypatch.setenv(k,v)


def api():
    p=plan();prior={**p['actual_error_audit_run'],'head_branch':w.a.BRANCH,'status':'completed','conclusion':'success'}
    current={'id':111,'path':w.WORKFLOW,'display_title':w.TITLE,'head_sha':'a'*40,'head_branch':w.a.BRANCH,'event':'workflow_dispatch','run_attempt':1}
    def get(path):
        if '/runs?' in path:return {'total_count':1,'workflow_runs':[current]}
        if path=='actions/runs/111':return current
        if path=='actions/runs/'+str(prior['id']):return prior
        raise AssertionError(path)
    return get


def test_only_one_genuinely_new_wave7_not_any_completed_final_dispatch(monkeypatch):
    env(monkeypatch);get=api();w.guard(plan(),api=get)
    def duplicate(path):
        value=get(path)
        return {'total_count':2,'workflow_runs':value['workflow_runs']*2} if '/runs?' in path else value
    with pytest.raises(ValueError,match='one new WAVE7'):w.guard(plan(),api=duplicate)
    def wrong(path):
        value=deepcopy(get(path))
        if path=='actions/runs/111':value['path']=w.final.WORKFLOW
        return value
    with pytest.raises(ValueError,match='new WAVE7 workflow'):w.guard(plan(),api=wrong)


def points(f1=.373,fpr=.40):
    return {arm:{'SpanF1':f1,'tokenFPR':fpr,'specification':spec} for arm,spec in c.specs().items()}


@pytest.mark.parametrize('f1,fpr,complete,passed',[(.372,.40,True,False),(.372001,.40,True,True),(.9,.400001,True,False),(.9,.1,False,False)])
def test_strict_original_FULL5_actual_FPR_gate_does_not_open_VAL(f1,fpr,complete,passed):
    decision=w.verdict(points(f1,fpr),complete=complete)
    assert decision['strictly_above_0_372_at_actual_FPR_le_0_40']==passed
    assert not any(decision[k] for k in ('VAL_authorized','VAL_opened','held_authorized','held_opened'))
    no_plaintext(decision)


def test_T_overshoot_cannot_be_rescued_by_sensitivity_unrestricted_or_frozen_controls():
    p=points(.9,.5)
    for arm,value in p.items():
        if value['specification']['calibration_budget']!=.40:value.update(SpanF1=.99,tokenFPR=.01)
    p['authored-control']={'SpanF1':.99,'tokenFPR':.01,'specification':{'objective':'fpr_budget','calibration_budget':.40,'eligible_for_final_ensemble':False}}
    result=w.verdict(p,complete=True)
    assert result['best_eligible_new_arm'] is None and not result['strictly_above_0_372_at_actual_FPR_le_0_40']
    assert result['next_step'].startswith('ACTUAL_ERROR_ANALYSIS')


def test_historical_threefold_GBM_and_matched_rebuilt_system_are_honestly_distinct_controls():
    old,_=w.validate(plan());report=w.a.read(w.ROOT/old['wave5_closure']['report_path'])
    summary=next(s for s in report['summaries'] if s['lane']=='gbm-small')
    assert summary['complete_five_fold_OOF'] and summary['completed_folds']==list(range(5))
    assert summary['arms'][w.MATCHED_GBM]['SpanF1']==.32510288065843623
    assert summary['arms'][w.MATCHED_GBM]['tokenFPR']==.35052083333333334
    assert summary['arms']['gbm-small__fpr_budget']['SpanF1']==.36649214659685864
    reference=report['historical_GBM_reference']
    assert reference['SpanF1']==.37155963302752293 and not reference['same_fold_procedure_as_V7']
    assert not reference['paired_superiority_claim']


def test_input_runtime_reuses_unchanged_science_only_for_genuinely_unstarted_treatments():
    p=plan();old,_=w.validate(p);runtime=inputs.runtime_plan(p)
    for key in ('recipe','self_training','legal_generation_parameters','matched_schedule','single_view_meta_parameters','source_runs','external_artifacts'):
        assert runtime[key]==old[key]
    assert runtime['files_sha256']=={**p['inherited_files_sha256'],**p['files_sha256']}
    assert not runtime['VAL_authorized'] and not runtime['held_authorized']
    assert runtime['new_input_amendment']['self']['unclassified_or_non_score_errors_swallowed'] is False


def workflow():return yaml.safe_load((w.ROOT/w.WORKFLOW).read_text())


def test_selection_has_no_legal_self_transitive_dependency_and_collectors_explicitly_run_after_failures():
    data=workflow();jobs=data['jobs']
    assert 'needs' not in jobs['selection_folds']
    assert jobs['selection_collect']['needs']==['selection_folds']
    assert jobs['selection_collect']['if']=="always() && github.event_name == 'workflow_dispatch'"
    assert jobs['input_repairs_terminal']['if']=="always() && github.event_name == 'workflow_dispatch'"
    assert 'selection_collect' not in jobs['input_repairs_terminal']['needs']
    assert 'selection_collect' not in jobs['self_admit'].get('needs',[])
    assert jobs['assemble_selection']['if']=="always() && needs.selection_collect.outputs.assemble == 'true'"
    assert data['concurrency']['cancel-in-progress'] is False
    assert jobs['registration_only']['if']=="github.event_name == 'push'"
    assert all('needs' in job or job.get('if')=="github.event_name == 'workflow_dispatch'" for name,job in jobs.items() if name!='registration_only')


def test_every_scientific_job_guards_before_dependencies_or_payload_and_raw_failures_are_retained():
    for data in (workflow(),yaml.safe_load((w.ROOT/w.FIT_WORKFLOW).read_text())):
        for name,job in data['jobs'].items():
            if name=='registration_only' or 'uses' in job:continue
            commands=[step['run'] for step in job['steps'] if 'run' in step]
            assert 'WAVE7_SELECTION_PLAN_SHA256' in commands[0]
            assert commands[1]=='python tools/v7_wave7_selection.py --stage guard'
            assert 'pip install' in commands[2]
            assert not any(text in '\n'.join(commands) for text in ('gh run rerun','gh workflow run','v7_wave6_finish.py','v7_wave7_error_navigation.py','--stage val'))
            assert any(step.get('uses')=='actions/upload-artifact@v6' and step.get('if')=='failure()' for step in job['steps'])


def test_nineteen_stateful_sections_do_not_restart_after_a_completed_schedule():
    data=yaml.safe_load((w.ROOT/w.FIT_WORKFLOW).read_text());jobs=data['jobs']
    assert len(jobs)==19 and list(jobs)==[f's{i:02d}' for i in range(19)]
    for index,job in enumerate(jobs.values()):
        if index:assert job['if']==f"needs.s{index-1:02d}.outputs.complete == 'false'"
        assert job['outputs']['complete']=='${{ steps.science.outputs.complete }}'
        assert any('--stage supplement-fit' in step.get('run','') and '--section '+str(index) in step['run'] for step in job['steps'])
