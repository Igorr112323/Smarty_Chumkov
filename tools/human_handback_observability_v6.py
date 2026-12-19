"""Pure post-seal A/B readiness, comparable-reference diff and retrain proposal.

No imports of a model or trainer. Outputs remain private human-data artifacts.
This is observability, NOT authority to admit labels, certify reviewers or train.
"""
from collections import Counter

from tools import new_human_v6 as h
from tools.new_human_v6_followup import discrepancy
from tools.review_gold_v6 import digest


def audit(items, passes, metadata, snapshot, decisions):
    left, right = passes
    if (len(metadata) != 2 or metadata[0]['reviewer_id'] == metadata[1]['reviewer_id']
            or set(left) != set(items) or set(right) != set(items)
            or any(r.get('status') != 'complete' for p in passes for r in p.values())):
        raise ValueError('two different, complete separately sealed passes required before audit')
    required = {pid for pid in items if left[pid]['spans'] != right[pid]['spans']}
    supplied = [r['annotation_id'] for r in decisions]
    if len(supplied) != len(set(supplied)) or set(supplied)-set(items):
        raise ValueError('arbitration decision IDs must be unique and in cohort')
    missing = sorted(required-set(supplied))
    refs = {r['annotation_id']:r for r in snapshot['records']}
    if set(refs) != set(items): raise ValueError('reference snapshot cohort differs')
    changes = []
    for pid in sorted(items):
        r = refs[pid]
        comparable = r['status'] == 'exact_input_reference'
        changes.append({'annotation_id':pid, 'input_sha256':items[pid]['input_sha256'],
            'reference_kind':r['reference_kind'] if comparable else None,
            'reference_status':r['status'], 'reference_label': 'сопоставимый exact-input reference' if comparable else 'нет эталона',
            'before_reference_sha256':digest(r['reference_spans']) if comparable else None,
            'A_sha256':digest(left[pid]['spans']), 'B_sha256':digest(right[pid]['spans']),
            'A_vs_reference_changed':left[pid]['spans'] != r['reference_spans'] if comparable else None,
            'B_vs_reference_changed':right[pid]['spans'] != r['reference_spans'] if comparable else None,
            'A_B_disagree':pid in required, 'arbitration_decision_supplied_NOT_yet_validated':pid in supplied})
    return {'agreement':{'schema':'v6-sealed-AB-agreement-v1', 'agreement':h.compare(items,left,right),
                'pass_sha256':[m['pass_sha256'] for m in metadata], 'admitted':False,
                'interpretation':'Cohen kappa is pass agreement, not label truth or a gold551 noise rate.'},
        'arbitration_status':{'schema':'v6-human-arbitration-status-v1', 'locked_pairs':len(items),
            'complete_passes':2, 'A_B_disagreement_pairs':len(required), 'required_annotation_ids':sorted(required),
            'decisions_supplied':len(supplied), 'missing_required_annotation_ids':missing,
            'status':'awaiting_post_seal_arbitration' if missing else 'decisions_complete_AWAITING_validation',
            'post_seal_arbitration_validated':False, 'TRAIN_admitted':False, 'retrain_authorized':False},
        'reference_diff':{'schema':'v6-reference-diff-two-passes-v1', 'records':changes,
            'reference_coverage':dict(Counter(r['reference_kind'] if r['status']=='exact_input_reference' else r['status']
                                             for r in snapshot['records'])),
            'A_NOT_adjudicated':discrepancy(items,{pid:r['spans'] for pid,r in left.items()},snapshot),
            'B_NOT_adjudicated':discrepancy(items,{pid:r['spans'] for pid,r in right.items()},snapshot),
            'adjudicated_comparison_available':False, 'gold551_error_rate_identifiable':False}}


def retrain_proposal(manifest, agreement, discrepancy_report):
    if manifest.get('model_retrain_or_inference_performed') is not False or manifest.get('admitted') is not False:
        raise ValueError('retrain proposal requires quarantined, not admitted labels')
    candidates = manifest['TRAIN_candidate_pairs']
    return {'schema':'v6-human-priority-retrain-PROPOSAL-v1', 'status':'awaiting_separate_TRAIN_authorization',
        'arbitration_completed':True, 'quarantined_pairs':manifest['all_labels_quarantined_pairs'],
        'TRAIN_candidate_pairs':candidates, 'reserved_audit_NEVER_TRAIN_pairs':manifest['reserved_audit_candidate_pairs'],
        'allocation_still_required':not manifest['curator_allocation_received'],
        'priority':'admitted new double-human labels ABOVE existing gold, weak and synthetic sources',
        'conflict_rule':'never union weak labels over accepted human labels; preserve input/label provenance and curator-approved replacement ledger',
        'agreement':agreement['agreement'],
        'comparable_reference_denominators':{k:v['compared_pairs'] for k,v in discrepancy_report['by_reference_kind'].items()},
        'no_reference_by_reason':discrepancy_report['not_comparable_by_reason'],
        'gold551_error_rate_identifiable':False,
        'required_approvals':['explicit curator allocation if absent', 'separate source-rights/isolation/QC and TRAIN admission',
            'prospectively pinned gold-rebuild manifest and honest refit plan'],
        'evaluation_plan':{'recipe_selection':'honest document/source-grouped outer TRAIN OOF; fold-local preprocessing and independent exact refits',
            'threshold_selection':'inner TRAIN CV only; never outer-label tuning',
            'objective':'maximum measured OOF F1 subject to tokenFPR<=.40; .35 exact-F1-tie preference only',
            'new_research_candidate_minimum_OOF_gain':.01, 'VAL':'once-only frozen winner and comparator; no tuning',
            'future_held':'separate authorization, model/policy freeze BEFORE access; point and CI; never tune',
            'uncertainty':'whole-document components primary, whole-pair sensitivity; paired differences and multiplicity; conditional not noise correction'},
        'TRAIN_admission_authorized':False, 'automatic_training':False, 'fits_performed':0,
        'VAL_changed':False, 'held_opened':False, 'runtime_promoted':False,
        'speed_warm1k_cold50k':'red/frozen, not bypassed by this proposal'}
