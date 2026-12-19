"""Authored fixtures and public source contracts only, never real datasets."""
import ast
import copy
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import zlib

import pytest
import yaml

from tools import auto_v6_evidence as j, qc_plain_evidence_v6 as e, rebuild_qc_plaintext_v6 as r
from tools import label_qc_auto_v6 as qc
from tools.protocol_common import sha256, write_json


def row(ident='AUTHORED-one'):
    return {'pair_id': ident, 'split': 'train', 'source_dataset': 'gold_v3', 'original_split': 'train',
            'document_text': 'An authored document with no external source.', 'model_output': 'fact ALPHA tail.',
            'spans': [{'start': 5, 'end': 8, 'text': 'ALPHA', 'type': 'entity',
                       'original_start': 5, 'original_end': 9, 'original_text': 'ALPHA',
                       'arbitrary_provenance': {'version': 7, 'order': ['b', 'a']}}], 'clean': False}


def plan_root(tmp_path):
    root = tmp_path / 'AUTHORED-plan'
    p = j.strict_json((r.ROOT / r.PLAN).read_bytes())
    from tools.audit_qc_transport_feasibility_v6 import FROZEN
    names = set(p['files_sha256']) | set(FROZEN)
    for name in FROZEN:
        names.update(j.strict_json((r.ROOT / name).read_bytes())['files_sha256'])
    for name in names:
        dst = root / name; dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(r.ROOT / name, dst)
    write_json(root / r.PLAN, p)
    return root, p


def test_curator_cancellation_not_old_storage_gate_and_all_old_pins_unchanged():
    plan = r.check_plan()
    a = j.strict_json((r.ROOT / r.AUTHORITY).read_bytes())
    assert a['retired_transport_layer_must_not_gate_or_be_reintroduced'] is True
    assert plan['packet_names'] == list(r.NAMES) and plan['VAL_or_held_read_authorized'] is False


@pytest.mark.parametrize('field', ['encrypted_transport_requirement_cancelled_for_TRAIN_packets_and_QC_evidence',
    'deterministic_TRAIN_registry_packet_replay_authorized',
    'any_SHA_mismatch_requires_STOP_and_report_without_source_substitution'])
def test_missing_latest_scope_or_exact_SHA_rule_refused(field, tmp_path):
    root, _ = plan_root(tmp_path)
    a = j.strict_json((root / r.AUTHORITY).read_bytes()); a.pop(field)
    write_json(root / r.AUTHORITY, a)
    with pytest.raises(ValueError, match='curator plaintext'): r.check_plan(root=root)


@pytest.mark.parametrize('change', ['missing-test', 'VAL', 'SELECT', 'rules', 'two-dispatches', 'frozen-SHA'])
def test_scope_expansion_or_dropped_prospective_pins_refused(change, tmp_path):
    root, p = plan_root(tmp_path)
    if change == 'missing-test': p['files_sha256'].pop('tests/test_qc_plaintext_rebuild_v6.py')
    if change == 'VAL': p['VAL_or_held_read_authorized'] = True
    if change == 'SELECT': p['SELECT_repeat_authorized'] = True
    if change == 'rules': p['numerical_rule_changes_authorized'] = True
    if change == 'two-dispatches': p['rebuild_dispatches'] = 2
    if change == 'frozen-SHA': p['files_sha256'][next(iter(r.FROZEN))] = 'f' * 64
    write_json(root / r.PLAN, p)
    with pytest.raises(ValueError): r.check_plan(root=root)


def test_missing_successful_fixture_receipt_refuses_execution(tmp_path):
    root, _ = plan_root(tmp_path)
    with pytest.raises(FileNotFoundError): r.check_plan(execute=True, root=root)


@pytest.mark.parametrize('marker', [r.EXECUTION, r.RECEIPT])
@pytest.mark.parametrize('linked', [False, True])
def test_terminal_or_dangling_marker_never_retries(marker, linked, tmp_path):
    root, _ = plan_root(tmp_path); path = root / marker
    if linked: path.symlink_to(root / 'AUTHORED-missing')
    else: path.write_text('{}')
    with pytest.raises(ValueError, match='already dispatched/terminal'): r.check_plan(execute=True, root=root)


