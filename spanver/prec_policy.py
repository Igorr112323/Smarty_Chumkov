"""Candidate decisions shared by cross-validation and local inference, study 20."""
from .compact_claims import span
from .claim_policy import overlap
from .prec_context import DENY,CAVEAT
from .mass_policy import locked,deploy,free
from .recovery import pool

def bounds(s):
    return s['start'],s['end']
def original(a,table,d,sig,cfg,k):
    return deploy(a,table,d,sig,locked(d,cfg['cuts'][k]),cfg,k)
def raw(a,table,d,sig,prior):
    sem,z,local=sig
    n=len(a)
    support=[s[2] for s in sem[1:]] or [sem[0][2]]
    avg=sum(support)/len(support)
    spread=max(support)-min(support)
    broad=.57*d['p'][2]+.43*z[1]
    active=.55*(1.-d['p'][0])+.45*z[0]
    full=sem[0][2]
    refusal=bool(DENY.search(a))
    short_refusal=refusal and n<175 and not CAVEAT.search(a)
    raw=[]
    for l,h,r in pool(a,table,d):
        frac=(h+1-l)/n
        global_span=frac>=.50
        loc=max((min(1.,v)*overlap((l,h),loc) for loc,v in local),default=0.)
        hit=max(((overlap((l,h),(b,e)),v) for b,e,v in sem[1:]),default=(0,full))
        agree=max((overlap((l,h),bounds(s)) for s in prior),default=0.)
        base=max((overlap((l,h),bounds(s)) for s in d['base']),default=0.)
        g=min(1.,broad*1.35) if global_span else max(d['p'][1],active-broad)
        best=hit[1]
        evid=full if global_span else best
        if global_span:
            align=.48*frac+.20*(l==0)+.18*(h==n-1)+.14*hit[0]
            shape=g*align
            semantic=.65*avg+.35*full
        else:
            align=hit[0]
            shape=g*align
            semantic=.35*best+.38*max(0,best-avg)+.27*align
        local_rank=.43*loc+.16*r+.22*semantic+.19*align
        wide_rank=.30*r+.34*broad+.22*active+.14*avg
        cls=wide_rank if global_span else local_rank
        raw.append(dict(l=l,h=h,r=r,full=global_span,loc=loc,g=g,frac=frac,agree=agree,
            base=base,evid=evid,shape=shape,align=align,semantic=semantic,cls=cls,hit=best))
    return dict(base=prior,raw=raw,active=active,broad=broad,spread=spread,avg=avg,
                refusal=short_refusal,direct=d['direct'],q=d['q'],has=bool(d['base']))

def score(ctx,probs):
    candidates=[]
    active=ctx['active']
    broad=ctx['broad']
    for r,p in zip(ctx['raw'],probs,strict=True):
        p=float(p)
        full=r['full']
        gap=r['evid']-ctx['avg']
        # Votes of models are correlated; one vote per family only.
        n=(p>=.32)+(r['r']>=.48)+((r['hit']>=.55 and r['align']>=.48) or r['loc']>=.32)
        confidence=.38*p+.20*r['r']+.23*r['cls']+.12*r['shape']+.07*active
        if not full:
            confidence+=.12*max(0.,gap)
        local=.24*p+.25*r['loc']+.16*r['r']+.20*r['semantic']+.15*r['align']
        whole=.23*p+.13*r['r']+.29*broad+.15*active+.20*r['align']
        rank=whole if full else local
        if full:
            rank-=.12*max(0.,ctx['spread']-.45)
        candidates.append(dict(r,prob=p,votes=int(n),quality=confidence,rank=rank))
    return candidates

def produce(c):
    return span(c['l'],c['h'],min(1.,max(.0,c['quality'])))
def choose(ctx,candidates,rule):
    if ctx['direct'] is not None or not candidates:
        return ctx['base']
    method=rule['method']
    t=rule.get('t',0.)
    prior=ctx['base']
    best=max(candidates,key=lambda c:c['quality']+.08*c['agree'])
    if method=='source':
        if len(prior)>1:
            return prior
        if prior:
            return [produce(best)] if best['agree']<1. and best['quality']>=t else prior
        if not ctx['refusal'] and best['quality']>=t+.08 and best['votes']>=2:
            return [produce(best)]
        return []
    if method in ('bound','snap','extend','narrow'):
        if len(prior)!=1:
            return prior
        alt=max(candidates,key=lambda c:c['rank']+rule.get('anchor',0)*c['agree'])
        old=max(candidates,key=lambda c:c['agree'])
        if method=='extend' and not alt['full']:
            return prior
        if method=='narrow' and alt['full']:
            return prior
        if method=='snap' and (alt['align']<.80 or alt['agree']==0):
            return prior
        return [produce(alt)] if alt['rank']>=old['rank']+t else prior
    if method in ('weak','gate','quorum','strict','dual','propose'):
        if ctx['refusal'] or (method=='weak' and ctx['has']) or (method=='gate' and not ctx['has']):
            return prior
        if method=='strict' and prior and max((c['votes'] for c in candidates if c['agree']>=.5),default=0)<2:
            return []
        if prior and method!='propose':
            return prior
        ok=[]
        for c in candidates:
            if not free(c['l'],c['h'],prior):
                continue
            if c['votes']<rule.get('quorum',2):
                continue
            add=.17*c['base'] if method=='gate' else .0
            value=(c['rank'] if method=='dual' else c['quality'])+add
            if value>=t:
                ok.append((value,c))
        if not ok:
            return prior
        return prior+[produce(max(ok,key=lambda x:x[0])[1])]
    if method in ('rerank','precision','width'):
        if ctx['refusal']:
            return []
        def strength(c):
            w=rule['mix']
            score=w*c['rank']+(1.-w)*c['quality']+rule.get('bonus',.08)*c['agree']
            if method=='precision':
                score+=.055*(c['votes']-2)
            if method=='width':
                score+=.10*c['shape']+.07*c['base']
            return score
        top=max(candidates,key=strength)
        return [produce(top)] if strength(top)>=t else []
    raise ValueError(method)
