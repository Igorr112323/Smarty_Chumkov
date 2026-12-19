"""Keep a possible broad hit while covering an independent opening or closing claim."""
from .pivot_syntax import pieces,clean
from .pivot_features import terms
from .claim_policy import overlap
from .support_windows import _HEADER
from .steady24_stack import apply
from .steady24_patch import emit
import re,math
from statistics import mean
def features(a,d,state,parent,base,group,coverage):
    start=list(map(tuple,apply(state,parent)))
    changes={};out=dict(start=start,changes=changes)
    if len(start)!=1 or base['force']:return out
    n=len(a);x=start[0]
    words=[(s.start(),s.end()-1) for s in re.finditer(r'\S+',a)]
    lines=[e for e in pieces(a,r'[^;.!?\n]+[;.!?]*') if e[1]-e[0]>12]
    if not words or len(lines)<2:return out
    d=_HEADER.sub(' ',d)
    source=set(terms(d))
    supports=[set(terms(d[u:v+1])) for u,v in pieces(d,r'[^;.!?\n]+[;.!?]*')]
    votes=[tuple(p[k]) for p in group for k in ['short','loc']]
    def about(t):
        content=set(terms(a[t[0]:t[1]+1]))
        f=len(content-source)/max(1,len(content))
        local=max((len(g&content) for g in supports),default=0)/max(1,len(content))
        return f,local,mean(overlap(t,y) for y in votes)
    prior=base['partial']-base['broad']
    missing=mean(v[3] for v in coverage)
    broad=mean(v[1] for v in coverage)
    fact=mean(v[5] for v in coverage)
    actual,doc,agree=about(x)
    def propose(k,y,q):
        if x==y or not (0<=y[0]<=y[1]<n):return
        novel,support,vote=about(q)
        scores=dict(difference=novel-actual,absence=novel,topic=1-support,
          mismatch=doc-support,agreement=vote-agree,relative=prior,known=missing,
          local=base['confidence'],claim=fact-broad,partial=base['partial'],
          contrast=novel+doc-support-actual,complement=1-overlap(x,q),
          broad=broad,consensus=vote,intervention=base['sharp'],grounded=support,
          likelihood=(novel-actual)+.3*vote+.3*(fact-broad))
        changes[k]=dict(target=[y],scores=scores)
    if 2*(x[1]-x[0]+1)>=n:
        for side,q in [('open',lines[0]),('close',lines[-1])]:
            if overlap(q,x)>=.5:continue
            for shape,w in [('same',x[1]+1-x[0]),('half',math.ceil(n/2))]:
                if side=='open':
                    y=(words[0][0],next((j for i,j in words if j-words[0][0]+1>=w),words[-1][1]))
                else:
                    y=(next((i for i,j in reversed(words) if words[-1][1]-i+1>=w),words[0][0]),words[-1][1])
                if 2*(y[1]+1-y[0])>=n and overlap(y,q)>=.5:
                    propose(side+'-'+shape,y,q)
        shared=[y for y in lines if 2*(y[1]+1-y[0])<n and overlap(y,x)<.50]
        if shared:
            q=max(shared,key=lambda y:about(y)[0]-about(y)[1]+.25*about(y)[2])
            propose('minor',q,q)
    else:
        for mode in ('phrase','all'):
            propose('complete-'+mode,clean(a,x,lines,words,mode,'both'),x)
        if len(lines[-1:]) and lines[-1][1]+1-lines[-1][0]<n*.5:
            propose('last',lines[-1],lines[-1])
    return out
