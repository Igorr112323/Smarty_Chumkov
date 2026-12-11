"""Public evidence consistency only, no corpus, people, model fitting or inference."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def obj(path):
    return json.loads((ROOT/path).read_text())


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def test_preparation_is_actual_successful_CI_not_a_model_or_curator_result():
    r=obj('data/v6_human_proposal_receipt.json')
    assert r['schema']=='v6-human-proposal-input-preflight-receipt-v1'
    assert r['conclusion']=='success' and r['run_attempt']==1 and r['event']=='workflow_dispatch'
    assert r['stage']=='prepare-only' and r['run_id']==47530771426 and r['job_id']==145707240073
    assert r['run_url']==f"https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/{r['run_id']}"
    assert r['plan_sha256']==sha('data/v6_oof_plan.json')
    for field in ('inputs_report','human_proposal_report'):
        assert sha(r[field+'_path'])==r[field+'_sha256']
        report=obj(r[field+'_path'])
        assert report['all_pass'] is True and report['provenance']['sha']==r['head_sha']
        assert int(report['provenance']['run_id'])==r['run_id']
    assert r['all_input_pools_validated'] is True
    for flag in ('model_fits_performed','model_inference_performed','OOF_metrics_or_bootstrap_performed',
                 'VAL_inference_performed','held_opened','applied','TRAIN_admission_authorized','runtime_promoted'):
        assert r[flag] is False
    assert r['curator_decision'] is r['human_AB_agreement'] is None
    assert r['new_human_labels_received']==r['currently_independent_eval_eligible_pairs']==0


def test_actual100_150_remains_exposed_grouped_and_unapplied():
    r=obj('data/v6_human_proposal_receipt.json'); report=obj(r['human_proposal_report_path'])
    p=report['allocation']; initial=obj('data/v6_next_preparation_approval.json')
    assert p==obj('docs/reports/v6-oof-evidence/human-allocation-proposal.json')
    assert sha('docs/reports/v6-oof-evidence/human-allocation-proposal.json')==r['allocation_proposal_file_sha256']
    assert p['cohort_sha256']==initial['cohort_sha256'] and p['guide_sha256']==initial['guide_sha256']
    assert p['allocation_status']=='feasible_exact_quota'
    assert p['requested_reserved_strata']==p['proposed_reserved_strata']
    a,b=map(set,(p['reserved_never_TRAIN_ids'],p['TRAIN_after_QC_candidate_ids']))
    assert len(a)==100 and len(b)==150 and len(a|b)==250 and not a&b
    assert p['document_components']==248 and len(p['mixed_stratum_document_components'])==2
    for group in p['mixed_stratum_document_components']:
        assert not (set(group['annotation_ids'])&a and set(group['annotation_ids'])&b)
    assert p['curator_decision'] is None and p['applied'] is p['TRAIN_admission_authorized'] is False
    assert p['reserved_role']=='EXPOSED_reannotation_audit_NOT_independent_evaluation'
    assert report['reference_coverage']=={'MT_weak_NOT_human_gold':125,'new_input_NO_exact_reference':125}
    assert report['reference_coverage'].get('existing_human_origin_gold',0)==0


def test_all_seven_source_populations_checked_without_quality_measurements():
    r=obj('data/v6_human_proposal_receipt.json'); report=obj(r['inputs_report_path'])
    assert report['gold_pairs']==551 and report['gold_spans']==213
    assert report['folds']['fold_sizes']==[184,184,183]
    assert report['folds']['gold_document_source_components']==533
    assert report['folds']['assignment_uses_labels_or_predictions'] is False
    assert report['parent_sources_excluded_for_incomplete_lineage']=={'incomplete_historical_donor_lineage:ru_clause_gen_v19':1638}
    assert len(report['populations'])==7
    for own in report['populations'].values():
        assert own['pools']['filtered']['pairs']==800 and own['pools']['weak']['pairs']==1000
        for name in ('parent','RuFacts','filtered800','gold'):
            assert own['isolation'][name]['known_parent_document_donor_overlap_after_exclusion']==0
        assert own['isolation']['head_generated_microclaims_used']==0
    assert 'OOF_arms' not in report and 'uncertainty' not in report


def test_actual_OOF_receipt_freezes_all_five_arms_and_exact32_plus32_refits():
    r=obj('data/v6_oof_selection_receipt.json'); d=obj(r['report_path'])
    assert r['run_id']==47531723018 and r['job_id']==145710196240 and r['run_attempt']==1
    assert r['conclusion']=='success' and r['event']=='workflow_dispatch' and r['repeat_authorized'] is False
    assert r['plan_sha256']==d['plan_sha256']==sha('data/v6_oof_plan.json')
    assert r['report_sha256']==sha(r['report_path']) and d['provenance']['sha']==r['head_sha']
    assert int(d['provenance']['run_id'])==r['run_id']
    assert d['all_pass'] is d['all_refits_exact'] is True
    assert len(d['OOF_arms'])==5 and d['gold_pairs']==551 and d['gold_spans']==213
    fits=[fit for arm in d['OOF_arms'].values() for fold in arm['fits'] for fit in (fold['inner_fit'],fold['outer_fit'])]
    fits += [f['fit'] for f in d['frozen_for_single_VAL'].values()]
    assert len(fits)==r['independent_fit_bundles']==r['independent_refit_bundles']==32
    assert sum(len(f['refit']['components']) for f in fits)==r['fitted_components_first_process']==96
    assert r['fitted_components_including_independent_repeat']==192
    assert len({f['model_sha256'] for f in fits})==32
    assert all(f['refit']['independent_process_exact_match'] is True for f in fits)
    for flag in ('VAL_inference_performed','VAL_used_for_selection','held_opened','runtime_promoted'):
        assert r[flag] is d[flag] is False
    for role,frozen in r['frozen_for_single_VAL'].items():
        for key in ('arm','recipe','model_sha256','policy_sha256'):
            assert frozen[key]==d['frozen_for_single_VAL'][role][key]


def test_OOF_raw_matrices_CIs_point_retention_and_budget_failure_are_not_hidden():
    r=obj('data/v6_oof_selection_receipt.json'); d=obj(r['report_path']); u=d['uncertainty']
    assert u['resamples']==20000 and u['seed']==20261203 and u['family_size']==7 and u['component_count']==533
    for name,arm in d['OOF_arms'].items():
        raw=arm['OOF'];sp,tok=raw['span_level'],raw['token_level']
        assert sp['tp']+sp['fn']==213 and sp['tn'] is None and raw['n_pairs']==551
        assert sp['f1']==2*sp['tp']/(2*sp['tp']+sp['fp']+sp['fn'])
        assert tok['fpr']==tok['fp']/(tok['fp']+tok['tn']) and tok['fp']+tok['tn']==13338
        assert tok['fpr']>.35
        for scope in ('primary_document_source_components','whole_pair_sensitivity'):
            q=u[scope]['arms'][name]
            assert q['SpanF1']['point']==sp['f1'] and q['tokenFPR']['point']==tok['fpr']
            for level in ('SpanF1','tokenFPR'):
                lo,hi=q[level]['CI95_percentile']; assert 0<=lo<=hi<=1
    selected='rufacts_endpoints_w1'
    assert d['selected_arm']==selected and [l['retained'] for l in d['layer_decisions']]==[True,False,False]
    assert d['selected_recipe']['filtered800_in_pretraining'] is False and d['selected_recipe']['gold_finetune_weight']==1.
    delta=d['OOF_arms'][selected]['OOF']['span_level']['f1']-d['OOF_arms']['common_control']['OOF']['span_level']['f1']
    assert delta==r['selected_OOF_delta_vs_control']==d['selected_OOF_delta_vs_control']
    assert delta<.01 and r['OOF_gain_at_least_01'] is d['OOF_gain_at_least_01'] is False
    for scope in ('primary_document_source_components','whole_pair_sensitivity'):
        comps=u[scope]['comparisons']; assert len(comps)==7
        assert sum(c['SpanF1']['Holm_p']<.05 for c in comps.values())==0
        assert sum(c['tokenFPR']['Holm_p']<.05 for c in comps.values())==1
        c=comps['plus_filtered800__vs__common_control']['tokenFPR']
        assert c['delta_vs_control']>0 and c['paired_delta_Bonferroni_simultaneous_CI95'][0]>0
        for name,comp in comps.items():
            a,b=name.split('__vs__')
            assert comp['SpanF1']['delta_vs_control']==d['OOF_arms'][a]['OOF']['span_level']['f1']-d['OOF_arms'][b]['OOF']['span_level']['f1']


def test_final_VAL_is_one_frozen_candidate_without_fit_or_retuning():
    r=obj('data/v6_oof_confirmation_receipt.json'); d=obj(r['report_path'])
    s=obj('data/v6_oof_selection_receipt.json')
    assert r['run_id']==47537915308 and r['job_id']==145729416802 and r['run_attempt']==1
    assert r['conclusion']=='success' and r['event']=='workflow_dispatch' and r['repeat_authorized'] is False
    assert r['plan_sha256']==d['plan_sha256']==s['plan_sha256']==sha('data/v6_oof_plan.json')
    assert r['report_sha256']==sha(r['report_path']) and d['provenance']['sha']==r['head_sha']
    assert int(d['provenance']['run_id'])==r['run_id']
    assert r['OOF_selection_run_id']==d['OOF_selection_run']==s['run_id']
    assert d['OOF_selection_report_sha256']==s['report_sha256']
    assert d['all_pass'] is True
    assert set(d['arms'])=={'control','selected'}
    assert d['candidate_arms_evaluated_on_VAL']==d['comparators_evaluated_on_VAL']==1
    for role,arm in d['arms'].items():
        for key in ('arm','recipe','model_sha256','policy_sha256'):
            assert arm[key]==s['frozen_for_single_VAL'][role][key]
        sp,tok=arm['VAL']['span_level'],arm['VAL']['token_level']
        assert arm['VAL']['n_pairs']==150 and sp['tp']+sp['fn']==49 and sp['tn'] is None
        assert sp['f1']==2*sp['tp']/(2*sp['tp']+sp['fp']+sp['fn'])
        assert tok['fpr']==tok['fp']/(tok['fp']+tok['tn']) and tok['fp']+tok['tn']==3445
        assert arm['VAL']==r['arms'][role]['VAL']
        for scope in ('primary_document_source_components','whole_pair_sensitivity'):
            stats=d['uncertainty'][scope]['arms'][role]
            assert stats['SpanF1']['point']==sp['f1'] and stats['tokenFPR']['point']==tok['fpr']
    for key in ('VAL_policy_search_or_fits','VAL_reference_changed','held_opened','runtime_promoted'):
        assert d[key] is r[key] is False
    assert d['uncertainty']['resamples']==20000 and d['uncertainty']['component_count']==131
    assert d['uncertainty']['family_size']==1


def test_final_point_gates_fail_without_claiming_statistical_equivalence_or_noisefloor():
    r=obj('data/v6_oof_confirmation_receipt.json'); d=obj(r['report_path'])
    selected=d['arms']['selected']['VAL']; control=d['arms']['control']['VAL']
    assert selected['span_level']['f1']<control['span_level']['f1']<d['historical_VAL_control_F1']
    for key in ('OOF_gain_at_least_01','VAL_not_worse_than_new_control','VAL_not_worse_than_historical_control','research_candidate_v2'):
        assert d[key] is r[key] is False
    assert d['status']=='v2_gate_NOT_met_no_rescue_or_promotion'
    for scope in ('primary_document_source_components','whole_pair_sensitivity'):
        comp=d['uncertainty'][scope]['comparisons']['selected__vs__control']
        assert comp['SpanF1']['delta_vs_control']==selected['span_level']['f1']-control['span_level']['f1']
        assert comp['SpanF1']['paired_delta_CI95_percentile'][0]<0<comp['SpanF1']['paired_delta_CI95_percentile'][1]
    assert selected['token_level']['fpr']<.35<d['uncertainty']['primary_document_source_components']['arms']['selected']['tokenFPR']['CI95_percentile'][1]
    assert r['campaign_ceiling_established'] is r['annotation_noise_floor_identified'] is False
    assert r['new_human_labels_used']==0 and r['human_AB_agreement'] is None


def test_actual_selection_and_confirmation_are_terminal_before_any_source_or_corpus_read(monkeypatch):
    import pytest
    from tools import run_oof_v6 as runner
    monkeypatch.setattr(runner,'_object',lambda *a:pytest.fail('terminal guard must precede even the plan read'))
    for mode in ('fixtures','prepare-only','select','confirm'):
        with pytest.raises(ValueError,match='cannot be repeated'): runner.check_plan(mode,ROOT)
