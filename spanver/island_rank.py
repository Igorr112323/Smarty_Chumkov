"""Rank disjoint local claims independently of the whole-answer decision."""
from math import exp, log
import numpy as np
from .support_windows import features
from .compact_claims import span
from .claim_inference import claims

def local_vectors(answer,group,items,layers,semantic=None):
    x=np.asarray(layers,dtype=float).reshape(-1,12)
    tokens=x[:,2:]
    ref=tokens.mean(0) if len(x) else np.zeros(10)
    units=[(l,r) for l,r,_ in claims(answer)]
    scores=semantic[1:] if semantic is not None else []
    summary=[]
    if semantic is not None:
        full=semantic[0][2]
        values=[s[2] for s in scores] or [full]
        summary=[full,min(values),max(values),np.mean(values),np.std(values)]
    for (l,r),v in items:
        fraction=(r-l+1)/max(1,len(answer))
        if fraction>.72:
            continue
        mask=(x[:,0]<=r)&(x[:,1]>l)
        inner=tokens[mask]
        other=tokens[~mask]
        mean=inner.mean(0) if len(inner) else ref
        delta=mean-(other.mean(0) if len(other) else ref)
        std=inner.std(0) if len(inner) else np.zeros(10)
        within=[(max(0,min(r,b)-max(l,a)+1),a,b) for a,b in units]
        length,sa,sb=max(within,default=(0,l,r))
        shape=[fraction,l/max(1,len(answer)),(l,r) in units,sa==l,sb==r,
               length/max(1,sb-sa+1),length/(r-l+1),len(units),r==len(answer)-1,
               answer[l].isupper(),answer[r] in '.;!?',l==0,int(answer[l:l+1]=='*')]
        sf=[]
        if semantic is not None:
            matches=[(max(0,min(r,b)-max(l,a)+1),s) for a,b,s in scores]
            w=max(matches,default=(0,full))[1]
            sf=summary+[w,w-summary[3],w-full,w-min(values),w==max(values)]
        yield (l,r), [*shape,*v[:90],*mean,*delta,*std,*group[:40],*sf]

def scored_vector(x,model):
    z=(np.asarray(x)-model['mu'])/model['sd']
    return float(np.dot(z,model['w'])+model['b'])

def sigmoid(x):
    return 1./(1.+exp(-max(-32.,min(32.,x))))

def choices(items,cut,maxcount=1):
    selected=[]
    for (l,r),s in sorted(items,key=lambda x:-x[1]):
        if s<cut:
            break
        if not any(l<=u['end'] and r>=u['start'] for u in selected):
            selected.append(span(l,r,float(s)))
            if len(selected)>=maxcount:
                break
    return selected

def merge(base,locals_,prefer=False):
    if not locals_:
        return base
    if prefer or not base:
        return locals_
    return base+[s for s in locals_ if all(s['end']<q['start'] or s['start']>q['end'] for q in base)]
