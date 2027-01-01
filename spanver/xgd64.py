"""XGD. Asymmetric answer margins with independent localization on recovered answers."""
from . import xz64 as z
from . import xga64 as ga
from . import xx64 as xx
import math,itertools
xm=xx.xm
BASE=(0,1,2,3,4,5,2901,5137)
CONTROL=tuple(z.menu64()[i] for i in BASE)
VIEW=((1,1),(3,3),(3,1),(1,3))
PAIR=((.25,.25),(.25,.85),(.50,.85),(.85,.50))
RECOVER=(-.08,-.04,0.,.04)
RETAIN=RECOVER+(.08,)
NARROW=(2,1,1,0,2,2,2)
def menu64():
    return [(-1,i,0,0,0,0,0) for i in range(len(BASE))]+list(itertools.product(
        range(len(VIEW)),range(len(PAIR)),range(len(RECOVER)),range(len(RETAIN)),range(4),range(3),range(4)))

def prep64(doc,answer):
    base=z.prep64(doc,answer)
    obs=z.describe64(doc,answer,base)
    return base,obs,xm.clean_document(doc)

def _value(item,amount,width):
    a,b,s,prior,update=item
    v,f,t,h,j=(s*(x+amount*u) for x,u in zip(prior,update,strict=True))
    return v,v+.2*t+.2*j,v+.1*f+.1*t+.2*h+.1*j,v+.15*j-.12*width

def _other(sample,rec,model,on):
    if not on:return ()
    order,spans=xx._options(sample[0],rec,((on,True),))
    if len(order[0])==1:return on
    rank,heads=model['locator'][1]
    logits=xx.logits(rec,rank,heads[1])
    whole=[row[0] for row in rec[3]]
    matrix=xx._risk_matrix(rec,spans)
    expected=xx._expected(logits,whole,-1.,matrix)
    return xx._decision((order,spans,{(1,1,0):expected}),(0,*NARROW[1:]))

def _proof(sample,doc,pair,off):
    if not off:return ((),(),())
    events=sample[0][5]
    words=pair[1]
    ok=len(events)==1 and events[0][3]>=2 and sum(t[4] for t in words)<=2
    if ok:
        keep=ga._index(doc)[1]
        ok=any(ga._use(t) and t[1] in keep for t in words)
    return ga._negative(sample,ok,off)

def _profile(a,pair,e,story,code,op,record,model,doc):
    sample=xm.sample64(a,pair,e,model)
    profile=z.profile64(sample,story,code,op,record,model)
    q,off,(xp,region),items=profile
    initial,possible=items[1][:2]
    assert initial==(z._r(sample,model,12)>=.7)
    assert bool(xp)==bool(region)
    legacy=tuple(z.decide_one(profile,choice) for choice in CONTROL)
    width=z.width(pair[0]['coords'],xp)
    values=tuple(tuple(_value(items[k[initial]],u[initial],width) for u in PAIR) for k in VIEW)
    neg=_proof(sample,doc,pair,off)
    pos=(region,xp,region if initial else _other(sample,record,model,xp),
         region if initial else tuple(xm.cost.action(sample[0],1,1,True)))
    return legacy,initial,possible,values,neg,pos

def generate64(answer,storage,model):
    (blocks,op,rec),(stories,code),doc=storage
    return [_profile(answer,pair,e,story,code,op,r,model,doc)
            for (pair,e),story,r in zip(blocks,stories,rec,strict=True)],op

def _take(initial,possible,value,u,d):
    if not possible:return initial
    return value>=RETAIN[d] if initial else value>RECOVER[u]

def decide_one(profile,recipe):
    k,h,u,d,c,p,m=recipe
    base,initial,possible,values,off,on=profile
    if k<0:return base[h]
    return on[m] if _take(initial,possible,values[k][h][c],u,d) else off[p]

def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(profile,recipe) for profile in profiles),()),op)

def _one(a,pair,e,op,r,story,coding,doc,model):
    sample=xm.sample64(a,pair,e,model)
    g,w,off,on,possible,ae=z.observed(sample,pair[0]['coords'],op,model)
    k,h,u,d,c,p,m=model['recipe']
    initial=g>=.70
    active=initial
    if possible:
        j=VIEW[k][initial]
        if j==3:g+=z.e_stats(story,model)[0]
        item=z.compute(g,j,w,coding,(),model['xz'][j],True)
        active=_take(initial,possible,_value(item,PAIR[h][initial],w)[c],u,d)
    if not active:return _proof(sample,doc,pair,off)[p] if p==1 else off if p==0 else ()
    if m==1:return on
    if not initial and m==2:return _other(sample,r,model,on)
    if not initial and m==3:return ae
    return z.localize(sample,r,model,on)

def infer64(doc,answer,model):
    k,h=model['recipe'][:2]
    if k<0:return z.infer64(doc,answer,dict(model,recipe=CONTROL[h]))
    (blocks,op,recs),(stories,coding),text=prep64(doc,answer)
    if op[0]=='clear':return ()
    choices=(_one(answer,pair,e,op,r,story,coding,text,model)
          for (pair,e),r,story in zip(blocks,recs,stories,strict=True))
    return xm.sem_apply(sum(choices,()),op)
