"""Exposure-aware allocation and post-handback audit, always PROPOSAL ONLY.

Pure helpers use authored fixtures in ordinary CI. Real inputs are supplied by
locked preparation/handback CI. No model import, predictions, fitting, automatic
TRAIN admission, relabeling of old locks, or claim of independent evaluation.
"""
from collections import Counter, defaultdict
import copy
import math
import re
from pathlib import Path

from tools import new_human_v6 as h
from tools.data_quality import document_keys
from tools.review_gold_v6 import digest, old_spans
from tools.protocol_common import write_json, sha256, provenance

KINDS = ('existing_human_origin_gold', 'MT_weak_NOT_human_gold', 'programmatic_NOT_human_gold')


def pair_input_sha(row):
    return digest({k: row[k] for k in ('document_text','model_output')})


def reference_snapshot(items, sources, source_lock):
    """Only exact-input comparisons; never borrow labels from a source answer.

    Controlled *new* answers usually have no reference. MT inputs have weak
    references, not old human gold. Conflicting exact references are retained
    as ambiguous/uncomparable rather than silently unioned or cherry-picked.
    """
    index = defaultdict(list)
    for row in sources:
        if row.get('split') != 'train': raise ValueError('reference snapshots are approved TRAIN only')
        kind = ('existing_human_origin_gold' if row.get('source_dataset') in {'gold_v3','mfava_train_v3'} else
                'MT_weak_NOT_human_gold' if row.get('supervision_role') == 'MT_weak_TRAIN_only_never_evaluation_gold' else
                'programmatic_NOT_human_gold')
        index[pair_input_sha(row)].append((row,kind))
    records = []
    for pid,item in sorted(items.items()):
        matches = index[pair_input_sha(item)]
        # Question is not a detector input, but a supplied, different question
        # still prevents claiming that the annotation task was the same.
        matches = [(p,k) for p,k in matches if not (p.get('query_text',p.get('question_text','')) or '')
                   or (p.get('query_text',p.get('question_text','')) or '') == item['question_text']]
        signatures = {digest(old_spans(p)) for p,k in matches}
        status = 'exact_input_reference' if len(signatures) == 1 else 'ambiguous_exact_references' if matches else 'new_input_NO_exact_reference'
        priority = {k:i for i,k in enumerate(KINDS)}
        ordered = sorted(matches, key=lambda pk: (priority[pk[1]],pk[0]['pair_id']))
        records.append({'annotation_id':pid, 'input_sha256':item['input_sha256'],
            'comparison_document_answer_sha256':pair_input_sha(item), 'status':status,
            'reference_kind':ordered[0][1] if status == 'exact_input_reference' else None,
            'reference_spans':old_spans(ordered[0][0]) if status == 'exact_input_reference' else None,
            'reference_pair_ids':[p['pair_id'] for p,k in ordered],
            'all_reference_kinds':sorted({k for p,k in ordered}),
            'conflicting_reference_label_hashes':sorted(signatures) if len(signatures)>1 else []})
    return {'schema':'v6-new-human-reference-snapshot-v1', 'source_lock':copy.deepcopy(source_lock), 'records':records,
        'prediction_or_selection_used':False, 'reference_is_new_human_truth':False}


def input_groups(items):
    parent, owner = {pid:pid for pid in items}, {}
    def find(pid):
        while parent[pid] != pid:
            parent[pid] = parent[parent[pid]]; pid = parent[pid]
        return pid
    for pid,p in sorted(items.items()):
        for key in sorted(document_keys(p)):
            if key in owner: parent[find(pid)] = find(owner[key])
            else: owner[key] = pid
    groups = defaultdict(list)
    for pid in sorted(items): groups[find(pid)].append(pid)
    return sorted(groups.values(),key=lambda g:g[0])


ALLOCATION_QUOTA = {'exact_clean':10,'number':10,'entity':10,'negation':10,'scope':10,'natural_MT':50}
ALLOCATION_SEARCH_LIMIT = 200000
ALLOCATION_SALT = 'v6-human100-150-proposal-v1'


