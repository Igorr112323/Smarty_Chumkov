"""Authored fixtures/static public source only; no crypto, corpus or recovery."""
import copy
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zlib

import pytest
import yaml

from tools import audit_qc_transport_feasibility_v6 as a, auto_v6_evidence as t
from tools.protocol_common import sha256, write_json


def plan_root(tmp_path):
    root = tmp_path / 'AUTHORED-plan'
    p = t.strict_json((a.ROOT / a.PLAN).read_bytes())
    for name in p['files_sha256']:
        target = root / name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a.ROOT / name, target)
    write_json(root / a.PLAN, p)
    return root, p


def packet_root(tmp_path):
    root = tmp_path / 'AUTHORED-contracts'
    for name in ('data/v6_auto_label_qc_receipt.json', 'data/v6_auto_transport.pub.pem',
                 'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json'):
        target = root / name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(a.ROOT / name, target)
    return root


def test_feasibility_authority_does_not_grant_any_recovery_or_execution():
    p = a.check_plan()
    assert p['execution_protocol_status'] == 'proposal_only_NOT_approved'
    assert all(p[f] is False for f in a.FORBIDDEN)
    assert a.frozen_source_pins()['any_original_plan_or_source_replaced'] is False


@pytest.mark.parametrize('field', a.FORBIDDEN)
def test_true_or_missing_execution_authority_is_refused(field, tmp_path):
    root, p = plan_root(tmp_path)
    p[field] = True; write_json(root / a.PLAN, p)
    with pytest.raises(ValueError, match='feasibility-only authority'): a.check_plan(root=root)
    del p[field]; write_json(root / a.PLAN, p)
    with pytest.raises(ValueError, match='feasibility-only authority'): a.check_plan(root=root)


def test_no_dropped_source_pin_or_extra_TRAIN_name(tmp_path):
    root, p = plan_root(tmp_path)
    p['files_sha256'].pop(a.WORKFLOW); write_json(root / a.PLAN, p)
    with pytest.raises(ValueError, match='feasibility-only authority'): a.check_plan(root=root)
    root, p = plan_root(tmp_path)
    p['TRAIN_packet_allowlist'].append('val-qc'); write_json(root / a.PLAN, p)
    with pytest.raises(ValueError, match='feasibility-only authority'): a.check_plan(root=root)


@pytest.mark.parametrize('path', ['../AUTHORED', '/tmp/AUTHORED', '.private/key.pem',
                                  'out/source.json', 'Dataset/source.json', 'artifacts/train.jsonl'])
def test_pin_paths_cannot_read_private_or_corpus_material(path, tmp_path):
    with pytest.raises(ValueError, match='public source pin'): a.verify_pins({path: 'a' * 64}, root=tmp_path)


def test_symlinked_public_contract_is_refused(tmp_path):
    root = packet_root(tmp_path); path = root / 'data/v6_auto_label_qc_receipt.json'
    real = path.with_name('AUTHORED-real.json'); path.rename(real); path.symlink_to(real)
    with pytest.raises(ValueError, match='linked transport'): a.packet_contracts(root=root)


def test_contracts_are_only_old_four_TRAIN_hashes_not_recovery(tmp_path, monkeypatch):
    for name in ('_crypto', 'encrypt', 'decrypt'):
        monkeypatch.setattr(t, name, lambda *args, **kw: pytest.fail('no crypto or packet opening'))
    root = packet_root(tmp_path); path = root / 'data/v6_auto_label_qc_receipt.json'
    r = t.strict_json(path.read_bytes()); del r['registry_outputs']['val-qc']; write_json(path, r)
    value = a.packet_contracts(root=root); t.no_plaintext(value)
    assert set(value) == set(a.NAMES)
    assert all(v['future_byte_equivalence_proven'] is False and v['reconstructed_in_this_audit'] is False for v in value.values())
    assert value['authored6000-qc']['canonical_payload_sha256'] == '66aee6dbf3514a57be5044b1d19319701bf347d690b8e6daf2fae116f1f3d23d'


@pytest.mark.parametrize('field,value', [('file', 'registry/val-qc.encrypted.json'),
    ('payload_sha256', 'f' * 64), ('encrypted_file_sha256', 'e' * 64)])
def test_old_payload_identity_cannot_be_replaced(field, value, tmp_path):
    root = packet_root(tmp_path); path = root / 'data/v6_auto_label_qc_receipt.json'
    r = t.strict_json(path.read_bytes()); r['registry_outputs']['train-qc'][field] = value; write_json(path, r)
    with pytest.raises(ValueError, match='original packet'): a.packet_contracts(root=root)


