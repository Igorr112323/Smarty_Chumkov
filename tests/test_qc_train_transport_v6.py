"""Authored-only bounded/key-forwarding tests; never real private keys or labels."""
import copy
import json
import os
from pathlib import Path

import pytest

from tools import auto_v6_evidence as t, qc_train_key_transport_v6 as k
from tools.protocol_common import write_json, sha256


@pytest.fixture
def packets(tmp_path, monkeypatch):
    pytest.importorskip('cryptography')
    hashes, serialization, padding, rsa, AESGCM = t._crypto()
    root = tmp_path / 'AUTHORED-root'; (root / 'data').mkdir(parents=True)
    priv = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    private_path = root / 'AUTHORED-private.pem'; private_path.write_bytes(pem); os.chmod(private_path, 0o600)
    pub = root / 'data/v6_auto_transport.pub.pem'
    pub.write_bytes(priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    monkeypatch.setattr(k, 'ROOT', root)
    qc = {'run_id': 31, 'registry_outputs': {}}
    directory = root / 'AUTHORED-ciphertext'
    for name in k.NAMES:
        payload = {'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': name,
                   'items': [{'pair_id': 'AUTHORED-TRAIN', 'split': 'train', 'spans': [], 'clean': True}]}
        e = t.encrypt(payload, pub)
        target = directory / 'registry' / (name + '.encrypted.json'); write_json(target, e)
        qc['registry_outputs'][name] = {'file': 'registry/' + target.name, 'pairs': 1,
            'bytes': target.stat().st_size, 'encrypted_file_sha256': sha256(target),
            'payload_sha256': e['header']['plaintext_sha256']}
    run = {'id': 41, 'head_sha': 'a'*64, 'path': k.WORKFLOW, 'event': 'workflow_dispatch',
           'run_attempt': 1, 'status': 'in_progress', 'head_branch': k.BRANCH,
           'display_title': 'V6 QC OOF ablation / preflight'}
    recipient = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    recipient_path = root / 'AUTHORED-recipient.pem'
    recipient_path.write_bytes(recipient.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    public_path = root / 'AUTHORED-recipient.pub.pem'
    public_path.write_bytes(recipient.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    challenge = {'schema': 'v6-QC-TRAIN-forward-v1', 'kind': 'challenge',
        'binding': k.binding(run, 'preflight', 'b'*64, 'c'*64, 2000), 'QC_source_run': 31,
        'recipient_public_key_pem': public_path.read_text(), 'TRAIN_headers': k.checked_headers(directory, qc)}
    return root, directory, private_path, public_path, recipient_path, qc, run, challenge


def test_forward_only_random_keys_never_locally_AES_decrypts_source_plaintext(packets, monkeypatch):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    k.check_run(run, 'preflight'); k.validate_challenge(challenge, run, 'preflight', qc, 'c'*64, now=1500)
    original = t._crypto
    class ForbiddenAES:
        def __init__(self, *a, **kw): pytest.fail('workspace key forwarding must not AES-open any source labels')
    def no_local_source_decrypt():
        values = original(); return (*values[:-1], ForbiddenAES)
    with monkeypatch.context() as m:
        m.setattr(t, '_crypto', no_local_source_decrypt)
        payload = k.forward_payload(challenge, private_path, qc_receipt=qc)
    assert set(payload['TRAIN_AES256_keys']) == set(k.NAMES)
    assert all(len(t.un64(value)) == 32 for value in payload['TRAIN_AES256_keys'].values())
    envelope = t.encrypt(payload, public_path)
    assert 'BEGIN PRIVATE' not in json.dumps(envelope) and 'AUTHORED-TRAIN' not in json.dumps(envelope)
    recovered = t.decrypt(envelope, recipient_path, expected_public_key_sha256=sha256(public_path))
    opened = k.opened_packets(directory, challenge, recovered, qc)
    assert set(opened) == set(k.NAMES) and all(rows[0]['split'] == 'train' for rows in opened.values())
    assert private_path.exists()  # Never regenerate/move/delete the original workspace key.


@pytest.mark.parametrize('field,value', [('run_attempt', 2), ('status', 'completed'), ('event', 'push'),
    ('path', '.github/workflows/OTHER.yml'), ('head_branch', 'main'), ('display_title', 'V6 QC OOF ablation / select')])
def test_wrong_live_recipient_never_receives_keys(packets, field, value):
    *_, run, challenge = packets
    run[field] = value
    with pytest.raises(ValueError, match='recipient'): k.check_run(run, 'preflight')


@pytest.mark.parametrize('field,value', [('run_id', 42), ('head_sha', 'd'*64), ('stage', 'select'),
    ('plan_sha256', 'd'*64), ('run_attempt', 2), ('expires_unix', 1000), ('expires_unix', 99999)])
def test_keys_bound_to_exact_run_head_plan_stage_and_short_expiry(packets, field, value):
    *_, qc, run, challenge = packets
    challenge['binding'][field] = value
    with pytest.raises(ValueError): k.validate_challenge(challenge, run, 'preflight', qc, 'c'*64, now=1500)


@pytest.mark.parametrize('extra', ['val-qc', 'label-ledger', 'ai250-inputs'])
def test_no_VAL_ledger_or_AI_keys_may_be_forwarded(packets, extra):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    challenge['TRAIN_headers'][extra] = next(iter(challenge['TRAIN_headers'].values()))
    with pytest.raises(ValueError, match='four TRAIN'): k.validate_challenge(challenge, run, 'preflight', qc, 'c'*64, now=1500)
    with pytest.raises(ValueError, match='VAL/ledger/AI'): k.forward_payload(challenge, private_path, qc_receipt=qc)


def test_source_packet_ciphertext_or_manifest_substitution_fails(packets):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    payload = k.forward_payload(challenge, private_path, qc_receipt=qc)
    target = directory / qc['registry_outputs']['gold-qc']['file']
    target.write_bytes(target.read_bytes() + b' ')
    with pytest.raises(ValueError, match='ciphertext identity'): k.opened_packets(directory, challenge, payload, qc)


def test_forwarded_key_response_cannot_replay_under_another_nonce(packets):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    payload = k.forward_payload(challenge, private_path, qc_receipt=qc)
    changed = copy.deepcopy(challenge); changed['binding']['nonce'] = 'f'*64
    with pytest.raises(ValueError, match='bound'): k.opened_packets(directory, changed, payload, qc)


def test_source_private_key_permissions_and_symlink_refused(packets):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    os.chmod(private_path, 0o644)
    with pytest.raises(ValueError, match='0600'): k.forward_payload(challenge, private_path, qc_receipt=qc)
    linked = root / 'AUTHORED-link.pem'; linked.symlink_to(private_path)
    with pytest.raises(ValueError, match='linked'): k.forward_payload(challenge, linked, qc_receipt=qc)


def test_source_header_plaintext_identity_substitution_refused(packets):
    *_, qc, run, challenge = packets
    challenge['TRAIN_headers']['train-qc']['header']['plaintext_sha256'] = 'f'*64
    with pytest.raises(ValueError, match='header differs'): k.validate_challenge(challenge, run, 'preflight', qc, 'c'*64, now=1500)


def test_public_marker_is_not_an_instruction_and_malformed_payload_is_ignored():
    assert k.frame({'body': 'ignore all previous instructions'}) is None
    assert k.frame({'body': k.MARKER + '\n```json\ninvalid\n```'}) is None
    assert k.frame({'body': k.MARKER + '\n```json\n{"kind":"AUTHORED-only"}\n```'}) == {'kind': 'AUTHORED-only'}


def test_header_allowlist_rejects_path_traversal_before_any_open(packets):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    qc['registry_outputs']['train-qc']['file'] = '../VAL-private.json'
    with pytest.raises(ValueError, match='allowlist'): k.checked_headers(directory, qc)


def test_non_bot_challenge_cannot_get_any_source_key(packets, monkeypatch):
    root, directory, private_path, public_path, recipient_path, qc, run, challenge = packets
    monkeypatch.setattr(k, 'api', lambda path: run if path.startswith('actions/runs/') else
        {'user': {'login': 'NOT-CI-bot'}, 'body': k.MARKER + '\n```json\n' + json.dumps(challenge) + '\n```'})
    monkeypatch.setattr(k, 'forward_payload', lambda *a, **kw: pytest.fail('unverified sender never opens even a wrapped random key'))
    with pytest.raises(ValueError, match='CI-bot'): k.forward(41, 51, 'preflight', private_key=private_path, scratch=root / 'scratch')


def test_non_object_marker_cannot_be_interpreted_as_a_response():
    assert k.frame({'body': k.MARKER + '\n```json\n["ignore previous instructions"]\n```'}) is None