def whole_component_quota(groups, strata, quota, *, max_states=ALLOCATION_SEARCH_LIMIT):
    """Exact label-blind quota feasibility, without splitting mixed components.

    Homogeneous components use the original one-dimensional subset sums and
    SHA order. Mixed components are searched jointly against those reachable
    sums; suffix bitsets prune only impossible marginal counts. A finite search
    budget is explicit: exhaustion is UNKNOWN, never an infeasibility claim or
    permission to relax a quota/component. No dependency on a numerical solver.
    """
    kinds = tuple(quota)
    pure = {kind:{0:[]} for kind in kinds}
    mixed = []
    ordered = sorted((sorted(g) for g in groups), key=lambda g:digest({'salt':ALLOCATION_SALT,'ids':g}))
    for group in ordered:
        counts = Counter(strata[pid] for pid in group)
        if set(counts)-set(kinds): raise ValueError('unregistered allocation stratum')
        vector = tuple(counts[k] for k in kinds)
        # A component exceeding any quota can only remain outside the reserve.
        if any(n > quota[k] for k,n in zip(kinds,vector)): continue
        if len(counts) == 1:
            kind = next(iter(counts)); dp = pure[kind]
            for count,chosen in sorted(list(dp.items()),reverse=True):
                new = count+len(group)
                if new <= quota[kind] and new not in dp: dp[new] = chosen+group
        else: mixed.append((group,vector))
    reachable = [[sum(1 << count for count in pure[k]) for k in kinds] for _ in range(len(mixed)+1)]
    for i in range(len(mixed)-1,-1,-1):
        for j,k in enumerate(kinds):
            bits = reachable[i+1][j]
            reachable[i][j] = (bits | (bits << mixed[i][1][j])) & ((1 << (quota[k]+1))-1)
    failed, visited = set(), 0
    class SearchLimit(Exception): pass
    def search(i, remaining):
        nonlocal visited
        state = (i,remaining)
        if state in failed: return None
        if visited >= max_states: raise SearchLimit()
        visited += 1
        if any(not ((reachable[i][j] >> n) & 1) for j,n in enumerate(remaining)):
            failed.add(state); return None
        # Prefer a completion by homogeneous groups when one already exists.
        if all(n in pure[k] for k,n in zip(kinds,remaining)):
            return [pid for k,n in zip(kinds,remaining) for pid in pure[k][n]]
        if i == len(mixed):
            failed.add(state); return None
        group,vector = mixed[i]
        if all(n >= v for n,v in zip(remaining,vector)):
            own = search(i+1,tuple(n-v for n,v in zip(remaining,vector)))
            if own is not None: return group+own
        own = search(i+1,remaining)
        if own is None: failed.add(state)
        return own
    try:
        chosen = search(0,tuple(quota.values()))
        status = 'feasible_exact_quota' if chosen is not None else 'exact_quota_infeasible'
    except SearchLimit:
        chosen, status = None, 'search_limit_UNKNOWN_feasibility'
    return {'status':status,'reserved_ids':sorted(chosen) if chosen is not None else [],
        'visited_states':visited,'max_states':max_states,
        'method':'joint_whole_component_subset_sum_v2','salt':ALLOCATION_SALT,
        'quota_relaxation_authorized':False,'component_split_authorized':False}


def allocation_proposal(items, lineage, packet):
    if packet.get('TRAIN_only_NOT_independent_evaluation') is not True:
        raise ValueError('preserve the sealed exposed TRAIN-only cohort lock')
    rows = {r['annotation_id']:r for r in lineage}
    if len(items) != 250 or set(rows) != set(items) or len(rows) != len(lineage):
        raise ValueError('exact locked250 source lineage required')
    strata = {}
    for pid,r in rows.items():
        if r.get('independent_evaluation_allowed') is not False:
            raise ValueError('existing cohort cannot be newly certified independent')
        if r.get('origin') == 'controlled_new_answer' and r.get('known_parent_TRAIN_document_exposure') is True:
            strata[pid] = r['intended_mechanical_stratum_NOT_human_gold']
        elif r.get('origin') == 'natural_upstream_generated_RAG_answer_after_MT' and r.get('known_prior_weak_TRAIN_exposure') is True:
            strata[pid] = 'natural_MT'
        else: raise ValueError('explicit known source exposure required')
    quota = ALLOCATION_QUOTA
    if Counter(strata.values()) != Counter({k:(125 if k == 'natural_MT' else 25) for k in quota}):
        raise ValueError('sealed125controlled+125natural strata differ')
    groups = input_groups(items)
    search = whole_component_quota(groups,strata,quota)
    feasible = search['status'] == 'feasible_exact_quota'
    reserved = search.pop('reserved_ids')
    train = sorted(set(items)-set(reserved)) if feasible else []
    mixed = [{'component_sha256':digest(g),'annotation_ids':g,
              'strata':dict(sorted(Counter(strata[pid] for pid in g).items()))}
             for g in groups if len({strata[pid] for pid in g}) > 1]
    if feasible and (len(reserved) != 100 or len(train) != 150
            or Counter(strata[pid] for pid in reserved) != Counter(quota)
            or any(set(g)&set(reserved) and set(g)&set(train) for g in groups)):
        raise AssertionError('allocation violated fixed quotas or whole document components')
    return {'schema':'v6-human100-150-allocation-PROPOSAL-v1', 'cohort_sha256':packet['cohort_sha256'],
        'guide_sha256':packet['guide_sha256'], 'source_lock':packet['source_lock'],
        'allocation_status':search['status'],'allocation_search':search,
        'requested_reserved_strata':dict(quota),'proposed_reserved_strata':dict(Counter(strata[pid] for pid in reserved)),
        'mixed_stratum_document_components':mixed,
        'unassigned_ids':[] if feasible else sorted(items),
        'curator_action_required':'approve or replace this unapplied proposal before labels; preserve whole document components and exposed scope' if feasible else
            'no partition proposed; curator must resolve infeasible/unknown fixed quotas before labels, without splitting components or rewriting locks',
        'reserved_never_TRAIN_ids':reserved, 'TRAIN_after_QC_candidate_ids':train,
        'reserved_pairs':len(reserved), 'TRAIN_candidate_pairs':len(train), 'document_components':len(groups),
        'requested_independent_human_eval_pairs':100, 'currently_independent_eval_eligible_pairs':0,
        'reserved_role':'EXPOSED_reannotation_audit_NOT_independent_evaluation',
        'true_independent_target_requires_new_unexposed_documents_and_prior_quarantine':True,
        'selection_uses_predictions_or_human_labels':False, 'curator_decision':None, 'applied':False,
        'immutable_cohort_guide_source_locks_changed':False, 'TRAIN_admission_authorized':False}


