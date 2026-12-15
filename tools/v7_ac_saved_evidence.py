# SPDX-License-Identifier: MIT
"""P1A ZERO-FIT: offline count auditors and bounded blocked-access receipt.

This session authenticated metadata, but both approved ZIP transports failed.
The exporter reproduces that CAPTURED observation, not another network attempt.
No real member was read, so this is NOT a completed A/C scientific analyzer.
The selective reader is separate; no production transport/scorer is imported.
"""
import ast
import hashlib
import json
import math
from pathlib import Path

from tools import v7_ac_evidence_reader as reader

ROOT = Path(__file__).resolve().parent.parent
BASE = 'f5c1c2af87aa07a0ebeebbe482b513f00367197e'
STALE = 'b3b97f418e701d1f9d0d1936b5af7ed2779bc6d8'
P1 = 'docs/reports/v7-evidence/p1-span-mechanism-diagnostic.json'
P1_SHA = 'e04ef68cf1752aa11b1867358d18f6514823a35bf14c491783ab3b6e1c86f144'
OUT = 'docs/reports/v7-evidence/p1a-ac-saved-evidence.json'
MD = 'docs/reports/p1a-ac-saved-evidence.md'
STATUS = 'ACCESS-BLOCKED / NO NEW FIT AUTHORIZED'
GATES = (None, .1, .2, .3, .4, .5, .6, .7, .8, .9)
PLANS = {
    'W7_original': ('data/v7_wave7_selection_plan.json', '5b3a1681714d981d48aa802150e78933b5b15d8f21ce7e2ae2bfad97d8811f0c'),
    'W7_executed': ('data/v7_wave7_selection_fixture_plan.json', '5ef263b3c915399f4e95ce98780575ab1688c6e93b76fc3627fa056fdff135e4'),
    'W8': ('data/v7_wave8_fixed_policy_gate_plan.json', 'ed3b42729ed5f4ff15a3c916126655a18e3565e9cd1a583aeb3eaf4eebcc420f'),
}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def verify_committed_sources(root=ROOT):
    """Static committed public metadata/source reads only; no archive IO."""
    root = Path(root)
    raw = (root/P1).read_bytes()
    if reader.sha(raw) != P1_SHA:
        raise reader.ProtocolError('P1_golden_mismatch')
    prior = reader.strict_json(raw)
    for path, expected in prior['public_input_file_sha256'].items():
        if reader.sha((root/path).read_bytes()) != expected:
            raise reader.ProtocolError('committed_public_receipt_mismatch')
    for path, expected in prior['source_findings']['code_file_sha256'].items():
        if reader.sha((root/path).read_bytes()) != expected:
            raise reader.ProtocolError('mechanistic_source_pin_mismatch')
    for path, expected in PLANS.values():
        if reader.sha((root/path).read_bytes()) != expected:
            raise reader.ProtocolError('historical_plan_pin_mismatch')
    return prior


def committed_bindings(root=ROOT):
    prior = verify_committed_sources(root)
    plan = reader.strict_json((Path(root)/PLANS['W8'][0]).read_bytes())
    result = []
    for fold in range(5):
        name = 'v7-wave7-selection-fold-' + str(fold)
        matches = [a for a in prior['native_artifact_lineage_metadata_NOT_consumed_payloads'] if a['name'] == name]
        if len(matches) != 1:
            raise reader.ProtocolError('ambiguous_committed_artifact')
        a = matches[0]; p = plan['parent_artifacts'][name]
        if any(a[k] != p[k] for k in ('id', 'name', 'size_in_bytes', 'digest')):
            raise reader.ProtocolError('committed_receipt_artifact_mismatch')
        result.append(reader.Binding(reader.W7_RUN, reader.W7_SHA, a['id'], name,
                                     a['size_in_bytes'], a['digest'][7:]))
    name = 'v7-wave8-fixed-policy-gate-FULL5'
    a, = [a for a in prior['native_artifact_lineage_metadata_NOT_consumed_payloads'] if a['name'] == name]
    auth = reader.strict_json((Path(root)/'docs/reports/v7-evidence/wave8-fixed-policy-gate/authentication.json').read_bytes())
    other, = [a for a in auth['artifacts'] if a['name'] == name]
    if any(a[k] != other[k] for k in ('id', 'name', 'size_in_bytes', 'digest')):
        raise reader.ProtocolError('W8_committed_receipt_mismatch')
    result.append(reader.Binding(reader.W8_RUN, reader.W8_SHA, a['id'], name,
                                 a['size_in_bytes'], a['digest'][7:]))
    return result


def count_identities(counts, empty):
    """Offline finite integer seven-count/unit checks, never a decoder."""
    import numpy as np
    c, e = np.asarray(counts), np.asarray(empty)
    if (e.ndim != 2 or e.shape[1] != 7 or c.ndim != 3 or c.shape[1:] != e.shape
            or not c.shape[0] or not e.shape[0]
            or c.dtype.kind not in 'iu' or e.dtype.kind not in 'iu'
            or not np.isfinite(c).all() or not np.isfinite(e).all()
            or (c < 0).any() or (e < 0).any() or (c > 10**9).any() or (e > 10**9).any()
            or (e[:, (0, 1, 3, 4)] != 0).any()
            or not np.array_equal(c[:,:,0] + c[:,:,2], np.broadcast_to(e[:,2],c.shape[:2]))
            or not np.array_equal(c[:,:,3] + c[:,:,5], np.broadcast_to(e[:,5],c.shape[:2]))
            or not np.array_equal(c[:,:,4] + c[:,:,6], np.broadcast_to(e[:,6],c.shape[:2]))):
        raise reader.ProtocolError('seven_count_identity_mismatch')
    return True


def rates(row):
    tp, fp, fn, _, token_fp, _, token_tn = (int(v) for v in row)
    return (2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.,
            token_fp/(token_fp+token_tn) if token_fp+token_tn else 0.)


