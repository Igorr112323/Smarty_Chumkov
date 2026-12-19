"""Authored private payloads and mocked API only; no corpus/network in tests."""
import copy
import json
from pathlib import Path
import zlib

import pytest

from tools import auto_v6_evidence as e


@pytest.fixture(scope='module')
def keys(tmp_path_factory):
    pytest.importorskip('cryptography')
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    folder = tmp_path_factory.mktemp('invented-transport-keys')
    private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    key = folder / 'authored-private.pem'; pub = folder / 'authored-public.pem'
    key.write_bytes(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                          serialization.NoEncryption()))
    pub.write_bytes(private.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    return key, pub, e.sha(pub.read_bytes())


def test_crypto_roundtrip_has_no_plaintext_and_fresh_randomness(keys):
    key, pub, digest = keys
    payload = {'schema': 'invented-only', 'document_text': '🦔 Вымышленный закрытый документ.', 'spans': []}
    a, b = e.encrypt(payload, pub), e.encrypt(payload, pub)
    assert a != b and payload['document_text'] not in json.dumps(a, ensure_ascii=False)
    assert e.decrypt(a, key, expected_public_key_sha256=digest) == payload
    assert e.decrypt(b, key, expected_public_key_sha256=digest) == payload
    assert a['header']['plaintext_sha256'] == e.sha(e.canonical(payload))


@pytest.mark.parametrize('mutation', ['aad_sha', 'cipher', 'nonce', 'wrapped', 'extra_header', 'extra_envelope', 'bounded_size'])
def test_aead_rejects_header_ciphertext_and_key_tampering_before_parsing(keys, mutation):
    from cryptography.exceptions import InvalidTag
    key, pub, digest = keys
    packet = e.encrypt({'invented-private': 'never a corpus'}, pub)
    if mutation == 'aad_sha': packet['header']['plaintext_sha256'] = '0'*64
    elif mutation == 'extra_header': packet['header']['ignored'] = 'not allowed'
    elif mutation == 'extra_envelope': packet['ignored'] = 'not allowed'
    elif mutation == 'bounded_size': packet['header']['plaintext_bytes'] = e.MAX_BYTES+1
    else:
        field = {'cipher':'ciphertext', 'nonce':'nonce', 'wrapped':'wrapped_key'}[mutation]
        parent = packet if mutation == 'cipher' else packet['header']
        raw = bytearray(e.un64(parent[field])); raw[0] ^= 1; parent[field] = e.b64(bytes(raw))
    with pytest.raises((ValueError, InvalidTag)): e.decrypt(packet, key, expected_public_key_sha256=digest)


def test_unregistered_public_key_and_weak_rsa_are_refused(keys, tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key, pub, digest = keys
    packet = e.encrypt({'invented': True}, pub)
    with pytest.raises(ValueError): e.decrypt(packet, key, expected_public_key_sha256='0'*64)
    weak = rsa.generate_private_key(public_exponent=65537, key_size=1024)
    path = tmp_path / 'weak.pem'
    path.write_bytes(weak.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    with pytest.raises(ValueError): e.encrypt({'invented': True}, path)


def test_encryption_refuses_symlink_and_hardlink_public_key(keys, tmp_path):
    _, pub, _ = keys
    link = tmp_path / 'linked-public.pem'; link.symlink_to(pub)
    with pytest.raises(ValueError): e.encrypt({}, link)
    hard = tmp_path / 'hard-public.pem'; hard.hardlink_to(pub)
    try:
        with pytest.raises(ValueError): e.encrypt({}, hard)
    finally: hard.unlink()


@pytest.mark.parametrize('value', [{'document_text':'invented'}, {'nested':{'spans':[]}}, {'items':[]},
    {'records':[{'rationale':'invented'}]}, {'pair_id':'invented'}, {'model_output':'invented'},
    {'nested':[{'source_pair_id':'invented'}]}, {'question_text':''}])
def test_public_transport_refuses_text_id_annotation_or_row_payload(value):
    with pytest.raises(ValueError): e.no_plaintext(value)


def test_aggregate_counts_and_ciphertext_are_permitted():
    e.no_plaintext({'pairs':250,'span_count':3,'source_counts':{'invented-source':2},
        'encrypted_packet':{'header':{'plaintext_sha256':'a'*64},'ciphertext':'AAAA'}})


def test_bounded_decompression_and_strict_json():
    with pytest.raises(ValueError): e.unpack(zlib.compress(b'x'*1024), 10)
    with pytest.raises(ValueError): e.unpack(zlib.compress(b'{}')+b'trailing', 2)
    with pytest.raises(ValueError): e.strict_json('{"a":1,"a":2}')
    with pytest.raises(ValueError): e.strict_json('{"a":NaN}')
    assert e.unpack(zlib.compress(b'{}'), 2) == b'{}'
    assert not e.valid_sha(True)


def invented_blind():
    from tools.new_human_v6 import input_sha
    from tools.review_gold_v6 import digest
    items = [{'annotation_id':f'invented-{i}', 'document_text':f'Авторский документ {i}.',
              'model_output':'Авторский ответ.', 'question_text':''} for i in range(250)]
    for r in items: r['input_sha256'] = input_sha(r)
    cohort = digest(sorted([{'annotation_id':r['annotation_id'],'input_sha256':r['input_sha256']} for r in items], key=lambda r:r['annotation_id']))
    return {'schema':'v6-ai250-blind-inputs-v1','cohort_sha256':cohort,'guide_sha256':'a'*64,'items':items}


def test_blind_gate_exact_cohort_fields_and_size():
    payload = invented_blind()
    kwargs = {'cohort_sha256':payload['cohort_sha256'],'guide_sha256':payload['guide_sha256']}
    assert e.blind_payload(payload, **kwargs) is payload
    for change in ('predictions','old_weak_labels','input_text','deleted_row','duplicate_id','cohort_sha'):
        own = copy.deepcopy(payload)
        if change in {'predictions','old_weak_labels'}: own['items'][0][change] = []
        elif change == 'input_text': own['items'][0]['model_output'] = 'Изменено'
        elif change == 'deleted_row': own['items'].pop()
        elif change == 'duplicate_id': own['items'][1]['annotation_id'] = own['items'][0]['annotation_id']
        else: own['cohort_sha256'] = '0'*64
        with pytest.raises(ValueError): e.blind_payload(own, **kwargs)


def test_plaintext_output_cannot_escape_private_area_or_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(e, 'ROOT', tmp_path)
    allowed = tmp_path / '.private/v6-auto/blind-inputs.json'
    assert e.private_output(allowed) == allowed
    for path in (tmp_path/'public.json', tmp_path/'.private/v6-auto/../../public.json'):
        with pytest.raises(ValueError): e.private_output(path)
    allowed.write_text('authored already exists')
    with pytest.raises(ValueError): e.private_output(allowed)
    link = tmp_path/'.private/v6-auto/link'; link.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError): e.private_output(link/'public.json')


def test_public_fetch_reassembles_only_exact_bot_run_sha_and_kind(tmp_path, monkeypatch):
    run = {'id':19,'path':e.WORKFLOW,'head_sha':'b'*40,'run_attempt':1,'event':'workflow_dispatch',
           'status':'completed','conclusion':'success','html_url':'https://github.com/invented','created_at':'2026-01-01T00:00:00Z'}
    report = {'schema':'invented-aggregate','pairs':250,'held_opened':False}
    raw = e.canonical(report)
    frame = {'schema':'v6-auto-public-frame-v1','run_id':'19','head_sha':run['head_sha'],'kind':'qc',
             'part':1,'parts':1,'bytes':len(raw),'sha256':e.sha(raw),'encoding':'zlib-base64','data':e.b64(zlib.compress(raw))}
    body = e.MARKER+'\n```json\n'+json.dumps(frame)+'\n```'
    comments = [{'user':{'login':'github-actions[bot]'},'body':body},
                {'user':{'login':'not-the-bot'},'body':body}]
    monkeypatch.setattr(e, 'gh', lambda path: run if path.startswith('actions/runs/') else comments)
    e.fetch(19, tmp_path)
    assert e.strict_json((tmp_path/'19/qc.json').read_bytes()) == report
    frame['head_sha'] = 'c'*40
    comments[0]['body'] = e.MARKER+'\n```json\n'+json.dumps(frame)+'\n```'
    with pytest.raises(ValueError): e.fetch(19, tmp_path)


def test_public_publish_is_ci_only_and_does_not_send_private_payload(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError): e.publish({'pairs':250}, 'qc')
    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    monkeypatch.setattr(e.subprocess, 'run', lambda *a,**k: (_ for _ in ()).throw(AssertionError('private POST')))
    with pytest.raises(ValueError): e.publish({'document_text':'invented private'}, 'qc')