def curator_allocation(decision, proposal, items):
    """A decision partitions proposals, never changes data/evaluation rights."""
    if decision is None: return None
    required = {'schema','cohort_sha256','guide_sha256','proposal_sha256','method','curator_id',
        'attestation_reference','chosen_before_label_inspection','uses_model_predictions',
        'independent_evaluation_claimed','reserved_never_TRAIN_ids','TRAIN_after_QC_candidate_ids'}
    if (not isinstance(decision,dict) or set(decision) != required or decision['schema'] != 'v6-human-allocation-curator-decision-v1'
            or decision['cohort_sha256'] != proposal['cohort_sha256'] or decision['guide_sha256'] != proposal['guide_sha256']
            or decision['proposal_sha256'] != digest(proposal) or decision['method'] != 'human'
            or decision['chosen_before_label_inspection'] is not True or decision['uses_model_predictions'] is not False
            or decision['independent_evaluation_claimed'] is not False):
        raise ValueError('explicit pre-label curator decision must preserve exposed, non-independent scope')
    h.text(decision['curator_id'],'curator identity'); h.text(decision['attestation_reference'],'curator attestation')
    a,b = decision['reserved_never_TRAIN_ids'],decision['TRAIN_after_QC_candidate_ids']
    if (not isinstance(a,list) or not isinstance(b,list) or any(not isinstance(pid,str) for pid in a+b)
            or len(a) != 100 or len(b) != 150 or len(set(a)) != 100 or len(set(b)) != 150
            or set(a)&set(b) or set(a)|set(b) != set(items)):
        raise ValueError('complete disjoint100/150 allocation required')
    if any(set(g)&set(a) and set(g)&set(b) for g in input_groups(items)):
        raise ValueError('curator allocation splits a known document component')
    return {'reserved':set(a),'train':set(b)}


def wilson(changed, n):
    if not n: return None
    z = 1.959963984540054; p = changed/n; d = 1+z*z/n
    center = (p+z*z/(2*n))/d
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0.,center-half),min(1.,center+half)]


