"""One decision per answer from a fixed prior and expected match and token coverage."""
from .shape25_surface import windows,overlap
from .pivot_features import terms
from .support_windows import _HEADER

def select(a,d,z,prob,cfg):
    if z['force']:return z['force']
    if not a or z['same'] or a.strip().lower() in d.lower():return []
    n=len(a);anchor=tuple(z['edge'][cfg['edge']])
    prior=z['rate'].get(cfg['signal'],0.)
    base=z['admitted'] and prior>=cfg['cut']
    grid=windows(a)
    q=prob[2::2];fraction=prob[3::2]
    # Anchor is evaluated using interpolation over the most similar windows.
    def estimate(y):
        if y in grid:
            j=grid.index(y);return q[j],fraction[j]
        w=[overlap(y,s)**12 for s in grid]
        return tuple(sum(x*t for x,t in zip(series,w))/max(1.e-12,sum(w)) for series in (q,fraction))
    src=set(terms(_HEADER.sub(' ',d)))
    def unsupported(x):
        text=a[x[0]:x[1]+1];v=terms(text)
        return sum(t not in src for t in v)/max(1,len(v))
    local=[(tuple(x),v) for x,v in z['support'] if x[1]-x[0]+1>=.14*n]
    def support(x):
        return max((.58*v[0]+.17*v[1]+.10*unsupported(x)+.10*overlap(x,z['lexical'])+
                   .05*overlap(x,z['component']) for t,v in local if x==t),default=0.)
    best=max((x for x,v in local),key=support,default=None)
    local_conf=support(best) if best else 0.
    def score(y):
        hit,cover=estimate(y)
        width=(y[1]+1-y[0])/n
        cost=width*(1.-cover)
        loc=0.
        if best:
            iou=overlap(y,best)
            loc=(.045*(iou>=.5)+.024*iou)*min(1.,local_conf/.46)
        return (hit+.105*cover-.082*cost+loc+.021*unsupported(y)+
                .036*overlap(y,anchor)+.012*(y==anchor)+.017*overlap(y,z['component']))
    # Keep word boundaries. Reposition only on net benefit over the prior.
    pool=[anchor,*grid]
    chosen=max(pool,key=score)
    hit,cover=estimate(chosen)
    p=.65*prob[0]+.35*z['prior']
    utility=.75*hit+.25*(.6*z['b']+.4*cover)
    if base:
        if utility<.18 and p<.34:return []
    elif not (utility>=.38 and p>=.51 and not z['pure'] and (z['admitted'] or z['margin']>-.06)):
        return []
    return [chosen]
