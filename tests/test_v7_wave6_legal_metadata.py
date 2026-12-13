"""Authored URL/checksum metadata only. No corpus, archive, XML, model or network."""
from copy import deepcopy
import hashlib
import pytest
from tools import v7_legal_transport as old, v7_wave6_legal_metadata as repair


def fixture(kind='bsd'):
    expected={f'corpus_xml_lite.{ext}':str(i)*32 for i,ext in enumerate(('z01','z02','z03','z04','zip'),1)}
    all_values={'corpus_xml_full.zip':'a'*32,**expected}
    data=('\r\n'.join(old.BASE_URL+name for name in all_values)+'\r\n').encode()
    lines=[f'MD5({name})= {md5}' if kind=='bsd' else f'{md5}  {name}' for name,md5 in all_values.items()]
    raw=('\r\n'.join(lines)+'\r\n').encode()
    approval={'metadata_files':{},'upstream_payload_manifest':{'lite_volume_md5':expected}}
    bind(approval,'data.txt',data);bind(approval,'md5sum.txt',raw)
    return data,raw,approval


def bind(approval,name,raw):
    approval['metadata_files'][name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def test_exact_BSD_format_repair_returns_only_original_five_lite_volumes_not_full():
    data,raw,approval=fixture();before=deepcopy(approval)
    with pytest.raises(ValueError,match='upstream filename/MD5'):old.volume_contract(data,raw,approval)
    result=repair.volume_contract(data,raw,approval)
    assert len(result)==5 and all('corpus_xml_lite.' in x['name'] for x in result)
    assert {x['name']:x['md5'] for x in result}==approval['upstream_payload_manifest']['lite_volume_md5']
    assert approval==before and raw.startswith(b'MD5(')


def test_GNU_contract_remains_exactly_identical_to_frozen_function():
    data,raw,approval=fixture('gnu')
    assert repair.volume_contract(data,raw,approval)==old.volume_contract(data,raw,approval)


@pytest.mark.parametrize('role',['data.txt','md5sum.txt'])
def test_source_metadata_identity_is_checked_before_format_normalization(role):
    data,raw,approval=fixture()
    with pytest.raises(ValueError,match='ORIGINAL'):
        repair.volume_contract(data+b'\n' if role=='data.txt' else data,raw+b'\n' if role=='md5sum.txt' else raw,approval)


@pytest.mark.parametrize('suffix',[b'MD5(corpus_xml_lite.zip)= '+b'5'*32,b'5'*32+b'  corpus_xml_lite.zip'])
def test_duplicate_even_equal_or_mixed_syntax_is_not_an_override(suffix):
    data,raw,approval=fixture();raw+=suffix+b'\r\n';bind(approval,'md5sum.txt',raw)
    with pytest.raises(ValueError,match='duplicate'):repair.volume_contract(data,raw,approval)


@pytest.mark.parametrize('bad_line',[b'MD5(../corpus_xml_lite.zip)= '+b'5'*32,b'MD5(corpus_xml_lite.zip)= '+b'x'*32,b'MD5(corpus_xml_lite.zip) = '+b'5'*32])
def test_no_path_alias_unknown_checksum_or_new_metadata_format(bad_line):
    data,raw,approval=fixture();raw+=bad_line+b'\r\n';bind(approval,'md5sum.txt',raw)
    with pytest.raises(ValueError,match='syntax'):repair.volume_contract(data,raw,approval)


def test_exact_original_approved_BSD_metadata_bytes_regression_no_network():
    from pathlib import Path
    from tools import v7_legal_prepare as admission
    root=Path(__file__).resolve().parent.parent
    approval=admission.read(root/admission.APPROVAL)
    payloads={}
    for name in ('data.txt','md5sum.txt'):
        raw=(root/'tests/fixtures/v7-wave6'/('ruslawod-'+name)).read_bytes()
        spec=approval['metadata_files'][name]
        assert len(raw)==spec['bytes']
        assert hashlib.sha256(raw).hexdigest()==spec['sha256']
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==spec['git_blob_sha1']
        assert b'\r\n' in raw
        payloads[name]=raw
    with pytest.raises(ValueError,match='upstream filename/MD5'):
        old.volume_contract(payloads['data.txt'],payloads['md5sum.txt'],approval)
    result=repair.volume_contract(payloads['data.txt'],payloads['md5sum.txt'],approval)
    assert len(result)==5
    assert {x['name']:x['md5'] for x in result}==approval['upstream_payload_manifest']['lite_volume_md5']
    assert all(x['url']==old.BASE_URL+x['name'] and '_lite.' in x['name'] for x in result)


def test_no_source_URL_or_approved_checksum_substitution():
    data,raw,approval=fixture();changed=data.replace(b'/rulawtexts/',b'/other-source/')
    bind(approval,'data.txt',changed)
    with pytest.raises(ValueError,match='all five'):repair.volume_contract(changed,raw,approval)
    data,raw,approval=fixture();approval['upstream_payload_manifest']['lite_volume_md5']['corpus_xml_lite.zip']='a'*32
    with pytest.raises(ValueError,match='all five'):repair.volume_contract(data,raw,approval)
