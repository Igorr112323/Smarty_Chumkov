"""Estimate localization success separately from response-level detection for one proposed swap."""
import math
from .swap_policy import active,overlap
from .swap_guard import select

def example(z,cells,f,o):
    if not o:
        return None
    r=active(cells)
    candidate=select(cells,o,[r['lr']],dict(mode='same_count',edge=0.))[0]
    own=next(x for x in cells if x['lr']==candidate)
    y=max(cells,key=lambda b:b['other'])
    both=bool(f) and y['other']>=0
    alternate=o['replace']
    lead=own['evidence']-(alternate['evidence'] if alternate else 0.)
    x=[r['margin'],y['other'],float(bool(f)),float(both),float(y['other']>=0),
       overlap(own['lr'],y['lr']),own['prior'],own['alt'],own['pure'],own['whole'],
       own['loc'],own['align'],own['semantic'],own['evidence'],own['signals']/3,
       float(own['full']),own['frac'],math.log1p(own['words']),own['cost'],
       z['active'],z['spread'],z['broad'],z['avg'],float(z['refusal']),lead,
       abs(own['alt']-own['prior']),float(own is not r)]
    return own,x

def posterior(head,x):
    score=head[0]+sum(a*b for a,b in zip(head[1:],x,strict=True))
    return 1./(1.+math.exp(-max(-30.,min(30.,score))))

def proposal(point,heads,kind,penalty):
    if point is None:
        return None
    r,x=point
    h,err,cover=[posterior(m,x) for m in heads]
    pre=.45+x[0]*.62+x[1]*.38
    if kind=='learn':
        s=h
    elif kind=='select':
        s=.51*h+.22*err+.27*pre
    elif kind=='pair':
        s=.40*h+.20*cover+.40*pre
    elif kind=='regular':
        s=.32*h+.48*pre+.20*r['evidence']
    elif kind=='protect':
        s=.25*h+.45*pre+.3*err+.05*(r['signals']-2)
    else:
        raise ValueError(kind)
    price=(1.-.5*(cover+r['pure']))*min(1.75,r['words']/33)**.75
    return s-penalty*price,r['lr']
