"""Prospective automatic QC + prediction-free AI250 transport, manual CI only.

This is NOT a rerun of the old human preparation or contract40 SELECT. It reads
successful locked preparations, audits raw supplied strings BEFORE C1U can hide
mismatches, and creates separate encrypted candidate registries. Zero fits,
predictions, threshold selection, bootstrap or VAL quality evaluation. No held.
"""
import argparse
from collections import Counter, defaultdict
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as transport, label_qc_auto_v6 as qc, new_human_v6 as human
from tools.auxiliary_census_v6 import deny_protected_opens, records
from tools.data_quality import document_keys, inspect_strict, pair_key, text_hash
from tools.freeze_data import DEVELOPMENT_SOURCES, prepare_development
from tools.levers_registry_v6 import load as load_front
from tools.prepare_levers_v6 import endpoint_case, repair_endpoint
from tools.protocol_common import provenance, sha256, write_json
from tools.registry_v6_next import load as load_prepared
from tools.training_registry import _object, _regular_file, load_auxiliary_registry, load_registry

PLAN = 'data/v6_auto_label_qc_plan.json'
FIXTURES = 'data/v6_auto_label_qc_fixtures_receipt.json'
RECEIPT = 'data/v6_auto_label_qc_receipt.json'
REQUIRED = {'tools/run_auto_label_qc_v6.py', 'tools/label_qc_auto_v6.py', 'tools/auto_v6_evidence.py',
            'tests/test_label_qc_auto_v6.py', 'tests/test_auto_v6_evidence.py', 'tests/test_auto_label_qc_plan_v6.py',
            '.github/workflows/v6-auto-label-qc.yml', 'requirements-auto-v6.txt',
            'docs/annotation/ai-silver-v6.md', 'docs/protocol/v6-auto-final-campaign.md',
            'data/v6_auto_transport.pub.pem', 'data/v6_contract40_plan.json'}


def check_plan(stage='fixtures', *, root=ROOT):
    root = Path(root)
    if stage not in {'fixtures', 'prepare'}: raise ValueError('explicit automatic QC stage required')
    if stage == 'prepare' and ((root / RECEIPT).exists() or (root / RECEIPT).is_symlink()):
        raise ValueError('completed automatic QC/transport cannot be repeated')
    p = _object(_regular_file(root / PLAN))
    if (p.get('schema') != 'v6-automatic-label-QC-plan-v1' or p.get('cohort_pairs') != 250
            or p.get('rule_codes') != ['R1', 'R2', 'R3', 'R4a', 'R4b']
            or p.get('corpus_stages') != ['prepare'] or p.get('prepare_attempts') != 1
            or p.get('annotation_provenance') != 'ai_assisted'
            or p.get('transport_public_key') != 'data/v6_auto_transport.pub.pem'
            or p.get('transport_public_key_sha256') != p.get('files_sha256', {}).get('data/v6_auto_transport.pub.pem')
            or any(p.get(k) is not False for k in ('held_authorized', 'model_operations_authorized',
                'VAL_quality_evaluation_authorized', 'human_annotation_claimed', 'TRAIN_admission_authorized'))):
        raise ValueError('unregistered automatic QC/AI transport scope')
    if not REQUIRED <= set(p.get('files_sha256', {})):
        raise ValueError('complete prospective rule/test/transport/source pins required')
    for name, expected in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or rel.parts[0] in {'Dataset', 'artifacts', 'out', '.private'}:
            raise ValueError('only contained public source/protocol/approval pins allowed')
        if sha256(_regular_file(root / rel)) != expected:
            raise ValueError('prospective automatic QC source pin changed: ' + name)
    a = _object(root / 'data/v6_next_preparation_approval.json')
    if p.get('cohort_sha256') != a['cohort_sha256'] or p.get('guide_sha256') != a['guide_sha256']:
        raise ValueError('do not replace or resize the sealed250 cohort/guide')
    if stage == 'prepare':
        f = _object(_regular_file(root / FIXTURES))
        report_path = Path(f.get('report_path', ''))
        if (not str(report_path).startswith('docs/reports/v6-auto-evidence/')
                or report_path.is_absolute() or '..' in report_path.parts):
            raise ValueError('contained public authored fixture report required')
        if (f.get('schema') != 'v6-automatic-QC-fixtures-receipt-v1' or f.get('conclusion') != 'success'
                or f.get('run_attempt') != 1 or f.get('plan_sha256') != sha256(root / PLAN)
                or f.get('corpus_opened') is not False or f.get('failures') != 0 or f.get('errors') != 0
                or type(f.get('tests')) is not int or f['tests'] < 1 or f.get('skipped') != 0
                or f.get('repeat_authorized') is not False
                or sha256(_regular_file(root / f['report_path'])) != f['report_sha256']):
            raise ValueError('same-plan successful zero-skip proof/transport fixtures required before corpus')
    return p


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')
            or os.environ.get('GITHUB_REPOSITORY') != transport.REPO
            or os.environ.get('GITHUB_REF') != 'refs/heads/arena/a09b0669-smarty-chumkov'):
        raise ValueError('first-attempt registered manual branch CI only; no acceptance/held')
    deny_protected_opens()


