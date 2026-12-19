# SPDX-License-Identifier: MIT
"""Authored resource sizes/split ZIPs only; no legal-source download."""
import json
from pathlib import Path

import pytest

from tools import v7_wave7_legal_resources as r,v7_legal_prepare as old,v7_legal_transport as t,v7_legal_python_archive as archive
from tools.protocol_common import sha256
from tools.auto_v6_evidence import no_plaintext


def expected():return {f'corpus_xml_lite.{x}':'a'*64 for x in ('z01','z02','z03','z04','zip')}
def listing(size,name='acts/authored.xml'):return f'Path = {name}\nSize = {size}\nFolder = -\nEncrypted = -'


def test_only_scoped_XML_limit_is_amended_and_restored_with_durable_rationale(tmp_path):
    before=old.MAX_XML_BYTES
    with pytest.raises(ValueError,match='resource budget'):t.archive_members(listing(64*1024**2))
    with r.resources(tmp_path,expected()):
        assert old.MAX_XML_BYTES==256*1024**2
        entries,other=t.archive_members(listing(64*1024**2));assert entries==[{'path':'acts/authored.xml','bytes':64*1024**2}]
        assert not other
    assert old.MAX_XML_BYTES==before==32*1024**2
    with pytest.raises(ValueError,match='resource budget'):t.archive_members(listing(64*1024**2))
    report=json.loads((tmp_path/'resource-guard-aggregate.json').read_text())
    assert report['above_previous_32MiB']==1 and report['maximum_XML_member_bytes']==64*1024**2
    assert not any(report['exact_violation_class_counts'].values())
    assert 'engineering' in (tmp_path/'resource-amendment-journal.jsonl').read_text()
    no_plaintext(report)


@pytest.mark.parametrize('size',[0,256*1024**2+1])
def test_next_exact_member_guard_disjunct_is_saved_before_failure_and_never_auto_raised_again(tmp_path,size):
    with pytest.raises(ValueError,match='resource budget'):
        with r.resources(tmp_path,expected()):t.archive_members(listing(size))
    assert old.MAX_XML_BYTES==32*1024**2
    native=json.loads((tmp_path/'native-exact-member-resource-inventory.json').read_text())
    assert native['entries'][0]['path']=='acts/authored.xml'
    kind='XML_MEMBER_EMPTY' if size==0 else 'XML_MEMBER_BYTES_GT_256MiB'
    assert native['entries'][0]['violations']==[kind]
    aggregate=json.loads((tmp_path/'resource-guard-aggregate.json').read_text())
    assert aggregate['exact_violation_class_counts'][kind]==1 and aggregate['first_offender_bytes']==size
    assert 'path' not in aggregate and 'first_offender_path_sha256' in aggregate


def test_total_and_count_guards_are_NOT_relaxed_and_exact_aggregate_diagnosis_is_available(tmp_path):
    # SeventeenGiB represented as68 metadata entries, not allocated RAM/payload.
    text='\n\n'.join(listing(256*1024**2,f'acts/{i}.xml') for i in range(68))
    with pytest.raises(ValueError,match='complete XML pool'):
        with r.resources(tmp_path,expected()):t.archive_members(text)
    report=json.loads((tmp_path/'resource-guard-aggregate.json').read_text())
    assert report['exact_violation_class_counts']['COMPLETE_XML_TOTAL_BYTES_GT_16GiB']==4
    assert old.MAX_XML_FILES==400000 and old.MAX_TOTAL_XML_BYTES==16*1024**3
    assert r.POLICY['XML_file_count_maximum']==400000 and r.POLICY['other_count_total_compressed_byte_limits_changed'] is False


@pytest.mark.parametrize('name',['../authored.xml','/absolute.xml','acts/./authored.xml'])
def test_permitted_size_does_not_weaken_paths_or_original_member_parser(tmp_path,name):
    with pytest.raises(ValueError):
        with r.resources(tmp_path,expected()):t.archive_members(listing(64*1024**2,name))


def test_all_five_volume_SHA_values_must_match_prior_observation_before_any_archive_listing(tmp_path,monkeypatch):
    monkeypatch.setattr(archive,'volume_paths',lambda _:list(tmp_path.glob('*.zip')))
    file=tmp_path/'corpus_xml_lite.zip';file.write_bytes(b'authored bytes')
    monkeypatch.setattr(archive,'listing',lambda _:pytest.fail('must authenticate first'))
    with pytest.raises(ValueError,match='SHA256 differs'):r.same_source_listing(file,expected(),tmp_path)
    assert '"matches": false' in (tmp_path/'resource-amendment-journal.jsonl').read_text()


def test_authored_split_ZIP_stream_output_SHA_parity_and_no_mutation_survive_scoped_amendment(tmp_path):
    from test_v7_legal_python_archive import split_fixture
    path,payload=split_fixture(tmp_path);identities={f.name:sha256(f) for f in archive.volume_paths(path)}
    with r.resources(tmp_path/'new-journal',identities) as checked:
        text=checked(path);entries,_=t.archive_members(text)
        archive.extract(path,tmp_path/'out-XML',entries,listing_file=tmp_path/'members.txt')
    assert {f.name:sha256(f) for f in archive.volume_paths(path)}==identities
    assert (tmp_path/'out-XML/acts/a.xml').read_bytes()==payload['acts/a.xml']
    assert json.loads((path.parent.parent/'alternative-reader.json').read_text())['all_member_output_SHA_checks_pass']


def test_UTF8_noDTD_entities_and_original_source_schema_are_still_enforced_under256MiB(tmp_path):
    with r.resources(tmp_path,expected()):
        for raw in (b'<!DOCTYPE x><act/>',b'<!ENTITY x "hi"><act/>',b'<AUTHORED/>'):
            with pytest.raises(ValueError):old.decode_ruslawod_xml(raw,identifier='authored',payload_sha256='a'*64)
