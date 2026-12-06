"""Authorized READ-ONLY diagnosis of existing failed QC preflight artifacts.

Only filenames, opaque ciphertext hashes/headers and the existing encrypted
trace are exported. No source packet is decrypted, no registry rebuilt, and no
fit/inference/quality/preflight is executed. Do not retry original preflight.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as t, qc_train_key_transport_v6 as keys
from tools.protocol_common import provenance, sha256, write_json

PLAN = 'data/v6_qc_preflight_diagnosis_plan.json'
WORKFLOW = '.github/workflows/v6-qc-preflight-diagnosis.yml'
TERMINAL = 'data/v6_qc_preflight_diagnosis_receipt.json'


def check_plan(*, root=ROOT):
    root = Path(root); p = t.strict_json(t.regular(root / PLAN).read_bytes())
    if (p.get('schema') != 'v6-QC-preflight-readonly-diagnosis-plan-v1'
            or p.get('source_failed_run') != 47564905803 or p.get('source_QC_run') != 47551713243
            or any(p.get(k) is not False for k in ('packet_decryption_authorized', 'preflight_execution_authorized',
                'model_operations_authorized', 'numerical_or_QC_rules_change_authorized', 'VAL_authorized', 'held_authorized'))):
        raise ValueError('read-only existing-artifact diagnosis scope required')
    for name, digest in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(t.regular(root / rel)) != digest:
            raise ValueError('read-only diagnosis source pin differs')
    return p


def guard():
    check_plan()
    if any((ROOT / p).exists() or (ROOT / p).is_symlink() for p in
           (TERMINAL, 'data/v6_qc_preflight_diagnosis_execution.json')):
        raise ValueError('read-only diagnosis already dispatched/closed')
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('read-only first-attempt manual CI required')
    for name in ('data/v6_qc_ablation_preflight_receipt.json', 'data/v6_auto_label_qc_receipt.json'):
        r = t.strict_json(t.regular(ROOT / name).read_bytes()); run = keys.api('actions/runs/' + str(r['run_id']))
        artifact = keys.api('actions/artifacts/' + str(r['artifact_id']))
        if (run['conclusion'] != r['conclusion'] or run['head_sha'] != r['head_sha'] or run['run_attempt'] != 1
                or run['status'] != 'completed' or artifact['expired'] or artifact['workflow_run']['id'] != r['run_id']
                or artifact['name'] != r['artifact_name'] or artifact['digest'] != r['artifact_digest_from_GitHub']):
            raise ValueError('exact failed/prepared source artifact metadata differs')
    history = keys.api('actions/workflows/v6-qc-preflight-diagnosis.yml/runs?event=workflow_dispatch&per_page=100')
    runs = [r for r in history['workflow_runs'] if r['head_branch'] == keys.BRANCH]
    if history['total_count'] > 100 or len(runs) != 1 or str(runs[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('one read-only diagnosis dispatch only')


def inventory(directory):
    directory = Path(directory)
    return [{'file': p.relative_to(directory).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha256(t.regular(p))}
            for p in sorted(directory.rglob('*')) if p.is_file()]


def collect(qc_directory, failure_directory, qc_receipt, failed_report):
    qc_directory, failure_directory = Path(qc_directory).absolute(), Path(failure_directory).absolute()
    roots = []
    for name in keys.NAMES:
        paths = list(qc_directory.rglob(name + '.encrypted.json'))
        if len(paths) != 1 or paths[0].parent.name != 'registry':
            raise ValueError('unique sealed TRAIN packet path required; no fallback selection')
        p = t.regular(paths[0]); expected = qc_receipt['registry_outputs'][name]
        if sha256(p) != expected['encrypted_file_sha256'] or p.stat().st_size != expected['bytes']:
            raise ValueError('existing TRAIN ciphertext identity differs')
        roots.append(p.parent.parent)
    if len(set(roots)) != 1:
        raise ValueError('all four TRAIN packets require the same actual artifact prefix')
    actual = roots[0]
    headers = keys.checked_headers(actual, qc_receipt)
    expected_chunk = failed_report['encrypted_numerical_evidence']['chunks']
    if len(expected_chunk) != 1:
        raise ValueError('only original one-chunk encrypted preflight trace expected')
    paths = list(failure_directory.rglob('chunk-0001.json'))
    if len(paths) != 1 or sha256(t.regular(paths[0])) != expected_chunk[0]['sha256']:
        raise ValueError('exact existing encrypted trace chunk required')
    chunk = t.strict_json(paths[0].read_bytes())
    return {'schema': 'v6-QC-preflight-readonly-diagnosis-v1',
        'QC_artifact_members': inventory(qc_directory), 'failure_artifact_members': inventory(failure_directory),
        'expected_reader_root_packet_present': (qc_directory / 'registry/train-qc.encrypted.json').is_file(),
        'actual_verified_QC_root_relative_to_download': actual.relative_to(qc_directory).as_posix(),
        'all_four_exact_TRAIN_ciphertexts_verified': True, 'TRAIN_headers': headers,
        'existing_failure_trace_ciphertext_chunk': chunk,
        'existing_failure_archive_sha256': failed_report['encrypted_numerical_evidence']['archive_sha256'],
        'existing_failure_archive_bytes': failed_report['encrypted_numerical_evidence']['archive_bytes'],
        'source_packet_decryption_performed': False, 'preflight_repeated': False,
        'model_operations_performed': False, 'quality_or_bootstrap_performed': False,
        'VAL_reference_opened': False, 'held_opened': False, 'all_pass': True}


def fetch(run_id, directory):
    run = keys.api('actions/runs/' + str(run_id))
    if run['path'] != WORKFLOW or run['run_attempt'] != 1:
        raise ValueError('first-attempt authorized diagnosis run required')
    found = []; page = 1
    while True:
        comments = keys.api(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            if c['user']['login'] != 'github-actions[bot]': continue
            d = keys.frame(c)
            if d and d.get('kind') == 'readonly-diagnosis' and str(d.get('run_id')) == str(run_id):
                if d['head_sha'] != run['head_sha'] or not 0 < d['bytes'] <= 100000:
                    raise ValueError('diagnostic frame source/dimensions differ')
                raw = t.unpack(t.un64(d['data']), d['bytes'])
                if t.sha(raw) != d['sha256']: raise ValueError('diagnostic aggregate SHA differs')
                value = t.strict_json(raw); t.no_plaintext(value)
                if value['provenance']['sha'] != run['head_sha'] or str(value['provenance']['run_id']) != str(run_id):
                    raise ValueError('diagnostic body provenance differs')
                found.append(raw)
        if len(comments) < 100: break
        page += 1
    if len(found) != 1: raise ValueError('one exact public diagnostic report required')
    out = Path(directory) / str(run_id); out.mkdir(parents=True, exist_ok=True)
    (out / 'diagnostic.json').write_bytes(found[0])
    write_json(out / '_verified-run.json', {'run': run,
        'jobs': keys.api('actions/runs/' + str(run_id) + '/jobs?per_page=100'),
        'artifacts': keys.api('actions/runs/' + str(run_id) + '/artifacts')})
    print('Fetched source-verified read-only layout/ciphertext diagnostic; no source labels.')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('guard', 'diagnose')); p.add_argument('--fetch', type=int)
    p.add_argument('--out', default='out/QC-readonly-diagnostic-public'); args = p.parse_args(argv)
    if args.fetch is not None: fetch(args.fetch, args.out); return 0
    guard()
    if args.mode == 'guard': return 0
    if args.mode != 'diagnose': p.error('explicit --mode or --fetch required')
    import xml.etree.ElementTree as ET
    cases = list(ET.parse('out/QC-readonly-diagnostic-public/unit.xml').getroot().iter('testcase'))
    if not cases or any(c.find(k) is not None for c in cases for k in ('failure', 'error', 'skipped')):
        raise ValueError('successful zero-skip authored read-only diagnostic tests required')
    qc = t.strict_json((ROOT / 'data/v6_auto_label_qc_receipt.json').read_bytes())
    failure = t.strict_json((ROOT / 'docs/reports/v6-qc-evidence/preflight-failure.json').read_bytes())
    report = collect('out/diagnostic-QC-source', 'out/diagnostic-failed-source', qc, failure)
    report.update(provenance=provenance(), plan_sha256=sha256(ROOT / PLAN),
                  source_failed_run=47564905803, source_QC_run=47551713243, authored_tests=len(cases))
    t.no_plaintext(report); path = Path(args.out) / 'diagnostic.json'; write_json(path, report)
    raw = path.read_bytes()
    keys.post({'kind': 'readonly-diagnosis', 'run_id': os.environ['GITHUB_RUN_ID'],
        'head_sha': os.environ['SPANVER_SOURCE_SHA'], 'bytes': len(raw), 'sha256': t.sha(raw),
        'data': t.b64(zlib.compress(raw, 9))})
    print('Read-only artifact root/ciphertext diagnosis complete; no decryption or preflight/model operations.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
