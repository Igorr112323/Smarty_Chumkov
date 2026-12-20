"""Owner-authorized, aggregate-only, local acceptance procedure for series 38.

No CI credentials, protected export, source checkout, prediction cache or
per-record output. A trial is one frozen self-contained inference bundle.
A confirmation is a new, separately logged run of the same unchanged bundle.
"""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
from tools import contract37 as protocol
from tools.data_quality import inspect_strict,split_integrity

BASE=Path('docs/reports/release38')
RECORD=BASE/'exam'
BUNDLES=Path('out/transfer38/bundles')
LEVELS=dict(span='span_level',token='token_level',answer='pair_existence',candidate='fragment_candidate_level')
FIELDS=('tp','fp','fn','tn','precision','recall','f1','fpr')


def now():
    return datetime.now(timezone.utc).isoformat()


def require(condition,reason):
    if not condition:raise RuntimeError(reason)


def encode(obj):
    return (json.dumps(obj,sort_keys=True,allow_nan=False,ensure_ascii=False,indent=1)+'\n').encode()


def create(p,obj):
    data=encode(obj)
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb')as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    return protocol.sha(data)


def digest(p):
    with Path(p).open('rb')as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def checked(p,expected):
    raw=Path(p).read_bytes()
    require(protocol.sha(raw)==expected,'digest mismatch')
    return json.loads(raw)


def qualifying(totals):
    def f1(c):
        return c['tp']+c['fp']+c['fn']>0 and 2*c['tp']>=c['fp']+c['fn']
    def fpr(c):
        return c['fp']+c['tn']>0 and 5*c['fp']<=2*(c['fp']+c['tn'])
    return (all(f1(totals[k])for k in ('span','token','answer')) and
            all(fpr(totals[k])for k in ('token','answer','candidate')))


def environment():
    import numpy,tokenizers,onnxruntime
    from onnxruntime.capi import onnxruntime_pybind11_state as ortlib
    from tokenizers import tokenizers as tok
    from numpy._core import _multiarray_umath as array
    paths=[Path(lib.__file__)for lib in (ortlib,tok,array)]
    if os.name=='nt' and os.environ.get('SPANVER_MSVC'):
        paths.extend(sorted(Path(os.environ['SPANVER_MSVC']).glob('*.dll')))
    return dict(python=platform.python_version(),machine=platform.machine(),platform=platform.platform(),
        interpreter=digest(sys.executable),modules={p.name:digest(p)for p in paths},
        numpy=numpy.__version__,tokenizers=tokenizers.__version__,onnxruntime=onnxruntime.__version__,
        provider='CPUExecutionProvider')


