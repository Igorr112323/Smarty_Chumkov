# SPDX-License-Identifier: MIT
# Original no-fit checkpoint handoff inspection; LICENSE-V7.
"""Exact failed wave2 traceback/runtime diagnosis IN CI, zero train updates.

Only the known section0 checkpoint and failed section1 trace are read; corpus
members/encoded rows are NOT decoded. Full raw state remains CI-only. Publish
known constant error messages and runtime metadata, NEVER arbitrary raw trace.
"""
import ast
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.auto_v6_evidence import gh,regular,no_plaintext
from tools.protocol_common import provenance,sha256,write_json,require_acceptance
from tools.stage1_evidence import publish

RECEIPT='data/v7_learning_wave2_001_prefix_receipt.json'
BRANCH='arena/a09b0669-smarty-chumkov'
OUT=ROOT/'out/v7-wave2-handoff-diagnostic'


def safe_trace(raw,source_root=ROOT):
    """Known source-code constants only. Unknown exception messages stay hashed."""
    text=raw.decode('utf-8');last=text.rstrip().splitlines()[-1]
    messages=set()
    for name in ('tools/v7_learning.py','tools/v7_wave2.py','tools/v7_runtime_continuation.py',
                 'tools/v7_checkpoint.py','spanver/v7_fit_engine.py','tools/v7_wave2_recovery.py',
                 'spanver/v7_goldstyle.py','spanver/v7_decoding.py','spanver/v7_candidate_stacking.py','spanver/v7_span_style.py'):
        tree=ast.parse((Path(source_root)/name).read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.Raise) and isinstance(node.exc,ast.Call):
                for arg in node.exc.args:
                    if isinstance(arg,ast.Constant) and isinstance(arg.value,str):messages.add(arg.value)
    kind,_,message=last.partition(': ')
    return {'trace_sha256':hashlib.sha256(raw).hexdigest(),'exception_type':kind if kind.isidentifier() else 'unknown',
            'known_constant_error_message':message if message in messages else None,
            'unknown_error_message_published':False,'raw_trace_published':False}


def extract_one(archive,name,destination,*,limit):
    with zipfile.ZipFile(archive) as packet:
        entries=[e for e in packet.infolist() if e.filename==name]
        if len(entries)!=1 or not 0<entries[0].file_size<=limit:raise ValueError('one bounded exact diagnostic member required')
        with packet.open(entries[0]) as incoming,Path(destination).open('xb') as output:
            while block:=incoming.read(1024*1024):output.write(block)