def audit_selector(candidates, totals, saved_policy, budget=.40):
    """Audit equality ONLY. Does not return/use a replacement policy."""
    import numpy as np
    totals = np.asarray(totals)
    if (totals.shape != (len(candidates), 7) or totals.dtype.kind not in 'iu'
            or (totals < 0).any() or not len(candidates)):
        raise reader.ProtocolError('selector_count_shape')
    points = [rates(row) for row in totals]
    eligible = [i for i, (_, fpr) in enumerate(points) if budget is None or fpr <= budget]
    if not eligible:
        raise reader.ProtocolError('no_eligible_saved_policy')
    keys = [(f1, fpr <= .38, -fpr, candidates[i]['threshold'] is None, -i)
            for i, (f1, fpr) in enumerate(points)]
    winner = max(eligible, key=lambda i: keys[i])
    expected = {**candidates[winner], 'grid_index': winner, 'grid_sha256': digest(candidates),
                'family': 'no_unit_merge', 'calibration_budget': budget,
                'calibration_SpanF1': points[winner][0], 'calibration_tokenFPR': points[winner][1],
                'equal_F1_preferred_tokenFPR': .38,
                'target_labels_used_for_policy': False, 'per_type_thresholds': False}
    if saved_policy != expected:
        raise reader.ProtocolError('saved_selector_equality_failed')
    survivors = list(eligible); chain = [len(survivors)]; decisive = None
    names = ('SpanF1', 'preference_0_38', 'lower_tokenFPR',
             'candidate_threshold_is_None', 'earlier_grid_index')
    for k, name in enumerate(names):
        best = max(keys[i][k] for i in survivors)
        survivors = [i for i in survivors if keys[i][k] == best]
        chain.append(len(survivors))
        if decisive is None and len(survivors) == 1:
            decisive = name
    table = []
    for i, (f1, fpr) in enumerate(points):
        table.append({'grid_index': i, 'gate_threshold': candidates[i].get('gate_threshold'),
            'TP': int(totals[i,0]), 'FP': int(totals[i,1]), 'FN': int(totals[i,2]),
            'SpanF1': f1, 'tokenFPR': fpr, 'eligible': i in eligible,
            'preference_0_38': fpr <= .38,
            'equal_F1_eligible_competitors': sum(j != i and points[j][0] == f1 for j in eligible)})
    return {'equality': True, 'winner_index': winner, 'decisive_component': decisive,
            'survivors_after_each_component': chain, 'choices': table}


def cross_bound_C(*, w7_order, w8_order, base_orders, frozen_grid, frozen_counts,
                  empty, gate, original, w8_grid, w8_counts, saved_policy):
    """C-only W7/W8 count-mask parity; synthetic tested, NOT run on real data."""
    import numpy as np
    if (not w7_order or len(set(w7_order)) != len(w7_order) or w8_order != w7_order
            or any(order != w7_order for order in base_orders)):
        raise reader.ProtocolError('C_order_mismatch')
    count_identities(frozen_counts, empty); count_identities(w8_counts, empty)
    gate = np.asarray(gate); base = np.asarray(frozen_counts); e = np.asarray(empty)
    if (base.shape[0] != len(frozen_grid) or len(w7_order) != len(e)
            or gate.shape != (len(e),) or gate.dtype.kind != 'f'
            or not np.isfinite(gate).all() or ((gate<0)|(gate>1)).any()):
        raise reader.ProtocolError('C_gate_shape_or_range')
    matches = [i for i,p in enumerate(frozen_grid)
               if p == {k: original[k] for k in ('threshold', 'decoder')}]
    if len(matches) != 1 or original['threshold'] is None:
        raise reader.ProtocolError('original_frozen_policy_nonunique_or_empty')
    expected_grid = [{**frozen_grid[matches[0]], 'gate_threshold': t,
                      'original_policy_sha256': digest(original)} for t in GATES]
    if w8_grid != expected_grid:
        raise reader.ProtocolError('W8_fixed_ten_choice_grid_mismatch')
    expected = np.asarray([np.where((np.ones(len(e),dtype=bool) if t is None else gate>=t)[:,None],
                                    base[matches[0]],e) for t in GATES])
    if not np.array_equal(w8_counts, expected):
        raise reader.ProtocolError('W7_W8_mask_count_parity_mismatch')
    audit = audit_selector(w8_grid, np.asarray(w8_counts).sum(axis=1), saved_policy)
    # In W8 component four is CONSTANT: it cannot explain the selected gate.
    if audit['decisive_component'] == 'candidate_threshold_is_None':
        raise reader.ProtocolError('invalid_W8_empty_base_explanation')
    return audit


