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
