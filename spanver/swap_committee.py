"""Aggregate policy families, not duplicate variants, and select a consensus interval."""
from .swap_policy import table,options,endpoint,details,rotate,active,overlap
from .swap_guard import select,decorate
from .swap_curve import proposal,decode
from .swap_budget import suggestion

def vote(branch,cfg,k,z,c,f,o,extras):
    if branch=='first':
        return rotate(z,c,f,o,cfg)
    if branch=='guard':
        return select(c,o,f,cfg)
    if branch=='transfer':
        cc,ff,oo=extras[cfg['head']]
        return select(cc,oo,ff,cfg['rule']) if cfg['rule'] else ff
    if branch=='curve':
        return decode(f,proposal(z,c,f,o,cfg['method'],cfg['w']),cfg['t'])
    if branch=='budget':
        return decode(f,suggestion(z,c,f,o,cfg['method'],cfg['w']),cfg['cuts'][k])
    raise ValueError(branch)

def source_views(answer,z,p,u,v,cut,heads):
    views={}
    for n in heads:
        cc=decorate(answer,details(z,table(z,dict(p,long=p[n]),u,v,cut)))
        ff=endpoint(z,cc,0)
        views[n]=(cc,ff,options(z,cc,ff))
    return views

def consensus(locks,k,z,views):
    c,f,o=views['long']
    if not o:
        return None
    supports={};anchors=set()
    for key,plans in locks.items():
        ballots=[];unique=[]
        for cfg in plans.values():
            if cfg not in unique:
                unique.append(cfg)
                lr=vote(key,cfg,k,z,c,f,o,views)
                ballots.append(lr)
                anchors.update(lr)
        supports[key]=ballots
    if not anchors:
        return None
    any_support=sum(sum(int(bool(v)) for v in group)/len(group) for group in supports.values())/len(locks)
    pool=[]
    for r in c:
        if r['lr'] not in anchors:
            continue
        family=[]
        med=[]
        for name,ballots in supports.items():
            near=[max((overlap(r['lr'],s) for s in v),default=0.) for v in ballots]
            family.append(sum(v>=.5 for v in near)/len(near))
            med.append(sum(near)/len(near))
        match=sum(family)/len(family)
        agreement=sum(med)/len(med)
        minimum=sorted(family)[1]
        hint=(.32*r['prior']+.23*r['alt']+.18*r['pure']+.27*r['quality'])
        quality=.46*match+.25*agreement+.29*hint
        pool.append((quality,r,match,minimum,hint))
    if not pool:
        return None
    quality,r,match,minimum,hint=max(pool,key=lambda x:x[0])
    inc=active(c)
    return r,quality,match,minimum,hint,any_support,inc['margin'],max(x['other'] for x in c)

def bid(point,mode,price):
    if point is None:
        return None
    r,q,v,lo,hit,support,delta,strong=point
    if mode=='plain':
        val=q
    elif mode=='veto':
        val=.64*q+.18*lo+.18*hit
    elif mode=='stack':
        val=.41*q+.23*(.5+delta)+.18*(.45+strong)+.18*hit
    elif mode=='risk':
        val=.42*q+.28*hit+.30*r['evidence']
    elif mode=='robust':
        val=.36*support+.22*q+.18*hit+.24*(.45+strong)
    elif mode=='confirm':
        val=.54*q+.26*hit+.20*(.45+strong)+.055*(r['signals']-2)
    else:
        raise ValueError(mode)
    return val-price*min(1.25,r['bill']/48),r['lr']