# Explicit original-P1 requests. These are availability, NOT measurement values.
RESIDUAL = (
    ('A_universe_anchor_counts', 'access_blocked', 'A_members_unread', 'A_only_design'),
    ('A_anchor_reuse_multiplicity', 'access_blocked', 'A_members_unread', 'A_only_design'),
    ('A_BCE_competitor_role_counts', 'access_blocked', 'A_members_unread', 'A_only_design'),
    ('A_excluded_feature_profiles', 'access_blocked', 'A_members_unread', 'A_only_features'),
    ('A_document_coverage_profiles', 'access_blocked', 'optional_A_record_not_opened', 'A_only_coverage_if_saved'),
    ('A_full_gold_multiplicity_by_pair', 'not_physically_saved', 'anchors_omit_unrepresentable_gold', 'A_only_gold_cardinalities'),
    ('A_genuine_head_OOF_scores_ranks_margins_stage', 'not_genuine_head_oof',
     'head_fitted_on_all_A_no_nested_head_oof_saved', 'nested_upstream_and_head_exclusions'),
    ('C_policy_seven_counts_emission_multiplicities', 'access_blocked', 'C_members_unread', 'C_only_counts'),
    ('C_gate_quantiles_AUROC_AUPRC_confusion', 'access_blocked', 'C_members_unread', 'cross_bound_C_gate'),
    ('C_policy_fixed_gate_contrast', 'access_blocked', 'C_members_unread', 'C_only_counts'),
    ('C_same_index_and_own_policy_scorer_contrasts', 'access_blocked', 'C_members_unread', 'C_only_counts'),
    ('C_threshold_decoder_sensitivity', 'access_blocked', 'C_members_unread', 'C_only_counts'),
    ('C_candidate_quantiles_AUROC_AUPRC_ranks_margins', 'not_physically_saved',
     'candidate_scores_only_in_forbidden_mixed_member', 'C_only_candidate_scores_and_matching'),
    ('C_all_candidates_high_or_low', 'not_physically_saved',
     'zero_emission_does_not_imply_all_candidates_low', 'C_only_candidate_scores'),
    ('C_universe_absence_and_full_per_gold_first_loss', 'not_physically_saved',
     'seven_counts_do_not_identify_candidate_or_gold_stages', 'C_only_stage_journal'),
    ('C_paired_span_identity_transitions', 'not_physically_saved',
     'seven_counts_do_not_identify_span_identity', 'C_only_stage_journal'),
    ('A_C_four_gold_type_breakdowns', 'access_blocked', 'type_labels_only_mixed_gold', 'separate_A_C_type_aggregates'),
    ('A_C_candidate_score_calibration_shift', 'not_genuine_head_oof',
     'A_head_OOF_absent_and_C_scores_mixed', 'nested_A_head_OOF_and_C_only_scores'),
    ('W7_W8_cross_binding', 'access_blocked', 'C_members_unread', 'cross_bound_C_gate'),
    ('W8_fifty_choice_table', 'access_blocked', 'W8_members_unread', 'W8_C_only_ten_choice_counts'),
    ('W8_fold4_null_reason', 'access_blocked', 'W8_members_unread', 'W8_C_only_ten_choice_counts'),
)


def build(root=ROOT):
    prior = verify_committed_sources(root)
    bindings = committed_bindings(root)
    return {
        'schema': 'p1a-ac-saved-evidence-v1', 'status': STATUS, 'base_commit': BASE,
        'stale_checkout_commit': STALE, 'prior_P1_sha256': P1_SHA,
        'checkout_isolation': {
            'old_HEAD_and_branch_unchanged': True, 'old_status_counts': {'modified':39,'deleted':5,'untracked':499},
            'old_status_sha256':'52880cf572403ac691efa7734a0f11f07f3de23424c631b291a1c354a9cd3699',
            'old_binary_diff_HEAD_sha256':'d7777da150892eab46ed55e9ad0ea8de8090b0a7bf3a9bb301382b6db21f0d58',
            'old_fingerprints_rechecked_equal':True,'new_detached_clean_base_verified':True,
            'old_dirty_files_copied':0,'old_tests_or_collector_started':0},
        'source_verification': {
            'P1_code_pins_verified': len(prior['source_findings']['code_file_sha256']),
            'historical_plans_sha256': {k:v[1] for k,v in PLANS.items()},
            'source_snapshot_byte_comparisons':{'W7':8,'W8':3},
            'authenticated_successful_first_attempt_runs':[reader.W7_RUN,reader.W8_RUN],
            'observation_scope':'captured_authenticated_metadata_not_offline_reauthentication'},
        'artifacts': [
            {'run':b.run,'head':b.head,'artifact_id':b.artifact_id,'name':b.name,
             'expected_zip_bytes':b.size,'expected_zip_sha256':b.digest,
             'authenticated_metadata_matched':True,'measured_zip_sha256':None,
             'verified_outer_zip':False,'members_opened':0,
             'ZIP_transport_attempts':2 if i==0 else 0}
            for i,b in enumerate(bindings)],
        'access': {
            'attempts':[
                {'method':'gh_api_zip','artifact_id':bindings[0].artifact_id,
                 'outcome':'authenticated_zip_tls_eof','process_exit':1,
                 'raw_error_sha256':'21217a4473a1fdbf6f7ad3fa52068bc25454d78cd6ad53777b1c1617fb4ffdea'},
                {'method':'authenticated_REST_Location_then_direct_GET','artifact_id':bindings[0].artifact_id,
                 'outcome':'authenticated_redirect_transport_failed','process_exit':None,'raw_error_sha256':None}],
            'downloaded_bytes':None,'downloaded_bytes_reason':'not_recorded_before_guaranteed_cleanup',
            'allowlisted_members_opened':0,'allowlisted_member_bytes':0,
            'measured_member_receipts':[],'forbidden_members_opened':0,
            'mixed_archives_persisted':0,'T_VAL_held_payloads_opened':0,
            'private_cleanup_completed':True,'signed_locations_or_tokens_retained':False},
        'measurements': {
            'A_fold_aggregates':None,'A_fold_occurrence_summary':None,'A_unique_population_claims':None,
            'A_feature_profiles':None,'C_fold_arm_aggregates':None,'C_gate_statistics':None,
            'C_policy_fixed_contrasts':None,'C_threshold_decoder_sensitivity':None,
            'W7_W8_parity':None,'W8_fifty_choice_table':None,'W8_fold4_null_reason':None,
            'real_data_audit_executed':False,
            'W8_null_semantics':'gate_disabled_original_baseline_not_whole_answer_empty',
            'W8_component_four':'candidate_threshold_is_None_constant_not_gate_threshold',
            'synthetic_tests_are_not_campaign_measurements':True},
        'residual_nulls':[{'request':q,'status':s,'reason':r,'minimum_future_member_or_protocol':f,'value':None}
                          for q,s,r,f in RESIDUAL],
        'mechanisms':[
            {'mechanism':m,'verdict':'unresolved','new_A_C_evidence':None}
            for m in ('pair_gate_clean_abstention','nonexclusive_anchors_ranking_localization',
                      'C_policy_threshold_decoder_instability','candidate_universe_absence',
                      'feature_document_coverage_limitation')],
        'next_research_GO': {
            'id':'P1B-IOU-SET-NULL-SINGLE-ATTEMPT', 'authorization':'proposal_only_not_authorized',
            'hypothesis':'independent_candidate_exact_loss_may_hurt_IoU_matched_set_recall',
            'intervention':'replace_W7_loss_with_IoU_set_structured_hinge_including_empty',
            'choice_basis':'forward_diagnostic_producing_hypothesis_not_new_measured_cause',
            'frozen_control':'frozen_TV0_e6', 'A_head_OOF_required_for_choice':False,
            'inference_overhead_measured':None,'heavy_dependencies_added':0,
            'new_separate_direct_GO_required':True},
        'safety':{k:0 for k in ('fits','optimizer_updates','encoder_inference_calls','head_inference_calls',
            'scorer_inference_calls','fitted_A_scores_reconstructed','policy_replacements','reselection',
            'T_VAL_held_payloads_opened','forbidden_members_opened','workflow_dispatches','reruns',
            'watchers','merges','tags','releases','successors','FULL5_experiments')},
        'reproducibility':{'offline_receipt_export_only':True,'in_memory_builds':2,
            'byte_identical':True,'raw_member_regeneration_available':False,
            'JSON_limit_bytes':131072,'MD_limit_lines':300},
        'contract':{'held_PASS':False,'VAL_PASS_claimed':False,'quality_open':True,'speed_open':True,
                    'P1_fully_closed':False,'full_STOP':True},
    }


