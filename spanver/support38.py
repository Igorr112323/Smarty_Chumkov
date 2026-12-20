"""Retrieve a block of evidence for each claim. No document or source ID features."""
import math
from .levels38 import intervals,logits
from .fact38 import Source,plain
from .guard38 import Guard,expand
from .fact38 import checksum
from pathlib import Path

GUARD={'guard-base.w':'1d94e8abde496e5d5a6a5d82115b2b1067ee28cdde90a32577119c779cb2fcc9',
       'guard.tok':'fb44f9acc5a6fd1720fa465c4fcc4eb716a196c865e8d13a46c85fb0e77a0eaa'}
GRAPH='a7fc041848bf311a52b69c260055a19741f067520cf532184eee5fb8699c0458'


def guard_engine(root,threads=3):
    import hashlib
    root=Path(root)
    if any(checksum(root/k)!=v for k,v in GUARD.items()):raise ValueError('grounding assets')
    raw=expand(root/'guard-base.w')
    if hashlib.sha256(raw).hexdigest()!=GRAPH:raise ValueError('expanded graph')
    return Guard(root,raw,threads)


def evidence(src,s,budget,mode):
    if mode=='wide' and len(src.full)<=budget*2.2:
        return plain(src.full)
    q,ranking,picks=src.retrieve(s)
    if mode=='short':
        return src.passages[ranking[0]].text
    selected={picks[0]}
    total=len(src.passages[picks[0]].text)
    if mode=='bridge' or mode=='wide':
        # Preserve source order whenever the complete selection fits.
        limit=int(budget*2.1)
        if len(src.full)<=limit:return plain(src.full)
        for k in picks[1:]+ranking[:4]:
            passage=src.passages[k]
            if k in selected or (total+len(passage.text)>limit and total>limit*.62):continue
            if not passage.short & q.short and total>=180:continue
            total+=len(passage.text)
            selected.add(k)
        if total<limit*.62:
            left,right=picks[0]-1,picks[0]+1
            for k in (left,right):
                if k<0 or k>=len(src.passages)or k in selected:continue
                t=len(src.passages[k].text)
                if total+t<=limit:
                    total+=t
                    selected.add(k)
        order=sorted(selected)
        if total>limit:order=[picks[0]]+[k for k in order if k!=picks[0]]
    elif mode=='relevant':
        order=picks[:3]
    else:raise ValueError(mode)
    return ' '.join(src.passages[k].text for k in order)


def guard_scores(net,a,source,mode='bridge',limit=320):
    main,parts=intervals(a)
    result=[]
    for x,y in [main]+[p for p in parts if p!=main]:
        s=plain(a[x:y])
        budget=limit-min(len(s)//2+3,int(limit*.47))
        support=evidence(source,s,budget,mode)
        result.append([x,y,*net.predict(support,s,limit)])
    return result


def attach(channels,mat,blocks):
    import numpy as np
    full=[];local=[]
    for i,items in enumerate(blocks):
        block={(l,r-1):logits(values)[0]for l,r,*values in items}
        full.append(block[tuple(mat['F'][i])])
        local.extend(block[tuple(b)]for b in mat['B'][mat['I']==i])
    for z,r in zip(channels,(full,local)):
        x=np.asarray(r)
        z['guard']=x
        z['consensus']=np.sqrt(x*z['semantic'])
        z['either']=np.maximum(x,z['semantic'])
        z['hybrid']=(.44*x+.56*z['grounded'])*(.6+.4*z['scale'])
        z['verify']=(.35*x+.20*z['semantic']+.25*z['novelty']+.20*z['quantity'])*z['scale']
    return channels
