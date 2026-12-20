"""Numerical evidence from the independent grounding model on development only."""
import os,json,time,argparse
from pathlib import Path
from spanver.support38 import GUARD,GRAPH,guard_engine,guard_scores
from spanver.fact38 import checksum,Source
from tools.extract38 import HOME,key,inputs,enable_runtime


def config(group,mode,limit,threads):
    return dict(group=group,mode=mode,limit=limit,threads=threads,graph=GRAPH,assets=GUARD,
      sources={s:checksum(s)for s in ('spanver/guard38.py','spanver/support38.py','spanver/fact38.py','spanver/levels38.py','tools/guardvec38.py')})


def path(group,mode,limit):
    return HOME/f'{group}-guard-{mode}-{limit}.ndjson'


def read(group,mode='bridge',limit=320,rows=None,allow_partial=False):
    if rows is None:rows=inputs(group)
    lines=path(group,mode,limit).read_bytes().splitlines()
    cfg=json.loads(lines[0])
    assert cfg==config(group,mode,limit,cfg['threads'])
    if not allow_partial:assert len(lines)==len(rows)+1
    values=[None]*len(rows)
    for t in lines[1:]:
        i,h,logits=json.loads(t)
        assert values[i] is None and h==key(rows[i]['model_output'],rows[i]['document_text'])
        values[i]=logits
    return values


def main():
    p=argparse.ArgumentParser()
    p.add_argument('groups',nargs='+')
    p.add_argument('--threads',type=int,default=3)
    p.add_argument('--limit',type=int,default=320)
    p.add_argument('--mode',choices=['bridge','wide','relevant','short'],default='bridge')
    opt=p.parse_args()
    h=enable_runtime()
    start=time.monotonic()
    net=guard_engine(os.environ['SPANVER_NLI_HOME'],opt.threads)
    print('ready',round(time.monotonic()-start,1),flush=True)
    for group in opt.groups:
        started=time.monotonic()
        count=net.calls
        rows=inputs(group)
        target=path(group,opt.mode,opt.limit)
        if not target.exists():
            with target.open('x',encoding='utf8',newline='\n')as f:
                print(json.dumps(config(group,opt.mode,opt.limit,opt.threads),sort_keys=True),file=f)
        values=read(group,opt.mode,opt.limit,rows,True)
        order=list(range(len(rows)))
        if group=='gold':order=order[551:]+order[:551]
        with target.open('a',encoding='utf8',newline='\n')as f:
            for j,i in enumerate(order):
                if values[i] is not None:continue
                row=rows[i]
                a,d=row['model_output'],row['document_text']
                z=guard_scores(net,a,Source(d),opt.mode,opt.limit)
                print(json.dumps([i,key(a,d),z],separators=(',',':'),allow_nan=False),file=f,flush=True)
                if j%30==0 or j==len(rows)-1:
                    print(group,j+1,len(rows),net.calls-count,round(time.monotonic()-started,1),flush=True)
        print(group,checksum(target),flush=True)


if __name__=='__main__':main()