# Closed recursive PUBLIC schema. No wildcard keys, arbitrary string leaves or
# pair/candidate-aligned numeric arrays. This report is BLOCKED: measured fields
# must be null, not fabricated tables. Source artifact IDs are fixed metadata,
# not pair identities. MD is rendered only after this guard.
def enum(*values): return ('enum',values)
def integer(lo=0,hi=10**12): return ('int',lo,hi)
def array(schema,lo,hi): return ('array',schema,lo,hi)
HASH = ('hex',64)
GIT = ('hex',40)
BINDING_SCHEMA = {
    'run':enum(reader.W7_RUN,reader.W8_RUN),'head':enum(reader.W7_SHA,reader.W8_SHA),
    'artifact_id':integer(),'name':enum(*(b for b in (
        *('v7-wave7-selection-fold-'+str(i) for i in range(5)), 'v7-wave8-fixed-policy-gate-FULL5'))),
    'expected_zip_bytes':integer(1,reader.MAX_ZIP),'expected_zip_sha256':HASH,
    'authenticated_metadata_matched':enum(True),'measured_zip_sha256':enum(None),
    'verified_outer_zip':enum(False),'members_opened':enum(0),'ZIP_transport_attempts':enum(0,2)}
PUBLIC_SCHEMA = {
    'schema':enum('p1a-ac-saved-evidence-v1'),'status':enum(STATUS),'base_commit':enum(BASE),
    'stale_checkout_commit':enum(STALE),'prior_P1_sha256':enum(P1_SHA),
    'checkout_isolation':{'old_HEAD_and_branch_unchanged':enum(True),
        'old_status_counts':{'modified':enum(39),'deleted':enum(5),'untracked':enum(499)},
        'old_status_sha256':HASH,'old_binary_diff_HEAD_sha256':HASH,
        'old_fingerprints_rechecked_equal':enum(True),'new_detached_clean_base_verified':enum(True),
        'old_dirty_files_copied':enum(0),'old_tests_or_collector_started':enum(0)},
    'source_verification':{'P1_code_pins_verified':integer(1,64),
        'historical_plans_sha256':{k:enum(v[1]) for k,v in PLANS.items()},
        'source_snapshot_byte_comparisons':{'W7':enum(8),'W8':enum(3)},
        'authenticated_successful_first_attempt_runs':array(enum(reader.W7_RUN,reader.W8_RUN),2,2),
        'observation_scope':enum('captured_authenticated_metadata_not_offline_reauthentication')},
    'artifacts':array(BINDING_SCHEMA,6,6),
    'access':{'attempts':array({'method':enum('gh_api_zip','authenticated_REST_Location_then_direct_GET'),
        'artifact_id':enum(16738244324),'outcome':enum('authenticated_zip_tls_eof','authenticated_redirect_transport_failed'),
        'process_exit':enum(1,None),'raw_error_sha256':('nullable',HASH)},2,2),
        'downloaded_bytes':enum(None),'downloaded_bytes_reason':enum('not_recorded_before_guaranteed_cleanup'),
        'allowlisted_members_opened':enum(0),'allowlisted_member_bytes':enum(0),
        'measured_member_receipts':array(enum(None),0,0),'forbidden_members_opened':enum(0),
        'mixed_archives_persisted':enum(0),'T_VAL_held_payloads_opened':enum(0),
        'private_cleanup_completed':enum(True),'signed_locations_or_tokens_retained':enum(False)},
    'measurements':{
        **{k:enum(None) for k in ('A_fold_aggregates','A_fold_occurrence_summary','A_unique_population_claims',
            'A_feature_profiles','C_fold_arm_aggregates','C_gate_statistics','C_policy_fixed_contrasts',
            'C_threshold_decoder_sensitivity','W7_W8_parity','W8_fifty_choice_table','W8_fold4_null_reason')},
        'real_data_audit_executed':enum(False),
        'W8_null_semantics':enum('gate_disabled_original_baseline_not_whole_answer_empty'),
        'W8_component_four':enum('candidate_threshold_is_None_constant_not_gate_threshold'),
        'synthetic_tests_are_not_campaign_measurements':enum(True)},
    'residual_nulls':array({'request':enum(*(r[0] for r in RESIDUAL)),
        'status':enum('measured','partially_measured','not_physically_saved','not_genuine_head_oof','access_blocked'),
        'reason':enum(*(r[2] for r in RESIDUAL)),
        'minimum_future_member_or_protocol':enum(*(r[3] for r in RESIDUAL)),'value':enum(None)},len(RESIDUAL),len(RESIDUAL)),
    'mechanisms':array({'mechanism':enum('pair_gate_clean_abstention','nonexclusive_anchors_ranking_localization',
        'C_policy_threshold_decoder_instability','candidate_universe_absence','feature_document_coverage_limitation'),
        'verdict':enum('unresolved'),'new_A_C_evidence':enum(None)},5,5),
    'next_research_GO':{'id':enum('P1B-IOU-SET-NULL-SINGLE-ATTEMPT'),'authorization':enum('proposal_only_not_authorized'),
        'hypothesis':enum('independent_candidate_exact_loss_may_hurt_IoU_matched_set_recall'),
        'intervention':enum('replace_W7_loss_with_IoU_set_structured_hinge_including_empty'),
        'choice_basis':enum('forward_diagnostic_producing_hypothesis_not_new_measured_cause'),
        'frozen_control':enum('frozen_TV0_e6'),'A_head_OOF_required_for_choice':enum(False),
        'inference_overhead_measured':enum(None),'heavy_dependencies_added':enum(0),
        'new_separate_direct_GO_required':enum(True)},
    'safety':{k:enum(0) for k in ('fits','optimizer_updates','encoder_inference_calls','head_inference_calls',
        'scorer_inference_calls','fitted_A_scores_reconstructed','policy_replacements','reselection',
        'T_VAL_held_payloads_opened','forbidden_members_opened','workflow_dispatches','reruns',
        'watchers','merges','tags','releases','successors','FULL5_experiments')},
    'reproducibility':{'offline_receipt_export_only':enum(True),'in_memory_builds':enum(2),
        'byte_identical':enum(True),'raw_member_regeneration_available':enum(False),
        'JSON_limit_bytes':enum(131072),'MD_limit_lines':enum(300)},
    'contract':{'held_PASS':enum(False),'VAL_PASS_claimed':enum(False),'quality_open':enum(True),
        'speed_open':enum(True),'P1_fully_closed':enum(False),'full_STOP':enum(True)},
}


