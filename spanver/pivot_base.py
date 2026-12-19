"""Recreate study 21 scores, including the pre-crop interval, without using any gold span."""
from .swap_policy import active
from .swap_budget import suggestion
from .swap_cover import alternatives,decide
from .swap_units import units
from .swap_curve import decode

def describe(a,d,c,z,f,o,nli,budget,cover,k):
    name=cover['parent']
    plan=budget[name]
    score=suggestion(z,c,f,o,name,plan['w'])
    cut=plan['cuts'][k]
    before=decode(f,score,cut)
    edge=score[1] if score else (before[0] if before else (0,len(a)-1))
    chosen=decide(alternatives(a,units(a,d,c,nli),c,[edge]),[edge],cover)[0] if score else edge
    base=[chosen] if before and score else before
    anchor=active(c)
    point=dict(base=base,old=f,edge=edge,chosen=chosen,active=bool(score),
               margin=score[0]-cut if score else -1.,cut=cut,
               prior_margin=anchor['margin'] if anchor else -1.,refusal=z['refusal'])
    if score:
        point.update({key:anchor[key] for key in ['signals','prior','alt','quality','semantic','loc','hit','agree','pure','cost','evidence']})
        point['parent']=anchor['lr']
        point['second']=max(r['other'] for r in c)
        point['votes']=[suggestion(z,c,f,o,n,budget[n]['w'])[0]-budget[n]['cuts'][k] for n in
              ('clean','unanimous','limited','priority','evidence','corroborate','two_pass')]
    return point