@pytest.mark.parametrize('field,value', [('public_key_sha256', 'd' * 64), ('plaintext_bytes', True)])
def test_old_header_key_and_bounded_length_are_required(field, value, tmp_path):
    root = packet_root(tmp_path); path = root / 'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json'
    r = t.strict_json(path.read_bytes()); r['TRAIN_headers']['train-qc']['header'][field] = value; write_json(path, r)
    with pytest.raises(ValueError, match='original packet'): a.packet_contracts(root=root)


def test_static_provenance_is_not_lossless_recovery_and_output_sealer_needs_old_key():
    value = a.source_constraints()
    assert value['closed_QC_prepare_reuse_allowed'] is False
    assert value['closed_QC_prepare_has_paired_TRAIN_VAL_and_AI_dependencies'] is True
    assert value['lossless_original_annotation_recovery_proven'] is False
    assert value['TRAIN_provenance_coverage_for_all_nine_R1_events_measured'] is False
    assert value['old_numeric_archive_sealer_depends_on_missing_original_key_identity'] is True


def test_secret_metadata_403_is_reported_without_dumping_stderr_or_inferring_access(monkeypatch):
    calls = []
    def run(argv, **kw):
        calls.append(argv)
        return SimpleNamespace(returncode=1, stdout='{"message":"Resource not accessible by integration","status":"403"}',
                               stderr='AUTHORED-sensitive-error must not be copied (HTTP 403)')
    monkeypatch.setattr(a.subprocess, 'run', run)
    value = a.metadata_probe('repos/' + t.REPO + '/actions/secrets/public-key', '{key_id,public_key_available:(.key!=null)}')
    assert value['http_status'] == 403 and value['secret_value_requested'] is False
    assert value['metadata'] == {'message': 'Resource not accessible by integration'}
    assert 'sensitive-error' not in json.dumps(value)
    assert calls[0][:2] == ['gh', 'api'] and '--method' not in calls[0] and '--include' not in calls[0]


def test_other_403_is_not_mislabeled_as_the_observed_integration_error(monkeypatch):
    monkeypatch.setattr(a.subprocess, 'run', lambda *args, **kw: SimpleNamespace(
        returncode=1, stdout='{"message":"AUTHORED-other-permission-error"}', stderr='HTTP 403'))
    value = a.metadata_probe('repos/' + t.REPO + '/actions/secrets/public-key', '{key_id,public_key_available:(.key!=null)}')
    assert value['metadata']['message'] == 'metadata request failed; no permissions inferred'


@pytest.mark.parametrize('endpoint,projection', [('actions/secrets', '.'),
    ('repos/' + t.REPO + '/actions/secrets/public-key', '.'),
    ('repos/' + t.REPO + '/actions/artifacts/123/zip', '.')])
def test_non_allowlisted_metadata_endpoints_or_unbounded_projections_refused(endpoint, projection, monkeypatch):
    monkeypatch.setattr(a.subprocess, 'run', lambda *args, **kw: pytest.fail('must reject before network'))
    with pytest.raises(ValueError, match='allowlisted read-only'): a.metadata_probe(endpoint, projection)


def source_api():
    values = {}
    plan = t.strict_json((a.ROOT / 'data/v6_auto_label_qc_plan.json').read_bytes())
    for name in ('data/v6_auto_label_qc_receipt.json', 'data/levers_v6_registry_approval.json',
                 'data/v6_next_preparation_approval.json', 'data/v6_qc_ablation_target_fixtures_receipt.json'):
        r = t.strict_json((a.ROOT / name).read_bytes())
        values['actions/runs/' + str(r['run_id'])] = {'status': 'completed', 'conclusion': r['conclusion'],
            'head_sha': r['head_sha'], 'event': r['event'], 'run_attempt': 1}
        values['actions/artifacts/' + str(r['artifact_id'])] = {'id': r['artifact_id'], 'name': r['artifact_name'],
            'expired': False, 'workflow_run': {'id': r['run_id'], 'head_sha': r['head_sha']}, 'expires_at': 'AUTHORED-not-real-expiry',
            'digest': r.get('artifact_digest_from_GitHub') or plan['source_artifact_digests'].get(str(r['artifact_id']))}
    return values


def test_source_availability_checks_exact_metadata_but_downloads_nothing(monkeypatch):
    values, calls = source_api(), []
    def gh(path): calls.append(path); return copy.deepcopy(values[path])
    monkeypatch.setattr(t, 'gh', gh)
    result = a.source_artifacts()
    assert len(result) == 4 and len(calls) == 8
    assert all(v['artifact_downloaded_or_parsed'] is False for v in result)
    assert not any('/zip' in path or '/contents' in path for path in calls)


