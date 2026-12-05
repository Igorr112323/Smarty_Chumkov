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
