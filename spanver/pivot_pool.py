"""Equal-weight votes per policy group. Return a contiguous word interval."""
from .pivot_syntax import compile_views,join
from .claim_policy import overlap
from statistics import median

def panels(e,rows,f):
    v=compile_views(e,rows,f)
    policies=e.books['syntax']
    pred={k:join(e,v,f,cfg) for k,cfg in policies.items() if k.startswith(('panel-','clause-','best-','safe-'))}
    return pred,v[2]
def summaries(panel,cfg):
    pred,words=panel
    values=[]
    for group in cfg['groups']:
        votes=[z[0] for k,z in pred.items() if k.startswith(group) and z]
        denom=sum(k.startswith(group) for k in pred)
        values.extend((lr,1./denom) for lr in votes)
    if not values:return 0.,None
    support=sum(w for _,w in values)/len(cfg['groups'])
    def quantile(i,p):
        total=sum(w for _,w in values)
        seen=0.
        for lr,w in sorted(values,key=lambda v:v[0][i]):
            seen+=w
            if seen>=p*total-1e-10:return lr[i]
        return lr[i]
    p=cfg['q']
    l,h=quantile(0,1.-p),quantile(1,p)
    def utility(q):return sum(w*overlap(lr,q) for lr,w in values)
    if l>h or cfg['geometry']=='vote':
        l,h=max((lr for lr,w in values),key=utility)
    elif cfg['geometry']=='cover':
        options=[(l,h)]+[lr for lr,w in values]
        l,h=max(options,key=lambda z:(sum(w for lr,w in values if overlap(lr,z)>=.5),utility(z)))
    return support,(l,h)
def vote(panel,forced,cfg):
    if forced:return forced
    score,lr=summaries(panel,cfg)
    return [lr] if lr and score>=cfg['minvote']-1e-10 else []
