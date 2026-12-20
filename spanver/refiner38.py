"""Runtime reduction for pre-calibrated child/parent comparison heads."""
import numpy as np
from .lattice38 import engineered
from .narrow38 import best,design,refine
from .readout38 import predict

def adjust(a,src,m,z,selected,policy,models):
    if not selected:return []
    d,l,names=engineered(a,src.full,src)
    owners=np.zeros(len(d),dtype='i8')
    estimates=[]
    cached={}
    for name in policy['heads']:
        head=models['region-'+name]
        language=head['language']
        if language not in cached:
            cached[language]=design(m,z,l,d,owners,names,language)
        p,c,x=cached[language]
        if not len(p):return selected
        estimates.append(predict(head['model'],x))
    if len(cached)>1:
        for q,r,_ in cached.values():
            if not (np.array_equal(p,q)and np.array_equal(c,r)):raise ValueError('different proposals')
    scores=np.mean(estimates,axis=0)
    choice=best(d,owners,p,c,scores,policy['kind'],policy['scope'])
    boxes=refine([[(u,v)for u,v,_ in selected]],choice,policy['threshold'])[0]
    return [(u,v,float(item[2])) for (u,v),item in zip(boxes,selected,strict=True)]