def test_C1U_recovers_independent_supplied_string_and_every_original_metadata_field():
    raw = row(); normalized = r.normalize([raw]); saved = copy.deepcopy(normalized)
    assert normalized[0]['spans'][0]['text'] == 'ALPH'
    restored, baseline, proof, ledger = r.restore_source_annotations(normalized)
    assert restored == [raw] and baseline == normalized == saved
    assert proof['full_TRAIN_row_roundtrip_equal'] and proof['recorded_C1U_groups_restored'] == 1
    fixed, edits, queue = qc.repair_supplied(restored[0])
    assert not queue and len(edits) == 1 and fixed['spans'][0]['end'] == 9
    assert fixed['spans'][0]['original_end'] == 9
    assert ledger['restoration_ledger'][0]['before'] == normalized[0]['spans']
    assert 'infer from normalized answer slices' in ledger['restoration_ledger'][0]['reason']


def test_P1_original_observations_roundtrip_without_guessing():
    a = row('AUTHORED-a'); a['spans'] = [{'start': 0, 'end': 3, 'text': 'fact', 'type': 'entity'}]
    b = row('AUTHORED-b'); b['spans'] = [{'start': 5, 'end': 9, 'text': 'ALPHA', 'type': 'number'}]
    normalized = r.normalize([a, b])
    restored, baseline, proof, _ = r.restore_source_annotations(normalized)
    assert restored == [a, b] and baseline == normalized
    assert proof['full_TRAIN_row_roundtrip_equal'] and proof['recorded_P1_observations_restored'] == 2
    _, _, incomplete, ledger = r.restore_source_annotations(normalized[:1])
    assert not incomplete['full_TRAIN_row_roundtrip_equal']
    assert incomplete['missing_recorded_P1_observations'] == 1
    assert ledger['missing_P1_source_pair_ids'] == ['AUTHORED-b']


@pytest.mark.parametrize('case', ['missing-source', 'bad-source', 'unknown-P1', 'VAL', 'duplicate-ID'])
def test_missing_or_unknown_provenance_cannot_be_filled_with_answer_slices(case):
    rows = r.normalize([row()])
    if case == 'missing-source': rows[0]['spans'][0].pop('source_spans')
    if case == 'bad-source': rows[0]['spans'][0]['source_spans'] = ['AUTHORED-not-a-span']
    if case == 'unknown-P1': rows[0]['annotation_reconciliation'] = {'rule': 'AUTHORED-unknown'}
    if case == 'VAL': rows[0]['split'] = 'val'
    if case == 'duplicate-ID': rows += copy.deepcopy(rows)
    with pytest.raises(ValueError): r.restore_source_annotations(rows)


def test_forged_roundtrip_metadata_is_detected_not_dropped():
    rows = r.normalize([row()]); rows[0]['spans'][0]['source_types'] = ['AUTHORED-forged']
    _, _, proof, ledger = r.restore_source_annotations(rows)
    assert not proof['full_TRAIN_row_roundtrip_equal']
    assert ledger['baseline_mismatches'][0]['different_paths'] == ['/spans/0/source_types/0']


def payload_fixture():
    clean = row(); clean.update(spans=[], clean=True)
    data = {name: [copy.deepcopy(clean)] for name in r.NAMES}
    contracts = {}
    for name, rows in data.items():
        raw = j.canonical({'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': name, 'items': rows})
        contracts[name] = {'sha256': j.sha(raw), 'bytes': len(raw), 'pairs': 1, 'spans': 0}
    return data, contracts


def test_entire_canonical_payload_including_provenance_not_only_labels():
    data, expected = payload_fixture()
    original = copy.deepcopy(expected)
    assert all(x['entire_canonical_payload_matches'] for x in r.check_payloads(data, expected).values())
    data['train-qc'][0]['provenance'] = {'AUTHORED': 'extra metadata changes original bytes'}
    result = r.check_payloads(data, expected)
    assert not result['train-qc']['entire_canonical_payload_matches']
    assert result['train-qc']['actual']['pairs'] == result['train-qc']['expected']['pairs']
    assert result['train-qc']['actual']['spans'] == result['train-qc']['expected']['spans']
    assert expected == original  # Never repin an expected SHA on mismatch.


