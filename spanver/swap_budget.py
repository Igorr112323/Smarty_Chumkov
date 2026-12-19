"""Score a potential exchange without reference to any other request."""
from .swap_policy import active
from .swap_guard import select
from .swap_curve import proposal
def suggestion(z,c,base,o,method,w):
    if method in ('mix','length','clean','budget','unanimous','corroborate','evidence'):
        return proposal(z,c,base,o,method,w)
    if not o:
        return None
    r=active(c)
    new=select(c,o,[r['lr']],dict(mode='same_count',edge=0.))
    top=max(c,key=lambda x:x['other'])
    supported=top['other']>=0
    price=min(1.,r['bill']/55)
    margin=r['margin']
    consensus=r['signals']>=2 and supported
    if method=='limited':
        bid=margin+.27*w*(consensus and not base)-.12*(r['signals']<2)-.12*price
    elif method=='two_pass':
        bid=margin+.18*w*consensus-.10*(r['signals']<2)-.08*price
        if not base and (not consensus or r['words']>60):
            bid=-1.
    elif method=='ranked':
        bid=(1-w)*margin+w*(r['evidence']-.52)+.05*(r['signals']-2)-.13*price
    elif method=='compete':
        another=o['restore']
        if not base and another['signals']>=2 and another['words']<=60:
            r=another
            new=[r['lr']]
        bid=.45*r['margin']+.30*(r['evidence']-.52)+.25*top['other']-.16*r['cost']
        bid+=w*.08*(r['signals']-2)
    elif method=='priority':
        # Consensus can earn a local slot even when the primary model is uncertain.
        strength=.28*r['prior']+.20*r['alt']+.18*r['quality']+.22*r['semantic']+.12*r['loc']
        bid=.36*margin+.28*top['other']+.36*(strength-.35)+.08*(r['signals']-2)
        bid-=.22*w*price
    else:
        raise ValueError(method)
    return bid,new[0]