def _check(value, schema):
    if isinstance(schema,dict):
        if type(value) is not dict or set(value) != set(schema):
            raise reader.ProtocolError('public_schema_keys')
        for key, sub in schema.items(): _check(value[key],sub)
        return
    kind = schema[0]
    if kind == 'nullable' and value is None: return
    if kind == 'nullable': return _check(value,schema[1])
    if kind == 'enum':
        if not any(type(value) is type(v) and value == v for v in schema[1]):
            raise reader.ProtocolError('public_enum')
    elif kind == 'int':
        if type(value) is not int or not schema[1] <= value <= schema[2]:
            raise reader.ProtocolError('public_integer')
    elif kind == 'hex':
        if type(value) is not str or len(value) != schema[1] or set(value)-set('0123456789abcdef'):
            raise reader.ProtocolError('public_hash')
    elif kind == 'array':
        if type(value) is not list or not schema[2] <= len(value) <= schema[3]:
            raise reader.ProtocolError('public_table_bound')
        for item in value: _check(item,schema[1])
    else:
        raise reader.ProtocolError('unknown_public_schema')


def guard(report):
    _check(report,PUBLIC_SCHEMA)
    if [(r['request'],r['status'],r['reason'],r['minimum_future_member_or_protocol'])
            for r in report['residual_nulls']] != list(RESIDUAL):
        raise reader.ProtocolError('residual_null_semantics')
    if report['source_verification']['authenticated_successful_first_attempt_runs'] != [reader.W7_RUN,reader.W8_RUN]:
        raise reader.ProtocolError('public_run_order')
    if [a['ZIP_transport_attempts'] for a in report['artifacts']] != [2,0,0,0,0,0]:
        raise reader.ProtocolError('public_attempt_counts')
    expected = committed_bindings()
    for actual, b in zip(report['artifacts'],expected):
        if tuple(actual[k] for k in ('run','head','artifact_id','name','expected_zip_bytes','expected_zip_sha256')) != (
                b.run,b.head,b.artifact_id,b.name,b.size,b.digest):
            raise reader.ProtocolError('public_artifact_binding')
    if len({row['mechanism'] for row in report['mechanisms']}) != 5:
        raise reader.ProtocolError('duplicate_mechanism')


