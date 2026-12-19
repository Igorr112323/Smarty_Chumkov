"""Conditional decision head. Uses inputs and out-of-fold first-level scores, no labels."""
import math
from .claim_policy import overlap
from .prec_policy import bounds,produce
from .prec_context import DENY,CAVEAT
from .local_ranker import predict_trees

def matrix(a,tab,d,sem,lex,nli):
    votes={bounds(s):v for s,v in zip(tab['rows'],zip(*d['v']))}
    n=len(a)
    vals=[z[2] for z in sem[1:]] or [sem[0][2]]
    average=sum(vals)/len(vals)
    risk=[max(v) for v in votes.values()]
    base=d['base']
    best=max(risk,default=0.)
    start=[*d['p'],min(d['g']),sum(d['g'])/4,max(d['g']),d['q'],int(bool(base)),
           best,min(risk,default=0.),sum(risk)/max(1,len(risk)),len(votes),
           sem[0][2],min(vals),max(vals),average,max(vals)-min(vals),len(vals),
           int(bool(DENY.search(a))),int(bool(CAVEAT.search(a)))]
    result=[]
    for (lr,x),nl in zip(lex,nli,strict=True):
        l,h=lr
        f=(h+1-l)/max(n,1)
        v=votes.get((l,h),[0.]*4)
        align,w=max(((overlap(lr,z[:2]),z[2]) for z in sem[1:]),default=(1.,sem[0][2]))
        support=[z[2] for z in sem[1:] if min(h,z[1])>=max(l,z[0])] or [sem[0][2]]
        base_iou=max((overlap(lr,bounds(s)) for s in base),default=0.)
        pair=sum(v)/len(v)
        competing=max((sum(t)/len(t) for k,t in votes.items() if overlap(lr,k)<.5),default=0.)
        raw=start+[min(v),max(v),pair,max(v)-min(v),best-pair,pair-competing,base_iou,align,w,w-average,
             max(support),min(support),sum(support)/len(support),align*w,
             float(f>=.5)*d['p'][2]+float(f<.5)*d['p'][1],d['p'][2]*f,1.-f]
        if nl is not None:
            near,wide,weak=nl
            high=max(near,wide)
            raw+=[near,wide,weak,near-weak,wide-weak,high,abs(near-wide),high-weak,(1.-high)*w,high*w]
        result.append([float(y) for y in raw]+list(x))
    return result

def logistics(x,head):
    v=head['b']+sum((a-b)*t for a,b,t in zip(x,head['mu'],head['w'],strict=True))
    return 1./(1.+math.exp(-max(-32.,min(32.,v))))

def evaluate(x,models):
    return [logistics(x,models['linear']),predict_trees(models['tree'],x),
            logistics(x,models['purity']),logistics(x,models['broad'])]

def utility(ctx,cands,posterior,rule):
    mode=rule['how']
    penalty=rule['cost']
    choices=[]
    for r,post in zip(cands,posterior,strict=True):
        lin,tree,pure,whole=post
        chance=.52*lin+.48*tree
        agreement=r['agree']
        f=r['frac']
        prior=r['quality']+.055*(r['votes']-2)
        old=.5*(r['quality']+r['rank'])+.08*agreement
        binary=whole if r['full'] else chance
        if mode=='direct':
            val=chance
        elif mode=='purity':
            val=.45*chance+.25*pure+.30*old
        elif mode=='stack':
            val=.52*chance+.16*binary+.32*old
        elif mode=='guard':
            val=.60*prior+.25*chance+.15*pure
        elif mode=='base':
            val=old
        elif mode=='school':
            val=.58*old+.42*chance
        elif mode=='precision':
            val=prior+.08*agreement
        elif mode=='cheap':
            val=.4*chance+.25*pure+.35*old+.06*agreement
        elif mode=='replace':
            val=.65*chance+.35*old+.10*agreement
        elif mode=='rank':
            val=.40*tree+.30*lin+.30*binary
        else:
            raise ValueError(mode)
        # Penalize expected false-token mass. No synthetic half-span or cropping.
        cost=(1-pure)*min(2.,(r['h']-r['l']+1)/210)**.65
        val-=penalty*cost
        if ctx['refusal']:
            val-=.10
        choices.append((val,r,pure,chance))
    if not choices:
        return None
    val,c,pure,chance=max(choices,key=lambda v:v[0])
    if mode=='replace':
        if len(ctx['base'])!=1:
            return None
        base=max(choices,key=lambda c:c[1]['agree'])
        val=val-base[0]
    if mode=='cheap' and ctx['base']:
        orig=max(choices,key=lambda c:c[1]['agree'])
        if val<=orig[0]+.045:
            val,c,pure,chance=orig
    return float(val),produce(c)

def decode(ctx,proposal,rule,cut):
    if ctx['direct'] is not None:
        return ctx['base']
    if rule['how']=='replace':
        return [proposal[1]] if proposal and proposal[0]>=cut else ctx['base']
    if proposal and proposal[0]>=cut:
        return [proposal[1]]
    return []
