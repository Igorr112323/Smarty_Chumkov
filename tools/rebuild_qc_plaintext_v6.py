"""Deterministic TRAIN-registry provenance replay, exact original plaintext SHA.

Does not call closed QCprepare, raw mixed-role sources, any paired VAL loader,
an estimator, metrics or policy search. All four exact original byte contracts
must match; a mismatch is a terminal report, never a substituted source.
"""
import argparse
from collections import Counter
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as j, label_qc_auto_v6 as qc, qc_plain_evidence_v6 as evidence
from tools.data_quality import inspect_strict, reconcile_positive_annotations, repair_text_and_union
from tools.protocol_common import provenance, sha256, write_json

PLAN = 'data/v6_qc_plaintext_plan.json'
AUTHORITY = 'data/v6_plaintext_curator_authorization.json'
FIXTURES = 'data/v6_qc_plaintext_fixtures_receipt.json'
EXECUTION = 'data/v6_qc_plaintext_rebuild_execution.json'
RECEIPT = 'data/v6_qc_plaintext_rebuild_receipt.json'
NAMES = ('train-qc', 'gold-qc', 'authored6000-qc', 'filtered800-qc')
C1U = 'C1U_v4_exact_text_union_intersections'
P1 = 'P1_union_complementary_positive_annotations_exact_input'
RAW_SOURCE_DATASETS = {'gold_v3', 'mfava_train_v3', 'ru_clause_gen_v19'}
FROZEN = {'data/v6_qc_ablation_plan.json': '976e7f74259b1983d218d5e9de8518df18e24ceacfc7deff146b24630e9cc276',
          'data/v6_qc_target_completion_plan.json': 'b6df5bd71b43bbf7988287b0f156b4f169d8973a0cae614e4b851c6a4ca35d13'}


def check_plan(*, execute=False, root=ROOT):
    root = Path(root); p = j.strict_json(j.regular(root / PLAN).read_bytes())
    a = j.strict_json(j.regular(root / AUTHORITY).read_bytes())
    if (a.get('authority') != 'curator_cancel_TRAIN_QC_transport_and_finish_V6'
            or a.get('encrypted_transport_requirement_cancelled_for_TRAIN_packets_and_QC_evidence') is not True
            or a.get('deterministic_TRAIN_registry_packet_replay_authorized') is not True
            or a.get('any_SHA_mismatch_requires_STOP_and_report_without_source_substitution') is not True
            or p.get('schema') != 'v6-QC-plaintext-replay-plan-v1' or p.get('packet_names') != list(NAMES)
            or p.get('rebuild_dispatches') != 1 or p.get('numerical_rule_changes_authorized') is not False
            or p.get('VAL_or_held_read_authorized') is not False or p.get('SELECT_repeat_authorized') is not False
            or any(p.get('files_sha256', {}).get(n) != h for n, h in FROZEN.items())):
        raise ValueError('explicit curator plaintext/exact-SHA-only replay authority required')
    required = {'tools/rebuild_qc_plaintext_v6.py', 'tools/qc_plain_evidence_v6.py',
                'tests/test_qc_plaintext_rebuild_v6.py', evidence.WORKFLOW, AUTHORITY,
                'tools/data_quality.py', 'tools/label_qc_auto_v6.py', 'data/v6_auto_label_qc_receipt.json',
                'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json', *FROZEN}
    if not required <= set(p.get('files_sha256', {})): raise ValueError('complete plaintext source/rule/test pins required')
    from tools.audit_qc_transport_feasibility_v6 import verify_pins, frozen_source_pins
    verify_pins(p['files_sha256'], root=root); frozen_source_pins(root=root)
    if execute:
        if any((root / n).exists() or (root / n).is_symlink() for n in (EXECUTION, RECEIPT)):
            raise ValueError('plaintext replay already dispatched/terminal; no implicit retry after mismatch/failure')
        r = j.strict_json(j.regular(root / FIXTURES).read_bytes())
        rel = Path(r['report_path'])
        if rel.is_absolute() or '..' in rel.parts or not rel.as_posix().startswith('docs/reports/v6-qc-evidence/'):
            raise ValueError('contained authored receipt required')
        body = j.strict_json(j.regular(root / rel).read_bytes())
        if (r['conclusion'] != 'success' or r['run_attempt'] != 1 or r['event'] not in {'push', 'workflow_dispatch'}
                or r['plan_sha256'] != sha256(root / PLAN) or r['tests'] < 1
                or any(r[k] != 0 for k in ('failures', 'errors', 'skipped')) or r['corpus_opened'] is not False
                or sha256(root / rel) != r['report_sha256'] or body['all_pass'] is not True
                or body['provenance']['sha'] != r['head_sha'] or int(body['provenance']['run_id']) != r['run_id']):
            raise ValueError('same-source/plan successful authored plaintext fixtures required')
    return p


