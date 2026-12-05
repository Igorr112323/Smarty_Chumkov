"""Read-only export of the already saved encrypted trace of47568258964.

No TRAIN packet download/decryption, source reconstruction, preflight or model
operation. This is NOT another completion attempt and cannot authorize one.
"""
import argparse
import os
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as t, qc_train_key_transport_v6 as k
from tools.protocol_common import provenance, sha256, write_json

PLAN = 'data/v6_qc_completion_failure_trace_plan.json'
RECEIPT = 'data/v6_qc_ablation_preflight_completion_receipt.json'
REPORT = 'docs/reports/v6-qc-evidence/preflight-path-completion-failure.json'
WORKFLOW = '.github/workflows/v6-qc-completion-failure-trace.yml'


def check_plan():
    p = t.strict_json(t.regular(ROOT / PLAN).read_bytes())
    if (p.get('schema') != 'v6-QC-completion-readonly-failure-trace-plan-v1' or p.get('source_failed_run') != 47568258964
            or any(p.get(f) is not False for f in ('source_packet_access_authorized', 'trace_decryption_in_CI_authorized',
                'preflight_or_model_execution_authorized', 'numerical_changes_authorized', 'VAL_or_held_authorized'))):
        raise ValueError('only existing encrypted error trace, not source or execution, authorized')
    for name, digest in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(t.regular(ROOT / rel)) != digest:
            raise ValueError('read-only trace source pin differs')
    return p


def guard():
    check_plan()
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'push'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1'):
        raise ValueError('first-attempt source-pinned read-only trace CI required')
    r = t.strict_json(t.regular(ROOT / RECEIPT).read_bytes())
    run, artifact = k.api('actions/runs/' + str(r['run_id'])), k.api('actions/artifacts/' + str(r['artifact_id']))
    if (run['id'] != 47568258964 or run['conclusion'] != 'failure' or run['status'] != 'completed'
            or run['head_sha'] != r['head_sha'] or run['run_attempt'] != 1
            or run['path'] != '.github/workflows/v6-qc-preflight-completion.yml'
            or artifact['expired'] or artifact['workflow_run']['id'] != r['run_id']
            or artifact['name'] != r['artifact_name'] or artifact['digest'] != r['artifact_digest_from_GitHub']):
        raise ValueError('exact failed completion artifact identity required')


def collect(directory, failure):
    entries = failure['encrypted_numerical_evidence']['chunks']
    if len(entries) != 1 or entries[0]['file'] != 'encrypted-numerical/chunk-0001.json':
        raise ValueError('only exact original single encrypted error trace permitted')
    paths = list(Path(directory).rglob('chunk-0001.json'))
    if len(paths) != 1 or sha256(t.regular(paths[0])) != entries[0]['sha256']:
        raise ValueError('unique unchanged original encrypted trace chunk required')
    packet = t.strict_json(paths[0].read_bytes())
    if (set(packet) != {'header', 'ciphertext'} or set(packet['header']) != t.HEADER_FIELDS
            or packet['header']['schema'] != t.SCHEMA
            or packet['header']['public_key_sha256'] != sha256(ROOT / 'data/v6_auto_transport.pub.pem')):
        raise ValueError('registered encrypted-only error trace envelope required')
    return {'schema': 'v6-QC-completion-readonly-error-ciphertext-v1', 'all_pass': True,
        'source_failed_completion_run': 47568258964, 'original_failed_preflight_run': 47564905803,
        'source_ciphertext_sha256': entries[0]['sha256'], 'encrypted_error_trace_chunk': packet,
        'archive_sha256': failure['encrypted_numerical_evidence']['archive_sha256'],
        'archive_bytes': failure['encrypted_numerical_evidence']['archive_bytes'],
        'source_packets_downloaded_or_opened': False, 'trace_decrypted_in_CI': False,
        'preflight_or_model_execution_performed': False, 'numerical_changes_performed': False,
        'VAL_or_held_opened': False, 'additional_preflight_authorized': False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--guard', action='store_true')
    args = p.parse_args(argv); guard()
    if args.guard: return 0
    import xml.etree.ElementTree as ET
    tests = list(ET.parse('out/QC-completion-trace-public/unit.xml').getroot().iter('testcase'))
    if not tests or any(c.find(s) is not None for c in tests for s in ('failure', 'error', 'skipped')):
        raise ValueError('zero-skip authored error-export regressions required')
    failure = t.strict_json(t.regular(ROOT / REPORT).read_bytes())
    value = collect('out/QC-completion-existing-failure', failure)
    value.update(provenance=provenance(), plan_sha256=sha256(ROOT / PLAN), authored_tests=len(tests))
    t.no_plaintext(value); write_json('out/QC-completion-trace-public/error-ciphertext.json', value)
    raw = t.canonical(value)
    k.post({'kind': 'completion-failure-trace-ciphertext', 'run_id': os.environ['GITHUB_RUN_ID'],
        'head_sha': os.environ['SPANVER_SOURCE_SHA'], 'bytes': len(raw), 'sha256': t.sha(raw),
        'data': t.b64(zlib.compress(raw, 9))})
    print('Exported only existing encrypted error trace; no source packet or numerical/preflight operation.')
    return 0


if __name__ == '__main__': raise SystemExit(main())
