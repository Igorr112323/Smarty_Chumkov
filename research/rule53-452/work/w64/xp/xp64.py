"""Prediction with fit-local, regularised depth-two additive updates."""
from . import xm64 as xm
import math
GATES=(0,12,15)
CUTS=tuple(i/100 for i in range(62,79))
MODES=((0,0.),)+tuple((n,c) for n in range(1,7) for c in (.5,1.,1.5))
prep64=xm.prep64
def _eval(features,network):
    intercept,trees=network
    out=[]
    for test,scores in trees:
        where=0
        for j,cut in test:
            where=where*2+int(features[j]>cut)
        out.append(scores[where])
    return intercept+math.fsum(out)
def _change(z):return max(-.18,min(.18,z/9.))
def _predict(sample,model):
    state,r,x=sample
    e,t,w=[_eval(x,model['forest'][k]) for k in ('E','T','W')]
    mean=(e+t)*.5
    v=(0.,e,t,mean,min(e,t),min(0.,mean),mean if e*t>0 else 0.)
    return [a*_change(v[k]) for k,a in MODES],w
def _new(sample,model,whole,score,modes):
    # Override only the intercept. XM sees an otherwise unmodified head.
    constant=((),(),(score,))
    state=sample[0]
    return xm._choose(sample,dict(model,whole=constant),tuple(xm.cost.action(state,1,1,True)),whole,
       tuple(xm.OPTIONS[j-2] for j in modes))
def _actions(sample,model,w):
    state,r,x=sample
    off=tuple(xm.cost.action(state,1,1,False))
    on=tuple(xm.cost.action(state,1,1,True))
    if not on:return off,(on,)*9
    old=xm._logit(x,model['whole'])
    whole=xm._whole(state)
    a,b=_new(sample,model,whole,old,(7,9))
    c,d=_new(sample,model,whole,(old+w)*.5,(7,9))
    e,f=_new(sample,model,whole,w,(7,9))
    same=(old>=0)==(w>=0)
    return off,(on,a,b,c,d,e,f,a if same else on,a if same else b)
def profile64(sample,model):
    correction,w=_predict(sample,model)
    gates=xm.gate64(sample,model)
    off,on=_actions(sample,model,w)
    return tuple(tuple(gates[j]+t for t in correction) for j in GATES),off,on
def generate64(answer,storage,model):
    blocks,op=storage
    return [profile64(xm.sample64(answer,pair,e,model),model) for pair,e in blocks],op
def decide64(profiles,op,recipe):
    g,j,cut,mode=recipe
    ix=GATES.index(g)
    result=sum((on[mode] if scores[ix][j]>=cut else off for scores,off,on in profiles),())
    return xm.sem_apply(result,op)
def _action(sample,model):
    g,j,cut,mode=model['recipe']
    state,r,x=sample
    key,amount=xm.RANGES[g]
    if amount:
        active={k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)}
        r+=amount*xm._delta(key,active)
    if j:
        n,c=MODES[j];e=t=0.
        if n!=2:e=_eval(x,model['forest']['E'])
        if n!=1:t=_eval(x,model['forest']['T'])
        mean=.5*(e+t)
        value=(0.,e,t,mean,min(e,t),min(0.,mean),mean if e*t>0 else 0.)[n]
        r+=c*_change(value)
    flag=r>=cut
    action=tuple(xm.cost.action(state,1,1,flag))
    if not flag or not action or mode==0:return action
    whole=xm._whole(state)
    old=xm._logit(x,model['whole'])
    new=_eval(x,model['forest']['W']) if mode>2 else 0.
    if mode>=7:
        same=(old>=0)==(new>=0)
        if mode==7 and not same:return action
        mode=1 if same else 2
    score=old if mode<=2 else (old+new)*.5 if mode<=4 else new
    return _new(sample,model,whole,score,(7 if mode%2 else 9,))[0]
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op=xm.prep64(doc,answer)
    if op[0]=='clear':return ()
    spans=sum((_action(xm.sample64(answer,pair,e,model),model) for pair,e in blocks),())
    return xm.sem_apply(spans,op)
