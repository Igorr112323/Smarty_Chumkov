# SPDX-License-Identifier: MIT
"""Read-only exact already-failed legal archive-listing traceback/logs.

No source volume/XML/model input; no retry/cancellation. Unknown utility output
stays in native artifacts. Public fields are only fixed enum/error-class codes.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import v7_wave6_readonly_trace as trace
from tools.auto_v6_evidence import gh,no_plaintext
from tools.protocol_common import sha256,provenance,write_json

OUT=ROOT/'out/v7-wave6-archive-readonly'
PLAN='data/v7_wave6_archive_diagnostic_plan.json'
ERRORS={
 'multivolume_zip_unsupported':('multivolume zip archives are not supported','multi-volume zip archives are not supported'),
 'archive_headers_error':('headers error',),
 'cannot_open_as_archive':('can not open the file as archive','cannot open the file as archive','can not open the file as [zip] archive'),
 'missing_volume':('missing volume',),
 'unexpected_end':('unexpected end of archive',),
 'unsupported_method':('unsupported method',),
 'not_implemented':('e_notimpl',),
}


def utility_codes(raw_trace,raw_log):
    text=raw_trace.decode('utf-8');log=raw_log.decode('utf-8',errors='replace').lower()
    kinds=re.findall(r'^([A-Za-z_][A-Za-z_0-9.]*(?:Error|Exception)): ',text,re.M)
    allowed={'subprocess.CalledProcessError','FileNotFoundError','OSError','ValueError','urllib.error.HTTPError'}
    kind=next((v for v in reversed(kinds) if v in allowed),None)
    exits=re.findall(r'returned non-zero exit status ([0-9]{1,3})',text)
    return {'known_exception_class':kind,'known_executable':'7z' if re.search(r"\['7z', 'l'",text) else None,
            'known_exit_status':int(exits[-1]) if exits and int(exits[-1])<=255 else None,
            'known_utility_error_codes':[name for name,patterns in ERRORS.items() if any(p in log for p in patterns)],
            'raw_trace_or_log_published':False,'unknown_utility_message_published':False}


def main():
    p=json.loads((ROOT/PLAN).read_text())
    if (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME')!='push'
            or os.environ.get('GITHUB_RUN_ATTEMPT')!='1' or os.environ.get('GITHUB_REPOSITORY')!='Igorr112323/Smarty_Chumkov'
            or os.environ.get('GITHUB_REF')!='refs/heads/arena/a09b0669-smarty-chumkov'
            or os.environ.get('SPANVER_SOURCE_SHA')!=os.environ.get('GITHUB_SHA')):
        raise ValueError('only exact first-attempt read-only CI, no scientific execution')
    run=gh('actions/runs/'+os.environ['GITHUB_RUN_ID'])
    if run['path']!='.github/workflows/v7-wave6-archive-diagnostic.yml' or run['head_sha']!=os.environ['GITHUB_SHA']:
        raise ValueError('registered read-only archive diagnosis workflow only')
    parent=gh('actions/runs/'+str(p['parent_run_id']))
    if parent['head_sha']!=p['parent_head_sha'] or parent['run_attempt']!=1:raise ValueError('exact already-executed parent source required')
    for plan_path in ['data/v7_wave6_common_plan.json','data/v7_wave6_recovery_plan.json']:
        plan=json.loads((ROOT/plan_path).read_text())
        for name,h in {**plan['files_sha256'],**plan.get('recovery_files_sha256',{})}.items():
            if sha256(ROOT/name)!=h:raise ValueError('running or historical source may not change')
    trace.OUT=OUT
    diagnostic=trace.inspect_target(p,p['target'],OUT/'existing-failure')
    # Trace evidence must survive a separately unavailable log endpoint. Such a
    # transport failure never authorizes a source intake, inference or fit retry.
    raw_trace=(OUT/'existing-failure/traceback.txt').read_bytes()
    report={'schema':'v7-wave6-readonly-archive-failure-diagnosis-v1','provenance':provenance(),
      'parent_run_id':p['parent_run_id'],'parent_head_sha':p['parent_head_sha'],'target':diagnostic,
      'utility_diagnosis':utility_codes(raw_trace,b''),'job_log_status':'not_requested',
      'raw_job_log_sha256':None,'source_archives_XML_or_models_opened':False,
      'new_optimizer_updates_or_inference_calls':0,'retry_or_cancellation':False,'VAL_opened':False,'held_opened':False,'all_pass':True}
    emit(report)
    log=OUT/'existing-job-log.txt'
    try:
        with log.open('xb') as handle:
            subprocess.run(['gh','api',f"repos/Igorr112323/Smarty_Chumkov/actions/jobs/{p['target']['job_id']}/logs"],stdout=handle,check=True,timeout=180)
        report.update(utility_diagnosis=utility_codes(raw_trace,log.read_bytes()),job_log_status='downloaded',raw_job_log_sha256=sha256(log))
    except (subprocess.SubprocessError,OSError):
        report['job_log_status']='transport_unavailable_no_source_replay'
    emit(report)


def emit(report):
    no_plaintext(report);write_json(OUT/'report.json',report)
    from tools.stage1_evidence import publish
    publish(report)


if __name__=='__main__':
    try:main()
    except Exception:
        # A reader error is distinct from a source failure and is itself
        # diagnosable without exposing arbitrary traceback exception text.
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        raw=traceback.format_exc().encode();(OUT/'reader-traceback.txt').write_bytes(raw)
        safe=trace.safe_trace(raw)
        emit({'schema':'v7-wave6-readonly-archive-reader-failure-v1','provenance':provenance(),
              'reader_failure':safe,'reader_utility_codes':utility_codes(raw,b''),
              'source_archives_XML_or_models_opened':False,'retry_or_cancellation':False,'all_pass':False})
        raise
