"""Real authored five-volume ZIP/7z fixtures, not legal-source payloads."""
from bisect import bisect_right
from hashlib import sha256
import io
import json
from pathlib import Path
import stat
import struct
import zipfile

import pytest

from tools import v7_legal_python_archive as a
from tools import v7_legal_transport as old


def split_fixture(tmp_path, *, names=('acts/a.xml', 'acts/b.xml', 'notice.txt'), linked=False, cd_spans=False, zip64=False):
    buffer = io.BytesIO()
    payload = {name: (b'<AUTHORED>'+b'A'*4096+b'</AUTHORED>') for name in names}
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED) as packet:
        for name in names:
            info = zipfile.ZipInfo(name)
            if linked: info.create_system = 3; info.external_attr = (stat.S_IFLNK | 0o777) << 16
            packet.writestr(info, payload[name])
    raw = bytearray(buffer.getvalue())
    end = raw.rfind(b'PK\x05\x06'); fields = list(a.END.unpack(raw[end:end+a.END.size]))
    cd_start, cd_size = fields[6], fields[5]
    cuts = [cd_start//5, cd_start*2//5, cd_start*3//5, cd_start+cd_size//2 if cd_spans else cd_start]
    starts = [0, *cuts]
    cursor = cd_start
    for _ in names:
        values = list(a.CD.unpack(raw[cursor:cursor+a.CD.size])); offset = values[-1]
        disk = bisect_right(starts, offset)-1; values[-1] = offset-starts[disk]; values[13] = disk
        raw[cursor:cursor+a.CD.size] = a.CD.pack(*values)
        cursor += a.CD.size+values[10]+values[11]+values[12]
    cd_disk = bisect_right(starts, cd_start)-1
    fields[1], fields[2], fields[3], fields[6] = 4, cd_disk, len(names), cd_start-starts[cd_disk]
    if zip64:
        record = struct.pack('<4sQ2H2I4Q', b'PK\x06\x06', 44, 45, 45, 4, cd_disk, len(names), len(names), cd_size, fields[6])
        locator = struct.pack('<4sIQI', b'PK\x06\x07', 4, end-starts[4], 5)
        fields[1], fields[2], fields[3], fields[4], fields[5], fields[6] = 0xffff, 0xffff, 0xffff, 0xffff, 0xffffffff, 0xffffffff
        raw[end:end+a.END.size] = record+locator+a.END.pack(*fields)
    else:
        raw[end:end+a.END.size] = a.END.pack(*fields)
    directory = tmp_path / 'legal-source/volumes'; directory.mkdir(parents=True)
    archive = directory / 'corpus_xml_lite.zip'
    paths = a.volume_paths(archive)
    for path, start, stop in zip(paths, starts, [*cuts, len(raw)]): path.write_bytes(raw[start:stop])
    return archive, payload


@pytest.mark.parametrize('cd_spans,zip64', [(False, False), (True, False), (False, True), (True, True)])
def test_original_disk_coordinates_and_CRC_extract_exact_same_content_without_CLI_or_mutation(tmp_path, monkeypatch, cd_spans, zip64):
    archive, payload = split_fixture(tmp_path, cd_spans=cd_spans, zip64=zip64)
    paths = a.volume_paths(archive); before = {path.name: sha256(path.read_bytes()).hexdigest() for path in paths}
    monkeypatch.setattr(old.subprocess, 'run', lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError('no CLI extraction')))
    listing = a.listing(archive); entries, others = old.archive_members(listing)
    assert [entry['path'] for entry in entries] == ['acts/a.xml', 'acts/b.xml']
    assert others == [{'path': 'notice.txt', 'reason': 'non_XML_other_material_not_extracted'}]
    target = tmp_path / 'XML'
    a.extract(archive, target, entries, listing_file=tmp_path / 'explicit-list.txt')
    assert {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()} == {'acts/a.xml', 'acts/b.xml'}
    for entry in entries: assert (target / entry['path']).read_bytes() == payload[entry['path']]
    report = json.loads((archive.parent.parent / 'alternative-reader.json').read_text())
    assert report['all_member_output_SHA_checks_pass']
    assert report['observed_original_volume_sha256'] == before
    assert {path.name: sha256(path.read_bytes()).hexdigest() for path in paths} == before
    assert report['reader'] == 'python_stdlib_explicit_split_ZIP_disk_coordinates'
    assert not report['XML_parsed'] and not report['source_bytes_mutated']


@pytest.mark.parametrize('name', ['../escape.xml', '/absolute.xml', 'act/../escape.xml', 'act/./alias.xml', 'bad\\file.xml', 'bad\nfile.xml'])
def test_unsafe_source_members_FAIL_before_extraction(tmp_path, name):
    archive, _ = split_fixture(tmp_path, names=(name, 'safe.xml'))
    with pytest.raises(ValueError): a.listing(archive)
    assert not (tmp_path / 'XML').exists()


def test_links_and_original_duplicate_members_FAIL_before_extraction(tmp_path):
    archive, _ = split_fixture(tmp_path, linked=True)
    with pytest.raises(ValueError, match='linked/device/encrypted'): a.listing(archive)


def test_no_implicit_XML_only_subset_to_evade_original_complete_pool_resource_gate(tmp_path, monkeypatch):
    archive, _ = split_fixture(tmp_path)
    monkeypatch.setattr(a.p, 'MAX_TOTAL_XML_BYTES', 10)
    with pytest.raises(ValueError, match='never silently shrink'): a.listing(archive)


