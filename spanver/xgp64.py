"""XGP. Left and right evidence with separate removal of answer history."""
from . import xgj64 as j
import itertools,math
z=j.z
xm=j.xm
xx=j.xx
avg=j.avg
BASE=(1,2,1,1,2,0)
assert BASE==j.menu64()[799]
REG=j.REG
BINS=j.BINS
ALPHA=(.30,.75,1.40)
PRICE=(0.,.14,.30)
PENALTIES=(24.,120.,12.)
codes=j.codes
source_codes=j.source_codes
inputs=j.inputs
estimate=j.estimate
def menu64():
    return [(-1,i,0,0,0,0,0,0) for i in range(6)]+list(itertools.product(
                     range(2),range(3),range(2),range(3),range(3),range(3),range(3),range(2)))
def reverse(doc,blocks):
    src=' '.join(reversed(xm.clean_document(doc).split()))
    idx=xm.lean.docindex(src,{},set(),True)
    history=[{},{},0,-1,-1]
    back=[]
    for (_,rows),_ in reversed(blocks):
        series,_=xx.ground._next_counts(idx,rows[::-1],history)
        back.append(series[::-1])
    return back[::-1]
def prep64(doc,answer):
    storage,code=j.prep64(doc,answer)
    return storage,code,reverse(doc,storage[0])
def _phase(lm,model):
    u,v=model['conditional'];theta=model['theta']
    cut=[(*t[:3],0,0,*t[5:8],0,0,t[10]) for t in lm]
    def contrast(t):return xm.dual.logprob(t,v)-xm.dual.logprob(t,u)
    def clamp(x):return min(12.,max(-12.,x))
    for a,b,f,r in zip(lm,cut,xx.ground.channels(lm,theta),xx.ground.channels(cut,theta),strict=True):
        x=contrast(a);y=contrast(b)
        yield tuple(map(clamp,(x,y,x-y,1.-f[4],f[3]-r[3],.5*int(bool(a[6]))+.5*int(bool(a[7])))))
def signals(pair,reverse_lm,model):
    left=tuple(_phase(pair[0]['lm'],model))
    right=tuple(_phase(reverse_lm,model))
    def both(x,y):
        return tuple((a+b)*.5 for a,b in zip(x,y))+tuple(abs(a-b) for a,b in zip(x,y))
    return left,right,tuple(both(*p) for p in zip(left,right,strict=True))
def margin(g):return min(.90,max(-.90,3.2*(g-.7)))
def allowed(state,op,possible,span):
    return bool(possible and op[0] not in ('clear','add') and not state[1][1] and not state[1][2] and len(span)==1)
def featurize(pair,span,g,raw):
    b,words=pair;n=len(raw);assert len(words)==n
    imp=[i for i,w in enumerate(words) if w[3] or w[4] or w[5]]
    inside=[i for i,(l,r) in enumerate(b['coords']) if any(p<=l<=q or p<=r<=q for p,q in span)]
    profile=[1.,margin(g),len(inside)/n,avg([not a[5] for a in b['lm']])]
    local=[[] for i in range(n)]
    k=max(1,n//3)
    for xs in zip(*raw,strict=True):
        near=[avg(xs[max(0,i-2):i+3]) for i in range(n)]
        chunks=[avg(xs[l:h]) for l,h,*_ in b['bounds']]
        center,other=avg(xs),avg(near)
        profile.extend((center,avg([xs[i] for i in imp]),max(near),avg(xs[:k]),avg(xs[-k:]),
                        avg([xs[i] for i in inside])-center,max(chunks)-min(chunks)))
        for i in range(n):local[i].extend((xs[i]-center,near[i]-other))
    return tuple(map(xm._round,profile)),tuple(tuple(map(xm._round,x)) for x in local)
def predict(x,head):
    means,scale,coef=head
    v=[min(3.,max(-3.,(a/4096.-u)*r)) for a,u,r in zip(x,means,scale,strict=True)]
    return tuple(round(math.fsum(t*w for t,w in zip(v,weights,strict=True)),10) for weights in coef)
def _variants(sample,record,on,model,vals):
    order,spans=xx._options(sample[0],record,((on,True),))
    if len(order[0])==1:return tuple(on for col in vals)
    rank,heads=model['locator'][1]
    logits=xx.logits(record,rank,heads[1])
    whole=[row[0] for row in record[3]]
    matrix=xx._risk_matrix(record,spans)
    def change(t):
        mid=avg(t)
        shifted=[v+max(-1.5,min(1.5,3.*(avg(t[l:h])-mid))) for v,(l,h,*_) in zip(logits,record[2],strict=True)]
        risk=xx._expected(shifted,whole,xx.BROAD[0],matrix)
        alt=xx._decision((order,spans,{(1,1,0):risk}),(0,*z.XX_RECIPE[1:]))
        if not alt:raise ValueError('empty alternative')
        return alt
    return tuple(change(t) for t in vals)
def _profile(a,pair,e,record,op,coding,reverse_lm,model):
    old=j._profile(a,pair,e,record,op,coding,model)
    basic,raw,_,_,_,options=old
    controls=basic+(j.decide_one(old,BASE),)
    g,_,off,on,possible,ae=raw
    original=options[0]
    if not possible or len(original)!=1:return controls,None
    sample=xm.sample64(a,pair,e,model)
    if not allowed(sample[0],op,possible,original):return controls,None
    changes=[];token=[]
    for sense,head in zip(signals(pair,reverse_lm,model),model['bidirectional'],strict=True):
        x,t=featurize(pair,original,g,sense)
        for h in head[:2]:
            u,v,w=predict(x,h)
            changes.append((u,.5*(u+v),.45*u+.30*v+.25*w))
        token.append([predict(row,head[2])[0] for row in t])
    other=_variants(sample,record,on,model,token)
    return controls,(original,abs(margin(g)),tuple(changes),other)
def generate64(answer,storage,model):
    (blocks,op,records),code,reverse_lm=storage
    return [_profile(answer,pair,e,r,op,code,rev,model)
                for (pair,e),r,rev in zip(blocks,records,reverse_lm,strict=True)],op
def decide_one(profile,recipe):
    base,k,m,h,u,v,mode,loc=recipe
    controls,extra=profile
    if base<0:return controls[k]
    old=controls[5-base]
    if not extra or len(old)>1:return old
    candidate,r,deltas,alternative=extra
    eta=round((r if old else -r)+ALPHA[u]*deltas[2*k+m][h],10)
    if old:
        if mode!=0 and eta<-PRICE[v]:return ()
        if old!=candidate:return old
    elif mode==2 or eta<=PRICE[v]:return ()
    return alternative[k] if loc else candidate
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    return decide64(*generate64(answer,prep64(doc,answer),model),model['recipe'])