def setup(tag):
    require(re.fullmatch('[a-z][a-z0-9-]{1,44}',tag),'trial name')
    require(not sys.flags.optimize,'run without -O')
    require(not os.environ.get('GITHUB_ACTIONS'),'local protocol only')
    os.environ['GIT_NO_LAZY_FETCH']='1'
    os.environ['GIT_TERMINAL_PROMPT']='0'
    os.environ['TOKENIZERS_PARALLELISM']='false'
    if os.name=='nt' and os.environ.get('SPANVER_MSVC'):
        global LIB
        LIB=os.add_dll_directory(os.environ['SPANVER_MSVC'])
    cfg=checked(protocol.REGISTRY,protocol.REGISTRY_ID)
    require(cfg['all_pass'],'frozen registry')
    meta=subprocess.check_output(['git','ls-tree',protocol.PIN,'--',protocol.SOURCE],text=True)
    require(meta.split()[2]==protocol.OBJECT,'pinned tree')
    dev={k:protocol.verify_split(Path('out/data',k+'.jsonl').read_bytes(),cfg,k+'.jsonl') for k in ('train','val')}
    require(split_integrity(dev)['ok'] and len(dev['val'])==150,'development')
    bundle=(BUNDLES/(tag+'.zip')).resolve()
    with zipfile.ZipFile(bundle,'r')as z:
        require(z.testzip()is None and len(set(z.namelist()))==len(z.namelist()),'portable archive')
        require(all(not k.endswith(('.pyc','.pyo'))and '__pycache__'not in k and '..'not in Path(k).parts and not Path(k).is_absolute()for k in z.namelist()),'zip content')
        files={name:protocol.sha(z.read(name))for name in z.namelist()}
        spec=json.loads(z.read('spanver/release38.json'))
        require(spec['id']==tag and spec['protocol']=='1.0.0','trial id')
        for name in ('spanver/evaluate.py','spanver/protocol_candidates.py'):
            require(digest(name)==files[name],'evaluator change')
    assets=Path(os.environ['SPANVER_NLI_HOME'])
    for name,value in spec['assets'].items():
        require(Path(name).name==name and digest(assets/name)==value,'asset check')
    sources=['tools/exam38.py','tools/contract37.py','tools/data_quality.py','docs/reports/release38/plan.md']
    plan=BASE/'decisions'/(tag+'.json')
    require(json.loads(plan.read_bytes())['id']==tag,'decision id')
    sources.append(plan.as_posix())
    fixed=dict(protocol='1.0.0',scope='owner-authorized local score-only, not GitHub Actions',
        runtime=environment(),id=tag,bundle=digest(bundle),members=files,assets=spec['assets'],
        sources={Path(k).as_posix():digest(k)for k in sources},registry=protocol.REGISTRY_ID,
        tree=protocol.PIN,blob=protocol.OBJECT,source_sha256=cfg['source_sha256'][protocol.SOURCE],
        split=cfg['outputs'][protocol.HELD],input='answer and document text only',
        evaluator='spanver.evaluate.metrics; IoU >= 0.5; audit-candidates-v1',
        pass_if='three F1 >= 1/2 and three FPR <= 2/5 using integer counts',
        settings=spec['settings'],no_subgroups=True)
    return bundle,cfg,dev,fixed,spec


def load_runner(bundle):
    require(not any(k=='spanver' or k.startswith('spanver.')for k in sys.modules),'module collision')
    sys.path.insert(0,str(bundle))
    from spanver.serve38 import Verifier
    from spanver.evaluate import metrics
    engine=Verifier(Path(os.environ['SPANVER_NLI_HOME']))
    for k,m in dict(sys.modules).items():
        if k=='spanver'or k.startswith('spanver.'):
            require(Path(m.__file__).resolve().is_relative_to(bundle),'incorrect import path')
    return engine,metrics


def totals(rows,runner,evaluator):
    calls=0
    def predict(row):
        nonlocal calls
        calls+=1
        spans=runner.predict(row['model_output'],row['document_text'])
        bounds=[(s['start'],s['end'])for s in spans]
        require(all(type(l)is int and type(h)is int and 0<=l<=h<len(row['model_output'])for l,h in bounds),'invalid bounds')
        require(len(set(bounds))==len(bounds),'duplicate spans')
        return spans
    r=evaluator(rows,predict,iou_threshold=.5)
    require(calls==len(rows) and r['protocol_version']=='1.0.0','evaluation protocol')
    selected={short:{key:r[original][key]for key in FIELDS}for short,original in LEVELS.items()}
    require(sum(selected['answer'][k]for k in FIELDS[:4])==calls,'answer conservation')
    return dict(pairs=calls,metrics=selected,passed=qualifying(selected))


def freeze(tag):
    base=RECORD/tag
    require(not (base/'freeze.json').exists(),'already frozen')
    bundle,registry,dev,fixed,spec=setup(tag)
    # Exercise the normalization code on validation only.
    trial=protocol.reconstruct([dict(r,split='test')for r in dev['val']])
    require(inspect_strict(protocol.lines(protocol.canonical(trial)),preserve_evaluation_membership=True)['ok'],'dry run')
    runner,metric=load_runner(bundle)
    result=totals(dev['val'],runner,metric)
    require(result['metrics']==spec['validation'],'packaged validation differs from development')
    receipt=create(base/'freeze.json',dict(utc=now(),config=fixed,validation=result))
    print('FROZEN',tag,receipt,flush=True)