def encode(report):
    guard(report)
    raw = (json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if len(raw)>131072: raise reader.ProtocolError('public_JSON_size')
    return raw


# Static prose cannot contain values derived from raw members. Only guarded
# source bindings and availability enums are interpolated in the tables below.
REPORT_START = '''# P1A-AC-EVIDENCE / ZERO-FIT — P1A-R1

**ACCESS-BLOCKED / NO NEW FIT AUTHORIZED. Полный STOP.**

## 1. Изоляция checkout и scope

Старый checkout не ремонтировался. Stale HEAD `b3b97f418e701d1f9d0d1936b5af7ed2779bc6d8` остался на исходной branch. Bounded fingerprint до/после совпал: 39 modified, 5 deleted, 499 untracked; status SHA256 `52880cf572403ac691efa7734a0f11f07f3de23424c631b291a1c354a9cd3699`, binary diff HEAD SHA256 `d7777da150892eab46ed55e9ad0ea8de8090b0a7bf3a9bb301382b6db21f0d58`. Ничего из dirty tree не копировалось; tests/collector там не запускались.

Разрешённые fetch + новый sibling detached worktree дали чистый base `f5c1c2af87aa07a0ebeebbe482b513f00367197e`: пустые status/staged/unstaged diff до работы. Собственная новая `.venv`; tools/spanver/tests разрешаются из нового worktree. P0B reports, annotations, workflows и CI не менялись.

Прочитаны исходный P1 report/JSON, W7/W8/calibration/repair/budget/transport/seal code и планы/receipts. P1 JSON SHA256 `e04ef68cf1752aa11b1867358d18f6514823a35bf14c491783ab3b6e1c86f144` совпал; все 19 mechanistic code pins и три plan SHA совпали. Дополнительно 8 W7 и 3 W8 файла побайтно сравнены с source commits. Исторический P1 base — контекст, не base нового diff.

## 2. Genuine sources: metadata доступна, ZIP transport заблокирован

Authenticated API независимо подтвердил completed/success, attempt 1, workflow_dispatch и exact source:
- W7 run **49262227885**, SHA `749166a9ae0a29ca1f3b2ee45af86a45306c3669`, workflow `v7-wave7-selection-continue.yml`.
- W8 run **49266076106**, SHA `d1d5a1c303bad4e02bbd9ac28a6f8595116880ad`, workflow `v7-wave8-fixed-policy-gate.yml`.

W7 names/digests сверены с P1 JSON и W8 parent plan; W8 единственный FULL5 artifact — с runner/workflow, authentication/publication receipt и run API. W8 folds являются members одного FULL5 ZIP, не пятью выдуманными artifacts.

| Source | Artifact ID | ZIP bytes (API/receipt) | Expected ZIP SHA256 |
|---|---:|---:|---|
'''
REPORT_END = '''
**Не выдаётся за доступ:** совпадение API digest не означает локально проверенные ZIP bytes. Две попытки только для W7 fold 0: `gh api .../zip` → exit 1 / TLS EOF; затем альтернативный authenticated REST reader (алгоритм Location-only/no-follow → direct signed GET) → transport error. Достигнутая фаза второго способа отдельно не зафиксирована; успешное получение 302/ZIP не заявляется. Raw error первого способа не сохранён; его SHA256 — `21217a4473a1fdbf6f7ad3fa52068bc25454d78cd6ad53777b1c1617fb4ffdea`. Token и signed URL оставались только в памяти; не печатались и не передавались сторонним сервисам. Anonymous/browser/proxy обхода не было.

Private temp dirs/ZIP удалены finally после обеих попыток. ZIP digest locally verified: **0**; selected/forbidden members opened: **0/0**; selected bytes: **0**; mixed ZIP persisted: **0**; T/VAL/held payloads opened: **0**. Число потенциально полученных transport bytes не измерено и оставлено `null`, не объявлено нулём. W7 folds 1–4 и W8 ZIP не скачивались после общего blocker.

## 3. Что реализовано и что реально измерено

Новый diagnostic-only stdlib reader не использует общий transport. До payload IO проверяет source binding, outer size/SHA, весь central directory на safety и однозначный exact allowlist; ZipFile.open вызывается только с allowlisted ZipInfo. Не читает ci-handoff, mixed C-T members, heads, gold или T. Разрешён один необязательный wrapper; traversal/дубликаты/aliases/links/special/encryption/неподдержанное сжатие отклоняются до открытия.

Заранее заданные bounds: ZIP ≤64 MiB, ≤4096 entries, member ≤64 MiB, total ≤256 MiB, ratio ≤1000. Temp dir 0700, ZIP 0600, cleanup failure terminal. Raw selected bytes могут возвращаться только в память; reusable cache/extraction отсутствуют. W7 allowlist — 18 необходимых members/fold; W8 — 25 C-only members в FULL5 ZIP. A-inner-records не открывался: optional coverage evidence нельзя объявить наличествующим по одному имени.

Добавлены count-identity, fixed-ten-choice cross-binding и selector-equality auditors. **Они проверены только synthetic тестами, не исполнены на campaign данных.** Это не завершённый A/C analyzer и не COLLECTED_PARTIAL.

Новые реальные A/C universe/anchor/feature profiles, C policy/count/gate tables, five-fold stability и W7↔W8 parity: **всё `null / access_blocked`**, не нули. Никаких fitted-A scores или heads не реконструировалось. Candidate probability/rank/first-loss statistics из семи counts не идентифицируются.

### W8 fold 4

Из committed P1 известно только `.4/.4/.4/.4/null`. **Причина fold 4 остаётся `null / access_blocked`**: 10×5 сохранённых C totals не прочитаны. Таблица не восстановлена из T-контекста, а synthetic tie пример не назван историческим результатом.

`gate_threshold=null` = **gate disabled / original frozen baseline**, не whole-answer empty. Исходный audit key среди FPR≤.40: `(SpanF1, tokenFPR≤.38, −tokenFPR, candidate_threshold is None, −grid_index)`. Четвёртый компонент относится к base candidate threshold, не gate threshold; при fixed nonempty base он постоянен. Требуемая цепочка eligible → F1 ties → ≤.38 → lower FPR → earlier index реализована для equality audit, но её фактические counts/reason для fold 4 неизвестны.

## 4. Остаточные null — availability, не отрицательный scientific результат

`not_physically_saved` ниже означает «нет в разрешённых физически отдельных members согласно коду записи», не отсутствие любых bytes в запрещённых mixed artifacts. Coverage, существование которого не проверено, отмечено access_blocked, а не fabricated not-saved.

| Запрос | Статус | Machine reason | Минимальный будущий member/protocol |
|---|---|---|---|
'''
REPORT_RESEARCH = '''
Identifiable при успешном source-bound доступе: A universe/anchor/design facts; C final counts, policy-fixed whole-answer gate effect, emission multiplicities и bounded threshold/decoder contrasts. Нельзя смешивать same-policy-index scorer contrast с each-arm-own-policy contrast: второй включает C policy choice и не является causal scorer effect.

Неидентифицируемы из семи C counts: per-gold top-k → threshold → NMS/count/min-length first-loss и paired span identity transitions. Zero emission не доказывает all-candidates-below-threshold. A anchor multiplicity — не полный gold multi-span histogram; fold-occurrences — не unique population. Scores разных folds не считаются сопоставимо откалиброванными.

## 5. Механизмы и границы вывода

| Механизм | Новый P1A вердикт | Основание |
|---|---|---|
| Pair gate / clean abstention | unresolved | C-only policy-fixed effects не прочитаны |
| Nonexclusive anchors, ranking/localization | unresolved | Допустимость по source известна; эмпирическая частота не измерена |
| C threshold/decoder/gate instability | unresolved | Нет C policies/counts для сравнения folds |
| Candidate universe absence | unresolved по новым данным | Старые A cardinalities 210 representable / 201 exact / 3 absent ослабляют absence-only объяснение, но не заменяют C stage attribution |
| Feature/document coverage limitation | unresolved | 16-feature profiles/coverage не прочитаны; сжатые lexical/DL inputs не равны отсутствию document информации |

Факты W7/W8 из исходного P1 отделены от новых измерений (их нет). Исторические T `exact TP 50→54`, `nonexact TP 22→3` не доказывают paired transitions или причинность localization loss. Нового T per-pair/per-type анализа нет.

Арифметика, не прогноз: frozen `72/105/141`; удалить даже все 81 исторических clean FP-spans → `72/24/141`, SpanF1 `144/309≈.4660<.50`. Удаление 40 FP + recovery 21 FN дало бы `93/65/120`, `186/371≈.50135`, но неизвестный actual tokenFPR. Поэтому gate-only не предлагается как достаточное SpanF1 решение. Нужны FN recovery **и** FP control; contractual actual FPR≤.40 остаётся обязательным.

## 6. Ровно одно предложение следующего GO — НЕ разрешение его выполнять

**P1B-IOU-SET-NULL-SINGLE-ATTEMPT** — минимальный forward diagnostic-producing эксперимент с одной содержательной гипотезой: independent candidate BCE + exact-localization pressure может ухудшать evaluator-consistent IoU≥.5 multi-span recall при конкурирующих positive anchors; set-level error и empty-set competition могут уменьшить FN без uncontrolled clean FP. Это source-мотивированная гипотеза, **не установленная P1A причина**. Новые данные не позволяют честно объявить intervention выбранным по измеренному bottleneck.

**Один основной intervention:** заменить только loss существующего W7 residual MLP на IoU-set structured hinge с ∅. Native universe, 16 excluded features, MLP 24 hidden units, initialization/400 updates/optimizer/seed и inference decoder grid заморожены; новых features, encoder/lexical/IDF fits, gate wave или generic pairwise ranker нет. Frozen TV0/e6 — неизменный control.

До отдельного GO фиксируется target construction: на A gold сформировать детерминированный evaluator-best feasible native multi-span set S* с **injective** candidate↔gold matching при IoU≥.5; только исходные candidates и геометрии существующего decoder family, без invented spans. Tie: evaluator SpanF1, total matched IoU, затем исходные indices. Nonrepresentable/conflicting gold не удалять, документировать aggregate ceiling. Clean target — ∅. Hard sets берутся только из неизменного native decoder grid плюс feasible target и ∅; set score — сумма тех же residual candidate logits, loss `max(0, max_S[SpanF1_A(S*,G)−SpanF1_A(S,G)+score(S)−score(S*)])`, fixed pair normalization. Relative delta не выдаёт unavoidable absence за устранимый loss. Match/SpanF1 для delta — неизменный evaluator; discrete hard-set construction detached. Нет exact-boundary бонуса; не softmax с принудительным одним span. Это одно изменение objective, labels derived only from A, не предложение новой candidate lattice или T error mining.

**Почему SpanF1:** loss оценивает matched whole multi-span sets и ∅, а не token union/existence; injectivity не награждает один candidate за несколько anchors. На clean loss требует предпочесть ∅. Улучшение не гарантировано; mismatch training set scores vs frozen inference threshold/decoder — заранее признанный риск, который C diagnostics обязаны показать.

**C и единственная попытка:** только genuinely excluded C scores; исходный C grid, budget .40, tie preference .38 и остальные tuple components неизменны. Ни pooling fold score scales, ни extra search/fallback. До запуска зафиксировать C success condition: каждый fold соблюдает actual tokenFPR≤.40; pooled **counts**, не scores, дают ≥.02 абсолютного SpanF1 прироста над frozen control и positive matched-TP не снижается; суммарные clean FP-spans не растут. Одновременно публиковать fold counts, clean multiplicities, per-gold universe/threshold/NMS/count/min-length losses, anchor conflicts и gate-disabled contrast. Публикация отрицательного результата обязательна; без favorable rerun, подбора seed или второго intervention.

**FULL5 не разрешён сейчас.** Лишь отдельный прямой GO может заранее зарегистрировать одну единственную FULL5 попытку после C condition выше и полностью сохранённых C diagnostics. При провале C — terminal negative report, никакого FULL5. При успехе T открывается только после lock policies в той future authorized attempt, однократно. Даже положительный FULL5 не разрешает VAL, held, successor или contractual PASS; held≥.50 при actual tokenFPR≤.40 и speed contract проверяются отдельно.

**Физическая изоляция с первого запуска:** отдельные A-only/C-only/T-only score и stage members с независимыми row orders, receipts и digests; никаких C-T containers. C-only содержит candidate probabilities/matching labels, policy-fixed per-gold stage loss, clean/positive gate data и aggregate type fields; source/run/fold/policy bindings обязательны. T-only записывается только в разрешённой future FULL5 фазе, не читается для выбора. Публичный exporter выдаёт только guarded bounded aggregates.

**A head-OOF не нужен для выбора этого intervention и не заявляется.** A training scores остаются in-sample; диагностический выбор опирается на genuinely excluded C. Если позже понадобится genuine nested head-OOF, held head partition исключается не только из head fit: для features всех head-training rows upstream encoder/lexical/IDF fits тоже обязаны исключать held head partition; held features строятся upstream fit без него. Разделение текущей A-inner-matrix этого не обеспечивает. Такой nested protocol требует отдельной регистрации и не входит в предложенную минимальную попытку.

**Стоимость:** новых тяжёлых dependencies нет. Нужен тот же W7 residual MLP по native candidates, asymptotic inference O(N×16×24); set construction/hinge — training-only, inference decoder прежний. Дополнительное время против frozen control **не измерено**, скорость не объявляется бесплатной. Договорный speed debt и lineage debt остаются открыты.

## 7. Проверки, воспроизводимость, commit и STOP

JSON — captured sanitized receipt + availability, не повторный network collector. Две независимые offline сборки из одних committed inputs byte-identical; raw A/C bytes недоступны, поэтому regeneration из прочитанных native members **не заявляется**. Recursive schema закрыта: exact keys/enums/hashes/scalars и ограниченные source/residual tables; blocked measurement fields обязаны быть null. MD генерируется только после guard, внешние strings не интерполируются.

Focused synthetic tests охватывают reader isolation/security, cleanup, count identities, W7↔W8 parity, exact selector equality/tie chain, null semantics, leak canaries и deterministic output. Существующие P1 14 cases не менялись. Из W7/W8 запускаются только явно перечисленные runnable authored calibration/gate tests без model fitting, fake GITHUB context или закрытых payloads; полные файлы с такими операциями не запускаются. Нет skip/xfail/deselect и CI-repair.

Фактические локальные команды (Python 3.11.2, собственная новая venv; каждый запуск без skip/xfail/deselect):
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q tests/test_v7_ac_saved_evidence.py` — **74 passed**.
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q tests/test_v7_span_mechanism_diagnostic.py` — **14 passed**, исходные cases/файл не изменены.
- Команда ниже — **11 passed** (один W7 calibration и десять W8 gate cases с параметризацией):
```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q \
 tests/test_v7_selection_repair.py::test_fixed_C_grid_and_gate_factorization_match_every_frozen_decoder_on_authored_inputs \
 tests/test_v7_wave8_fixed_policy_gate.py::test_only_gate_threshold_changes_and_every_C_pair_count_is_retained \
 tests/test_v7_wave8_fixed_policy_gate.py::test_whole_answer_subset_and_per_pair_FP_tokenFP_monotonicity \
 tests/test_v7_wave8_fixed_policy_gate.py::test_all_ties_keep_no_gate_and_exact_original_predictions \
 tests/test_v7_wave8_fixed_policy_gate.py::test_T_gold_cannot_change_the_C_choice_or_the_target_decisions \
 tests/test_v7_wave8_fixed_policy_gate.py::test_C_order_scope_and_finite_gate_guards \
 tests/test_v7_wave8_fixed_policy_gate.py::test_base_recalibration_is_prohibited
```

JSON SHA256 приведён в финальном ответе. Diff/AST/scope guard и `git diff --check` выполняются перед единственным commit/push. Message включает `[skip ci]`, чтобы не открыть automatic VAL workflow. Parent должен быть exact clean base; origin проверяется до/после push, старый fingerprint — повторно.

**NO NEW FIT AUTHORIZED. Полный STOP.** Ни предложенный research GO, ни FULL5/VAL/held/dispatch/rerun/watchers/merge/tag/release/successor не исполняются. P1 не снят полностью, contractual/held/VAL PASS не объявляется.
'''


def render_markdown(report):
    guard(report)
    rows = []
    for b in report['artifacts']:
        wave = 'W8 FULL5' if b['run']==reader.W8_RUN else 'W7 fold '+b['name'][-1]
        rows.append(f"|{wave}|{b['artifact_id']}|{b['expected_zip_bytes']}|`{b['expected_zip_sha256']}`|")
    nulls = [f"|{r['request']}|{r['status']}|`{r['reason']}`|`{r['minimum_future_member_or_protocol']}`|"
             for r in report['residual_nulls']]
    text = REPORT_START+'\n'.join(rows)+'\n'+REPORT_END+'\n'.join(nulls)+'\n'+REPORT_RESEARCH
    if len(text.splitlines())>300:
        raise reader.ProtocolError('public_MD_size')
    return text


def static_guard(root=ROOT):
    """Scope is also checked by git externally; this scans only the new code."""
    files = ('tools/v7_ac_saved_evidence.py','tools/v7_ac_evidence_reader.py')
    forbidden = {'fit','probabilities','scored','decode','decode_policy','downloaded','fetch',
                 'extract_archive','extract','extractall','open_registered_parent','fold_inputs','load_gold',
                 'train','backward','step','eval','exec','compile','__import__'}
    for path in files:
        tree = ast.parse((Path(root)/path).read_bytes())
        for node in ast.walk(tree):
            if isinstance(node,ast.Call):
                name = getattr(node.func,'attr',getattr(node.func,'id',None))
                if name in forbidden: raise reader.ProtocolError('forbidden_call_in_new_code')
        for node in tree.body:
            if isinstance(node,ast.Import):
                if any(n.name.startswith(('torch','transformers','urllib','requests','subprocess')) for n in node.names):
                    raise reader.ProtocolError('online_or_training_top_level_import')
    return True


def main():
    static_guard()
    first,second = build(),build()
    raw = encode(first)
    if raw != encode(second): raise reader.ProtocolError('nondeterministic_aggregate')
    markdown = render_markdown(first)
    (ROOT/OUT).write_bytes(raw)
    (ROOT/MD).write_text(markdown,encoding='utf-8')
    print(STATUS+'; JSON bytes='+str(len(raw))+'; SHA256='+reader.sha(raw))
    print('Real selected/forbidden member opens=0/0; fits/inference=0; FULL STOP.')


if __name__ == '__main__':
    main()
