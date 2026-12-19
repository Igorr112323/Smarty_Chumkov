"""Budgeted alternatives to repair. Scores are for selection, not confidence."""
from math import log1p
from .expert_choice import dual,summary
from .compact_claims import span

def proposals(a,table,d,sem,z,local,mode):
    initial=dual(a,table,d,sem,z,local,'repair')
    if mode=='repair' or d['direct'] is not None:
        return initial
    n=len(a)
    if mode in ('cost','density'):
        # Reduce the preference for spending the entire false-token budget on one answer.
        penalty=.06 if mode=='cost' else .12
        return [(s,w-penalty*log1p((s['end']-s['start']+1)/120.)) for s,w in initial]
    gl,lo,hi,avg,spread=summary(sem)[:5]
    expected=.5*(z[1]+d['p'][2])
    if mode=='intent':
        # Retain answer-level evidence when almost every segment is unsupported.
        if not initial and min(gl,avg)>.65 and expected>.2:
            w=.55*expected+.25*avg+.20*gl
            return [(span(0,n-1,w),w)]
        return initial
    if not local or len(sem)<3:
        return initial
    if mode in ('consensus','independent','sentence'):
        # A soft vote over distinct overlapping candidate hypotheses.
        from .claim_policy import overlap
        hard=[(lr,min(q,1.)) for lr,q in local if lr[1]-lr[0]+1<=.65*n]
        if not hard:
            return initial
        evidence=[]
        for (l,r),w in hard:
            neighbors=sorted((v for u,v in hard if overlap(u,(l,r))>=.5),reverse=True)
            vote=sum(neighbors[:3])/min(len(neighbors),3)
            j=max(sem[1:],key=lambda h:overlap((l,r),h[:2]))
            support=j[2]
            align=overlap(j[:2],(l,r))
            strength=.24*w+.17*vote+.19*support+.22*max(0.,support-avg)+.10*align+.08*(1.-d['p'][0])
            evidence.append((strength,l,r,j))
        w,l,r,j=max(evidence)
        if mode=='sentence':
            l,r=j[:2]
        if (spread>.55 and expected<.40 and w>.38) or (
                mode=='independent' and not initial and w>.47):
            return [(span(l,r,w),.60*d['q']+.40*w if d['base'] else w)]
        return initial
    candidates=[]
    for (l,r),value in local:
        if 2*(r-l+1)>=n:
            continue
        support=max((max(0,min(r,h)-max(l,b)+1),v) for b,h,v in sem[1:])[1]
        w=.40*min(1.,value)+.24*support+.20*max(0.,support-avg)+.16*(1.-d['p'][0])
        candidates.append((span(l,r,w),w))
    if not candidates:
        return initial
    candidates.sort(key=lambda item:-item[1])
    if mode=='sibling':
        extra=[(s,w) for s,w in candidates if w>.35 and
               all(s['end']<u['start'] or s['start']>u['end'] for u,_ in initial)]
        return initial+extra[:1]
    if mode=='contrast':
        s,w=candidates[0]
        if expected<.35 and spread>.33 and w>.36:
            return [(s,.5*d['q']+.5*w if d['base'] else w)]
        return initial
    raise ValueError(mode)