def run_once(tag,mode,lock):
    base=RECORD/tag
    frozen=checked(base/'freeze.json',lock)
    bundle,registry,dev,fixed,spec=setup(tag)
    require(frozen['config']==fixed,'changed after freeze')
    engine,metric=load_runner(bundle)
    previous=None
    if mode=='confirm':
        previous=checked_previous(base,lock,'gate')
    require(not (base/(mode+'.json')).exists(),'receipt already exists')
    intent=create(base/(mode+'-intent.json'),dict(utc=now(),id=tag,mode=mode,freeze=lock,
        previous=digest(base/'gate.json')if previous is not None else None,
        scope='one aggregate-only assessment, no per-item output, one source read'))
    try:
        raw=subprocess.check_output(['git','-c','credential.interactive=false','cat-file','blob',protocol.OBJECT],stderr=subprocess.DEVNULL)
        require(protocol.sha(raw)==fixed['source_sha256'],'source')
        source=protocol.lines(raw)
        require(len(source)==1200,'source size')
        canonical=protocol.canonical(protocol.reconstruct(source))
        del raw,source
        rows=protocol.verify_split(canonical,registry,protocol.HELD)
        del canonical
        qc=inspect_strict(rows,preserve_evaluation_membership=True)
        require(qc['ok'] and qc['pairs']==351 and qc['spans']==248 and split_integrity(dict(**dev,held=rows))['ok'],'split')
        del dev,qc
        result=totals(rows,engine,metric)
        require(result['metrics']['span']['tp']+result['metrics']['span']['fn']==248,'span conservation')
        outcome=dict(complete=True,**result)
        if previous is not None:outcome['identical']=previous['metrics']==result['metrics']
    except BaseException:
        # Never persist exception details, local state or a partial score.
        outcome=dict(complete=False)
    create(base/(mode+'.json'),dict(utc=now(),id=tag,mode=mode,freeze=lock,intent=intent,**outcome))


def checked_previous(base,lock,mode):
    r=json.loads((base/(mode+'.json')).read_bytes())
    require(r['freeze']==lock and r['intent']==digest(base/(mode+'-intent.json'))and r['complete'],'invalid receipt')
    intent=json.loads((base/(mode+'-intent.json')).read_bytes())
    require(r['id']==base.name==intent['id'] and r['mode']==intent['mode']==mode and intent['freeze']==lock,'trial link')
    require(r['pairs']==351 and qualifying(r['metrics'])==r['passed'],'pass arithmetic')
    if mode=='confirm':
        previous=checked_previous(base,lock,'gate')
        require(intent['previous']==digest(base/'gate.json'),'previous assessment digest')
        require(r['identical']==(previous['metrics']==r['metrics']),'incorrect comparison result')
    return r


def assess(tag,mode,lock):
    require(re.fullmatch('[a-z][a-z0-9-]{1,44}',tag),'trial name')
    require(mode in ('gate','confirm')and lock and re.fullmatch('[0-9a-f]{64}',lock),'assessment arguments')
    base=RECORD/tag
    checked(base/'freeze.json',lock)
    require(not (base/(mode+'-intent.json')).exists()and not (base/(mode+'.json')).exists(),'session already attempted')
    # The parent learns the aggregate pass bit only. Both output streams of
    # the assessment subprocess are inaccessible, including native runtimes.
    cmd=[sys.executable,'-B',str(Path(__file__).resolve()),tag,mode,'--lock',lock,'--isolated']
    p=subprocess.run(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if p.returncode or not (base/(mode+'.json')).exists():
        raise SystemExit('FAILED. No aggregate result available. Do not repeat this session.')
    r=checked_previous(base,lock,mode)
    status='PASS' if r['passed'] else 'NO PASS'
    if mode=='confirm':
        gate=checked_previous(base,lock,'gate')
        if not r['identical']:status='INCONSISTENT'
        elif not gate['passed']:status='NO PASS'
    print('COMPLETE',tag,mode,status,digest(base/(mode+'.json')),flush=True)
    if status=='INCONSISTENT':raise SystemExit(2)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('tag')
    ap.add_argument('mode',choices=['freeze','gate','confirm'])
    ap.add_argument('--lock')
    ap.add_argument('--isolated',action='store_true',help=argparse.SUPPRESS)
    args=ap.parse_args()
    if args.mode=='freeze':
        freeze(args.tag)
    elif args.isolated:
        with open(os.devnull,'wb')as null:
            os.dup2(null.fileno(),1)
            os.dup2(null.fileno(),2)
            run_once(args.tag,args.mode,args.lock)
    else:
        assess(args.tag,args.mode,args.lock)

if __name__=='__main__':main()