def verify_ci_sources(plan):
    """Network metadata only, BEFORE corpus. No token/private artifact download."""
    current = transport.gh('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (current['path'] != transport.WORKFLOW or current['run_attempt'] != 1
            or current['head_sha'] != os.environ['SPANVER_SOURCE_SHA']):
        raise ValueError('current automatic preparation source differs')
    history = transport.gh('actions/workflows/v6-auto-label-qc.yml/runs?event=workflow_dispatch&per_page=100')
    if history['total_count'] > 100: raise ValueError('history requires explicitly extended no-repeat audit')
    for r in history['workflow_runs']:
        if (str(r['id']) != os.environ['GITHUB_RUN_ID'] and r['head_branch'] == current['head_branch']
                and r['display_title'] == 'V6 automatic label QC / prepare' and r['id'] < current['id']):
            raise ValueError('earlier prepare dispatch exists; no implicit retry even after failure')
    for name in ('data/levers_v6_registry_approval.json', 'data/auxiliary_registry_v6_approval.json',
                 'data/v6_next_preparation_approval.json', FIXTURES):
        a = _object(ROOT / name)
        r = transport.gh(f"actions/runs/{a['run_id']}")
        if r['conclusion'] != 'success' or r['run_attempt'] != 1 or r['head_sha'] != a['head_sha']:
            raise ValueError('successful source/fixtures run differs')
        z = transport.gh(f"actions/artifacts/{a['artifact_id']}")
        expected_digest = (a.get('artifact_digest_from_GitHub') or plan['source_artifact_digests'].get(str(a['artifact_id'])))
        if (not expected_digest or z['expired'] or z['workflow_run']['id'] != a['run_id'] or z['name'] != a['artifact_name']
                or z['digest'] != expected_digest):
            raise ValueError('exact source/fixtures artifact identity differs')


def signature_audit(rows):
    counts = Counter()
    for row in rows:
        for span in row['spans']: counts[endpoint_case(row['model_output'], span)] += 1
    return {'pairs': len(rows), 'span_count': sum(len(r['spans']) for r in rows), 'supplied_text_cases': dict(counts),
            'offset_slice_equality_is_semantic_proof': False}


def duplicate_audit(rows):
    grouped = defaultdict(list)
    for row in rows: grouped[(row['document_text'], row['model_output'])].append(row)
    result = Counter()
    for group in grouped.values():
        if len(group) < 2: continue
        result['repeated_exact_input_groups'] += 1
        result['observations_in_repeated_exact_inputs'] += len(group)
        if len({bool(r['spans']) for r in group}) != 1:
            result['clean_positive_conflict_groups_UNCHANGED'] += 1
        elif len({qc.digest(qc.label_signature(r)) for r in group}) != 1:
            result['positive_label_disagreement_groups_UNCHANGED'] += 1
        else: result['identical_annotation_groups'] += 1
    return {'counts': dict(result), 'new_automatic_conflict_resolution': False,
            'known_parent_P1_policy_unchanged': True, 'model_voting_used': False}


