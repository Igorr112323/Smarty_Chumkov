"""Two experts for short missing support versus globally incomplete answers."""
from math import exp,log
import numpy as np
from .compact_claims import span
from .recovery import pool
from .claim_policy import overlap

def summary(units):
    all_risk=units[0][2]
    values=[w for _,_,w in units[1:]] or [all_risk]
    mass=[r+1-l for l,r,_ in units[1:]] or [1]
    avg=float(np.average(values,weights=mass))
    return [all_risk,min(values),max(values),avg,max(values)-min(values),
            float(np.std(values)),sum(t*(v>.5) for t,v in zip(mass,values))/sum(mass),
            sum(t*(v>.9) for t,v in zip(mass,values))/sum(mass),all_risk-avg,
            values[-1]-values[0],len(values),min(values)*all_risk]

def dual(a,table,d,sem,learned,local,mode):
    if d['direct'] is not None:
        return [(s,1.) for s in d['direct']]
    options=pool(a,table,d)
    if not options:
        return []
    n=len(a)
    whole=max(options,key=lambda z:z[1]-z[0])
    primary=d['base']
    any_risk=1-d['p'][0]
    gl,lo,hi,avg,spread,*_=summary(sem)
    raw=max(x[2] for x in options)
    relevance=learned[0]
    expected=.5*(learned[1]+d['p'][2])
    whole_score=.42*expected+.18*whole[2]+.10*raw+.16*avg+.09*gl+.05*relevance
    # Local candidates never inherit the old minimum evidence threshold.
    local_rows=[]
    for (l,r),value in local:
        if r-l+1>.66*n:
            continue
        support=max(((max(0,min(r,h)-max(l,b)+1),v) for b,h,v in sem[1:]),default=(0,gl))[1]
        gap=max(0.,support-avg)
        direct=max((w for b,h,w in options if b==l and h==r),default=0)
        aligned=max((overlap((l,r),s[:2]) for s in sem[1:]),default=0)
        novelty=.12*support+.26*gap+.10*direct+.09*aligned+.06*any_risk
        strength=.34*min(1.,value)+novelty
        local_rows.append((span(l,r,strength),strength))
    local_rows.sort(key=lambda x:-x[1])
    score=d['q']
    keep=[(s,score) for s in primary]
    if mode.startswith('repair'):
        # High contrast is useful for refining a selection that already exists.
        if mode=='repair-soft':
            score=.76*score+.24*(relevance*.5+avg*.5)
            keep=[(s,score) for s in primary]
        if len(sem)>2 and local_rows and spread>.65 and expected<.44:
            s,w=local_rows[0]
            if w>.35:
                keep=[(s,.65*score+.35*w if primary else w)]
        return keep
    if mode in ('wide','broad'):
        whole_score=.70*whole_score+.30*score
    if mode in ('bridge','wide','stable'):
        if primary:
            whole_score=.52*whole_score+.48*score
        elif mode=='bridge':
            whole_score*=.82
    if mode=='stable':
        whole_score=.45*whole_score+.55*score if primary else .65*whole_score
    if mode in ('direct','stable'):
        if primary and primary[0]['end']+1-primary[0]['start']<n*.5:
            keep=[(s,.5*score+.5*w) for s,w in local_rows[:1]] or keep
            if whole_score<.36 and keep:
                return keep
    if mode=='broad':
        return [(span(whole[0],whole[1],whole_score),whole_score)]
    if local_rows and (local_rows[0][1]>whole_score+(.04 if mode=='stable' else 0.) or
                       (spread>.78 and expected<.22 and mode=='direct')):
        if mode=='plural':
            best=local_rows[0]
            return [best]+[(s,w) for s,w in local_rows[1:] if
                             (s['end']<best[0]['start'] or s['start']>best[0]['end']) and w>.36][:1]
        return local_rows[:1]
    return [(span(whole[0],whole[1],whole_score),whole_score)]
