"""Interpolate on word boundaries between a broad and a claim-centred interval."""
import re
from .pivot_blend import apply
from .claim_policy import overlap
def candidates(a,p,offers,out,col):
    if (len(out)!=1 or not offers or p['edge'][0]!=0 or p['edge'][1]!=len(a)-1
       or 2*(out[0][1]+1-out[0][0])<len(a)):
        return None
    base=out[0]
    chosen=offers[col][1]
    if chosen[1]-chosen[0]>=base[1]-base[0]:return None
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    return base,chosen,words
def shrink(out,options,amount):
    if options is None:return out
    prior,edge,units=options
    ll=round((1-amount)*prior[0]+amount*edge[0])
    hh=round((1-amount)*prior[1]+amount*edge[1])
    l=next((x for x,y in reversed(units) if x<=ll),prior[0])
    h=next((y for x,y in units if hh<=y),prior[1])
    if h-l>=prior[1]-prior[0] or l>h:return out
    return [(l,h)]
def predict(e,cfg,slot):
    if slot:return slot
    parent=cfg['parent']
    if parent.startswith('blend/'):
        out=apply(e,e.books['blend'][parent.split('/')[1]])
    else:out=e.run(parent)
    opts=candidates(e.a,e.p,e.offers,out,cfg['col'])
    return shrink(out,opts,cfg['amount'])