def diff_paths(a, b, path=''):
    if type(a) is not type(b): return [path or '/']
    if isinstance(a, dict):
        result = []
        for key in sorted(set(a) | set(b)):
            where = path + '/' + str(key)
            if key not in a or key not in b: result.append(where)
            else: result.extend(diff_paths(a[key], b[key], where))
        return result
    if isinstance(a, list):
        if len(a) != len(b): return [path + '/length']
        return [p for i, (x, y) in enumerate(zip(a, b)) for p in diff_paths(x, y, path + '/' + str(i))]
    return [] if a == b else [path or '/']


def restore_source_annotations(rows):
    """Invert only recorded C1U/P1 evidence; re-run the pinned forward pipeline.

    Never recover supplied annotation text from an answer slice. No dropped P1
    observation is guessed. Exact full-row roundtrip is necessary, and the four
    original payload SHA gates remain independently mandatory afterward.
    """
    if not rows or any(r.get('split') != 'train' for r in rows): raise ValueError('TRAIN-only registry replay required')
    ids = {r['pair_id'] for r in rows}
    if len(ids) != len(rows): raise ValueError('unique original TRAIN identities required')
    restored, ledger, missing = [], [], set()
    for original in rows:
        row = copy.deepcopy(original); reconciliation = row.pop('annotation_reconciliation', None)
        supplied = row['spans']; p1 = False
        if reconciliation is not None:
            if (set(reconciliation) != {'rule', 'source_pair_ids', 'original_observation_spans'}
                    or reconciliation['rule'] != P1 or not isinstance(reconciliation['original_observation_spans'], list)):
                raise ValueError('unknown P1 provenance cannot be reconstructed by guessing')
            missing.update(set(reconciliation['source_pair_ids']) - ids)
            supplied = reconciliation['original_observation_spans']; p1 = True
        spans, groups = [], 0
        for span in supplied:
            if span.get('repair') == C1U:
                source = span.get('source_spans')
                if not isinstance(source, list) or not source or any(not isinstance(s, dict) for s in source):
                    raise ValueError('missing recorded pre-C1U supplied annotations; no slice-based reconstruction')
                spans.extend(copy.deepcopy(source)); groups += 1
            else: spans.append(copy.deepcopy(span))
        row.update(spans=spans, clean=not spans); restored.append(row)
        if p1 or groups:
            ledger.append({'pair_id': row['pair_id'], 'rule': 'recorded_P1_observation_then_recorded_C1U_source_group',
                'recorded_C1U_groups_restored': groups, 'recorded_P1_observation_restored': p1,
                'before': copy.deepcopy(original['spans']), 'restored_supplied_annotations': copy.deepcopy(spans),
                'reason': 'restore independent pipeline annotation/provenance, never infer from normalized answer slices'})
    baseline = normalize(restored)
    mismatches = [{'pair_id': a['pair_id'], 'different_paths': diff_paths(a, b)}
                  for a, b in zip(rows, baseline) if j.canonical(a) != j.canonical(b)]
    proof = {'full_TRAIN_row_roundtrip_equal': not mismatches and not missing,
        'registry_order_preserved': [r['pair_id'] for r in rows] == [r['pair_id'] for r in baseline],
        'recorded_C1U_groups_restored': sum(e['recorded_C1U_groups_restored'] for e in ledger),
        'recorded_P1_observations_restored': sum(e['recorded_P1_observation_restored'] for e in ledger),
        'rows_with_provenance_restored': len(ledger), 'missing_recorded_P1_observations': len(missing),
        'baseline_full_row_mismatches': len(mismatches),
        'baseline_expected_canonical_sha256': j.sha(j.canonical(rows)),
        'baseline_actual_canonical_sha256': j.sha(j.canonical(baseline)),
        'answer_slice_used_as_independent_annotation': False}
    return restored, baseline, proof, {'restoration_ledger': ledger, 'baseline_mismatches': mismatches,
                                      'missing_P1_source_pair_ids': sorted(missing)}


