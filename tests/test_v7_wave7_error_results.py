"""Checks of actual authenticated CI error-analysis aggregates; no corpus IO."""
from pathlib import Path

import pytest

from tools import v7_wave7_error_navigation as r
from tools import auto_v6_evidence as transport
from spanver.v7_inputs import canonical, digest

EVIDENCE = r.ROOT / 'docs/reports/v7-evidence/wave7-error-navigation'


def actual(): return r.a.read(EVIDENCE / 'result.json')


def test_actual_next_audit_is_one_successful_source_bound_run_not_another_final_wave6_or_product_sweep():
    auth = r.a.read(EVIDENCE / 'authentication.json'); run = auth['run']; report = actual()
    assert run['id'] == 49180295461 and run['head_sha'] == 'f22e3d77d9f69e50590e25756297770a2fabbe89'
    assert run['status'] == 'completed' and run['conclusion'] == 'success' and run['run_attempt'] == 1
    assert run['path'] == r.WORKFLOW and run['display_title'] == r.TITLE and run['head_branch'] == r.a.BRANCH
    assert report['provenance']['sha'] == run['head_sha'] and str(report['provenance']['run_id']) == str(run['id'])
    assert report['schema'] == 'v7-wave7-actual-error-navigation-and-next-levers-v2' and report['all_pass']
    assert report['plan_sha256'] == r.sha256(r.ROOT/r.PLAN)
    science_jobs = [job for job in auth['jobs'] if job['name'] == 'error_navigation']
    assert len(science_jobs) == 1 and science_jobs[0]['conclusion'] == 'success'
    artifacts = [artifact for artifact in auth['artifacts'] if artifact['name'] == r.ARTIFACT]
    assert len(artifacts) == 1
    r.c.artifact_identity(artifacts[0], run_id=run['id'], source_sha=run['head_sha'])
    assert auth['native_raw_artifact_payloads_NOT_downloaded_locally']


def test_complete_SHA_framed_publication_reconstructs_exact_aggregate_payload_not_raw_evidence():
    auth = r.a.read(EVIDENCE / 'authentication.json')
    publications = [x for x in auth['source_bound_publications'] if x['schema'] == actual()['schema']]
    assert len(publications) == 1
    proof = publications[0]; value = r.a.read(EVIDENCE/proof['path'])
    raw = canonical({'report': value, 'aggregate_public_files': {}})
    assert transport.sha(raw) == proof['payload_sha256'] and len(raw) == proof['payload_bytes']
    assert value == actual() and proof['comments']
    assert len({c['id'] for c in proof['comments']}) == len(proof['comments'])
    transport.no_plaintext(value)


@pytest.mark.parametrize('profile,span_counts,representable,unrepresentable,clean_FP', [
    ('frozen-TV0-e6', [72, 105, 141], 138, 3, 81),
    ('lexical-native-frozen', [66, 118, 147], 144, 3, 83),
    ('mixed-gbm-small-base-boundary', [66, 116, 147], 144, 3, 86),
    ('mixed-gbm-base-boundary', [68, 98, 145], 142, 3, 77),
])
def test_all_error_classes_exhaust_actual_original_FULL5_metrics_and_gold(profile, span_counts, representable, unrepresentable, clean_FP):
    point = actual()['complete_original_FULL5_error_decomposition'][profile]; counts = point['counts']
    product = r.a.read(r.ROOT/r.product.PLAN)['original_FULL5_metrics'][profile]
    assert [counts[k] for k in ('TP', 'FP', 'FN')] == span_counts
    assert point['complete_folds'] == list(range(5)) and counts['pairs'] == 551 and counts['gold_spans'] == 213
    assert counts['TP']+counts['FN'] == 213
    assert point['SpanF1'] == 2*counts['TP']/(2*counts['TP']+counts['FP']+counts['FN']) == product['span_level']['f1']
    assert point['actual_tokenFPR'] == product['token_level']['fpr'] <= .40
    assert counts['FN_candidate_representable_but_not_matched'] == representable
    assert counts['FN_no_native_candidate_reaches_IoU_0_5'] == unrepresentable
    assert representable+unrepresentable == counts['FN']
    assert sum(point['FP_classes'].values()) == counts['FP']
    assert point['FP_classes']['FP_gold_clean_answer'] == counts['FP_spans_on_gold_clean_answers'] == clean_FP
    assert sum(point['matched_prediction_IoU_histogram'].values()) == counts['TP']
    assert sum(point['unmatched_gold_best_native_candidate_IoU_histogram'].values()) == counts['FN']
    assert sum(point['missed_gold_type_counts'].values()) == counts['FN']
    assert not point['causal_data_bottleneck_or_human_ceiling_claimed']


def test_actual_lever_follows_best_frozen_control_errors_without_overwriting_mixed_verdict():
    value = actual(); best = value['best_same_partition_primary_FULL5_including_frozen_controls']
    assert best['profile'] == 'frozen-TV0-e6' and best['SpanF1'] == .36923076923076925
    assert value['best_new_wave6_arm']['SpanF1'] == .35883905013192613
    counts = value['complete_original_FULL5_error_decomposition'][best['profile']]['counts']
    assert value['next_lever_decision'] == r.error_audit.choose_levers(counts)
    assert value['next_lever_decision']['prioritized_new_levers'] == [
        'OWN_A_LOCALIZATION_AND_HARD_NEGATIVE_HEAD_OBJECTIVE_ON_SAVED_EXCLUDED_FEATURES',
        'OWN_A_CLEAN_ANSWER_GATE_FROM_INNER_CROSSFITTED_FEATURES']
    assert value['complete_original_FULL5_error_decomposition']['frozen-TV0-e6']['unmatched_gold_best_native_candidate_IoU_histogram']['IoU_1'] == 129
    assert value['observed_TRAIN_development_analysis_NOT_blind_evidence']


def test_real_Python_archive_observation_is_split_ZIP_but_no_unobserved_size_count_diagnosis_is_invented():
    observed = actual()['actual_native_legal_reader_observation']
    assert observed['first_six_archive_bytes_hex'] == '504b0708504b'
    assert observed['exact_violated_shared_guard'] == '1<=XML_bytes<=33554432 AND preceding_XML_count<400000'
    assert observed['which_disjunct_failed_not_recorded_in_native_observation']
    assert observed['same_content_output_SHA_not_reached']
    assert len(observed['observed_original_volume_sha256']) == 5
    assert all(r.valid_sha(h) for h in observed['observed_original_volume_sha256'].values())
    assert all(observed[k] is False for k in ('CLI_7z_called', 'XML_parsed', 'source_bytes_mutated', 'new_source_intake_extraction_or_retry'))
    assert observed['observed_volume_SHA_is_NOT_upstream_authentication']


def test_actual_error_analysis_is_not_a_model_fit_or_VAL_or_human_review():
    report = actual()
    assert report['actual_stage'] == 'SAVED_PREDICTION_ERROR_AUDIT_COMPLETE'
    assert report['new_model_fit_implementation_and_sealing_still_required']
    assert not report['new_model_fit_executed']
    assert report['new_encoder_teacher_lexical_IDF_or_meta_fits'] == report['new_model_or_generator_inference_calls'] == 0
    assert all(report[k] is False for k in ('new_curve_or_threshold_search', 'new_source_intake_or_QC_retry',
        'new_human_annotations_or_review_performed', 'causal_data_bottleneck_or_human_ceiling_claimed',
        'VAL_authorized', 'VAL_opened', 'held_authorized', 'held_opened'))
    assert report['proven_annotation_ceiling'] is None
    r.validate(r.a.read(r.ROOT/r.PLAN))