@pytest.mark.parametrize('case', ['expired', 'digest', 'source-run', 'head', 'artifact-head', 'attempt', 'event'])
def test_missing_expired_or_substituted_source_artifact_metadata_refused(case, monkeypatch):
    values = source_api()
    artifact = values['actions/artifacts/15945932359']; run = values['actions/runs/47551713243']
    if case == 'expired': artifact['expired'] = True
    if case == 'digest': artifact['digest'] = 'sha256:' + 'f' * 64
    if case == 'source-run': artifact['workflow_run']['id'] = 123
    if case == 'artifact-head': artifact['workflow_run']['head_sha'] = 'f' * 40
    if case == 'head': run['head_sha'] = 'f' * 40
    if case == 'attempt': run['run_attempt'] = 2
    if case == 'event': run['event'] = 'pull_request'
    monkeypatch.setattr(t, 'gh', lambda path: copy.deepcopy(values[path]))
    with pytest.raises(ValueError, match='retained source/fixture'): a.source_artifacts()


def history_api():
    result = {}
    for workflow, run_id in [('v6-qc-ablation.yml', 47564905803),
                              ('v6-qc-preflight-completion.yml', 47568258964), ('v6-qc-target-completion.yml', None)]:
        rows = [] if run_id is None else [{'id': run_id, 'head_branch': a.BRANCH, 'run_attempt': 1,
            'display_title': 'V6 QC OOF ablation / preflight', 'conclusion': 'failure'}]
        result['actions/workflows/' + workflow + '/runs?event=workflow_dispatch&per_page=100'] = {'total_count': len(rows), 'workflow_runs': rows}
    return result


def test_old_FAILURES_remain_separate_and_target_dispatch_is_zero(monkeypatch):
    values = history_api(); monkeypatch.setattr(t, 'gh', lambda path: copy.deepcopy(values[path]))
    result = a.histories()
    assert result['v6-qc-ablation.yml']['preflight_run_ids'] == [47564905803]
    assert result['v6-qc-preflight-completion.yml']['preflight_run_ids'] == [47568258964]
    assert result['v6-qc-target-completion.yml']['preflight_run_ids'] == []


@pytest.mark.parametrize('stage', ['preflight', 'select'])
def test_new_dispatch_cannot_be_silently_claimed_absent(stage, monkeypatch):
    values = history_api(); value = values['actions/workflows/v6-qc-target-completion.yml/runs?event=workflow_dispatch&per_page=100']
    value.update(total_count=1, workflow_runs=[{'id': 123, 'head_branch': a.BRANCH,
                 'display_title': 'V6 QC OOF ablation / ' + stage}])
    monkeypatch.setattr(t, 'gh', lambda path: copy.deepcopy(values[path]))
    with pytest.raises(ValueError, match='preserved previous FAILs'): a.histories()


def good_run():
    return {'path': a.WORKFLOW, 'run_attempt': 1, 'event': 'push', 'head_branch': a.BRANCH,
            'head_sha': 'a' * 40, 'repository': {'full_name': t.REPO}, 'status': 'completed',
            'conclusion': 'success', 'created_at': 'AUTHORED-created-time'}


@pytest.mark.parametrize('field,value', [('path', 'OTHER.yml'), ('run_attempt', 2), ('event', 'workflow_dispatch'),
    ('head_branch', 'main'), ('head_sha', 'a' * 64), ('conclusion', 'failure'), ('repository', {'full_name': 'AUTHORED/fork'})])
def test_wrong_run_or_retry_or_failed_audit_cannot_be_authenticated(field, value):
    run = good_run(); run[field] = value
    with pytest.raises(ValueError, match='first-attempt'): a.check_run(run, completed=True)


def test_audit_success_is_never_recovery_readiness_and_opens_no_keys_packets_or_models(monkeypatch):
    for name in ('_crypto', 'encrypt', 'decrypt'):
        monkeypatch.setattr(t, name, lambda *args, **kw: pytest.fail('no key/crypto operations'))
    values = {**source_api(), **history_api()}; monkeypatch.setattr(t, 'gh', lambda path: copy.deepcopy(values[path]))
    monkeypatch.setattr(a, 'metadata_probe', lambda endpoint, projection: {'AUTHORED_metadata_only': True})
    result = a.build_report(); t.no_plaintext(result)
    assert result['all_pass'] is True and result['execution_ready'] is False
    assert result['recovery_protocol_execution_approved'] is False
    assert all(result[f] is False for f in ('keys_generated_or_private_key_read', 'secrets_written_or_values_requested',
        'source_datasets_or_packets_opened', 'packet_reconstruction_performed', 'source_QCprepare_repeated',
        'preflight_or_model_operations_performed', 'annotation_or_admission_performed', 'VAL_or_held_opened'))


