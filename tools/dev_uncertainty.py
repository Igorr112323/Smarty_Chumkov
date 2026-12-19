"""Paired group bootstrap. Conditional on development selections; not a holdout interval."""
import json
import random
from pathlib import Path
import numpy as np
from tools.independent_audit import norm, digest
from tools.extent_predict import apply_gate, probability, DEFAULT
from tools.check_ranks import read
from spanver.measurement import measure
from spanver.module import verify
from tools.dev_minimal import minimal
from tools.short_latency import text

def rate(x):
    tp,fp,fn=x
    return 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None

def main():
    rows=read('val')
    head=json.loads(DEFAULT.read_text('utf8'))
    feats=np.load('out/extent-design.npy',allow_pickle=False)[-len(rows):]
    grouped={}
    for row,x in zip(rows,feats,strict=True):
        d=row['document_text']
        original=verify(row['model_output'],d)
        gated=apply_gate(original,probability(x,head),head['cut'])
        counts=grouped.setdefault(digest(norm(d)),np.zeros((2,3),dtype=int))
        for j,r in enumerate([original,gated]):
            z=measure([row],[r['spans']])['span']
            counts[j]+=[z['tp'],z['fp'],z['fn']]
    rng=np.random.default_rng(117812)
    a=np.array(list(grouped.values()))
    stats=[]
    for _ in range(5000):
        v=a[rng.integers(len(a),size=len(a))].sum(0)
        old,new=map(rate,v)
        if old is not None and new is not None:
            stats.append([old,new,new-old])
    data=dict(doc_groups=len(a),seed=117812,valid=len(stats),raw=a.sum(0).tolist(),
              order=['production','extent','paired_difference'],
              percentiles_025_5_975=np.quantile(stats,[.025,.5,.975],axis=0).tolist(),
              changed_number_proposals=len(minimal(text(52),text(50))))
    print(data)
    Path('out/uncertainty.json').write_text(json.dumps(data,indent=2)+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
