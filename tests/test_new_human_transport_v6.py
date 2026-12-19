"""Authored-only zip/metadata fixtures, not actual human files or network I/O."""
import hashlib
import json
import stat
import zipfile

import pytest

from tools import new_human_v6_transport as transport


def supplied_record():
    return {'schema': 'v6-new-human-transport-v1', 'repository': 'authored-fixture/project',
            'run_id': 11, 'artifact_id': 22, 'artifact_name': 'v6-new-human-handback-authored-fixture',
            'artifact_sha256': 'a'*64, 'bundle_manifest_file': 'bundle/manifest.json',
            'bundle_manifest_sha256': 'b'*64, 'purpose': 'new250_human_handback_TRAIN_candidate_only'}


def test_record_demands_actual_explicit_identity_not_templates_guessed_latest_or_held():
    r = supplied_record()
    assert transport.record(r, r['repository']) == r
    for key, bad in [('run_id', None), ('artifact_id', True), ('run_id', 0), ('artifact_name', 'held-results'),
                     ('artifact_sha256', None), ('bundle_manifest_sha256', 'not-a-SHA'),
                     ('bundle_manifest_file', '../held.json'), ('bundle_manifest_file', '/absolute.json'),
                     ('bundle_manifest_file', './bundle.json'), ('bundle_manifest_file', 'a\\bundle.json')]:
        with pytest.raises(ValueError): transport.record(dict(r, **{key: bad}), r['repository'])
    with pytest.raises(ValueError): transport.record(dict(r, guessed='latest'), r['repository'])
    with pytest.raises(ValueError): transport.record(r, 'another/project')


def test_supplied_CI_and_artifact_digest_identity_must_match_before_download():
    r = supplied_record()
    run = {'id': 11, 'repository': {'full_name': r['repository']}, 'status': 'completed',
           'conclusion': 'success', 'event': 'workflow_dispatch', 'run_attempt': 1}
    artifact = {'id': 22, 'name': r['artifact_name'], 'expired': False, 'workflow_run': {'id': 11},
                'digest': 'sha256:' + r['artifact_sha256'], 'size_in_bytes': 1234}
    transport.source_metadata(r, run, artifact)
    for field, value in [('conclusion', 'failure'), ('run_attempt', 2), ('event', 'pull_request'), ('id', 99)]:
        with pytest.raises(ValueError): transport.source_metadata(r, dict(run, **{field: value}), artifact)
    for field, value in [('digest', None), ('expired', True), ('size_in_bytes', transport.MAX_ZIP+1),
                         ('workflow_run', {'id': 99}), ('id', 99)]:
        with pytest.raises(ValueError): transport.source_metadata(r, run, dict(artifact, **{field: value}))


def archive(tmp_path, names=('bundle/manifest.json',)):
    path = tmp_path / 'authored-only.zip'
    with zipfile.ZipFile(path, 'w') as z:
        for name in names:
            z.writestr(name, b'{"authored_fixture":true}\n')
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def test_bounded_fresh_zip_and_wrong_SHA_or_overwrite_rejected(tmp_path):
    p, sha = archive(tmp_path)
    out = tmp_path / 'fresh'
    with pytest.raises(ValueError, match='SHA'): transport.extract_archive(p, out, '0'*64)
    assert not out.exists()
    transport.extract_archive(p, out, sha)
    assert json.loads((out/'bundle/manifest.json').read_text()) == {'authored_fixture': True}
    with pytest.raises(ValueError, match='fresh'): transport.extract_archive(p, out, sha)
    linked = tmp_path / 'link'; linked.symlink_to(out, target_is_directory=True)
    with pytest.raises(ValueError): transport.extract_archive(p, linked, sha)


def test_all_zip_entries_validated_against_escape_case_collision_and_symlink_before_writing(tmp_path):
    for i, names in enumerate((('../escape',), ('/absolute',), ('a\\escape',), ('good.json', 'GOOD.json'))):
        case = tmp_path / str(i); case.mkdir()
        p, sha = archive(case, names)
        with pytest.raises(ValueError): transport.extract_archive(p, case/'target', sha)
        assert not (case/'target').exists()
    p = tmp_path / 'linked.zip'
    with zipfile.ZipFile(p, 'w') as z:
        info = zipfile.ZipInfo('bundle/link'); info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(info, '../../other')
    with pytest.raises(ValueError, match='linked'):
        transport.extract_archive(p, tmp_path/'forbidden', hashlib.sha256(p.read_bytes()).hexdigest())
    assert not (tmp_path/'forbidden').exists()


def test_uncompressed_zip_limit_rejected_before_any_output(monkeypatch, tmp_path):
    p, sha = archive(tmp_path)
    monkeypatch.setattr(transport, 'MAX_EXPANDED', 1)
    with pytest.raises(ValueError, match='bounded'): transport.extract_archive(p, tmp_path/'target', sha)
    assert not (tmp_path/'target').exists()


def test_real_human_transport_refuses_local_before_record_or_network(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(transport, '_regular_file', lambda *a: pytest.fail('must not read supplied files locally'))
    monkeypatch.setattr(transport.subprocess, 'check_output', lambda *a: pytest.fail('must not request an API locally'))
    with pytest.raises(ValueError, match='manual CI'):
        transport.main(['--record', 'data/reviews/v6-new/missing.json'])