def normalize(rows):
    return reconcile_positive_annotations([repair_text_and_union(r) for r in rows])


def derive_datasets(front, prepared):
    before, baseline, proof, ledger = restore_source_annotations(front['train.jsonl'])
    corrected, source_edits, unresolved = [], [], []
    for row in before:
        if row.get('source_dataset') in RAW_SOURCE_DATASETS:
            own, edits, queue = qc.repair_supplied(row)
            source_edits.extend(edits); unresolved.extend(queue)
        else: own = copy.deepcopy(row)
        corrected.append(own)
    train = normalize(corrected)
    synthetic, changes = [], []
    for row in front['synthetic6000.jsonl']:
        own, edits = qc.repair_controlled(row); synthetic.append(own); changes.extend(edits)
    index = {r['pair_id']: r for r in synthetic}
    filtered = [index[r['pair_id']] for r in prepared['filtered800.jsonl']]
    datasets = {'train-qc': train, 'gold-qc': [r for r in train if r['source_dataset'] in {'gold_v3', 'mfava_train_v3'}],
                'authored6000-qc': synthetic, 'filtered800-qc': filtered}
    ledger.update(source_edits=source_edits, unresolved_TRAIN_UNCHANGED=unresolved, generator_edits=changes,
                  normalized_TRAIN_differences=[{'pair_id': a['pair_id'], 'different_paths': diff_paths(a, b),
                      'before': copy.deepcopy(a['spans']), 'after': copy.deepcopy(b['spans']),
                      'reason': 'original proof-only source rule before unchanged C1U/P1 replay'}
                      for a, b in zip(front['train.jsonl'], train) if j.canonical(a) != j.canonical(b)])
    proof.update(source_repair_rule_counts=dict(Counter(c for e in source_edits for c in e['reason_codes'])),
                 generator_changed_pairs=len(changes), unresolved_TRAIN_reason_counts=dict(Counter(e['reason'] for e in unresolved)),
                 normalized_TRAIN_changed_pairs=len(ledger['normalized_TRAIN_differences']))
    return datasets, proof, ledger


def original_contracts(*, root=ROOT):
    root = Path(root)
    receipt = j.strict_json(j.regular(root / 'data/v6_auto_label_qc_receipt.json').read_bytes())
    headers = j.strict_json(j.regular(root / 'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json').read_bytes())['TRAIN_headers']
    if set(headers) != set(NAMES): raise ValueError('exact original four TRAIN contracts required')
    result = {}
    for name in NAMES:
        entry, header = receipt['registry_outputs'][name], headers[name]
        if (entry['file'] != 'registry/' + name + '.encrypted.json'
                or entry['payload_sha256'] != header['header']['plaintext_sha256']
                or entry['encrypted_file_sha256'] != header['encrypted_file_sha256']):
            raise ValueError('original plaintext/ciphertext receipt contract differs')
        result[name] = {'sha256': entry['payload_sha256'], 'bytes': header['header']['plaintext_bytes'],
                        'pairs': entry['pairs'], 'spans': entry['span_count']}
    return result


def archive_original_ciphertexts(source, target, *, root=ROOT):
    """Copy the original approved artifact unchanged; never decrypt any role."""
    source, target, root = Path(source), Path(target), Path(root)
    receipt = j.strict_json(j.regular(root / 'data/v6_auto_label_qc_receipt.json').read_bytes())
    expected = {v['file']: v['encrypted_file_sha256'] for v in receipt['registry_outputs'].values()}
    ledger = receipt['private_before_after_reason_ledger']
    expected[ledger['file']] = ledger['encrypted_file_sha256']
    for name, digest in expected.items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(j.regular(source / rel)) != digest:
            raise ValueError('historical original encrypted blob differs: ' + name)
    if j.canonical(j.strict_json(j.regular(source / 'qc.json').read_bytes())) != j.regular(
            root / receipt['report_path']).read_bytes():
        raise ValueError('historical original QC aggregate differs')
    if not (source / 'ai250-inputs-encrypted.json').is_file():
        raise ValueError('preserve original blind-input encrypted blob, without opening plaintext')
    target.mkdir(parents=True, exist_ok=False)
    manifest = {}
    for path in sorted(source.rglob('*')):
        if path.is_symlink(): raise ValueError('historical archive cannot follow linked input')
        if path.is_dir(): continue
        rel = path.relative_to(source)
        destination = target / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(j.regular(path), destination)
        if sha256(path) != sha256(destination): raise ValueError('historical byte copy differs')
        manifest[rel.as_posix()] = {'sha256': sha256(destination), 'bytes': destination.stat().st_size}
    value = {'schema': 'v6-original-QC-artifact-unchanged-archive-v1',
             'original_run_id': receipt['run_id'], 'original_artifact_id': receipt['artifact_id'],
             'original_artifact_digest': receipt['artifact_digest_from_GitHub'],
             'copied_files': manifest, 'all_six_registered_encrypted_blobs_exact': True,
             'original_blind_input_ciphertext_preserved': True, 'any_decryption_performed': False,
             'historical_FAILs': [47564905803, 47568258964],
             'historical_FAILs_overwritten_or_repeated': False}
    write_json(target / '_unchanged-copy-manifest.json', value)
    return value


