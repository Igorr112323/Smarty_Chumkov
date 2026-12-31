"""Pure request-local consensus with the public Q-18651 fallback.
All span endpoints in emitted coordinates are inclusive.
"""
import re
CUTS=((0,0),(18,0),(0,48),(18,48),(32,72))
def gates64(pred,n):
    flags=tuple(map(bool,pred));m=sum(flags)
    base=(m>=2,m==3,m>=1)+flags+tuple(v for hit in flags for v in (hit and m>=2,hit or m>=2))
    return tuple(tuple(bool(m) if small and n<=small else v and (not big or n<=big or m>=2)
                       for small,big in CUTS) for v in base)
def _vote(answer,items,need):
    change={}
    for hyp in items:
        for l,h in hyp:
            change[l]=change.get(l,0)+1;change[h+1]=change.get(h+1,0)-1
    out=[];cnt=0;start=None
    for x,v in sorted(change.items()):
        cnt+=v
        if cnt>=need and start is None:
            if out and (out[-1][1]+1==x or answer[out[-1][1]+1:x].isspace()):
                start=out.pop()[0]
            else:start=x
        if cnt<need and start is not None:
            out.append((start,x-1));start=None
    assert cnt==0 and start is None
    return tuple(out)
def _len(x):
    return sum(b-a+1 for a,b in x)
def _sim(x,y):
    hit=sum(max(0,min(b,d)-max(a,c)+1) for a,b in x for c,d in y)
    return hit/(_len(x)+_len(y)-hit)
def bounds64(answer,pred):
    valid=tuple(p for p in pred if p)
    if not valid:return ((),)*11
    full=((len(answer)-len(answer.lstrip()),len(answer.rstrip())-1),)
    firsts=tuple(next(pred[j] for j in order if pred[j]) for order in ((0,1,2),(1,2,0),(2,0,1)))
    med=max(valid,key=lambda p:sum(_sim(p,v) for v in valid))
    block=((min(x[0][0] for x in valid),max(x[-1][1] for x in valid)),)
    return (full,*firsts,min(valid,key=_len),max(valid,key=_len),block,_vote(answer,valid,1),
            _vote(answer,valid,len(valid)) or med,_vote(answer,valid,2) or med,med)
def finalize64(coords,op):
    if op[0]=='clear':return ()
    if op[0]=='add':
        l,h=op[1],op[2]-1
        return tuple(sorted([(a,b) for a,b in coords if l>b or a>h]+[(l,h)]))
    assert op[0]=='keep'
    return coords
def combine64(answer,pred,op,recipe):
    active=gates64(pred,len(answer.split()))[recipe[2]][recipe[3]]
    return finalize64(bounds64(answer,pred)[recipe[4]] if active else (),op)
def infer64(doc,answer,model):
    from . import xa64,xc64,xs64,sem64
    theta=model['theta']
    if len(answer)>4096 or len(doc)>65536:return xs64._reference(doc,answer,theta)
    ap=xa64.infer64(doc,answer,dict(model['a'],theta=theta))
    cp=xc64.infer64(doc,answer,dict(model['c'],theta=theta))
    qp=xs64._reference(doc,answer,theta)
    return combine64(answer,(ap,cp,qp),sem64.inspect64(doc,answer),model['recipe'])
