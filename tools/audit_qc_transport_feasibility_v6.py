"""Read-only public metadata/source audit; NOT a key or packet recovery runner.

No dataset, private key, cryptography, reconstruction, QCprepare, preflight,
model or annotation operation. Evidence publication is the only network write.
This script cannot authorize recovery or protected storage provisioning.
"""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as t
from tools.protocol_common import provenance, sha256, write_json

PLAN = 'data/v6_qc_transport_feasibility_plan.json'
WORKFLOW = '.github/workflows/v6-qc-transport-feasibility.yml'
BRANCH = 'arena/a09b0669-smarty-chumkov'
JOB = 'authored-metadata-only-no-keys-or-source-payloads'
ARTIFACT = 'v6-QC-transport-feasibility-public-metadata'
OUT = 'out/QC-transport-feasibility'
MARKER = '<!--v6-QC-transport-feasibility-only-v1-->'
NAMES = ('train-qc', 'gold-qc', 'authored6000-qc', 'filtered800-qc')
FROZEN = {'data/v6_qc_ablation_plan.json': '976e7f74259b1983d218d5e9de8518df18e24ceacfc7deff146b24630e9cc276',
          'data/v6_qc_preflight_completion_plan.json': '28aa00de42f9eda4bba174c203a95a7c516ecc3cac3b39b78edcc92a44bfa591',
          'data/v6_qc_target_completion_plan.json': 'b6df5bd71b43bbf7988287b0f156b4f169d8973a0cae614e4b851c6a4ca35d13'}
FORBIDDEN = ('key_generation_authorized', 'key_or_secret_write_authorized', 'packet_reconstruction_authorized',
             'source_data_read_authorized', 'QCprepare_repeat_authorized', 'preflight_or_model_execution_authorized',
             'VAL_or_held_access_authorized', 'AI_annotation_or_admission_authorized')
REQUIRED = {'tools/audit_qc_transport_feasibility_v6.py', 'tests/test_qc_transport_feasibility_v6.py', WORKFLOW,
            'docs/protocol/v6-qc-transport-recovery-proposal.md',
            'data/v6_qc_transport_session_access_probe.json', 'data/v6_qc_target_completion_transport_blocker.json',
            'data/v6_auto_label_qc_receipt.json', 'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json',
            *FROZEN}


def verify_pins(pins, *, root=ROOT):
    root = Path(root)
    for name, digest in pins.items():
        rel = Path(name)
        if (rel.is_absolute() or '..' in rel.parts or not rel.parts
                or rel.parts[0] in {'Dataset', 'artifacts', 'out', '.private'}
                or not t.valid_sha(digest) or sha256(t.regular(root / rel)) != digest):
            raise ValueError('feasibility public source pin differs: ' + name)


def check_plan(*, root=ROOT):
    root = Path(root); p = t.strict_json(t.regular(root / PLAN).read_bytes())
    if (p.get('schema') != 'v6-QC-transport-feasibility-only-plan-v1'
            or p.get('authority') != 'authorize_transport_recovery_feasibility_plan'
            or any(p.get(f) is not False for f in FORBIDDEN)
            or p.get('audit_workflow') != WORKFLOW or p.get('TRAIN_packet_allowlist') != list(NAMES)
            or p.get('execution_protocol_status') != 'proposal_only_NOT_approved'
            or not REQUIRED <= set(p.get('files_sha256', {}))
            or any(p['files_sha256'].get(n) != h for n, h in FROZEN.items())):
        raise ValueError('feasibility-only authority; no key, source, secret write or execution allowed')
    verify_pins(p['files_sha256'], root=root)
    return p


def frozen_source_pins(*, root=ROOT):
    verify_pins(FROZEN, root=root)
    for name in FROZEN:
        p = t.strict_json(t.regular(Path(root) / name).read_bytes())
        verify_pins(p['files_sha256'], root=root)
    return {'all_three_existing_QC_registrations_and_their_source_pins_exact': True,
            'any_original_plan_or_source_replaced': False}