def discrepancy(items, final, snapshot):
    if (snapshot.get('schema') != 'v6-new-human-reference-snapshot-v1'
            or snapshot.get('prediction_or_selection_used') is not False):
        raise ValueError('locked pre-handback reference snapshot required')
    refs = {r['annotation_id']:r for r in snapshot['records']}
    if len(refs) != len(snapshot['records']) or set(refs) != set(items) or set(final) != set(items):
        raise ValueError('reference/final/packet cohorts differ')
    groups = {kind:[] for kind in KINDS}; uncovered = Counter(); records = []
    for pid,item in sorted(items.items()):
        r = refs[pid]
        if r['input_sha256'] != item['input_sha256'] or r['comparison_document_answer_sha256'] != pair_input_sha(item):
            raise ValueError('reference snapshot input changed')
        if r['status'] != 'exact_input_reference':
            if r['status'] not in {'new_input_NO_exact_reference','ambiguous_exact_references'} or r['reference_spans'] is not None:
                raise ValueError('unknown/noncomparable reference schema')
            uncovered[r['status']] += 1; continue
        kind = r['reference_kind']
        if kind not in KINDS: raise ValueError('do not conflate weak labels with old human gold')
        before = h.spans(r['reference_spans'],item['model_output']); after = h.spans(final[pid],item['model_output'])
        changed = before != after
        tokens = list(re.finditer(r'\S+',item['model_output']))
        def covered(spans,token): return any(s['start'] < token.end() and s['end'] >= token.start() for s in spans)
        token_changed = sum(covered(before,t) != covered(after,t) for t in tokens)
        row = {'annotation_id':pid,'reference_kind':kind,'before_sha256':digest(before),'after_sha256':digest(after),
            'exact_typed_span_set_changed':changed,'pair_presence_changed':bool(before) != bool(after),
            'token_binary_disagreements':token_changed,'compared_tokens':len(tokens),
            'before_spans':len(before),'after_spans':len(after)}
        groups[kind].append(row); records.append(row)
    summary = {}
    for kind,rows in groups.items():
        n = len(rows); changed = sum(r['exact_typed_span_set_changed'] for r in rows); nt = sum(r['compared_tokens'] for r in rows)
        subset = {r['annotation_id']:items[r['annotation_id']] for r in rows}
        ref_labels = {pid:{'spans':refs[pid]['reference_spans']} for pid in subset}
        final_labels = {pid:{'spans':final[pid]} for pid in subset}
        summary[kind] = {'compared_pairs':n,'changed_pairs':changed,'pair_discrepancy_fraction':changed/n if n else None,
            'pair_discrepancy_Wilson_CI95':wilson(changed,n),
            'pair_presence_changed':sum(r['pair_presence_changed'] for r in rows), 'compared_tokens':nt,
            'token_disagreements':sum(r['token_binary_disagreements'] for r in rows),
            'token_discrepancy_fraction':sum(r['token_binary_disagreements'] for r in rows)/nt if nt else None,
            'reference_vs_arbitrated_agreement_NOT_independent_passes':h.compare(subset,ref_labels,final_labels) if n else None}
    return {'schema':'v6-observed-annotation-discrepancy-v1','total_locked_pairs':len(items),
        'comparable_pairs':sum(len(v) for v in groups.values()),'not_comparable_by_reason':dict(uncovered),
        'by_reference_kind':summary,'records':records,
        'old_human_gold_error_rate_identifiable':False,'universal_annotation_noise_rate':None,'irreducible_noise_floor':None,
        'interpretation':'Observed exact-input reference discrepancy, NOT a true noise/error rate. Weak-reference changes are not errors of existing human gold; new inputs have no before denominator. A/B kappa is agreement, not truth. Wilson intervals assume independent pairs, not proven component/domain independence.'}


def rebuild(items, left, right, metadata, decisions, arbmeta, snapshot, proposal, decision=None):
    allocation = curator_allocation(decision,proposal,items)
    rows,audit = h.propose(items,left,right,decisions,metadata,arbmeta)
    final = {r['pair_id']:r['spans'] for r in rows}
    by_id = {r['annotation_id']:r for r in audit}; enriched = []
    for pid in sorted(items):
        enriched.append(dict(by_id[pid], before_A=left[pid]['spans'],before_B=right[pid]['spans'],after=final[pid]))
    neutral,train,reserved = [],[],[]
    for row in rows:
        pid = row['pair_id']; own = dict(row,split='unassigned',TRAIN_admitted=False)
        neutral.append(own)
        if allocation and pid in allocation['train']: train.append(dict(own,split='train',proposal_only=True))
        elif allocation and pid in allocation['reserved']:
            reserved.append(dict(own,split='reserved_audit',never_TRAIN=True,independent_evaluation_eligible=False))
    if allocation and (len(train) != 150 or len(reserved) != 100 or {r['pair_id'] for r in train}&{r['pair_id'] for r in reserved}):
        raise AssertionError('allocation leaked reserved inputs into TRAIN proposal')
    return {'all_quarantined':neutral,'TRAIN_candidate':train,'reserved_audit_candidate':reserved,
        'before_after_reason':enriched,'discrepancy':discrepancy(items,final,snapshot),
        'manifest':{'schema':'v6-human-handback-rebuild-PROPOSAL-v1','locked_pairs':len(items),
            'curator_allocation_received':allocation is not None,'TRAIN_candidate_pairs':len(train),
            'reserved_audit_candidate_pairs':len(reserved),'all_labels_quarantined_pairs':len(neutral),
            'independent_evaluation_eligible_pairs':0,'admitted':False,'TRAIN_changed':False,'VAL_changed':False,'held_opened':False,
            'model_retrain_or_inference_performed':False,'accepted_human_priority':'above existing gold/weak/synthetic ONLY after separate TRAIN approval',
            'next_action':'separate curator allocation, rights/isolation/TRAIN authorization and prospectively registered OOF refit; NEVER automatic admission or training'}}