def test_order_is_part_of_the_complete_plaintext_contract():
    data, expected = payload_fixture()
    a = data['gold-qc'][0]; b = dict(a, pair_id='AUTHORED-other', document_text='Another authored document.')
    data['gold-qc'] = [a, b]
    raw = j.canonical({'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': 'gold-qc', 'items': [a, b]})
    expected['gold-qc'] = {'sha256': j.sha(raw), 'bytes': len(raw), 'pairs': 2, 'spans': 0}
    data['gold-qc'].reverse()
    result = r.check_payloads(data, expected)['gold-qc']
    assert result['actual']['bytes'] == result['expected']['bytes']
    assert not result['entire_canonical_payload_matches']


@pytest.mark.parametrize('case', ['missing-role', 'extra-role', 'val-row'])
def test_only_four_nonempty_TRAIN_payloads_allowed(case):
    data, contracts = payload_fixture()
    if case == 'missing-role': data.pop('gold-qc')
    if case == 'extra-role': data['val-qc'] = []
    if case == 'val-row': data['train-qc'][0]['split'] = 'val'
    with pytest.raises(ValueError): r.check_payloads(data, contracts)


def test_old_all_four_SHA_and_byte_contracts_are_unmodified_public_history():
    values = r.original_contracts()
    assert [values[n]['bytes'] for n in r.NAMES] == [12492552, 3215123, 15808671, 2054922]
    assert values['train-qc']['sha256'] == '081fc2963d10f6546b1fa4d73f5756886be3b2b0c0dcc95bffc6931cc9dc4d53'
    assert values['authored6000-qc']['sha256'] == '66aee6dbf3514a57be5044b1d19319701bf347d690b8e6daf2fae116f1f3d23d'


def archive_fixture(tmp_path):
    root, source, target = tmp_path / 'AUTHORED-root', tmp_path / 'AUTHORED-source', tmp_path / 'AUTHORED-archive'
    source.mkdir(); (source / 'registry').mkdir()
    outputs = {}
    for n in [*r.NAMES, 'val-qc']:
        path = source / 'registry' / (n + '.encrypted.json'); path.write_bytes(b'AUTHORED-opaque-cipher-' + n.encode())
        outputs[n] = {'file': path.relative_to(source).as_posix(), 'encrypted_file_sha256': sha256(path)}
    (source / 'label-ledger.encrypted.json').write_bytes(b'AUTHORED-opaque-ledger')
    (source / 'ai250-inputs-encrypted.json').write_bytes(b'AUTHORED-opaque-blind-packet')
    report = {'schema': 'AUTHORED-aggregate', 'all_pass': True}
    write_json(source / 'qc.json', report)
    (root / 'data').mkdir(parents=True); (root / 'docs/reports').mkdir(parents=True)
    (root / 'docs/reports/AUTHORED.json').write_bytes(j.canonical(report))
    receipt = {'registry_outputs': outputs, 'private_before_after_reason_ledger': {'file': 'label-ledger.encrypted.json',
        'encrypted_file_sha256': sha256(source / 'label-ledger.encrypted.json')}, 'report_path': 'docs/reports/AUTHORED.json',
        'run_id': 123, 'artifact_id': 456, 'artifact_digest_from_GitHub': 'sha256:' + 'a' * 64}
    write_json(root / 'data/v6_auto_label_qc_receipt.json', receipt)
    return root, source, target


def test_original_blobs_archived_byte_for_byte_without_crypto(tmp_path, monkeypatch):
    for name in ('_crypto', 'encrypt', 'decrypt'):
        monkeypatch.setattr(j, name, lambda *args, **kw: pytest.fail('no crypto or plaintext recovery from history'))
    root, source, target = archive_fixture(tmp_path)
    value = r.archive_original_ciphertexts(source, target, root=root)
    assert value['all_six_registered_encrypted_blobs_exact'] and not value['any_decryption_performed']
    assert value['historical_FAILs'] == [47564905803, 47568258964]
    for name in value['copied_files']:
        assert (source / name).read_bytes() == (target / name).read_bytes()