def packet_contracts(*, root=ROOT):
    root = Path(root)
    r = t.strict_json(t.regular(root / 'data/v6_auto_label_qc_receipt.json').read_bytes())
    d = t.strict_json(t.regular(root / 'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json').read_bytes())
    if set(d['TRAIN_headers']) != set(NAMES): raise ValueError('only exact four original TRAIN header contracts')
    result = {}
    for name in NAMES:
        entry, original = r['registry_outputs'][name], d['TRAIN_headers'][name]
        h = original['header']
        if (entry['file'] != 'registry/' + name + '.encrypted.json'
                or not t.valid_sha(entry['payload_sha256']) or type(h['plaintext_bytes']) is not int
                or not 0 < h['plaintext_bytes'] <= t.MAX_BYTES
                or h['plaintext_sha256'] != entry['payload_sha256']
                or original['encrypted_file_sha256'] != entry['encrypted_file_sha256']
                or h['public_key_sha256'] != sha256(root / 'data/v6_auto_transport.pub.pem')):
            raise ValueError('original packet SHA/header/provenance contract differs')
        result[name] = {'dataset_name': name, 'canonical_payload_sha256': entry['payload_sha256'],
            'canonical_payload_bytes': h['plaintext_bytes'], 'original_ciphertext_sha256': entry['encrypted_file_sha256'],
            'registered_TRAIN_pairs': entry['pairs'], 'schema': 'v6-auto-QC-candidate-dataset-v1',
            'identity_condition': 'entire canonical JSON payload including all metadata/order, not counts alone',
            'reconstructed_in_this_audit': False, 'future_byte_equivalence_proven': False}
    return result


def function(path, name):
    module = ast.parse(t.regular(path).read_text())
    return next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == name)