def fetch_archive(spec,directory):
    actual=gh(f"actions/artifacts/{spec['id']}")
    if any(actual[k]!=spec[k] for k in ('id','name','digest','size_in_bytes','workflow_run')) or actual['expired']:
        raise ValueError('exact authenticated prefix/failure artifact metadata required')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False);path=directory/'source.zip'
    with path.open('xb') as target:
        subprocess.run(['gh','api',f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{spec['id']}/zip"],stdout=target,check=True)
    if path.stat().st_size!=spec['size_in_bytes'] or 'sha256:'+sha256(path)!=spec['digest']:
        raise ValueError('diagnostic archive size/SHA differs before member parse')
    return path


def main():
    import json
    from tools.v7_engineering_pilot import configure_cpu
    from spanver.v7_fit_engine import runtime_fingerprint
    if (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch'
            or os.environ.get('GITHUB_REF')!='refs/heads/'+BRANCH or os.environ.get('GITHUB_RUN_ATTEMPT')!='1'
            or os.environ.get('GITHUB_REPOSITORY')!='Igorr112323/Smarty_Chumkov'
            or not os.environ.get('GITHUB_RUN_ID') or not os.environ.get('GITHUB_SHA')
            or os.environ.get('SPANVER_V7_HANDOFF_DIAGNOSTIC')!='1'
            or os.environ.get('SPANVER_SOURCE_SHA')!=os.environ.get('GITHUB_SHA')):
        raise ValueError('explicit first-attempt CI-only no-fit handoff inspection required')
    require_acceptance('Inspect exact committed V7 prefix and failed handoff; zero new training, no corpus/VAL/held read')
    current=gh('actions/runs/'+os.environ['GITHUB_RUN_ID'])
    history=gh('actions/workflows/v7-pilot-log-diagnostic.yml/runs?event=workflow_dispatch&per_page=100')
    title='V7 learning / wave2-handoff-diagnostic / wave2-domain-001'
    own=[r for r in history['workflow_runs'] if r['head_branch']==BRANCH and r['display_title']==title]
    if (history['total_count']>100 or len(own)!=1 or str(own[0]['id'])!=os.environ['GITHUB_RUN_ID']
            or current['display_title']!=title or current['head_sha']!=os.environ['GITHUB_SHA']
            or current['path']!='.github/workflows/v7-pilot-log-diagnostic.yml'):
        raise ValueError('one explicit diagnostic dispatch only, not training/retry authority')
    OUT.mkdir(parents=True,exist_ok=False)
    receipt=json.loads(regular(ROOT/RECEIPT).read_text());run=gh('actions/runs/47789657418')
    if (run['head_sha']!=receipt['run']['head_sha'] or run['status']!='completed' or run['conclusion']!='failure'
            or run['run_attempt']!=1 or receipt['optimizer_updates']!=1251 or receipt['gold_fits_started']):
        raise ValueError('known terminal failed run and committed1251 prefix only')
    for key,identifier,conclusion in (('completed_section_job',146529233572,'success'),('failed_section_job',146630810693,'failure')):
        job=gh(f'actions/jobs/{identifier}')
        if job['run_id']!=run['id'] or job['conclusion']!=conclusion or job['id']!=receipt[key]['id']:
            raise ValueError('actual successful prefix/failed handoff jobs required')
    failed=fetch_archive(receipt['failed_artifact'],OUT/'failed')
    extract_one(failed,'failure-traceback.txt',OUT/'failure-traceback.txt',limit=65536)
    trace=safe_trace((OUT/'failure-traceback.txt').read_bytes())
    prefix=fetch_archive(receipt['prefix_artifact'],OUT/'prefix')
    extract_one(prefix,'fit/checkpoint/manifest.json',OUT/'manifest.json',limit=32768)
    expected=receipt['committed_checkpoint']
    if sha256(OUT/'manifest.json')!=expected['manifest_sha256']:raise ValueError('externally pinned manifest before torch read')
    manifest=json.loads((OUT/'manifest.json').read_text())
    if manifest!=expected['manifest']:raise ValueError('exact known committed checkpoint manifest required')
    extract_one(prefix,'fit/checkpoint/state.pt',OUT/'state.pt',limit=4000000000)
    if sha256(OUT/'state.pt')!=manifest['state_file']['sha256']:raise ValueError('pinned tensor SHA before weights-only deserialization')
    import torch
    state=torch.load(OUT/'state.pt',map_location='cpu',weights_only=True)
    if state['signature_sha256']!=manifest['signature_sha256'] or state['next_batch']!=1251:
        raise ValueError('exact committed parent signature/cursor required')
    configure_cpu({'cpu_cores':2,'torch_threads':2,'interop_threads':1,'seed':20261203})
    old=state['signature']['runtime'];new=runtime_fingerprint()
    changed={k:{'parent':old.get(k),'current_inspector':new.get(k)} for k in sorted(set(old)|set(new)) if old.get(k)!=new.get(k)}
    from spanver.v7_inputs import digest
    if digest(state['signature'])!=state['signature_sha256']:raise ValueError('parent signature body hash differs')
    report={'schema':'v7-wave2-handoff-diagnostic-v1','provenance':provenance(),'failed_run_id':run['id'],
        'receipt_sha256':sha256(ROOT/RECEIPT),'trace':trace,'parent_next_batch':state['next_batch'],
        'parent_binding':state['signature']['binding'],'parent_schedule':state['signature']['schedule'],
        'parent_runtime':old,'current_inspector_runtime':new,'runtime_differences':changed,
        'note':'Inspector host is a NEW host, not the failed section1 host; raw failure message is independently source-allowlisted',
        'manifest_sha256':expected['manifest_sha256'],'state_file_sha256':manifest['state_file']['sha256'],
        'checkpoint_opened_in_CI':True,'corpus_members_decoded':False,'new_optimizer_updates':0,'inference_performed':False,
        'quality_result':None,'VAL_or_held_opened':False,'runtime_promoted':False,'all_pass':True}
    no_plaintext(report);write_json(OUT/'report.json',report);publish(report)
    print(json.dumps({'trace':trace,'changed_runtime_fields':list(changed),'new_optimizer_updates':0}),flush=True)


if __name__=='__main__':
    try:main()
    except BaseException as error:
        if os.environ.get('GITHUB_ACTIONS')=='true':
            # Do not publish arbitrary exception text, paths or source rows.
            OUT.mkdir(parents=True,exist_ok=True)
            report={'schema':'v7-wave2-handoff-diagnostic-failure-v1','provenance':provenance(),
                'error_type':type(error).__name__,'new_optimizer_updates':0,'quality_result':None,
                'VAL_or_held_opened':False,'runtime_promoted':False,'all_pass':False}
            write_json(OUT/'failure.json',report)
            try:publish(report)
            except Exception:pass
        raise
