"""Development-only paired query features. No rows written to public reports."""
from __future__ import annotations
import argparse,time
import numpy as np
from tools.extract38 import HOME,key,inputs
from tools.scoreboard38 import REPORT,export
from spanver.fact38 import Source,checksum
from spanver.surprise38 import Russian,COLUMNS,ASSETS,extend

def path(group):
    return HOME/('masked-'+group+'.npz')

def signature():
    return [checksum('spanver/'+s+'38.py')for s in ('fact','levels','surprise')]

def take(group,rows,m):
    with np.load(path(group),allow_pickle=False)as store:
        assert list(store['data'])==[key(r['model_output'],r['document_text'])for r in rows]
        assert list(store['source'])==signature()
        assert np.array_equal(store['I'],m['I'])
        return extend(m,store['U'])

def process(net,group):
    from functools import lru_cache
    start=time.monotonic()
    before=net.count
    rows=inputs(group)
    digest=[key(r['model_output'],r['document_text'])for r in rows]
    if path(group).exists():
        with np.load(path(group),allow_pickle=False)as z:
            assert np.isfinite(z['U']).all()
            assert list(z['data'])==digest and list(z['source'])==signature()
        print(group,'reuse',len(rows),flush=True)
        return
    blocks=[];owner=[]
    @lru_cache(maxsize=256)
    def cached(a,d):
        return net.rows(a,Source(d))
    for j,r in enumerate(rows):
        a,d=r['model_output'],r['document_text']
        block=cached(a,d)
        assert block.shape[1]==len(COLUMNS)
        blocks.append(block)
        owner.extend([j]*len(block))
        if j%75==0:print(group,j+1,len(rows),net.count-before,round(time.monotonic()-start,2),flush=True)
    matrix=np.concatenate(blocks)
    assert np.isfinite(matrix).all()
    np.savez_compressed(path(group),data=digest,I=owner,U=matrix,source=signature())
    record=dict(source=signature(),tool=checksum(__file__),collection=group,weights=ASSETS,
        shape=list(matrix.shape),rows=len(rows),sequences=net.count-before,elapsed=round(time.monotonic()-start,2),
        model='https://huggingface.co/cointegrated/rubert-tiny2',license='MIT',numeric=checksum(path(group)),
        mode='Each word group masked in one of 3 phases, identical masks with and without retrieved evidence. Tanh GELU, comparison on a fixed negative pool extended by local subwords. No unconditional probability interpretation.')
    print('done',group,record['elapsed'],export(REPORT/('masked-'+group+'.json'),record),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('groups',nargs='+')
    args=p.parse_args()
    net=Russian('models/rubert-tiny2',True)
    for name in args.groups:process(net,name)