def test_intake_listing_to_extraction_volume_SHA_change_is_FAIL(tmp_path):
    archive, _ = split_fixture(tmp_path)
    entries, _ = old.archive_members(a.listing(archive))
    path = a.volume_paths(archive)[0]; raw = bytearray(path.read_bytes()); raw[100] ^= 1; path.write_bytes(raw)
    with pytest.raises(ValueError, match='same original volume SHA'):
        a.extract(archive, tmp_path/'XML', entries, listing_file=tmp_path/'list.txt')


def test_corrupt_original_member_fails_native_CRC_even_with_consistent_container_SHA(tmp_path):
    archive, _ = split_fixture(tmp_path)
    path = a.volume_paths(archive)[0]; raw = bytearray(path.read_bytes()); raw[100] ^= 1; path.write_bytes(raw)
    entries, _ = old.archive_members(a.listing(archive))
    with pytest.raises(zipfile.BadZipFile, match='CRC'):
        a.extract(archive, tmp_path/'XML', entries, listing_file=tmp_path/'list.txt')


def test_original_nonarchive_is_diagnosed_not_fallback_source_or_CLI(tmp_path):
    directory = tmp_path/'source/volumes'; directory.mkdir(parents=True)
    archive = directory/'corpus_xml_lite.zip'
    for path in a.volume_paths(archive): path.write_bytes(b'AUTHORED NOT AN ARCHIVE')
    with pytest.raises(ValueError, match='end directory missing'): a.listing(archive)
    observation = json.loads((archive.parent.parent/'alternative-reader-observation.json').read_text())
    assert not observation['CLI_7z_called'] and not observation['XML_parsed']


def test_py7zr_used_only_for_actual7z_format_and_exact_member_allowlist(tmp_path):
    py7zr = pytest.importorskip('py7zr')
    buffer = io.BytesIO()
    with py7zr.SevenZipFile(buffer, mode='w') as packet:
        packet.writestr(b'<AUTHORED>only</AUTHORED>', 'act/unit.xml')
        packet.writestr(b'NOTICE NOT TRAINING', 'notice.txt')
    raw = buffer.getvalue(); directory = tmp_path/'source/volumes'; directory.mkdir(parents=True)
    archive = directory/'corpus_xml_lite.zip'; paths = a.volume_paths(archive)
    cuts = [0, len(raw)//5, 2*len(raw)//5, 3*len(raw)//5, 4*len(raw)//5, len(raw)]
    for path, start, end in zip(paths, cuts, cuts[1:]): path.write_bytes(raw[start:end])
    entries, _ = old.archive_members(a.listing(archive))
    a.extract(archive, tmp_path/'XML', entries, listing_file=tmp_path/'list.txt')
    assert (tmp_path/'XML/act/unit.xml').read_bytes() == b'<AUTHORED>only</AUTHORED>'
    assert not (tmp_path/'XML/notice.txt').exists()
    assert json.loads((archive.parent.parent/'alternative-reader.json').read_text())['reader'] == 'py7zr_1_0_0_original_7z'


def test_zip64_extra_fields_include_original_disk_and_offset_in_the_declared_order():
    extra = struct.pack('<HHQQQI', 1, 28, 30, 20, 10, 4)
    assert a.extra_zip64(extra, 0xffffffff, 0xffffffff, 0xffffffff, 0xffff) == (30, 20, 10, 4)
    with pytest.raises(ValueError, match='truncated'): a.extra_zip64(extra[:-1], 0xffffffff, 0xffffffff, 0xffffffff, 0xffff)


def test_same_old_intake_and_manifest_last_are_used_by_real_Python_archive_adapter(tmp_path, monkeypatch):
    import shutil
    from tests.test_v7_legal_transport import source_ci, contracts
    from tools import v7_legal_prepare as p
    source_ci(monkeypatch)
    archive, payload = split_fixture(tmp_path/'authored-volume-fixture')
    root = tmp_path/'ci-checkout'; root.mkdir()
    for name in (p.APPROVAL, p.LICENSE_RESOLUTION, p.EXCLUSIONS):
        target = root/name; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p.ROOT/name, target)
    from tools.protocol_common import write_json
    write_json(root/p.COMMON_PLAN, {'AUTHORED': 'final plan fixture'})
    common = {'legal_license_resolution_sha256': p.sha256(root/p.LICENSE_RESOLUTION)}
    monkeypatch.setattr(p, 'approved_scope', lambda **kw: ({}, common))
    data, md5, _ = contracts()
    monkeypatch.setattr(old, 'pinned_metadata', lambda name,*args,**kw: data if name == 'data.txt' else md5 if name == 'md5sum.txt' else b'AUTHORED METADATA')
    def volume(spec, target, **kwargs):
        shutil.copyfile(archive.parent/spec['name'], target)
        return {'name': spec['name'], 'bytes': target.stat().st_size, 'md5': spec['md5'], 'sha256': p.sha256(target)}
    monkeypatch.setattr(old, 'download_volume', volume)
    seal = a.source_job(root=root)
    manifest = p.read(root/p.SOURCE_MANIFEST)
    assert not seal['XML_parsing_started'] and not manifest['source_XML_parsed']
    assert seal['volume_count'] == 5 and seal['manifest_sha256'] == p.sha256(root/p.SOURCE_MANIFEST)
    assert {v['path']: v['sha256'] for v in manifest['xml_files']} == {
        'xml/'+name: sha256(raw).hexdigest() for name,raw in payload.items() if name.endswith('.xml')}
    assert not (root/p.OUT).exists()
    assert p.read(root/p.SOURCE_DIRECTORY/'alternative-reader.json')['all_member_output_SHA_checks_pass']