def normalized_diff(before, after, role):
    if [r['pair_id'] for r in before] != [r['pair_id'] for r in after]:
        raise ValueError('QC must not change frozen membership/order')
    result = []
    for b, a in zip(before, after):
        if any(b[k] != a[k] for k in ('document_text', 'model_output', 'split')):
            raise ValueError('QC cannot change input text or split')
        if qc.label_signature(b) != qc.label_signature(a):
            result.append({'pair_id': b['pair_id'], 'role': role, 'before': [qc.minimal(s) for s in b['spans']],
                           'after': [qc.minimal(s) for s in a['spans']],
                           'reason': 'registered proof-only source repair before unchanged C1U/P1; raw proof ledger retained'})
    return result


def check_blind_sources(directory, front, aux, prepared_approval):
    """Validation may use curator lineage IN CI; it never enters blind payload."""
    items, packet = human.load_packet(Path(directory) / 'human-packets/A')
    other, pb = human.load_packet(Path(directory) / 'human-packets/B')
    if (items != other or packet['cohort_sha256'] != prepared_approval['cohort_sha256']
            or packet['guide_sha256'] != prepared_approval['guide_sha256']
            or pb['cohort_sha256'] != packet['cohort_sha256'] or pb['guide_sha256'] != packet['guide_sha256']):
        raise ValueError('sealed original A/B task/guide identity differs')
    ledger = _object(_regular_file(Path(directory) / 'curator-only-source-lineage.json'))['records']
    index = {r['pair_id']: r for r in front['train.jsonl'] + aux['silver_train.jsonl']}
    if len(ledger) != 250 or {r['annotation_id'] for r in ledger} != set(items):
        raise ValueError('complete source exposure ledger required')
    for r in ledger:
        item, source = items[r['annotation_id']], index[r['source_pair_id']]
        if (source['split'] != 'train' or source['document_text'] != item['document_text']
                or r['source_document_sha256'] != text_hash(item['document_text'])
                or item['annotation_id'] != 'new-v6-' + item['input_sha256'][:24]):
            raise ValueError('sealed source exposure identity differs')
        if r['origin'] == 'natural_upstream_generated_RAG_answer_after_MT':
            if (source.get('supervision_role') != 'MT_weak_TRAIN_only_never_evaluation_gold'
                    or source['model_output'] != item['model_output']):
                raise ValueError('natural task is not the approved exposed TRAIN input')
        elif r['origin'] == 'controlled_new_answer':
            if source.get('source_dataset') != 'gold_v3': raise ValueError('controlled source rights differ')
            unit = source['document_text'][r['source_unit_start']:r['source_unit_end_inclusive']+1]
            mutation = r['mutation']
            if mutation:
                pos = mutation['start_in_source_unit']
                if unit[pos:pos+len(mutation['before'])] != mutation['before']:
                    raise ValueError('controlled original source clause differs')
                unit = unit[:pos] + mutation['after'] + unit[pos+len(mutation['before']):]
            if unit != item['model_output']: raise ValueError('controlled immutable answer differs')
        else: raise ValueError('unregistered source exposure')
    payload = {'schema': 'v6-ai250-blind-inputs-v1', 'cohort_sha256': packet['cohort_sha256'],
               'guide_sha256': packet['guide_sha256'], 'items': [items[k] for k in sorted(items)]}
    transport.blind_payload(payload, cohort_sha256=packet['cohort_sha256'], guide_sha256=packet['guide_sha256'])
    return payload, ledger


def audit_microclaims(train, limit):
    from tools.detector_augmentation import generate
    rows, original = generate(train, limit=limit)
    # These declared labels cover the entire mutated local sentence. A changed
    # token can still form a true/ambiguous statement; this audit does NOT turn
    # them into semantically certified negatives/positives under the new guide.
    for row in rows:
        kind = row['synthetic_label_rule']
        if kind == 'exact_clean':
            if row['model_output'] != row['document_text'] or row['spans']:
                raise ValueError('microclaim exact clean rule differs')
        else:
            if len(row['spans']) != 1: raise ValueError('microclaim mutation target set differs')
            span = row['spans'][0]
            if row['model_output'][span['start']:span['end']+1] != span['text'] or span['type'] != 'unsupported_addition':
                raise ValueError('microclaim declared local-sentence label differs')
            if kind.startswith('local_'):
                if row['model_output'][:span['start']] != row['document_text'] + ' ':
                    raise ValueError('microclaim supported prefix/target boundary differs')
            elif span['start'] != 0 or span['end'] != len(row['model_output'])-1:
                raise ValueError('microclaim whole mutation geometry differs')
    return {'pairs': len(rows), 'span_count': sum(len(r['spans']) for r in rows),
            'rule_counts': original['rules'], 'slice_and_declared_rule_consistency_pass': True,
            'semantic_truth_proven_by_replay': False, 'new_automatic_semantic_corrections': 0,
            'actual_current_head_use': 0}


