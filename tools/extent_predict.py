"""Experimental CPU inference. No label, split, pair ID or question accepted."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from delivery117812.spanver.module import verify, validate_input
from spanver.answer_risk import attach
from spanver.model_features import load_model
from tools.dev_contrast import features as attention
from tools.dev_rank_study import features

DEFAULT=Path(__file__).with_name('extent_attention.json')

def design(a,d,table):
    import numpy as np
    full,items=features(dict(model_output=a,document_text=d))
    v=np.array([p[:22] for _,p,_ in items])
    agg=np.r_[v.min(0),v.max(0),v.std(0)] if len(v) else np.zeros(66)
    # Match tools.dev_layer_study.block with the two contrast columns removed.
    matrix=np.asarray(table,dtype=float).reshape(-1,12)
    vals=matrix[(matrix[:,0]<len(a))&(matrix[:,1]>0),2:]
    if len(vals):
        z=np.stack([vals.mean(axis=0),vals.std(axis=0),vals.min(axis=0),vals.max(axis=0)],axis=1)
    else:
        z=np.zeros((10,4))
    return np.r_[full,z[[0,1,2,4,5,6,8,9]].flatten(),agg]

def probability(x,head):
    if len(x)!=head['width'] or not all(map(math.isfinite,x)):
        raise ValueError('invalid feature vector')
    scores=list(head['base'])
    for trees in head['rounds']:
        for i,tree in enumerate(trees):
            node=tree[0]
            while len(node)>1:
                f,t,l,r=node
                node=tree[l if x[f]<=t else r]
            scores[i]+=node[0]
    v=[math.exp(s-max(scores)) for s in scores]
    return [q/sum(v) for q in v]

def apply_gate(result,p,cut):
    keep=p[1]+p[2]>=cut
    spans=result['spans'] if keep else []
    meta=dict(result['meta'],n_spans=len(spans),extent_kept=bool(keep),
              extent_p_positive=float(p[1]+p[2]),extent_cut=cut)
    return attach(dict(result,spans=spans,meta=meta))

class Predictor:
    def __init__(self,weights,head=DEFAULT):
        self.head=json.loads(Path(head).read_text('utf8'))
        self.bundle=load_model(weights)
        if self.head['schema']!='extent-attention-1' or self.bundle['sha']!=self.head['encoder']:
            raise ValueError('incompatible local encoder')

    def __call__(self,a,d):
        import time
        start=time.perf_counter()
        validate_input(a,d)
        # Quadratic lexical comparisons are limited explicitly in this research mode.
        if len(a)>5000 or len(d)>50000:
            raise ValueError('experimental limits: 5000 answer / 50000 document')
        result=verify(a,d)
        if result['spans']:
            x=design(a,d,attention(self.bundle,a,d))
            result=apply_gate(result,probability(x,self.head),self.head['cut'])
        result['meta'].update(backend='extent-attention-1',elapsed_ms=round((time.perf_counter()-start)*1000))
        return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--answer-file',type=Path,required=True)
    parser.add_argument('--document-file',type=Path,required=True)
    parser.add_argument('--weights',default='models/rubert-tiny2')
    args=parser.parse_args()
    p=Predictor(args.weights)
    print(json.dumps(p(args.answer_file.read_text('utf8'),args.document_file.read_text('utf8')),ensure_ascii=False))

if __name__=='__main__':
    main()
