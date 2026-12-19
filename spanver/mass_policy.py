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