def source_constraints(*, root=ROOT):
    root = Path(root)
    path = root / 'tools/run_auto_label_qc_v6.py'; prepare = function(path, 'prepare')
    called = {n.func.id if isinstance(n.func, ast.Name) else n.func.attr for n in ast.walk(prepare)
              if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))}
    constants = {n.value for n in ast.walk(prepare) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    quality = root / 'tools/data_quality.py'
    provenance_fields = {n.value for name in ('repair_text_and_union', 'reconcile_positive_annotations')
                         for n in ast.walk(function(quality, name))
                         if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    seal_path = root / 'tools/run_qc_ablation_v6.py'; seal = function(seal_path, 'seal_private')
    seal_constants = {n.value for n in ast.walk(seal) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    if (not {'load_registry', 'check_blind_sources', 'prepare_development', 'audit_microclaims'} <= called
            or 'val-qc' not in constants or 'data/v6_auto_transport.pub.pem' not in seal_constants
            or not {'source_spans', 'original_observation_spans'} <= provenance_fields):
        raise ValueError('registered closed source/dependency scope differs')
    return {'closed_QC_prepare_reuse_allowed': False,
        'closed_QC_prepare_has_paired_TRAIN_VAL_and_AI_dependencies': True,
        'closed_prepare_entrypoint': {'file': path.relative_to(root).as_posix(), 'line': prepare.lineno,
            'source_sha256': sha256(path)},
        'old_preparation_is_not_a_TRAIN_only_recovery_adapter': True,
        'TRAIN_provenance_field_implementation_present': ['original_observation_spans', 'source_spans'],
        'TRAIN_provenance_coverage_for_all_nine_R1_events_measured': False,
        'lossless_original_annotation_recovery_proven': False,
        'provenance_retention_source_sha256': sha256(quality),
        'existing_TRAIN_only_reader': 'tools/contract40_completion_inputs_v6.py:front_train; immutable source, not invoked here',
        'old_numeric_archive_sealer_depends_on_missing_original_key_identity': True,
        'old_numeric_archive_sealer_source_sha256': sha256(seal_path),
        'no_old_public_key_or_pinned_source_replaced': True}


def metadata_probe(endpoint, projection):
    """GH metadata only. Never request secret values, contents or ZIPs."""
    allowed = {'repos/' + t.REPO: '{private,visibility,permissions}',
               'repos/' + t.REPO + '/environments': '{total_count}',
               'repos/' + t.REPO + '/actions/secrets/public-key': '{key_id,public_key_available:(.key!=null)}'}
    if allowed.get(endpoint) != projection: raise ValueError('allowlisted read-only metadata projections only')
    p = subprocess.run(['gh', 'api', endpoint, '--jq', projection], capture_output=True, text=True)
    try: value = t.strict_json(p.stdout)
    except ValueError: value = {}
    match = re.search(r'HTTP (\d+)', p.stderr)
    status = int(match.group(1)) if match else 200 if p.returncode == 0 else None
    if p.returncode:
        message = value.get('message') if isinstance(value, dict) else None
        value = {'message': 'Resource not accessible by integration'
                 if status == 403 and message == 'Resource not accessible by integration'
                 else 'metadata request failed; no permissions inferred'}
    return {'endpoint': endpoint, 'http_status': status, 'returncode': p.returncode,
            'metadata': value, 'read_only': True, 'secret_value_requested': False}


def source_artifacts(*, root=ROOT):
    root = Path(root); result = []
    qc_plan = t.strict_json(t.regular(root / 'data/v6_auto_label_qc_plan.json').read_bytes())
    for name in ('data/v6_auto_label_qc_receipt.json', 'data/levers_v6_registry_approval.json',
                 'data/v6_next_preparation_approval.json', 'data/v6_qc_ablation_target_fixtures_receipt.json'):
        r = t.strict_json(t.regular(root / name).read_bytes())
        run = t.gh('actions/runs/' + str(r['run_id']))
        artifact = t.gh('actions/artifacts/' + str(r['artifact_id']))
        expected = r.get('artifact_digest_from_GitHub') or qc_plan['source_artifact_digests'].get(str(r['artifact_id']))
        if (not expected or run['status'] != 'completed' or run['conclusion'] != r['conclusion']
                or run['head_sha'] != r['head_sha'] or run['run_attempt'] != 1 or run['event'] != r['event']
                or artifact['expired'] or artifact['workflow_run']['id'] != r['run_id']
                or artifact['workflow_run']['head_sha'] != r['head_sha']
                or artifact['name'] != r['artifact_name'] or artifact['digest'] != expected):
            raise ValueError('exact retained source/fixture artifact metadata differs')
        result.append({'receipt': name, 'run_id': r['run_id'], 'head_sha': run['head_sha'], 'artifact_id': artifact['id'],
            'artifact_name': artifact['name'], 'digest': artifact['digest'], 'expired': artifact['expired'],
            'expires_at': artifact['expires_at'], 'artifact_downloaded_or_parsed': False})
    return result


def histories():
    result = {}
    for name, preflight_id in [('v6-qc-ablation.yml', 47564905803),
                               ('v6-qc-preflight-completion.yml', 47568258964),
                               ('v6-qc-target-completion.yml', None)]:
        history = t.gh('actions/workflows/' + name + '/runs?event=workflow_dispatch&per_page=100')
        if history['total_count'] > 100: raise ValueError('history requires explicit extended audit')
        runs = [r for r in history['workflow_runs'] if r['head_branch'] == BRANCH]
        pre = [r for r in runs if r['display_title'] == 'V6 QC OOF ablation / preflight']
        numerical = [r for r in runs if r['display_title'] == 'V6 QC OOF ablation / select']
        if (numerical or (preflight_id is None and pre)
                or (preflight_id is not None and (len(pre) != 1 or pre[0]['id'] != preflight_id
                    or pre[0]['conclusion'] != 'failure' or pre[0]['run_attempt'] != 1))):
            raise ValueError('preserved previous FAILs/no target dispatch/no numerical work differ')
        result[name] = {'preflight_run_ids': [r['id'] for r in pre], 'numerical_select_dispatch_count': len(numerical)}
    return result


def build_report(*, root=ROOT):
    root = Path(root); check_plan(root=root)
    return {'schema': 'v6-QC-transport-feasibility-audit-v1', 'provenance': provenance(),
        'plan_sha256': sha256(root / PLAN), 'all_pass': True, 'audit_completed_NOT_recovery_success': True,
        'execution_ready': False, 'recovery_protocol_execution_approved': False,
        'session_key_resource_incident': 'data/v6_qc_target_completion_transport_blocker.json',
        'session_authenticated_access_probe': t.strict_json(t.regular(root / 'data/v6_qc_transport_session_access_probe.json').read_bytes()),
        'CI_token_probes_NOT_session_token_permissions': {
            'repository': metadata_probe('repos/' + t.REPO, '{private,visibility,permissions}'),
            'secret_public_key': metadata_probe('repos/' + t.REPO + '/actions/secrets/public-key', '{key_id,public_key_available:(.key!=null)}'),
            'environments': metadata_probe('repos/' + t.REPO + '/environments', '{total_count}')},
        'frozen_source_pins': frozen_source_pins(root=root), 'original_four_TRAIN_payload_contracts': packet_contracts(root=root),
        'source_constraints': source_constraints(root=root), 'retained_artifact_metadata': source_artifacts(root=root),
        'manual_workflow_history': histories(),
        'remaining_gates': ['protected original key backup or explicitly approved durable escrow; session secret metadata403',
            'fresh independent-context authored-only escrow persistence/readback proof, after key-generation/storage authorization',
            'TRAIN-only provenance completeness and entire four-payload SHA equivalence; not tested or reconstructed here',
            'separate agreed recovery protocol/source-bound receipt, then new transport-aware authored/no-fit gates before any OOF'],
        'keys_generated_or_private_key_read': False, 'secrets_written_or_values_requested': False,
        'source_datasets_or_packets_opened': False, 'packet_reconstruction_performed': False,
        'source_QCprepare_repeated': False, 'preflight_or_model_operations_performed': False,
        'annotation_or_admission_performed': False, 'VAL_or_held_opened': False,
        'warning': 'Planning/API/source-metadata evidence only. Counts/hashes are old registered contracts, not newly reconstructed data or quality results. Repo-admin identity does not imply this integration has Secrets API scope. No recovery execution is authorized.'}


def check_run(run, *, completed=False):
    if (run.get('path') != WORKFLOW or run.get('run_attempt') != 1 or run.get('event') != 'push'
            or run.get('head_branch') != BRANCH or run.get('repository', {}).get('full_name') != t.REPO
            or not re.fullmatch('[0-9a-f]{40}', run.get('head_sha', ''))
            or (completed and (run['status'] != 'completed' or run['conclusion'] != 'success'))):
        raise ValueError('exact first-attempt branch push metadata-only workflow required')


def fetch(run_id, out):
    run = t.gh('actions/runs/' + str(run_id)); check_run(run, completed=True)
    artifacts = t.gh('actions/runs/' + str(run_id) + '/artifacts')
    jobs = t.gh('actions/runs/' + str(run_id) + '/jobs?per_page=100')
    if (artifacts['total_count'] != 1 or artifacts['artifacts'][0]['name'] != ARTIFACT
            or artifacts['artifacts'][0]['expired'] or artifacts['artifacts'][0]['workflow_run']['id'] != run_id
            or artifacts['artifacts'][0]['workflow_run']['head_sha'] != run['head_sha']
            or not re.fullmatch('sha256:[0-9a-f]{64}', artifacts['artifacts'][0].get('digest', ''))
            or jobs['total_count'] != 1 or jobs['jobs'][0]['name'] != JOB or jobs['jobs'][0]['conclusion'] != 'success'):
        raise ValueError('one exact successful authored/metadata job and public evidence artifact required')
    page, found = 1, []
    while True:
        comments = t.gh(f"issues/28/comments?since={run['created_at']}&per_page=100&page={page}")
        for c in comments:
            body = c.get('body', '')
            if c['user']['login'] != 'github-actions[bot]' or not body.startswith(MARKER) or len(body) > 60000: continue
            f = t.strict_json(body.split('```json\n', 1)[1].split('\n```', 1)[0])
            if str(f.get('run_id')) != str(run_id): continue
            if (set(f) != {'schema', 'run_id', 'head_sha', 'bytes', 'sha256', 'data'}
                    or f['schema'] != 'v6-QC-feasibility-public-frame-v1' or f['head_sha'] != run['head_sha']
                    or type(f['bytes']) is not int or not 0 < f['bytes'] < 100000):
                raise ValueError('feasibility source/size differs')
            raw = t.unpack(t.un64(f['data']), f['bytes'])
            if t.sha(raw) != f['sha256']: raise ValueError('feasibility public aggregate SHA differs')
            value = t.strict_json(raw); t.no_plaintext(value)
            if (value['provenance']['sha'] != run['head_sha'] or str(value['provenance']['run_id']) != str(run_id)
                    or value['schema'] != 'v6-QC-transport-feasibility-audit-v1' or value['all_pass'] is not True
                    or value.get('plan_sha256') != sha256(ROOT / PLAN)
                    or value['execution_ready'] is not False or value['recovery_protocol_execution_approved'] is not False):
                raise ValueError('feasibility body source/scope differs')
            found.append(raw)
        if len(comments) < 100: break
        page += 1
    if len(found) != 1: raise ValueError('one exact source-bound feasibility report required')
    target = Path(out) / str(run_id); target.mkdir(parents=True, exist_ok=True)
    path = target / 'feasibility.json'
    if path.exists() and t.regular(path).read_bytes() != found[0]: raise ValueError('refuse conflicting evidence overwrite')
    path.write_bytes(found[0]); write_json(target / '_verified-run.json', {'run': run, 'jobs': jobs, 'artifacts': artifacts})


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--fetch', type=int)
    p.add_argument('--out', default=OUT); p.add_argument('--guard', action='store_true'); args = p.parse_args(argv)
    if args.guard:
        check_plan(); frozen_source_pins(); print('Feasibility-only pins exact; recovery/execution NOT authorized.'); return 0
    if args.fetch:
        fetch(args.fetch, args.out); print('Fetched only source-verified feasibility/API metadata; no source packets or keys.'); return 0
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'push'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('read-only first-attempt source-pinned CI only')
    run = t.gh('actions/runs/' + os.environ['GITHUB_RUN_ID']); check_run(run)
    if run['head_sha'] != os.environ['SPANVER_SOURCE_SHA']: raise ValueError('current audit head differs')
    import xml.etree.ElementTree as ET
    tests = list(ET.parse(Path(args.out) / 'unit.xml').getroot().iter('testcase'))
    if not tests or any(c.find(k) is not None for c in tests for k in ('failure', 'error', 'skipped')):
        raise ValueError('zero-skip authored feasibility tests required')
    value = build_report(); value['authored_tests'] = len(tests); t.no_plaintext(value)
    write_json(Path(args.out) / 'feasibility.json', value); raw = t.canonical(value)
    frame = {'schema': 'v6-QC-feasibility-public-frame-v1', 'run_id': os.environ['GITHUB_RUN_ID'],
             'head_sha': os.environ['SPANVER_SOURCE_SHA'], 'bytes': len(raw), 'sha256': t.sha(raw),
             'data': t.b64(zlib.compress(raw, 9))}
    body = MARKER + '\n```json\n' + json.dumps(frame, separators=(',', ':')) + '\n```'
    subprocess.run(['gh', 'api', '--method', 'POST', 'repos/' + t.REPO + '/issues/28/comments', '--input', '-'],
                   input=json.dumps({'body': body}), text=True, stdout=subprocess.PIPE, check=True)
    print('Read-only feasibility audit complete; execution readiness FALSE; no source/key operations.')
    return 0


if __name__ == '__main__': raise SystemExit(main())
