"""Read-only error-ciphertext export: authored-only no decryption or selection."""
from pathlib import Path

import pytest

from tools import export_qc_completion_failure_trace_v6 as e, auto_v6_evidence as t
from tools.protocol_common import write_json,sha256


def fixture(tmp_path):
    chunk = tmp_path / 'encrypted-numerical/chunk-0001.json'
    header = {k: 'AUTHORED-opaque' for k in t.HEADER_FIELDS}
    header.update(schema=t.SCHEMA,public_key_sha256=sha256(e.ROOT/'data/v6_auto_transport.pub.pem'))
    write_json(chunk, {'header':header,'ciphertext':'AUTHORED-opaque-error'})
    f = {'encrypted_numerical_evidence':{'chunks':[{'file':'encrypted-numerical/chunk-0001.json','sha256':sha256(chunk)}],
          'archive_sha256':'a'*64,'archive_bytes':123}}
    return chunk, f


def test_exports_only_same_existing_ciphertext_without_decrypting(tmp_path,monkeypatch):
    chunk,f=fixture(tmp_path)
    monkeypatch.setattr(t,'decrypt',lambda *a,**kw:pytest.fail('no decrypt in read-only export'))
    v=e.collect(tmp_path,f);t.no_plaintext(v)
    assert v['source_ciphertext_sha256']==sha256(chunk) and v['additional_preflight_authorized'] is False
    assert v['source_packets_downloaded_or_opened'] is False and v['preflight_or_model_execution_performed'] is False


@pytest.mark.parametrize('case',['hash','duplicate','linked'])
def test_ambiguous_tampered_or_linked_error_trace_is_refused(tmp_path,case):
    chunk,f=fixture(tmp_path)
    if case=='hash':f['encrypted_numerical_evidence']['chunks'][0]['sha256']='f'*64
    if case=='duplicate':
        other=tmp_path/'OTHER/chunk-0001.json';other.parent.mkdir();other.write_bytes(chunk.read_bytes())
    if case=='linked':
        real=tmp_path/'AUTHORED-real.json';chunk.rename(real);chunk.symlink_to(real)
    with pytest.raises((ValueError,FileNotFoundError)):e.collect(tmp_path,f)


def test_readonly_scope_and_all_pins():
    p=e.check_plan()
    assert p['source_failed_run']==47568258964 and p['preflight_or_model_execution_authorized'] is False
