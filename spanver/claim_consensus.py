"""Minimum expected interval error over natural clauses and complete adjacent statements."""
from .claim_policy import overlap
from .claim_inference import claims
from .compact_claims import span
from .recovery import pool
from .expert_choice import summary

def consensus(a,table,d,sem,z,local,mode):
    if d['direct'] is not None:
        return [(s,1.) for s in d['direct']]
    n=len(a)
    gl,lo,hi,avg,spread=summary(sem)[:5]
    available=pool(a,table,d)
    if not available:
        return []
    risks={(l,r):u for l,r,u in available}
    bounds=set(risks)
    sentences=claims(a)
    for i,(l,_,_) in enumerate(sentences):
        for _,r,_ in sentences[i:i+6]:
            bounds.add((l,r))
    whole=(0,n-1)
    bounds.add(whole)
    def support(lr):
        return max(((overlap(lr,(l,r)),v) for l,r,v in sem[1:]),default=(0.,gl))[1]
    prior=.55*d['p'][2]+.45*z[1]
    any_error=.55*(1.-d['p'][0])+.45*z[0]
    # Conditional mass of local errors. The density is over locations, not document tokens.
    wide=.53*prior+.18*avg+.10*gl+.12*risks.get(whole,0.)+.07*any_error
    atom=max(0.,any_error-prior)
    compact=.42*atom+.20*spread+.16*hi+.12*max((v for lr,v in local),default=0.)+.10*any_error
    if mode=='main':
        wide=.62*wide+.38*d['q']
    if mode=='base' and not d['base']:
        return []
    locations=[]
    for lr,w in local:
        if 2*(lr[1]-lr[0]+1)>=n:
            continue
        s=support(lr)
        likelihood=.12*risks.get(lr,0.)+.43*min(1.,w)+.24*max(0.,s-avg)+.21*s
        locations.append((lr,likelihood**3))
    normalization=sum(w for lr,w in locations) or 1.
    def utility(c):
        def credit(iou):
            # Gradual reward for overlap, full credit reserved for precise boundaries.
            if mode=='exact':
                return iou*iou
            return min(1.,max(0.,(iou-.38)/.24))*.74+.26*iou
        loc=sum(w*credit(overlap(c,lr)) for lr,w in locations)/normalization
        full=credit(overlap(c,whole))
        if mode=='evidence':
            part=[(v,max(0,min(r,c[1])-max(l,c[0])+1)) for l,r,v in sem[1:]]
            local_risk=sum(v*width for v,width in part)/max(1,sum(width for v,width in part))
            return (full*wide+loc*compact)*(.72+.28*local_risk)
        return full*wide+loc*compact
    best=max(sorted(bounds),key=utility)
    risk=utility(best)
    if mode=='base':
        risk=.77*d['q']+.23*risk
    elif mode=='rescue':
        risk=.5*risk+.5*d['q'] if d['base'] else .75*risk
    else:
        risk=.85*risk+.15*d['q']
    risk=min(1.,float(risk))
    return [(span(*best,risk),risk)]
