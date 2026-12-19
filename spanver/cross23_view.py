"""Compact decision evidence, with no access to reference spans."""
from .pivot_pool import panels,vote,summaries
from .pivot_trim import prepare
from .pivot_conf import measures
from .pivot_blend import estimates
from .claim_policy import overlap

def observe(e,regions,forced):
    pan=panels(e,regions,forced)
    safe=vote(pan,forced,e.books['pool']['safe'])
    robust=vote(pan,forced,e.books['pool']['robust'])
    weights,lr=summaries(pan,e.books['pool']['safe'])
    src=prepare(e,regions,forced)
    scores=[]
    for name in ('cost/fee','cost/pure','cost/balanced','target/hit','target/proof','target/overall'):
        obs=measures(e,src,regions,name)
        if obs:scores.append(obs[1])
    old=lr or e.p['chosen']
    if not (0<=old[0]<=old[1]<len(e.a)):old=[0,len(e.a)-1]
    if regions:
        chosen=max(regions,key=lambda x:x[1][0])
        whole=max(regions,key=lambda x:x[0][1]-x[0][0])
        short=max((r for r in regions if 2*(r[0][1]-r[0][0]+1)<len(e.a)),key=lambda x:x[1][0],default=chosen)
    else:
        chosen=short=whole=(old,(0.,0.,0.))
    p=e.p
    v=estimates(e)
    return dict(safe=safe,robust=robust,forced=forced,old=old,base=p['base'],proposed=p['chosen'],
       active=p['active'],votes=weights,margin=sum(scores)/len(scores) if scores else -1.,
       top=max(scores,default=-1.),floor=min(scores,default=-1.),prior=p['margin'],
       med=v.get('median',-1.),sty=e.style,full=whole[1],best=chosen,short=short,
       local=e.scores['all'],pure=p.get('pure',0.),same=overlap(old,p['chosen']))