@pytest.mark.parametrize('option', ['--generate-key', '--recover', '--reconstruct', '--prepare', '--preflight', '--decrypt'])
def test_no_execution_or_key_recovery_CLI_exists(option, monkeypatch):
    monkeypatch.setattr(t, 'gh', lambda *args, **kw: pytest.fail('no network for unknown execution option'))
    with pytest.raises(SystemExit) as err: a.main([option])
    assert err.value.code == 2


def fetch_api(run_id):
    run = good_run()
    value = {'schema': 'v6-QC-transport-feasibility-audit-v1', 'provenance': {'sha': run['head_sha'], 'run_id': str(run_id)},
             'plan_sha256': sha256(a.ROOT / a.PLAN), 'all_pass': True, 'execution_ready': False,
             'recovery_protocol_execution_approved': False}
    raw = t.canonical(value)
    frame = {'schema': 'v6-QC-feasibility-public-frame-v1', 'run_id': run_id, 'head_sha': run['head_sha'],
             'bytes': len(raw), 'sha256': t.sha(raw), 'data': t.b64(zlib.compress(raw))}
    comment = {'user': {'login': 'github-actions[bot]'}, 'body': a.MARKER + '\n```json\n' + json.dumps(frame) + '\n```'}
    return {'actions/runs/' + str(run_id): run,
        'actions/runs/' + str(run_id) + '/artifacts': {'total_count': 1, 'artifacts': [{'name': a.ARTIFACT,
            'expired': False, 'digest': 'sha256:' + 'c' * 64, 'workflow_run': {'id': run_id, 'head_sha': run['head_sha']}}]},
        'actions/runs/' + str(run_id) + '/jobs?per_page=100': {'total_count': 1, 'jobs': [{'name': a.JOB, 'conclusion': 'success'}]},
        "issues/28/comments?since=AUTHORED-created-time&per_page=100&page=1": [comment]}


def test_only_successful_source_bound_public_audit_can_be_fetched(tmp_path, monkeypatch):
    values = fetch_api(123); calls = []
    def gh(path): calls.append(path); return copy.deepcopy(values[path])
    monkeypatch.setattr(t, 'gh', gh); a.fetch(123, tmp_path)
    result = t.strict_json((tmp_path / '123/feasibility.json').read_bytes())
    assert result['execution_ready'] is False and all('/zip' not in p for p in calls)


@pytest.mark.parametrize('case', ['failed-job', 'artifact-head', 'artifact-digest', 'untrusted-author', 'duplicate-report', 'head-frame'])
def test_failed_ambiguous_or_forged_public_evidence_cannot_be_fetched(case, tmp_path, monkeypatch):
    values = fetch_api(123)
    comments = values['issues/28/comments?since=AUTHORED-created-time&per_page=100&page=1']
    if case == 'failed-job': values['actions/runs/123/jobs?per_page=100']['jobs'][0]['conclusion'] = 'failure'
    if case == 'artifact-head': values['actions/runs/123/artifacts']['artifacts'][0]['workflow_run']['head_sha'] = 'f' * 40
    if case == 'artifact-digest': values['actions/runs/123/artifacts']['artifacts'][0]['digest'] = 'AUTHORED-not-SHA'
    if case == 'untrusted-author': comments[0]['user']['login'] = 'AUTHORED-not-CI-bot'
    if case == 'duplicate-report': comments.append(copy.deepcopy(comments[0]))
    if case == 'head-frame': comments[0]['body'] = comments[0]['body'].replace('a' * 40, 'f' * 40)
    monkeypatch.setattr(t, 'gh', lambda path: copy.deepcopy(values[path]))
    with pytest.raises(ValueError): a.fetch(123, tmp_path)
    assert not (tmp_path / '123/feasibility.json').exists()


def test_workflow_has_no_secret_consumption_corpus_download_dispatch_or_model_entrypoint():
    source = (a.ROOT / a.WORKFLOW).read_text(); workflow = yaml.load(source, Loader=yaml.BaseLoader)
    assert set(workflow['on']) == {'push'}
    assert workflow['on']['push']['branches'] == [a.BRANCH]
    assert workflow['permissions'] == {'contents': 'read', 'actions': 'read', 'issues': 'write'}
    assert set(workflow['jobs']) == {a.JOB}
    assert not any(s in source for s in ('secrets.', 'download-artifact', 'workflow_dispatch', 'SPANVER_ACCEPTANCE',
                                         '--preflight', '--select', 'environment:', 'id-token:', 'cache:'))
    assert 'persist-credentials: false' in source and 'lfs: false' in source
    assert 'tools/audit_qc_transport_feasibility_v6.py --guard' in source
    assert 'tests/test_qc_transport_feasibility_v6.py' in source
