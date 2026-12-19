"""Decouple local factual errors from answer-wide failures. No gold at inference."""
from .prec_policy import produce,bounds
from .claim_policy import overlap

def options(ctx,cands,post,dense,mode):
    if ctx['direct'] is not None:
        return None
    groups=[[],[]]
    for r,p,q in zip(cands,post,dense,strict=True):
        lin,tree,pure,broad=p
        hit,inside,any_error=q
        risk=.5*lin+.5*tree
        blend=.55*risk+.20*hit+.25*pure
        vote=r['quality']+.055*(r['votes']-2)+.08*r['agree']
        prior=.5*(r['rank']+r['quality'])+.06*r['agree']
        cost=(1.-.65*pure-.35*inside)*min(2.,(r['h']-r['l']+1)/190)**.7
        local=.38*r['loc']+.26*r['align']+.22*r['semantic']+.14*r['r']
        conflict=r['hit']-ctx['avg']
        if mode=='votes':
            score=vote
        elif mode=='stack':
            score=.49*blend+.35*prior+.16*any_error-.14*cost
        elif mode=='consensus':
            signals=sorted([vote,prior,blend,.5*(hit+inside),.6*risk+.4*r['r']])
            score=signals[2]-.08*cost
        elif mode=='experts':
            if r['full']:
                score=.36*vote+.28*blend+.22*broad+.14*ctx['broad']-.19*cost
            else:
                score=.32*local+.24*vote+.26*blend+.18*hit+.16*conflict
        elif mode=='weak':
            corroborated=(r['align']>.7 and r['hit']>.62) or max(inside,pure)>.56
            score=.38*vote+.42*blend+.20*r['rank']-.14*cost
            if corroborated and not ctx['base']:
                score+=.065*any_error+.05*max(0,conflict)
        elif mode=='contrast':
            gap=max(0.,conflict)
            score=.27*vote+.39*blend+.15*any_error+.19*prior-.11*cost
            score+=(-.05*ctx['spread'] if r['full'] else .16*gap)
        else:
            raise ValueError(mode)
        score-=.11*ctx['refusal']
        groups[int(r['full'])].append((float(score),produce(r)))
    return [sorted(g,key=lambda x:x[0],reverse=True) for g in groups]

def decode(ctx,groups,cuts,extra=False):
    if groups is None:
        return ctx['base']
    ok=[(g[0][0]-t,j,g[0][1]) for j,(g,t) in enumerate(zip(groups,cuts)) if g and g[0][0]>=t]
    if not ok:
        return []
    value,j,win=max(ok)
    if extra and j==0:
        for score,s in groups[0][1:]:
            if score<cuts[0]+.055:
                break
            if overlap(bounds(win),bounds(s))==0:
                return sorted([win,s],key=bounds)
    return [win]
