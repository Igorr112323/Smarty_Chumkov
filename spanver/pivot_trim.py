"""Length-aware word alignment for already accepted regions. No label or threshold input."""
from .pivot_cost import choices,decide
from .pivot_target import proposals
from .pivot_local import strength
from .claim_policy import overlap
from math import ceil
import re

def anchors(e,rows):
    local=max(e.parts,key=lambda t:strength(t[2],'phrase'),default=None)
    top=max(rows,key=lambda r:r[1][0]+.08*r[1][2],default=None)
    if not top:return {}
    sub=[z for z in rows if z[0][1]+1-z[0][0]<.5*len(e.a)]
    point=max(sub,key=lambda r:r[1][0]+.10*r[1][2],default=top)[0]
    geo=e.offers[0][1] if e.offers else point
    head=local[:2] if local else point
    return {'peak':point,'near':geo,'phrase':head,'tail':[len(e.a)-1]*2,
            'center':[0,len(e.a)-1],'full':top[0]}
def contract(n,words,prior,anchor,rate,kind):
    l,h=prior
    if h-l+1<.5*n or h-l<65 or not words:return prior
    target=max(ceil(n*.5),ceil((h-l+1)*rate))
    if target>=h-l+1:return prior
    lo=max(l,min(h-target+1,round((anchor[0]+anchor[1]+1-target)*.5)))
    if kind=='follow':
        if anchor[1]-anchor[0]+1>=h-l+1:return prior
        lo=max(l,min(h-target+1,round((1-rate)*anchor[0]+rate*l)))
    hi=lo+target-1
    a=next((x for x,y in reversed(words) if x<=lo),l)
    b=next((y for x,y in words if y>=hi),h)
    return (max(l,a),min(h,b))
def prepare(e,rows,forced):
    return (choices(e,rows,forced),proposals(e,rows,forced),anchors(e,rows),
      [(m.start(),m.end()-1) for m in re.finditer(r'\S+',e.a)])
def parent(e,src,forced,name):
    if forced:return forced
    cost,target,_,_=src
    family,key=name.split('/')
    cfg=e.books[family][key]
    if family=='cost':return decide(e,cost,None,cfg)
    if not target:return e.p['base']
    z,lr=target[cfg['key']]
    return [lr] if z>=cfg['cut'] else []
def align(e,src,forced,p,cfg):
    if forced or len(p)!=1 or not src[2]:return p
    return [contract(len(e.a),src[3],p[0],src[2][cfg['mode']],cfg['rate'],cfg['kind'])]
def run(e,rows,forced,cfg):
    src=prepare(e,rows,forced)
    return align(e,src,forced,parent(e,src,forced,cfg['parent']),cfg)
