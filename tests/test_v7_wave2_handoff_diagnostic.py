# SPDX-License-Identifier: MIT
"""Authored error/zip fixtures only; never campaign checkpoint IO."""
import zipfile
import pytest
from tools import v7_wave2_handoff_diagnostic as d


def test_trace_publication_is_known_constant_only_not_arbitrary_private_message():
    known=b'Traceback (most recent call last):\nValueError: continuation must retain complete source/data/schedule/model binding\n'
    got=d.safe_trace(known)
    assert got['exception_type']=='ValueError'
    assert got['known_constant_error_message']=='continuation must retain complete source/data/schedule/model binding'
    assert not got['raw_trace_published'] and not got['unknown_error_message_published']
    raw=b'ValueError: AUTHORED-DUMMY-PRIVATE-ANSWER-CANNOT-LEAVE-TRACE\n'
    got=d.safe_trace(raw)
    assert got['known_constant_error_message'] is None
    assert 'AUTHORED-DUMMY' not in str(got)


def test_only_exact_bounded_zip_member_is_decoded(tmp_path):
    packet=tmp_path/'authored.zip'
    with zipfile.ZipFile(packet,'w') as z:
        z.writestr('allowed.txt',b'AUTHORED-ALLOWED')
        z.writestr('never.txt',b'AUTHORED-NEVER-DECODED')
    d.extract_one(packet,'allowed.txt',tmp_path/'result.txt',limit=32)
    assert (tmp_path/'result.txt').read_bytes()==b'AUTHORED-ALLOWED'
    assert not (tmp_path/'never.txt').exists()
    with pytest.raises(ValueError,match='bounded exact'):
        d.extract_one(packet,'allowed.txt',tmp_path/'denied.txt',limit=1)
    assert not (tmp_path/'denied.txt').exists()


def test_inspector_local_scope_refuses_before_API_checkpoint_or_corpus_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(d,'gh',lambda *a:pytest.fail('local inspector reached API'))
    with pytest.raises(ValueError,match='CI-only no-fit'):
        d.main()