def process_handback(out, manifest, base, items, packet, passes, metadata, decisions, arbmeta, *, propose_candidates=True):
    """Strict import continuation; approved snapshots, not arbitrary old labels."""
    from tools.review_gold_v6 import pinned_file, obj
    config = manifest.get('followup')
    if not isinstance(config,dict) or set(config) - {'reference_snapshot','allocation_proposal','curator_decision'} or not {'reference_snapshot','allocation_proposal'} <= set(config):
        raise ValueError('handback requires the separately CI-sealed reference/allocation followup bundle')
    receipt_path = Path(__file__).resolve().parent.parent / 'data/v6_human_proposal_receipt.json'
    receipt = obj(receipt_path)
    if (receipt.get('conclusion') != 'success' or receipt.get('run_attempt') != 1 or receipt.get('applied') is not False
            or receipt.get('cohort_sha256') != packet['cohort_sha256'] or receipt.get('guide_sha256') != packet['guide_sha256']):
        raise ValueError('actual successful pre-label proposal receipt required')
    rp,ap = (pinned_file(base,config[k]) for k in ('reference_snapshot','allocation_proposal'))
    if sha256(rp) != receipt['reference_snapshot_sha256'] or sha256(ap) != receipt['allocation_proposal_file_sha256']:
        raise ValueError('pre-handback reference/allocation snapshot bytes changed')
    snapshot,proposal = obj(rp),obj(ap)
    if snapshot['source_lock'] != receipt['reference_source_lock'] or proposal['source_lock'] != packet['source_lock']:
        raise ValueError('source locks must not be rewritten by a handback')
    decision = obj(pinned_file(base,config['curator_decision'])) if 'curator_decision' in config else None
    from tools.human_handback_observability_v6 import audit, retrain_proposal
    observed = audit(items,passes,metadata,snapshot,decisions)
    out = Path(out)
    # Always retain agreement/diffs/pending-arbitration status, including an
    # incomplete or invalid arbitration. These are NOT adjudicated labels.
    write_json(out/'agreement.json',dict(observed['agreement'],provenance=provenance()))
    write_json(out/'arbitration-status.json',observed['arbitration_status'])
    write_json(out/'reference-diff-A-B.json',observed['reference_diff'])
    if not propose_candidates:
        return observed
    result = rebuild(items,*passes,metadata,decisions,arbmeta,snapshot,proposal,decision)
    write_json(out/'arbitration-status.json',dict(observed['arbitration_status'],
        status='validated_all_disagreements_resolved',post_seal_arbitration_validated=True))
    write_json(out/'human-retrain-proposal.json',dict(retrain_proposal(result['manifest'],observed['agreement'],result['discrepancy']),
        cohort_sha256=packet['cohort_sha256'],guide_sha256=packet['guide_sha256'],reference_snapshot_sha256=sha256(rp)))
    for name,key in (('all_new_human_quarantined.jsonl','all_quarantined'),('candidate_TRAIN150_NOT_admitted.jsonl','TRAIN_candidate'),
                     ('candidate_reserved100_audit_NEVER_TRAIN.jsonl','reserved_audit_candidate')):
        h.write_jsonl(out/name,result[key])
    write_json(out/'before-after-reason.json',{'records':result['before_after_reason']})
    write_json(out/'observed-annotation-discrepancy.json',result['discrepancy'])
    write_json(out/'candidate-manifest.json',dict(result['manifest'],cohort_sha256=packet['cohort_sha256'],guide_sha256=packet['guide_sha256'],
        reference_snapshot_sha256=sha256(rp),allocation_proposal_sha256=sha256(ap),
        files_sha256={n:sha256(out/n) for n in ('all_new_human_quarantined.jsonl','candidate_TRAIN150_NOT_admitted.jsonl',
            'candidate_reserved100_audit_NEVER_TRAIN.jsonl','before-after-reason.json','observed-annotation-discrepancy.json',
            'agreement.json','arbitration-status.json','reference-diff-A-B.json','human-retrain-proposal.json')}))
    return result
