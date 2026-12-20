"""Numerical, resumable development-only local NLI extraction."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
from spanver.fact38 import Entailment,Source,checksum,ASSETS
from tools.replay34 import development

HOME=Path('out/transfer38')


def enable_runtime():
    if os.name=='nt' and os.environ.get('SPANVER_MSVC'):
        return os.add_dll_directory(os.environ['SPANVER_MSVC'])


def key(a,d):
    return hashlib.sha256((a+'\0'+d).encode('utf-8')).hexdigest()


def inputs(group):
    if group=='gold':
        r,v,_=development()
        return r+v
    if group in ('parallel','paraphrase','challenge','auxiliary','authored','mixture','diverse','contrast','rewrite','manual','manualval','workshop','russian','russianval','notes','notesval'):
        from tools.corpus38 import get
        return get(group)
    raise ValueError(group)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--group',default='gold')
    ap.add_argument('--view',choices=['top','context','second'],default='top')
    ap.add_argument('--threads',default=4,type=int)
    ap.add_argument('--limit',default=224,type=int)
    ap.add_argument('--stop',default=0,type=int)
    opts=ap.parse_args()
    handle=enable_runtime()
    assert 80<=opts.limit<=512
    root=Path(os.environ['SPANVER_NLI_HOME'])
    HOME.mkdir(exist_ok=True,parents=True)
    start=time.time()
    rows=inputs(opts.group)
    target=HOME/(opts.group+'-'+opts.view+'-'+str(opts.limit)+'.ndjson')
    version=dict(assets=ASSETS,source=checksum('spanver/fact38.py'),group=opts.group,
                 kind=opts.view,max_tokens=opts.limit,threads=opts.threads)
    if not target.exists():
        with target.open('x',encoding='utf-8',newline='\n') as f:
            print(json.dumps(version),file=f,flush=True)
    lines=target.read_bytes().splitlines()
    assert json.loads(lines[0])==version
    saved=[json.loads(t)for t in lines[1:]]
    for i,(digest,out) in enumerate(saved):
        assert digest==key(rows[i]['model_output'],rows[i]['document_text'])
    if len(saved)==len(rows):
        return
    net=Entailment(root,opts.threads)
    print('ready',len(rows),len(saved),'elapsed',round(time.time()-start,2),flush=True)
    with target.open('a',encoding='utf8',newline='\n') as f:
        for i,row in enumerate(rows):
            if i<len(saved):
                continue
            if opts.stop and i>=opts.stop:
                break
            a,d=row['model_output'],row['document_text']
            out=net.run(a,Source(d),opts.view,opts.limit)
            print(json.dumps([key(a,d),out],allow_nan=False,separators=(',',':')),file=f,flush=True)
            if i%20==0 or i+1==len(rows):
                print(opts.group,opts.view,i+1,len(rows),net.calls,round(time.time()-start,2),flush=True)


if __name__=='__main__':
    main()
