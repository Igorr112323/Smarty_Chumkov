"""Concentrate evidence under uncertain positions. Only observed text boundaries are returned."""
from .pivot_local import strength
from .pivot_score import posterior,vec
from .pivot_features import profile,context
from .claim_policy import overlap
from .protocol_candidates import candidate_spans
import math,re

def regions(a,d,parts,lm,models):
    # Alternative spans are restrictions of natural clauses or full contiguous statements.
    if not parts or len(a)<28:return []
    dc=context(d)
    intervals={(l,h) for l,h,_ in candidate_spans(a) if (l,h)!=(0,len(a)-1)}
    intervals.update((l,h) for l,h,x in parts)
    if not intervals:return []
    out=[]
    for l,h in sorted(intervals):
        if h-l+1<10:continue
        s=a[l:h+1]
        x=profile(s,dc,lm)
        n=next((v['nli'] for u,w,v in parts if u<=l and w>=h),None)
        if n is None:
            n=max(parts,key=lambda r:overlap((l,h),r[:2]))[2]['nli']
        x['nli']=n
        scores=[posterior(vec(x,m['local']),m['claim']) for m in models]
        natural=int(a[h] in '.!?;' or h==len(a)-1)
        lexical=strength(x,'phrase');surprise=strength(x,'lm')
        fact=strength(x,'bind')
        semantic=strength(x,'nli')
        p0,p1,p2,p3=scores
        s0=.40*lexical+.24*surprise+.26*semantic+.10*fact
        s1=.39*p0+.27*p3+.19*p1+.15*p2
        raw=[s0,s1,.55*s0+.45*s1,p0,p1,p2,p3,.45*semantic+.35*p3+.2*surprise]
        out.append(((l,h),[v+.06*natural for v in raw]))
    return out
def proposals(a,regions):
    if not regions:return None
    n=len(a)
    # Whole-answer and nested-region references agree whenever the proposed interval
    # preserves half the source while also covering at least half of a smaller claim.
    windows={r for r,_ in regions}
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    for (l,h),_ in regions:
        if 4*(h-l+1)<n:continue
        for fraction in (.50,.60,.72):
            size=math.ceil(fraction*n)
            for start in (h+1-size,(l+h+1-size)//2,l):
                start=min(max(0,start),n-size)
                left=next((u for u,v in reversed(words) if u<=start),0)
                right=next((v for u,v in words if v>=start+size-1),n-1)
                windows.add((left,right))
    good=[lr for lr in sorted(windows) if 2*(lr[1]+1-lr[0])>=n]
    return good
def propose(a,values):
    if not values:return None
    options=proposals(a,values)
    if not options:return None
    widths=[(h-l+1)/len(a) for (l,h),v in values]
    eligible=[j for j,x in enumerate(widths) if x>=.25]
    if not eligible:return None
    # Every column independently ranks claim hypotheses. No gold spans enter this operation.
    ret=[]
    for col in range(len(values[0][1])):
        mass=[math.exp(9.*(values[j][1][col]-.5)) for j in eligible]
        norm=sum(mass)
        best=None
        for lr in options:
            gain=sum(w for w,j in zip(mass,eligible) if overlap(lr,values[j][0])>=.50)/norm
            price=(lr[1]-lr[0]+1)/len(a)
            score=gain-.065*price
            if not best or score>best[0]:best=(score,lr)
        ret.append([best[0],best[1]])
    return ret
def refine(a,pred,p,offers,rule):
    if not pred or not offers or not p['active'] or p['edge'][0]!=0 or p['edge'][1]!=len(a)-1:
        return pred
    if len(pred)!=1 or 2*(pred[0][1]-pred[0][0]+1)<len(a):
        return pred
    strength,lr=offers[rule['col']]
    if strength<rule['minimum']:
        return pred
    return [lr]
