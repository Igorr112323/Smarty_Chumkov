"""Authored nested-artifact/ciphertext-only read-only diagnosis regressions."""
import copy
from pathlib import Path

import pytest

from tools import auto_v6_evidence as t, diagnose_qc_preflight_v6 as d
from tools.protocol_common import write_json, sha256


def fixture(tmp_path, *, prefix='v6-auto-public'):
    root = tmp_path / 'AUTHORED-QC'; target = root / prefix if prefix else root
    qc = {'registry_outputs': {}}
    for name in d.keys.NAMES:
        header = {'schema': t.SCHEMA, 'public_key_sha256': sha256(d.ROOT / 'data/v6_auto_transport.pub.pem'),
                  'plaintext_sha256': 'a'*64, 'plaintext_bytes': 99, 'compressed_bytes': 55,
                  'wrapped_key': 'AUTHORED-not-decrypted', 'nonce': 'AUTHORED-not-decrypted'}
        p = target / 'registry' / (name + '.encrypted.json')
        write_json(p, {'header': header, 'ciphertext': 'AUTHORED-not-decrypted'})
        qc['registry_outputs'][name] = {'file': 'registry/' + p.name, 'encrypted_file_sha256': sha256(p),
            'bytes': p.stat().st_size, 'payload_sha256': 'a'*64}
    failure = tmp_path / 'AUTHORED-failure'; chunk = failure / 'encrypted-numerical/chunk-0001.json'
    write_json(chunk, {'header': {'AUTHORED-encrypted-header': True}, 'ciphertext': 'AUTHORED-opaque-trace'})
    report = {'encrypted_numerical_evidence': {'chunks': [{'sha256': sha256(chunk)}],
              'archive_sha256': 'b'*64, 'archive_bytes': 123}}
    return root, failure, qc, report


def test_actual_nested_artifact_paths_are_proven_without_decryption(tmp_path, monkeypatch):
    root, failure, qc, report = fixture(tmp_path)
    monkeypatch.setattr(t, 'decrypt', lambda *a, **kw: pytest.fail('read-only diagnosis must not decrypt any packet'))
    result = d.collect(root, failure, qc, report)
    assert not result['expected_reader_root_packet_present']
    assert result['actual_verified_QC_root_relative_to_download'] == 'v6-auto-public'
    assert result['all_four_exact_TRAIN_ciphertexts_verified'] and result['source_packet_decryption_performed'] is False
    assert result['preflight_repeated'] is False and result['model_operations_performed'] is False
    t.no_plaintext(result)


def test_diagnostic_does_not_assume_a_nested_root_when_not_observed(tmp_path):
    result = d.collect(*fixture(tmp_path, prefix=''))
    assert result['expected_reader_root_packet_present'] and result['actual_verified_QC_root_relative_to_download'] == '.'


def test_duplicate_candidate_artifact_roots_fail_not_pick_first(tmp_path):
    root, failure, qc, report = fixture(tmp_path)
    source = root / 'v6-auto-public/registry/train-qc.encrypted.json'
    target = root / 'OTHER/registry/train-qc.encrypted.json'; target.parent.mkdir(parents=True)
    target.write_bytes(source.read_bytes())
    with pytest.raises(ValueError, match='unique sealed'): d.collect(root, failure, qc, report)


def test_exact_original_ciphertext_and_trace_hashes_required(tmp_path):
    root, failure, qc, report = fixture(tmp_path)
    qc['registry_outputs']['train-qc']['encrypted_file_sha256'] = 'f'*64
    with pytest.raises(ValueError, match='ciphertext identity'): d.collect(root, failure, qc, report)
    root, failure, qc, report = fixture(tmp_path / 'second')
    report['encrypted_numerical_evidence']['chunks'][0]['sha256'] = 'f'*64
    with pytest.raises(ValueError, match='encrypted trace'): d.collect(root, failure, qc, report)


def test_source_aliases_and_traversal_not_treated_as_authorized_artifact(tmp_path):
    root, failure, qc, report = fixture(tmp_path)
    source = root / 'v6-auto-public/registry/train-qc.encrypted.json'
    moved = tmp_path / 'AUTHORED-real.json'; source.rename(moved); source.symlink_to(moved)
    with pytest.raises(ValueError, match='linked'): d.collect(root, failure, qc, report)


def test_diagnosis_plan_is_readonly_and_source_bound():
    p = d.check_plan()
    assert p['preflight_execution_authorized'] is False and p['packet_decryption_authorized'] is False
    assert p['model_operations_authorized'] is False and p['source_failed_run'] == 47564905803


def test_real_workflow_relative_download_paths_have_the_same_prefix_proof(tmp_path, monkeypatch):
    root, failure, qc, report = fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = d.collect(Path(root.name), Path(failure.name), qc, report)
    assert result['actual_verified_QC_root_relative_to_download'] == 'v6-auto-public'
