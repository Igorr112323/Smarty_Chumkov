"""Independent estimates of detectable errors under resampled evidence features."""
from .pivot_score import vec
from .pivot_retain import predict
from .claim_policy import overlap

KEYS=('shape','phrase','lm','bind','nli')
def forest(x,trees):
    leaves=[]
    for tree in trees:
        j=0
        while len(tree[j])>2:
            k,b,l,r=tree[j]
            j=l if x[k]<=b else r
        leaves.append(tree[j])
    risk=sum(a for a,b in leaves)/len(leaves)
    broad=sum(b for a,b in leaves)/len(leaves)
    sd=(sum((a-risk)**2 for a,b in leaves)/len(leaves))**.5
    return risk,broad,sd
def signals(e,v):
    prob,wide,sd=v
    head=e.scores['all'];prior=head['positive']
    spatial=overlap(e.p['chosen'],head['region'])
    pos=e.style[0]
    consensus=.40*prob+.35*prior+.25*pos
    compatible=.45*wide+.25*head['broad']+.30*head['local']*spatial
    return dict(trees=prob,upper=prob+.45*sd,sure=prob-.45*sd,
            consensus=consensus,distinct=max(prob,prior),local=compatible,
            context=.55*prob+.45*max(prior,head['local']),
            support=.70*consensus+.30*compatible)
def decide(e,pred,slot,sc,cfg):
    if slot:return slot
    if not pred:return []
    if cfg['weak_only'] and e.p['base']:return pred
    if sc[cfg['signal']]<cfg['limit']:return []
    return pred
def apply(e,cfg,slot,stats):
    pred=predict(e,e.books['retain'][cfg['parent']],slot)
    return decide(e,pred,slot,signals(e,stats),cfg)