def prepare(args, plan):
    parent, parent_val, parent_prov = load_registry(args.registry, with_provenance=True)
    front, front_prov = load_front(args.front_registry, parent, parent_val)
    prepared, prepared_approval = load_prepared(args.prepared_registry, front)
    aux, aux_prov = load_auxiliary_registry(Path(args.auxiliary_registry) / 'registry', purpose='isolated_silver_experiment')
    payload, lineage = check_blind_sources(args.prepared_registry, front, aux, prepared_approval)
    frozen = _object(ROOT / 'data/frozen_manifest.json')
    fingerprint_path = _regular_file(ROOT / 'data/protected_fingerprints.json')
    if sha256(fingerprint_path) != frozen['protected_fingerprints_sha256']:
        raise ValueError('protected opaque fingerprint SHA differs')
    fingerprints = _object(fingerprint_path)
    active = {r['pair_id'] for r in parent + parent_val}
    blocked_keys = {k for role in fingerprints['roles'].values() for k in role['document_keys']}
    blocked_ids = {p for role in fingerprints['roles'].values() for p in role['pair_ids']}
    baseline_sources, candidate_sources = [], []
    source_audits, edits, unresolved = {}, [], []
    raw_gold = None
    for name in DEVELOPMENT_SOURCES:
        path = _regular_file(ROOT / name)
        if sha256(path) != frozen['source_sha256'][name]: raise ValueError('approved raw development source SHA differs')
        source = list(records(path)); base, candidate, current, safe = [], [], [], []
        for row in source:
            # Exclusion uses only input identities/fingerprints. NEVER inspect
            # protected-overlap span labels outside the approved active rows.
            if row['pair_id'] in active:
                current.append(row)
                b, _ = repair_endpoint(row)
                a, changes, queue = qc.repair_supplied(b)
                edits.extend(dict(c, source=name) for c in changes)
                unresolved.extend(dict(c, source=name) for c in queue)
            else: b = a = row
            donor = row.get('donor_document_sha256')
            if (row['pair_id'] in active or (row['pair_id'] not in blocked_ids
                    and not document_keys(row) & blocked_keys and not (donor and 'raw:' + donor in blocked_keys))):
                safe.append(row)
            base.append(b); candidate.append(a)
        source_audits[name] = {'active_raw_before_prior_endpoint_fixes': signature_audit(current),
            'unprotected_raw_before_prior_endpoint_fixes': signature_audit(safe),
            'active_after_prior_endpoint_fixes': signature_audit([r for r in base if r['pair_id'] in active]),
            'active_after_new_proof_only_fixes': signature_audit([r for r in candidate if r['pair_id'] in active]),
            'active_duplicate_conflicts': duplicate_audit(current),
            'blocked_or_inactive_rows_not_relabelled': len(source)-len(current)}
        baseline_sources.append(base); candidate_sources.append(candidate)
        if name == DEVELOPMENT_SOURCES[0]: raw_gold = source
    bt, bv, _ = prepare_development(baseline_sources, fingerprints)
    if human.canonical(bt) != human.canonical(front['train.jsonl']) or human.canonical(bv) != human.canonical(front['val.jsonl']):
        raise ValueError('prior endpoint+C1U/P1 baseline does not exactly reproduce locked front registry')
    train, val, quarantine = prepare_development(candidate_sources, fingerprints)
    diffs = normalized_diff(bt, train, 'train') + normalized_diff(bv, val, 'val')
    corrected_synthetic, generator_edits = [], []
    for row in front['synthetic6000.jsonl']:
        fixed, log = qc.repair_controlled(row)
        corrected_synthetic.append(fixed); generator_edits.extend(log)
    syn_index = {r['pair_id']: r for r in corrected_synthetic}
    # Freeze the old source-only800 membership FIRST. Its old full-conjunct
    # purity() requires old labels and must never be run on newly narrowed labels.
    filtered = [syn_index[r['pair_id']] for r in prepared['filtered800.jsonl']]
    gold = [r for r in train if r.get('source_dataset') in {'gold_v3', 'mfava_train_v3'}]
    normalized_diff(prepared['gold-only.jsonl'], gold, 'gold_TRAIN')
    # Full raw donor replay checks implementation consistency, NOT the falsity
    # of a foreign clause inferred from missing words. Existing labels retained.
    from tools.synth_rushallu_v26 import generate as donor_generate
    donor = donor_generate([r for r in raw_gold if r['split'] == 'train'], target_count=1200)
    donor = [r for r in donor if r['pair_id'] in active]
    actual_donor = [r for r in train if r.get('source_dataset') == 'rushallu_style_v26_regenerated']
    if {r['pair_id'] for r in donor} != {r['pair_id'] for r in actual_donor}:
        raise ValueError('active donor generation identity differs')
    donor_index = {r['pair_id']: r for r in donor}
    for row in actual_donor:
        expected = donor_index[row['pair_id']]
        if (row['document_text'] != expected['document_text'] or row['model_output'] != expected['model_output']
                or qc.label_signature(row) != qc.label_signature(expected)):
            raise ValueError('active donor generation/independent supplied clause geometry differs')
    generator_audit = {'authored_closed_worlds': {'pairs': len(corrected_synthetic),
            'span_count': sum(len(r['spans']) for r in corrected_synthetic),
            'independent_input_and_clause_alignment_checked_for_every_row': True,
            'changed_pairs': len(generator_edits), 'filtered800_changed_pairs': sum(
                qc.label_signature(a) != qc.label_signature(b) for a,b in zip(prepared['filtered800.jsonl'], filtered)),
            'closed_template_proof_not_human_gold': True},
        'active_donor_clauses': {'pairs': len(donor), 'span_count': sum(len(r['spans']) for r in donor),
            'independent_supplied_clause_geometry': signature_audit(donor), 'exact_replay_consistency_pass': True,
            'new_label_changes': 0, 'foreign_clause_semantics_proven_by_missing_words': False,
            'limitation': 'low content-word overlap does not certify unsupportedness; no semantic auto-relabeling'},
        'head_microclaim_rules400': audit_microclaims(bt, 400),
        'head_microclaim_rules1400': audit_microclaims(bt, 1400)}
    datasets = {'train-qc': train, 'val-qc': val, 'gold-qc': gold, 'authored6000-qc': corrected_synthetic,
                'filtered800-qc': filtered}
    checks = {name: inspect_strict(rows, preserve_evaluation_membership=name == 'val-qc') for name,rows in datasets.items()}
    if any(not r['ok'] for r in checks.values()): raise ValueError('new candidate registry structural QC failed')
    for name, rows in datasets.items():
        if name == 'val-qc': continue
        for row in rows:
            if (row['pair_id'] in blocked_ids or document_keys(row) & blocked_keys
                    or (row.get('donor_document_sha256') and 'raw:' + row['donor_document_sha256'] in blocked_keys)):
                raise ValueError('candidate TRAIN output overlaps protected/VAL fingerprints')
    public = Path(args.out); public.mkdir(parents=True, exist_ok=False)
    pubkey = ROOT / plan['transport_public_key']
    outputs = {}
    for name, rows in datasets.items():
        target = public / 'registry' / (name + '.encrypted.json')
        sealed = transport.encrypt({'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': name, 'items': rows}, pubkey)
        write_json(target, sealed)
        outputs[name] = {'pairs': len(rows), 'span_count': sum(len(r['spans']) for r in rows),
            'payload_sha256': sealed['header']['plaintext_sha256'], 'encrypted_file_sha256': sha256(target),
            'bytes': target.stat().st_size, 'file': target.relative_to(public).as_posix(),
            'structural_QC_pass': True, 'candidate_only_NOT_approved_replacement': True}
    private_ledger = {'schema': 'v6-auto-label-QC-private-ledger-v1', 'source_edits': edits, 'unresolved_UNCHANGED': unresolved,
        'normalized_label_changes': diffs, 'generator_edits': generator_edits, 'cohort_source_lineage': lineage,
        'rule_semantics': 'docs/protocol/v6-auto-final-campaign.md', 'quarantine_count': len(quarantine)}
    ledger_path = public / 'label-ledger.encrypted.json'
    write_json(ledger_path, transport.encrypt(private_ledger, pubkey))
    encrypted_inputs = {'schema': 'v6-ai250-encrypted-input-export-v1', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'cohort_sha256': plan['cohort_sha256'], 'guide_sha256': plan['guide_sha256'],
        'pair_count': 250, 'prediction_free': True, 'old_labels_or_lineage_exported': False,
        'AI_labels_completed': 0, 'human_labels_completed': 0, 'independent_evaluation_pairs': 0,
        'encrypted_packet': transport.encrypt(payload, pubkey)}
    write_json(public / 'ai250-inputs-encrypted.json', encrypted_inputs)
    report = {'schema': 'v6-automatic-label-QC-report-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'source_lock': {'approved_parent_manifest_sha256': parent_prov['approved_data_manifest_sha256'],
            'front_manifest_sha256': front_prov['manifest_sha256'], 'prepared_manifest_sha256': prepared_approval['manifest_sha256'],
            'auxiliary_manifest_sha256': aux_prov['auxiliary_manifest_sha256']},
        'source_audits': source_audits, 'new_raw_source_correction_events': len(edits),
        'raw_source_rule_event_counts': dict(Counter(k for r in edits for k in r['reason_codes'])),
        'unresolved_reason_counts_UNCHANGED': dict(Counter(r['reason'] for r in unresolved)),
        'normalized_changed_pairs': dict(Counter(r['role'] for r in diffs)),
        'generator_audit': generator_audit, 'registry_outputs': outputs,
        'private_before_after_reason_ledger': {'file': ledger_path.name, 'encrypted_file_sha256': sha256(ledger_path),
            'source_event_count': len(edits), 'generator_event_count': len(generator_edits),
            'plaintext_published': False},
        'cohort_sha256': plan['cohort_sha256'], 'AI_labels_completed': 0, 'human_labels_completed': 0,
        'reference_VAL_labels_frozen_before_any_new_fit': True, 'existing_references_overwritten': False,
        'OOF_or_VAL_quality_effects': 'NOT_MEASURED_in_QC_only_stage',
        'model_fits_performed': False, 'model_inference_performed': False, 'threshold_search_performed': False,
        'bootstrap_performed': False, 'VAL_quality_evaluation_performed': False, 'held_opened': False,
        'TRAIN_admission_authorized': False, 'new_AI_silver_requires_own_seal_and_selection_registration': True,
        'all_pass': True}
    transport.no_plaintext(report)
    write_json(public / 'qc.json', report)
    return report, encrypted_inputs


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', choices=['guard', 'prepare'], required=True)
    p.add_argument('--registry', default='out/data'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source'); p.add_argument('--auxiliary-registry', default='out/auxiliary-source')
    p.add_argument('--out', default='out/v6-auto-public')
    args = p.parse_args(argv); context(); plan = check_plan('prepare')
    verify_ci_sources(plan)
    if args.stage == 'guard':
        print('Prospective proof rules, successful fixtures, source artifacts and no-repeat guard passed; no corpus opened.')
        return 0
    report, encrypted_inputs = prepare(args, plan)
    transport.publish(report, 'qc'); transport.publish(encrypted_inputs, 'ai250-inputs-encrypted')
    print('Candidate label QC and blind-input encryption complete: zero model operations; held untouched.')
    return 0


if __name__ == '__main__':
    try: main()
    except Exception as error:
        # Corpus/library exception messages can contain source snippets/IDs.
        # Publish only type and public stack locations; never str(error).
        import traceback
        failure = {'schema': 'v6-auto-label-QC-failure-v1', 'provenance': provenance(),
            'error_type': type(error).__name__, 'frames': [{'file': Path(f.filename).name, 'line': f.lineno,
                'function': f.name} for f in traceback.extract_tb(error.__traceback__)],
            'all_pass': False, 'model_operations_performed': False, 'held_opened': False,
            'retry_authorized': False, 'source_exception_message_withheld': True}
        write_json(ROOT / 'out/v6-auto-failure/failure.json', failure)
        if os.environ.get('GITHUB_ACTIONS') == 'true': transport.publish(failure, 'failure')
        print('Automatic QC stopped; public type/stack-only failure report retained. No implicit retry.', file=sys.stderr)
        sys.exit(1)
