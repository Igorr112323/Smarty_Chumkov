"""Charge predicted unsupported-token errors during interval choice, before emitting."""
from .pivot_blend import estimates
from .claim_policy import overlap
import math
def choices(e,regions,forced):
    if forced or not regions:return None
    full=len(e.a)
    original=e.local('overall',True) if e.p['active'] else e.p['base']
    ref=original[0] if original else (0,full-1)
    z=estimates(e)
    base=e.p['margin'] if e.p['active'] else (.25 if e.p['base'] else -.4)
    median=z.get('median',base)
    style=e.style
    agree=z.get('precision',base)
    universe=[]
    for lr,(p,m,c) in regions:
        length=len(e.a[lr[0]:lr[1]+1].split())
        price=min(3,length/40)
        # m is estimated character mass as a fraction of answer. c is local purity.
        purity=min(1.,max(0.,.5*(c+m*full/(lr[1]+1-lr[0]))))
        bill=price*(1-purity)
        gain=price*(2*purity-.5)
        sup=overlap(lr,ref)
        universe.append((tuple(lr),p,purity,bill,gain,sup))
    results={}
    for decoder,minsize,weight in [('any',0,0),('vote',0,.055),('wide',.50,.025)]:
        use=[r for r in universe if r[0][1]-r[0][0]+1>=minsize*full]
        for budget,price,bonus in [('hit',0.,0.),('fee',.055,.008),('balanced',.07,.04),('pure',.12,.06)]:
            def utility(r):
                lr,p,c,cost,value,sup=r
                return p+weight*sup-price*cost+bonus*value
            best=max(use,key=utility)
            lr,p,c,cost,value,sup=best
            q=p-.225
            k=utility(best)-.225-weight*.5
            for tag,score in [
                ('direct',.50*k+.50*median),
                ('paired',.65*k+.35*agree),
                ('stable',.30*k+.70*median),
                ('ratio',.5*q+.5*median-.07*cost),
                ('clean',.4*k+.4*median+.2*(style[0]-.36)),
                ('focused',.6*k+.4*median+.10*(sup-.50))]:
                results[decoder+'-'+budget+'-'+tag]=[score,lr]
    return results
def decide(e,s,forced,cfg):
    if forced:return forced
    if not s:return e.p['base']
    score,lr=s[cfg['key']]
    return [lr] if score>=cfg['cut'] else []
