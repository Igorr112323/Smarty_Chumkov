"""Combine the fold's votes, retaining an explicit evidence test for invented properties."""
from statistics import median
from .claim_policy import overlap
from .pivot_rescue import final
from .pivot_runtime import cut
def estimates(e):
    if not e.p['active']:return {}
    def bounded(t):return max(-.4,min(.4,t))
    z=bounded(e.p['margin'])
    u=[bounded(e.margin('rescue',mode)) for mode in ('strict','safe','overall','zero','learn-standard','fixed-weak-missed')]
    v=[bounded(e.margin('style',mode)) for mode in ('strict','both','balance','partial','explain','novel')]
    r=median(u);f=median(v);m=median([r,f,z])
    need=min(r,f)
    launch=max(r,f)
    avg=(z+r+f)/3.
    return dict(median=m,mean=avg,agree=need,maximum=launch,
          precision=.55*z+.45*need,rescue=.40*z+.6*launch,
          blend=.5*avg+.5*(need if z>0 else launch),
          local=.5*u[-1]+.5*v[-1],conservative=.4*z+.3*u[1]+.3*v[0],
          adaptive=min(u[0],v[0]) if z<0 else max(u[0],v[0]),
          robust=.25*z+.75*median(u+v),base=z)
def interval(e,mode):
    if not e.p['active']:return e.p['base']
    if mode=='base':return [e.p['chosen']]
    if mode.startswith('local-'):return e.local(mode[6:],True)
    old=e.local('overall',True)
    lo,hi=old[0]
    if not e.offers or e.p['edge'][0]!=0 or e.p['edge'][1]!=len(e.a)-1:
        return old
    col=int(mode[-1])
    top,q=e.offers[col]
    if not (.5*len(e.a)<=hi-lo+1 and q[1]-q[0]+1>=.84*(hi-lo+1) and top>=.3):
        return old
    if mode.startswith('soft') and overlap(q,old[0])<.45:return old
    return [q]
def apply(e,cfg,forced=None):
    if forced and cfg.get('fact'):return forced
    if not e.p['active']:return e.p['base']
    s=estimates(e)[cfg['method']]
    return final(e.p,interval(e,cfg['edge']),s,cut(cfg,e.k))
