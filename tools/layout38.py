"""Development candidate geometry. Cache numeric features, never text or IDs."""
from __future__ import annotations
import argparse,time
from collections import Counter
import numpy as np
from spanver.lattice38 import engineered
from spanver.fact38 import checksum
from spanver import evaluate as ev
from tools.scoreboard38 import ROOT,REPORT,export,CounterRow
from tools.extract38 import inputs,key


def destination(group):
    return ROOT/('lattice-'+group+'.npz')


def fingerprint():
    return [checksum(p)for p in ('spanver/lattice38.py','spanver/fact38.py','spanver/levels38.py','tools/layout38.py')]


def labels(row,bounds):
    scorer=CounterRow(row)
    true=scorer.reference
    gold={(s['start'],s['end'])for s in row['spans']}
    targets=[]
    for lo,hi in bounds:
        l,r=int(lo),int(hi)
        quality=max([ev.iou(l,r,a,b)for a,b in gold]or[0.])
        selected=scorer.mask([(l,r)])
        overlap=(selected&true).bit_count()
        purity=overlap/max(1,selected.bit_count())
        f1=2*overlap/max(1,selected.bit_count()+true.bit_count())
        targets.append([int(quality>=.5),quality,purity,f1,int((l,r)in gold)])
    return np.array(targets,dtype='f4')


def load(group,rows):
    with np.load(destination(group),allow_pickle=False)as data:
        if list(data['files'])!=fingerprint():raise ValueError('stale code')
        if list(data['digests'])!=[key(x['model_output'],x['document_text'])for x in rows]:raise ValueError('data changed')
        return {k:data[k]for k in ['L','D','K','Y','names']}


def generate(group):
    t=time.monotonic()
    rows=inputs(group)
    goal=destination(group)
    if goal.is_file():
        load(group,rows)
        return
    matrices=[];owners=[];boxes=[];ys=[]
    for i,row in enumerate(rows):
        a,d=row['model_output'],row['document_text']
        candidates,features,names=engineered(a,d)
        if not i:order=names
        if names!=order or not np.isfinite(features).all():raise ValueError('inconsistent layout')
        owners.extend([i]*len(candidates))
        boxes.append(candidates);matrices.append(features)
        ys.append(labels(row,candidates))
        if i%100==0:print(group,i,len(rows),len(owners),round(time.monotonic()-t,2),flush=True)
    L=np.vstack(matrices)
    B=np.vstack(boxes)
    Y=np.vstack(ys)
    np.savez_compressed(goal,L=L,D=B,K=np.array(owners),Y=Y,names=np.array(names),
         files=fingerprint(),digests=[key(x['model_output'],x['document_text'])for x in rows])
    record=dict(group=group,n=len(rows),candidates=len(B),columns=len(names),target_hit=int(Y[:,0].sum()),
                exact=int(Y[:,4].sum()),references=sum(len(row['spans'])for row in rows),files=fingerprint())
    export(REPORT/('lattice-'+group+'-input.json'),record)
    print(group,L.shape,goal.stat().st_size,round(time.monotonic()-t,1),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('group',nargs='+')
    for group in p.parse_args().group:generate(group)
