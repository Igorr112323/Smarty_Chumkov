"""Use a separate estimate of the risk of omission for a supported but incomplete answer."""
from .steady24_patch import features as make_patch,emit
from .pivot_features import terms
from .support_windows import _HEADER
from .claim_policy import overlap
from .pivot_syntax import pieces
import re,math
import numpy as np
def features(a,d,z,base,group,coverage,parent):
    patch=make_patch(a,d,base,group,parent['parent'])
    start=emit(patch,parent)
    if z['force']:return dict(start=start,changes={})
    linear,tree=coverage
    p,b,s,miss,whole,fact=map(float,.55*np.asarray(linear)+.45*np.asarray(tree))
    n=len(a)
    clean=1.-p
    dense=base['prob'];sparse=base['partial'];position=base['consensus']
    novelty=1.-z['frac']
    likely=.60*miss+.20*z['prior']+.20*base['broad']
    old=base['ratings'][parent['parent']['signal']]
    a0=base['sharp']
    extent=base['focus']
    risk=base['confidence']
    changes={}
    def offer(action,pred,ratings):
        if pred==start:return
        changes[action]=dict(target=pred,scores=ratings)
    part=tuple(base['short']);mid=tuple(base['focus'])
    common=dict(posterior=p,wide=b,omission=miss,whole=whole,tree=tree[3],
        tree_global=tree[4],partial=s,fact=fact,confidence=dense,base=old,
        transfer=likely,plausible=whole-.18*novelty,unique=miss-.12*base['sharp'],
        agreement=min(miss,z['b']),dense=miss+.24*dense,contrast=whole+.25*position,
        positive=p-.12*int(z['pure']),listed=miss+.06*int('\n' in a),
        conditional=miss/max(.05,p),local=fact+.2*position,combined=miss+.1*old)
    if not start:
        offer('include',[mid],common)
        offer('finish',[(0,n-1)],common)
        offer('include-short',[part],common)
    else:
        x=start[0]
        words=terms(a[x[0]:x[1]+1]);source=set(terms(_HEADER.sub(' ',d)))
        unknown=sum(t not in source for t in words)/max(1,len(words))
        shift=unknown-novelty
        cost=(x[1]+1-x[0])/n
        veto={k:-v for k,v in common.items()}
        veto.update(trust=clean-.15*shift,clean=clean-.25*base['prob'],bound=clean-.08*base['consensus'],
           residual=clean-.22*base['broad']+.2*novelty,copy=clean-.12*novelty,price=clean+.12*cost,
           bias=clean-.10*int(n>275)-.10*int(z['pure']),length=clean-.20*int(n>200))
        offer('abstain',[],veto)
        if cost<.50:
            full=dict(common)
            full.update(restore=b-s-.15*shift,calibrated=base['broad']-base['partial']+b-s,
                        likely=miss-.25*unknown,reject=1.-position,weak=-a0)
            offer('restore',[mid],full)
            offer('complete',[(0,n-1)],full)
        else:
            specific=dict(common)
            specific.update(relative=s-b,focus=position-.25*miss,localized=risk+.4*(s-b),
                joint=base['partial']+s-b,unsupported=fact-miss)
            offer('localize',[part],specific)
    return dict(start=start,changes=changes)
