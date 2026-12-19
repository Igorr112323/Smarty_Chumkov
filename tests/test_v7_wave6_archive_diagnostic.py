"""Authored utility errors; no real traceback/network/archive/source access."""
from copy import deepcopy
import json
import subprocess

from tools import v7_wave6_archive_diagnostic as d
from tools.v7_wave6_archive_diagnostic import utility_codes


def test_known_utility_class_return_status_and_fixed_error_enum_only():
    trace=b"subprocess.CalledProcessError: Command '['7z', 'l', '-slt', '-ba', 'PRIVATE_PATH']' returned non-zero exit status 2.\n"
    result=utility_codes(trace,b'ERROR: Headers Error\nPrivate archive member contents not copied\n')
    assert result['known_exception_class']=='subprocess.CalledProcessError'
    assert result['known_executable']=='7z' and result['known_exit_status']==2
    assert result['known_utility_error_codes']==['archive_headers_error']
    assert 'PRIVATE_PATH' not in str(result) and 'contents' not in str(result)


def test_unknown_utility_output_is_not_public_plaintext():
    result=utility_codes(b'UnknownError: PRIVATE TEXT\n',b'UNKNOWN PRIVATE ARCHIVE DATA')
    assert result['known_exception_class'] is None and result['known_utility_error_codes']==[]
    assert 'PRIVATE' not in str(result) and not result['raw_trace_or_log_published']


def test_missing_executable_is_distinct_from_source_or_QC_failure():
    result=utility_codes(b"FileNotFoundError: [Errno 2] No such file or directory: '7z'\n",b'')
    assert result['known_exception_class']=='FileNotFoundError' and result['known_exit_status'] is None


def test_trace_is_published_before_unavailable_log_endpoint(monkeypatch,tmp_path):
    monkeypatch.setattr(d,'ROOT',tmp_path);monkeypatch.setattr(d,'OUT',tmp_path/'out')
    (tmp_path/'data').mkdir()
    (tmp_path/d.PLAN).write_text(json.dumps({'parent_run_id':23,'parent_head_sha':'b'*40,'target':{'job_id':24}}))
    for name in ('v7_wave6_common_plan.json','v7_wave6_recovery_plan.json'):
        (tmp_path/'data'/name).write_text('{"files_sha256":{}}')
    for k,v in {'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'push','GITHUB_RUN_ATTEMPT':'1',
                'GITHUB_REPOSITORY':'Igorr112323/Smarty_Chumkov','GITHUB_REF':'refs/heads/arena/a09b0669-smarty-chumkov',
                'SPANVER_SOURCE_SHA':'a'*40,'GITHUB_SHA':'a'*40,'GITHUB_RUN_ID':'25'}.items():monkeypatch.setenv(k,v)
    monkeypatch.setattr(d,'gh',lambda path:({'path':'.github/workflows/v7-wave6-archive-diagnostic.yml','head_sha':'a'*40}
                         if path=='actions/runs/25' else {'head_sha':'b'*40,'run_attempt':1}))
    def trace_fixture(_p,_t,where):
        where.mkdir(parents=True)
        (where/'traceback.txt').write_bytes(b"FileNotFoundError: PRIVATE NAME\n")
        return {'traceback_sha256':'c'*64}
    monkeypatch.setattr(d.trace,'OUT',tmp_path/'out')
    monkeypatch.setattr(d.trace,'inspect_target',trace_fixture)
    def unavailable(*_a,**_k):raise subprocess.CalledProcessError(1,['authored-log-command'])
    monkeypatch.setattr(d.subprocess,'run',unavailable)
    emitted=[];monkeypatch.setattr(d,'emit',lambda report:emitted.append(deepcopy(report)))
    d.main()
    assert len(emitted)==2 and emitted[0]['job_log_status']=='not_requested'
    assert emitted[1]['job_log_status']=='transport_unavailable_no_source_replay'
    assert emitted[1]['utility_diagnosis']['known_exception_class']=='FileNotFoundError'
    assert not emitted[1]['source_archives_XML_or_models_opened']
    assert 'PRIVATE' not in str(emitted)
