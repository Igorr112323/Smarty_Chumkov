"""A complementary clause must be disjoint from the first interval and independently supported."""
from .steady24_vote import emit as parent
from .claim_policy import overlap
from .pivot_features import terms
from .pivot_syntax import pieces
from .support_windows import _HEADER
import re
from statistics import mean

def features(a,d,base,group,cfg):
    start=list(map(tuple,parent(base,cfg)))
    if base['force'] or not start:return dict(start=start,changes={})
    x=start[0];n=len(a)
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    anchors=[tuple(e[k]) for e in group for k in ['short','loc']]
    candidates=list(dict.fromkeys([tuple(base['short']),tuple(base['local'])]+anchors))
    source=set(terms(_HEADER.sub(' ',d)))
    def novelty(t):
        tokens=terms(a[t[0]:t[1]+1])
        return sum(s not in source for s in tokens)/max(1,len(tokens))
    def confidence(t):
        return mean(.72*(overlap(t,q)>=.5)+.28*overlap(t,q) for q in anchors)
    def value(t):return .72*confidence(t)+.28*novelty(t)
    candidates+=pieces(a,r'[^.!?;\n]+[.!?;]*')
    candidates+=pieces(a,r'[^,;.!?:\n]+[,;:.!?]*')
    candidates=sorted(set(t for t in candidates if 10<=t[1]+1-t[0]<.50*n))
    outside=[q for q in candidates if overlap(q,x)==0.]
    preferred=max(candidates,key=value,default=x)
    alternative=max(outside,key=value,default=None)
    def segment(t):
        keep=[(l,h) for l,h in words if l>=t[0] and h<=t[1]]
        return (keep[0][0],keep[-1][1]) if keep else None
    def remaining(q):
        left=segment((0,q[0]-1));right=segment((q[1]+1,n-1))
        return max((r for r in [left,right] if r and 2*(r[1]+1-r[0])>=n),
                   key=lambda r:overlap(r,x),default=None)
    changes={}
    def add(tag,q,target):
        if q is None or target==start:return
        assert all(0<=l<=h<n for l,h in target)
        assert len(target)<2 or target[0][1]<target[1][0]
        s=confidence(q);novel=novelty(q);delta=novel-novelty(x);sep=1.-overlap(q,x)
        prior=base['partial']-base['broad']
        scores=dict(agree=s,risk=base['confidence'],strong=s+prior,novel=novel,delta=delta,
             switch=s*.55+.45*sep+prior,partial=base['partial'],local=s+.80*base['sharp'],
             joint=.35*s+.25*delta+.15*novel+.25*base['confidence'],
             clash=sep+.5*base['sharp']+.25*prior,relative=prior+.30*delta)
        changes[tag]=dict(target=target,scores=scores)
    if alternative:
        add('extra',alternative,sorted([x,alternative]))
        add('relocate',alternative,[alternative])
    if preferred!=x:
        rest=remaining(preferred)
        if rest and overlap(preferred,x)<.50:
            add('paired',preferred,sorted([rest,preferred]))
        add('replace',preferred,[preferred])
    return dict(start=start,changes=changes)

def emit(z,cfg):
    op=z['changes'].get(cfg['action'])
    return op['target'] if op and op['scores'][cfg['score']]>=cfg['cut'] else z['start']
