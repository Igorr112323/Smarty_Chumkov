"""Reuse identical premise/claim calls inside a paired development batch only.

No model calibration, result memoization by row identifiers or disk-bound
inference cache. The benchmark and the shipped program do not import this.
"""
from functools import lru_cache
import sys,os,time,json
from tools.extract38 import inputs,enable_runtime,key
from tools import guardvec38 as g,vectors38 as n
from tools.scoreboard38 import REPORT,export
from spanver.fact38 import Source,checksum
from spanver.support38 import guard_scores,guard_engine

def collect(model,groups):
    assert model in ('nli','guard') and set(groups)<={'workshop','diverse','rewrite','manual','manualval'}
    dll=enable_runtime()
    net=n.engine(3) if model=='nli' else guard_engine(os.environ['SPANVER_NLI_HOME'],3)
    base=net.predict
    net.predict=lru_cache(4096)(base)
    for group in groups:
        start=time.monotonic()
        net.predict.cache_clear()
        if model=='nli':
            n.process(net,group,'top',224,3)
            fp=n.HOME/(group+'-top-224n.ndjson')
        else:
            rows=inputs(group)
            fp=g.path(group,'bridge',320)
            if not fp.exists():
                with fp.open('x',encoding='utf8',newline='\n')as f:print(json.dumps(g.config(group,'bridge',320,3),sort_keys=True),file=f)
            saved=g.read(group,rows=rows,allow_partial=True)
            with fp.open('a',encoding='utf8',newline='\n')as f:
                for j,x in enumerate(rows):
                    if saved[j] is not None:continue
                    a,d=x['model_output'],x['document_text']
                    res=guard_scores(net,a,Source(d),'bridge',320)
                    print(json.dumps([j,key(a,d),res],allow_nan=False,separators=(',',':')),file=f,flush=True)
                    if j%32==0:print(group,j+1,len(rows),net.predict.cache_info(),round(time.monotonic()-start,1),flush=True)
            g.read(group,rows=rows)
        info=net.predict.cache_info()
        report=dict(input=group,model=model,source=checksum(__file__),cache='exact arguments (premise, hypothesis, maximum length) in current development group only',
            hits=info.hits,misses=info.misses,seconds=round(time.monotonic()-start,2),file=checksum(fp))
        print('completed',group,info,export(REPORT/('memo-'+model+'-'+group+'.json'),report),flush=True)
if __name__=='__main__':collect(sys.argv[1],sys.argv[2:])