def check_payloads(datasets, contracts):
    if set(datasets) != set(NAMES) or set(contracts) != set(NAMES): raise ValueError('exact four TRAIN payloads only')
    result = {}
    for name in NAMES:
        rows = datasets[name]
        if not rows or any(r.get('split') != 'train' for r in rows): raise ValueError('no VAL/held/AI rows in replay')
        payload = {'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': name, 'items': rows}
        raw = j.canonical(payload); expected = contracts[name]
        actual = {'sha256': j.sha(raw), 'bytes': len(raw), 'pairs': len(rows), 'spans': sum(len(r['spans']) for r in rows)}
        result[name] = {'expected': expected, 'actual': actual,
                        'entire_canonical_payload_matches': actual == expected,
                        'structural_QC_pass': inspect_strict(rows)['ok']}
    return result


def verify_sources():
    plan = j.strict_json((ROOT / 'data/v6_auto_label_qc_plan.json').read_bytes()); checked = []
    for name in ('data/v6_auto_label_qc_receipt.json', 'data/levers_v6_registry_approval.json',
                 'data/v6_next_preparation_approval.json', FIXTURES):
        r = j.strict_json(j.regular(ROOT / name).read_bytes()); run = j.gh('actions/runs/' + str(r['run_id']))
        z = j.gh('actions/artifacts/' + str(r['artifact_id']))
        digest = r.get('artifact_digest_from_GitHub') or plan['source_artifact_digests'].get(str(r['artifact_id']))
        if (run['id'] != r['run_id'] or run['status'] != 'completed' or run['conclusion'] != r['conclusion'] or run['run_attempt'] != 1
                or run['head_sha'] != r['head_sha'] or run['event'] != r['event'] or not digest
                or z['id'] != r['artifact_id'] or z['expired'] or z['workflow_run']['id'] != r['run_id']
                or z['workflow_run']['head_sha'] != r['head_sha']
                or z['name'] != r['artifact_name'] or z['digest'] != digest):
            raise ValueError('exact approved registry/history/authored source metadata differs')
        checked.append({'run_id': run['id'], 'artifact_id': z['id'], 'artifact_name': z['name'], 'digest': z['digest']})
    current = j.gh('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    history = j.gh('actions/workflows/v6-qc-plaintext.yml/runs?event=workflow_dispatch&per_page=100')
    relevant = [r for r in history['workflow_runs'] if r['head_branch'] == evidence.BRANCH and r['display_title'] == 'V6 QC plaintext / rebuild']
    if (history['total_count'] > 100 or len(relevant) != 1 or str(relevant[0]['id']) != os.environ['GITHUB_RUN_ID']
            or current['path'] != evidence.WORKFLOW or current['head_sha'] != os.environ['SPANVER_SOURCE_SHA']
            or str(current['id']) != os.environ['GITHUB_RUN_ID'] or current['event'] != 'workflow_dispatch'
            or current['repository']['full_name'] != j.REPO
            or current['run_attempt'] != 1 or current['head_branch'] != evidence.BRANCH):
        raise ValueError('one exact first-attempt source-bound TRAIN replay dispatch required')
    from tools.audit_qc_transport_feasibility_v6 import histories
    histories()  # Preserved two failures, no old-entrypoint numerical study/target preflight.
    return checked


def run_rebuild(args):
    from tools.contract40_completion_inputs_v6 import front_train
    from tools.registry_v6_next import load as load_prepared
    directory, public = Path(args.out), Path(args.public_out)
    directory.mkdir(parents=True, exist_ok=False); public.mkdir(parents=True, exist_ok=False)
    result, code = None, 1
    try:
        history = archive_original_ciphertexts(args.historical_source, args.history_out)
        front = front_train(args.front_registry)
        prepared, approval = load_prepared(args.prepared_registry, front)
        datasets, proof, ledger = derive_datasets(front, prepared)
        checks = check_payloads(datasets, original_contracts())
        for name in NAMES:
            payload = {'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': name, 'items': datasets[name]}
            path = directory / 'registry' / (name + '.json'); path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f: f.write(j.canonical(payload))
        write_json(directory / 'provenance-before-after-reason.json', ledger)
        passed = proof['full_TRAIN_row_roundtrip_equal'] and all(
            v['entire_canonical_payload_matches'] and v['structural_QC_pass'] for v in checks.values())
        result = {'schema': 'v6-QC-plaintext-rebuild-v1', 'provenance': provenance(), 'all_pass': passed,
            'plan_sha256': sha256(ROOT / PLAN), 'curator_authority_sha256': sha256(ROOT / AUTHORITY),
            'original_payload_contracts': checks, 'provenance_replay': proof,
            'historical_original_artifact_archive': history,
            'source_lock': {'front_manifest_sha256': j.strict_json((ROOT / 'data/levers_v6_registry_approval.json').read_bytes())['manifest_sha256'],
                            'prepared_manifest_sha256': approval['manifest_sha256']},
            'candidate_plaintext_packets_directory': 'registry',
            'plaintext_provenance_ledger_sha256': sha256(directory / 'provenance-before-after-reason.json'),
            'mismatched_payload_names': [n for n, v in checks.items() if not v['entire_canonical_payload_matches']],
            'source_admitted_for_next_no_fit_preflight': passed,
            'ordinary_TRAIN_files_and_raw_evidence_authorized': True,
            'closed_QCprepare_repeated': False, 'source_substitution_performed': False,
            'VAL_reference_or_cache_payload_opened': False, 'held_opened': False,
            'model_fits_or_inference_performed': False, 'metrics_or_bootstrap_performed': False,
            'no_fit_preflight_performed': False, 'silver_or_stacking_performed': False,
            'warning': 'Complete canonical JSON bytes, metadata and order must match all four old SHA contracts. Candidate files on a FAIL are diagnostic only and cannot be admitted. Source-rule/provenance counts are not QC quality gains.'}
        code = 0 if passed else 1
    except Exception as error:
        (directory / 'failure-trace.txt').write_text(traceback.format_exc())
        result = {'schema': 'v6-QC-plaintext-rebuild-failure-v1', 'provenance': provenance(),
            'plan_sha256': sha256(ROOT / PLAN), 'all_pass': False, 'error_type': type(error).__name__,
            'error': str(error)[:1200], 'source_admitted_for_next_no_fit_preflight': False,
            'source_substitution_performed': False, 'model_fits_or_inference_performed': False,
            'metrics_or_bootstrap_performed': False, 'VAL_reference_or_cache_payload_opened': False, 'held_opened': False,
            'closed_QCprepare_repeated': False, 'no_fit_preflight_performed': False}
    result['retry_authorized'] = False
    write_json(directory / 'manifest.json', result)
    write_json(public / 'rebuild.json', result); evidence.publish('rebuild', result)
    print('Exact TRAIN plaintext replay', 'SUCCESS' if code == 0 else 'FAIL: STOP, no substitution or next stage', flush=True)
    return code


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--guard', action='store_true')
    p.add_argument('--fixtures', action='store_true'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source')
    p.add_argument('--historical-source', default='out/qc-original/v6-auto-public')
    p.add_argument('--history-out', default='out/qc-original-archive')
    p.add_argument('--out', default='out/qc-plaintext-packets')
    p.add_argument('--public-out', default='out/v6-qc-plain-public'); a = p.parse_args(argv)
    if a.guard:
        check_plan(execute=not a.fixtures)
        if not a.fixtures: context(); verify_sources()
        print('Curator cancellation/exact-source/SHA/no-repeat guards passed; no datasets opened.'); return 0
    context(); check_plan(execute=True); verify_sources()
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens()
    return run_rebuild(a)


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('GITHUB_REPOSITORY') != j.REPO
            or os.environ.get('GITHUB_REF') != 'refs/heads/' + evidence.BRANCH or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('first-attempt branch manual TRAIN-only CI required, no local source replay or held context')


if __name__ == '__main__': raise SystemExit(main())