def test_changed_historical_ciphertext_is_never_archived_as_original(tmp_path):
    root, source, target = archive_fixture(tmp_path)
    (source / 'registry/train-qc.encrypted.json').write_bytes(b'AUTHORED-forged')
    with pytest.raises(ValueError, match='historical original encrypted blob'): r.archive_original_ciphertexts(source, target, root=root)
    assert not target.exists()


def evidence_api(run_id=123, *, failed=False):
    run = {'path': e.WORKFLOW, 'run_attempt': 1, 'event': 'workflow_dispatch', 'head_branch': e.BRANCH,
        'repository': {'full_name': j.REPO}, 'head_sha': 'a' * 40, 'status': 'completed',
        'conclusion': 'failure' if failed else 'success', 'created_at': 'AUTHORED-time',
        'display_title': 'V6 QC plaintext / rebuild'}
    value = {'schema': 'AUTHORED-rebuild', 'provenance': {'sha': run['head_sha'], 'run_id': str(run_id)},
        'all_pass': not failed, 'source_admitted_for_next_no_fit_preflight': not failed}
    raw = j.canonical(value)
    frame = {'schema': 'v6-QC-plaintext-public-frame-v1', 'run_id': run_id, 'head_sha': run['head_sha'],
        'kind': 'rebuild', 'part': 1, 'parts': 1, 'bytes': len(raw), 'sha256': j.sha(raw),
        'data': j.b64(zlib.compress(raw))}
    comment = {'user': {'login': 'github-actions[bot]'}, 'body': e.MARKER + '\n```json\n' + json.dumps(frame) + '\n```'}
    return {'actions/runs/' + str(run_id): run,
        'actions/runs/' + str(run_id) + '/artifacts': {'total_count': 1, 'artifacts': [{
            'name': 'v6-QC-plaintext-rebuild-public-receipt', 'expired': False, 'digest': 'sha256:' + 'b' * 64,
            'workflow_run': {'id': run_id, 'head_sha': run['head_sha']}}]},
        'actions/runs/' + str(run_id) + '/jobs?per_page=100': {'jobs': [
            {'name': 'exact-four-TRAIN-payloads', 'conclusion': run['conclusion']}]},
        'issues/28/comments?since=AUTHORED-time&per_page=100&page=1': [comment]}


@pytest.mark.parametrize('failed', [False, True])
def test_aggregate_fetch_preserves_actual_success_or_FAIL_without_ZIP_download(failed, tmp_path, monkeypatch):
    api, calls = evidence_api(failed=failed), []
    def gh(path): calls.append(path); return copy.deepcopy(api[path])
    monkeypatch.setattr(j, 'gh', gh); e.fetch(123, tmp_path)
    body = j.strict_json((tmp_path / '123/rebuild.json').read_bytes())
    assert body['all_pass'] is not failed
    assert all('/zip' not in path for path in calls)


@pytest.mark.parametrize('case', ['artifact-head', 'artifact-digest', 'expired', 'run-head', 'job', 'bot', 'frame-SHA', 'partial'])
def test_forged_or_incomplete_evidence_refused_before_archiving(case, tmp_path, monkeypatch):
    api = evidence_api(); a = api['actions/runs/123/artifacts']['artifacts'][0]
    comments = api['issues/28/comments?since=AUTHORED-time&per_page=100&page=1']
    if case == 'artifact-head': a['workflow_run']['head_sha'] = 'f' * 40
    if case == 'artifact-digest': a['digest'] = 'AUTHORED-not-a-digest'
    if case == 'expired': a['expired'] = True
    if case == 'run-head': api['actions/runs/123']['head_sha'] = 'f' * 40
    if case == 'job': api['actions/runs/123/jobs?per_page=100']['jobs'][0]['conclusion'] = 'failure'
    if case == 'bot': comments[0]['user']['login'] = 'AUTHORED-not-CI'
    if case == 'frame-SHA': comments[0]['body'] = comments[0]['body'].replace('"sha256": "', '"sha256": "f')
    if case == 'partial': comments[0]['body'] = comments[0]['body'].replace('"parts": 1', '"parts": 2')
    monkeypatch.setattr(j, 'gh', lambda path: copy.deepcopy(api[path]))
    with pytest.raises(ValueError): e.fetch(123, tmp_path)
    assert not (tmp_path / '123/rebuild.json').exists()


