"""Input-only alternatives to a shared gate. Scores are decision scores, not probabilities."""
from math import exp
from .compact_claims import span
from .protocol_candidates import candidate_spans
from .claim_policy import overlap

def pool(answer,table,view):
    weights=[sum(col)/len(col) for col in zip(*view['v'])]
    coords={(z['start'],z['end']):w for z,w in zip(table['rows'],weights,strict=True)}
    bounds=[(l,r) for l,r,s in candidate_spans(answer)]
    if not bounds:
        return []
    return [(l,r,coords.get((l,r),0.)) for l,r in bounds]

def alternatives(answer,table,view,sem,local,mode):
    """Return disjoint candidate intervals and scores before C-only calibration."""
    if view['direct'] is not None:
        return [(s,1.) for s in view['direct']]
    options=pool(answer,table,view)
    if not options:
        return []
    base=view['base']
    n=len(answer)
    if mode=='old':
        return [(s,view['q']) for s in base]
    if mode=='bypass':
        return [(s,s['risk']) for s in base]
    if mode=='max':
        l,r,score=max(options,key=lambda row:row[2])
        return [(span(l,r,score),score)]
    hot=next(((l,r,w) for l,r,w in options if r-l+1>=n-.5),None)
    if hot is None:
        hot=max(options,key=lambda row:row[1]-row[0])
    left,right,global_risk=hot
    _,small,large=view['p']
    any_risk=small+large
    high=max(s for l,r,s in options)
    candidates=[]
    localmap={tuple(c):v for c,v in local}
    level=.38*large+.22*any_risk+.23*global_risk+.17*high
    if sem:
        whole,*units=sem
        scores=[x[2] for x in units] or [whole[2]]
        mean=sum(scores)/len(scores)
        spread=max(scores)-min(scores)
        evidence=.6*whole[2]+.4*mean
        if mode in ('ground','selective','elastic','evidence'):
            level=.75*level+.25*evidence
    if mode=='selective':
        level-=.09*spread
    if mode=='elastic':
        level-=.09*min(1.,len(answer.split())/85)
    candidates.append((span(left,right,level),level))
    for l,r,risk in options:
        f=(r-l+1)/n
        if f>.72 or (l,r) not in localmap:
            continue
        z=min(1.,localmap[l,r])
        cost=.34*z+.25*risk+.22*small+.19*any_risk
        if sem:
            mass,p=max([(max(0,min(r,b)-max(l,a)+1),p) for a,b,p in units],default=(0,whole[2]))
            contrast=p-mean
            if mode in ('ground','selective','elastic','evidence'):
                cost=.8*cost+.20*p+.12*contrast
            if mode=='selective':
                cost+=.15*contrast
            if mode=='elastic':
                cost+=.055*(1-f)
            if mode=='evidence':
                cost=.35*z+.1*risk+.10*any_risk+.15*p+.30*max(0,contrast)
        if mode=='context':
            cost=.38*z+.32*risk+.30*any_risk
        if mode=='independent':
            cost=.5*z+.35*risk+.15*small
        if mode=='unfiltered':
            cost=risk
        if mode=='mixed':
            cost=.38*z+.30*risk+.18*any_risk+.14*small
            if base and view['q']>=level and len(base)==1 and (base[0]['start'],base[0]['end'])==(l,r):
                cost=max(cost,view['q'])
        candidates.append((span(l,r,cost),cost))
    chosen=[]
    for s,score in sorted(candidates,key=lambda row:-row[1]):
        if any(min(v['end'],s['end'])>=max(v['start'],s['start']) for v,_ in chosen):
            continue
        chosen.append((s,score))
        if len(chosen)>=2 or mode in ('single','mixed'):
            break
    return chosen
