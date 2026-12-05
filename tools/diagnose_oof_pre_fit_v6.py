"""Read one ALREADY failed pre-fit CI log; no corpus download, fit or inference."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.protocol_common import provenance,sha256,write_json

RUN=47529265599
JOB=145702587261
HEAD='f98f34faea0c4827c0fa82acb0c785a38016c9f8'


def main():
    if (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT')!='1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('diagnostic transport requires manual first-attempt CI')
    prefix='repos/Igorr112323/Smarty_Chumkov/actions/'
    def api(path): return json.loads(subprocess.check_output(['gh','api',prefix+path]))
    run=api(f'runs/{RUN}'); job=api(f'jobs/{JOB}')
    if run['conclusion']!='failure' or run['head_sha']!=HEAD or run['run_attempt']!=1 or job['run_id']!=RUN:
        raise ValueError('explicit failed pre-fit source identity differs')
    step=next(s for s in job['steps'] if s['name'].startswith('Gold551 outer OOF'))
    if step['conclusion']!='skipped': raise ValueError('NOT a pre-fit failure; no technical retry permission')
    raw=subprocess.check_output(['gh','api',prefix+f'jobs/{JOB}/logs'])
    out=ROOT/'out/v6-oof-diagnostic';out.mkdir(parents=True,exist_ok=False)
    path=out/'source-job.PRIVATE.log';path.write_bytes(raw)
    lines=raw.decode('utf-8','replace').splitlines()
    frames=[]; exceptions=[]
    for line in lines:
        # Source filenames/line numbers/function names are public code, not
        # locals, annotation text or labels. Do not publish arbitrary log lines.
        m=re.search(r'File "([^"\n]+\.py)", line (\d+), in ([\w<>]+)',line)
        if m: frames.append({'file':Path(m[1]).name,'line':int(m[2]),'function':m[3]})
        m=re.search(r'\b(ValueError|KeyError|TypeError|FileNotFoundError|PermissionError|AssertionError): (.*)',line)
        if m:
            message=m[2]
            # These project error messages contain schema/lock descriptions,
            # never source text. All other messages are redacted but hashed.
            allowed=('cross-stratum document component','exact100/150 whole-document proposal infeasible',
                'sealed input/source exposure relationship differs','controlled source rights changed',
                'controlled source unit changed','new-answer lineage differs from locked input',
                'unknown source exposure','immutable original cohort/guide differs','sealed125controlled+125natural strata differ',
                'existing cohort cannot be newly certified independent','exact locked250 source lineage required',
                'preserve the sealed exposed TRAIN-only cohort lock','natural task is not the previously exposed weak TRAIN input')
            safe=message if any(message.startswith(p) for p in allowed) or (m[1]=='KeyError' and re.fullmatch(r"'[A-Za-z0-9_./-]{1,100}'",message)) else '[redacted: see private source log]'
            import hashlib
            exceptions.append({'type':m[1],'message':safe,'message_sha256':hashlib.sha256(message.encode()).hexdigest()})
    write_json(out/'v6-oof-failure.json',{'schema':'v6-oof-pre-fit-log-diagnostic-v1','provenance':provenance(),
        'source_run':RUN,'source_job':JOB,'source_head':HEAD,'source_conclusion':run['conclusion'],
        'source_log_sha256':sha256(path),'frames':frames[-12:],'exceptions':exceptions[-4:],
        'OOF_fit_step_conclusion':step['conclusion'],'model_fits_started':False,'VAL_inference_performed':False,
        'corpus_reconstruction_or_download_in_this_diagnostic':False,'diagnostic_only':True,'all_pass':False})


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        if os.environ.get('GITHUB_ACTIONS')=='true':
            import traceback,hashlib
            message=re.sub(r'https?://[^\s]+','[URL redacted]',str(error))
            out=ROOT/'out/v6-oof-diagnostic';out.mkdir(parents=True,exist_ok=True)
            write_json(out/'v6-oof-failure.json',{'schema':'v6-oof-log-transport-failure-v1','provenance':provenance(),
                'source_run':RUN,'source_job':JOB,'error_type':type(error).__name__,'error':message[:1000],
                'frames':[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(error.__traceback__)],
                'model_fit_or_corpus_processing_in_this_diagnostic':False,'diagnostic_only':True,'all_pass':False})
        raise