def test_rebuild_workflow_cannot_fit_infer_or_consume_raw_mixed_VAL_sources():
    source = (r.ROOT / e.WORKFLOW).read_text(); w = yaml.load(source, Loader=yaml.BaseLoader)
    assert set(w['on']) == {'workflow_dispatch'}
    assert w['on']['workflow_dispatch']['inputs']['stage']['options'] == ['fixtures', 'rebuild']
    assert 'download-artifact' not in str(w['jobs']['authored-exact-bytes-and-provenance'])
    assert 'persist-credentials: false' in source and 'lfs: false' in source
    assert not any(s in source for s in ('secrets.', 'freeze_data.py', 'run_auto_label_qc_v6.py',
        'prepare_levers_v6.py', 'requirements-auto', 'requirements-train', 'SPANVER_ACCEPTANCE', 'environment:'))
    module = ast.parse((r.ROOT / 'tools/rebuild_qc_plaintext_v6.py').read_text())
    calls = {n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id for n in ast.walk(module)
        if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))}
    assert not calls & {'fit', 'predict', 'predict_proba', 'prepare_development', 'load_registry', 'records', 'decrypt', 'encrypt'}


def test_no_local_corpus_execution_context(monkeypatch):
    for k in ('GITHUB_ACTIONS', 'GITHUB_EVENT_NAME', 'GITHUB_RUN_ATTEMPT', 'SPANVER_ACCEPTANCE'):
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(ValueError, match='manual TRAIN-only CI'): r.context()


def source_api(tmp_path, monkeypatch):
    root = tmp_path / 'AUTHORED-public-receipts'; (root / 'data').mkdir(parents=True)
    plan = j.strict_json((r.ROOT / 'data/v6_auto_label_qc_plan.json').read_bytes())
    write_json(root / 'data/v6_auto_label_qc_plan.json', plan)
    values = {}
    for name in ('data/v6_auto_label_qc_receipt.json', 'data/levers_v6_registry_approval.json',
                 'data/v6_next_preparation_approval.json', r.FIXTURES):
        receipt = ({'run_id': 23, 'artifact_id': 24, 'head_sha': 'c' * 40, 'conclusion': 'success',
                    'event': 'push', 'artifact_name': 'AUTHORED-fixtures',
                    'artifact_digest_from_GitHub': 'sha256:' + 'd' * 64} if name == r.FIXTURES
                   else j.strict_json((r.ROOT / name).read_bytes()))
        write_json(root / name, receipt)
        values['actions/runs/' + str(receipt['run_id'])] = {'id': receipt['run_id'], 'status': 'completed',
            'conclusion': receipt['conclusion'], 'run_attempt': 1, 'head_sha': receipt['head_sha'], 'event': receipt['event']}
        values['actions/artifacts/' + str(receipt['artifact_id'])] = {'id': receipt['artifact_id'],
            'name': receipt['artifact_name'], 'expired': False,
            'workflow_run': {'id': receipt['run_id'], 'head_sha': receipt['head_sha']},
            'digest': receipt.get('artifact_digest_from_GitHub') or plan['source_artifact_digests'][str(receipt['artifact_id'])]}
    current = {'id': 123, 'event': 'workflow_dispatch', 'path': e.WORKFLOW,
        'head_sha': 'a' * 40, 'run_attempt': 1, 'head_branch': e.BRANCH, 'repository': {'full_name': j.REPO},
        'display_title': 'V6 QC plaintext / rebuild'}
    values['actions/runs/123'] = current
    values['actions/workflows/v6-qc-plaintext.yml/runs?event=workflow_dispatch&per_page=100'] = {
        'total_count': 1, 'workflow_runs': [copy.deepcopy(current)]}
    monkeypatch.setattr(r, 'ROOT', root)
    monkeypatch.setenv('GITHUB_RUN_ID', '123'); monkeypatch.setenv('SPANVER_SOURCE_SHA', 'a' * 40)
    from tools import audit_qc_transport_feasibility_v6 as history
    monkeypatch.setattr(history, 'histories', lambda: {'AUTHORED': 'preserve previous failures'})
    monkeypatch.setattr(j, 'gh', lambda path: copy.deepcopy(values[path]))
    return values


