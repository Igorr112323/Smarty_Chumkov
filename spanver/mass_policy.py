"""Study 19. Functions consume only inference-time features. See the three frozen policies."""
from .claim_decision import blend,decide
from .compact_claims import span
from .claim_policy import overlap

def integrate(answer,table,d,fresh,weight):
    if not weight:
        return d
    gates,risks=fresh
    # D1 (member zero) stays fixed, the three bag votes are replaced in equal proportion.
    def mix(x,y):
        return [(1-weight)*a+weight*b for a,b in zip(x,y,strict=True)]
    g=d['g'][:1]+mix(d['g'][1:],gates)
    v=d['v'][:1]+[mix(x,y) for x,y in zip(d['v'][1:],risks,strict=True)]
    base,q=decide(answer,blend(answer,table,g,v),d['p'],'balanced')
    return dict(d,base=base,q=q,g=g,v=v)

def scored(d):
    return (d['direct'],1.) if d['direct'] is not None else (d['base'],d['q'])

def locked(d,cut):
    s,q=scored(d)
    return s if q>=cut else []

def free(l,r,chosen):
    return all(r<s['start'] or s['end']<l for s in chosen)

def shortlist(a,table,d,sig,base,mode):
    """Rank disjoint additions before thresholding. Never replace a retained prediction."""
    if d['direct'] is not None:
        return []
    from .recovery import pool
    sem,z,local=sig
    _,narrow,wide=d['p']
    active=.55*(narrow+wide)+.45*z[0]
    broad=.5*(wide+z[1])
    # The fixed grid is shared with the FPR evaluator. No extra sliding windows.
    options=pool(a,table,d)
    out=[]
    for l,r,risk in options:
        if not free(l,r,base):
            continue
        full=r-l+1>=.5*len(a)
        loc=max((min(1.,v)*overlap((l,r),u) for u,v in local),default=0.)
        covered=max((overlap((l,r),(a0,b0))*s for a0,b0,s in sem[1:]),default=0.)
        prior=broad if full else max(narrow,active-broad)
        if mode=='votes':
            score=.62*risk+.24*active+.14*prior
        elif mode=='local':
            score=.48*loc+.20*risk+.17*covered+.15*active if not full else .3*risk+.38*broad+.22*active+.10*sem[0][2]
        elif mode=='gate':
            score=.52*prior+.23*active+.16*risk+.09*(sem[0][2] if full else covered)
        else:
            raise ValueError(mode)
        out.append((l,r,min(score,1.)))
    selected=[]
    for l,r,value in sorted(out,key=lambda t:-t[2]):
        if free(l,r,selected):
            selected.append(span(l,r,value))
            if len(selected)==4:
                break
    return selected

def add(base,ranked,cfg,k):
    cut=max(cfg["minimum"],cfg["floors"][k])
    return base+[s for s in ranked[:cfg['extra']] if s['risk']>=cut]

def deploy(a,tab,d,sig,base,cfg,k):
    if cfg['stage']==2:
        return add(base,shortlist(a,tab,d,sig,base,cfg['mode']),cfg,k)
    if cfg['stage']==3:
        return combine(a,tab,d,sig,base,cfg,k)
    raise ValueError(cfg['stage'])

def experts(a,tab,d,sig):
    from .decision_refine import proposals
    sem,z,local=sig
    return (proposals(a,tab,d,sem,z,local,'independent'),
            proposals(a,tab,d,sem,z,local,'repair'))

def assemble(a,d,sig,base,choices2,cv,cr,fusion,threshold):
    from .island_rank import choices,merge
    if d['direct'] is not None:
        return d['direct']
    sem,z,local=sig
    v,r=choices2
    independent=[s for s,w in v if w>=cv]
    repair=[s for s,w in r if w>=cr]
    fresh=choices(local,threshold,1)
    fresh=[dict(x,risk=min(1.,x['risk']),confidence=min(1.,x['risk'])) for x in fresh]
    semantic=merge(base,fresh,d['p'][1]>d['p'][2])
    parts=[independent,repair,semantic]
    def box(s):
        return s['start'],s['end']
    def similarity(s,others):
        return max((overlap(box(s),box(u)) for u in others),default=0.)
    # These branches share inputs and often return exactly the same coordinates.
    # Count each branch once, and do not re-add the same interval or a nested copy.
    candidates={box(s):s for items in parts for s in items}
    chosen=[]
    ordered=[]
    for (l,h),s in candidates.items():
        sims=[similarity(s,group) for group in parts]
        count=sum(v>=.5 for v in sims)
        individual=similarity(s,fresh)
        local_peak=max((overlap((l,h),(b,e))*w for b,e,w in sem[1:]),default=0.)
        short=2*(h-l+1)<len(a)
        support=local_peak if short else .5*(sem[0][2]+z[1])
        if fusion=='quorum':
            keep=count>=2
        elif fusion=='union':
            keep=True
        elif fusion=='verified':
            keep=count>=2 or (sims[0]==1. and support>=.33) or (individual>=.7 and support>=.55)
        elif fusion=='extend':
            keep=sims[0]==1. or (sims[1]==1. and support>.55) or (individual>.68 and support>.44)
        elif fusion=='reinforce':
            keep=(sims[0]==1. or sims[1]>=.6 or individual>.68 or
                  (sims[2]==1. and (support>.36 or (short and d['p'][1]>.25))))
        elif fusion=='retain':
            keep=sims[0]==1. or sims[1]+sims[2]>=1.35 or (sims[2]==1. and not independent)
        elif fusion in ('vote_local','vote_gap','vote_strict'):
            # Combine the two leading validation schemes. Require corroboration
            # for an isolated semantic hit unless the voting expert abstained.
            rescue=(not independent and individual==1.)
            if fusion=='vote_gap':
                rescue=rescue and local_peak>=.45
            if fusion=='vote_strict':
                rescue=rescue and local_peak>=.70
            keep=count>=2 or rescue
        elif fusion=='patch':
            keep=sims[0]==1. or (sims[1]==1. and sims[2]>=.5) or (not independent and individual==1.)
        else:
            raise ValueError(fusion)
        if keep:
            score=.40*sims[0]+.22*sims[1]+.17*sims[2]+.11*individual+.10*support
            ordered.append((score,l,h,s))
    for _,l,h,s in sorted(ordered,key=lambda x:-x[0]):
        if free(l,h,chosen):
            chosen.append(s)
    return chosen

def combine(a,tab,d,sig,base,cfg,k):
    if cfg['parent']['stage']==2:
        base=deploy(a,tab,d,sig,base,cfg['parent'],k)
    return assemble(a,d,sig,base,experts(a,tab,d,sig),cfg['cv'][k],cfg['cr'][k],cfg['fusion'],cfg['threshold'])
