"""Synthetic diagnostic traces/ZIPs only; no external/corpus/model calls."""
from pathlib import Path
import json
import zipfile
import pytest
from tools import v7_wave6_readonly_trace as d


def archive(tmp_path, items):
    p=tmp_path/'fake.zip'
    with zipfile.ZipFile(p,'w') as z:
        for key,value in items:z.writestr(key,value)
    return p


def test_safe_trace_only_source_constants_and_repository_coordinates():
    raw=(b'Traceback (most recent call last):\n'
         b'  File "/home/runner/work/Smarty_Chumkov/Smarty_Chumkov/spanver/v7_self_training.py", line 91, in _teacher_mask\n'
         b'    private source answer text never copied\n'
         b'ValueError: every nonwhite answer character needs teacher coverage\n')
    result=d.safe_trace(raw)
    assert result['known_constant_error_message']=='every nonwhite answer character needs teacher coverage'
    assert result['repository_frames']==[{'repository_path':'spanver/v7_self_training.py','line':91,'function':'_teacher_mask'}]
    assert not result['raw_traceback_published'] and 'private source' not in json.dumps(result)


def test_unknown_message_and_path_are_hashed_never_published():
    raw=b'Traceback (most recent call last):\n  File "/some/raw/personal/file.py", line 2, in secret\nValueError: PRIVATE_CLAUSE_NOT_A_CODE_CONSTANT\n'
    result=d.safe_trace(raw)
    assert result['known_constant_error_message'] is None and not result['repository_frames']
    assert 'PRIVATE_CLAUSE' not in json.dumps(result) and '/some/raw' not in json.dumps(result)


def test_diagnostic_zip_reads_only_two_members_ignores_private_journal(tmp_path):
    path=archive(tmp_path,[('local-failure/traceback.txt',b'AUTHORED TRACE'),('local-failure/context.json',b'{}'),('private-access.jsonl',b'NOT READ AS DATA')])
    result=d.read_members(path)
    assert result=={'traceback.txt':b'AUTHORED TRACE','context.json':b'{}'}


@pytest.mark.parametrize('bad',['../traceback.txt','/traceback.txt','local-failure\\traceback.txt'])
def test_bad_zip_paths_rejected_even_if_not_selected(tmp_path,bad):
    path=archive(tmp_path,[('traceback.txt',b'A'),('context.json',b'{}'),(bad,b'X')])
    with pytest.raises(ValueError,match='regular diagnostic'):d.read_members(path)


def test_no_duplicate_trace_choice(tmp_path):
    path=archive(tmp_path,[('traceback.txt',b'A'),('local-failure/traceback.txt',b'B'),('context.json',b'{}')])
    with pytest.raises(ValueError,match='unambiguous'):d.read_members(path)


def test_both_exact_members_required(tmp_path):
    path=archive(tmp_path,[('traceback.txt',b'A')])
    with pytest.raises(ValueError,match='both saved'):d.read_members(path)


def test_local_guard_fails_before_api_or_old_snapshot_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    with pytest.raises(ValueError,match='read-only diagnostic CI'):
        d.guard({'source_branch':'arena/a09b0669-smarty-chumkov'},api=lambda _:pytest.fail('network not allowed'))


def test_trace_size_is_bounded():
    with pytest.raises(ValueError,match='bounded exact'):d.safe_trace(b'X'*262145)