def test_only_original_source_metadata_and_one_rebuild_dispatch(tmp_path, monkeypatch):
    source_api(tmp_path, monkeypatch)
    assert len(r.verify_sources()) == 4


@pytest.mark.parametrize('case', ['artifact-head', 'artifact-id', 'artifact-digest', 'run-head', 'source-run-id',
    'current-path', 'current-event', 'duplicate', 'second-attempt'])
def test_exact_source_metadata_or_rebuild_repeat_cannot_be_forged(case, tmp_path, monkeypatch):
    values = source_api(tmp_path, monkeypatch)
    artifact = values['actions/artifacts/15945932359']
    if case == 'artifact-head': artifact['workflow_run']['head_sha'] = 'f' * 40
    if case == 'artifact-id': artifact['id'] = 999
    if case == 'artifact-digest': artifact['digest'] = 'sha256:' + 'f' * 64
    if case == 'run-head': values['actions/runs/47551713243']['head_sha'] = 'f' * 40
    if case == 'source-run-id': values['actions/runs/47551713243']['id'] = 999
    if case == 'current-path': values['actions/runs/123']['path'] = 'AUTHORED-other.yml'
    if case == 'current-event': values['actions/runs/123']['event'] = 'push'
    if case == 'second-attempt': values['actions/runs/123']['run_attempt'] = 2
    if case == 'duplicate':
        h = values['actions/workflows/v6-qc-plaintext.yml/runs?event=workflow_dispatch&per_page=100']
        h['workflow_runs'].append(dict(h['workflow_runs'][0], id=122)); h['total_count'] = 2
    with pytest.raises(ValueError): r.verify_sources()


def test_actual_hash_mismatch_stops_and_never_admits_diagnostic_files(tmp_path, monkeypatch):
    from tools import contract40_completion_inputs_v6 as c, registry_v6_next as prepared
    monkeypatch.setattr(c, 'front_train', lambda directory: {})
    monkeypatch.setattr(prepared, 'load', lambda directory, front: ({}, {'manifest_sha256': 'a' * 64}))
    monkeypatch.setattr(r, 'archive_original_ciphertexts', lambda *args: {'AUTHORED_unchanged_archive': True})
    datasets, contracts = payload_fixture()
    datasets['train-qc'][0]['AUTHORED_extra_metadata'] = True
    monkeypatch.setattr(r, 'derive_datasets', lambda *args: (datasets, {'full_TRAIN_row_roundtrip_equal': True},
                                                          {'AUTHORED_ledger': []}))
    monkeypatch.setattr(r, 'original_contracts', lambda: contracts)
    published = []
    monkeypatch.setattr(e, 'publish', lambda kind, body: published.append(copy.deepcopy(body)))
    args = SimpleNamespace(out=tmp_path / 'packets', public_out=tmp_path / 'public',
        front_registry='AUTHORED', prepared_registry='AUTHORED', historical_source='AUTHORED', history_out='AUTHORED')
    assert r.run_rebuild(args) == 1
    assert published[0]['mismatched_payload_names'] == ['train-qc']
    assert published[0]['source_admitted_for_next_no_fit_preflight'] is False
    assert published[0]['retry_authorized'] is False and published[0]['source_substitution_performed'] is False
    assert published[0]['no_fit_preflight_performed'] is False
    assert published[0]['model_fits_or_inference_performed'] is False
    assert (args.out / 'registry/train-qc.json').is_file()
    assert j.strict_json((args.out / 'manifest.json').read_bytes())['all_pass'] is False
