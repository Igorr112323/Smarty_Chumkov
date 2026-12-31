"""XQ. No NLI or tokenizers needed for the student. Teacher paths require precomputed input."""
import math
from . import xp64 as xp
from . import xm64 as xm
prep64=xm.prep64
GATES=xp.GATES
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((n,c) for n in range(1,5) for c in (.5,1.))
def support(obs):
    def terms(row):
        a,b,c,d=(x/1000000. for x in row)
        return a,b,c,d,max(a,c),.5*(b+d),min(b,d),max(b,d),a-c,b-d,1.-max(a,c)+.175*(b+d)
    z=[terms(t) for t in obs]
    units=z[1:] or z
    return tuple(round(t*4096.) for j,q in enumerate(zip(*units)) for t in
                 (z[0][j],min(q),max(q),math.fsum(q)/len(q),max(q)-min(q)))
def _prepare(sample,model,signal):
    x=sample[-1] if signal is None else support(signal)
    heads=model['student'] if signal is None else (model['teacher'],)
    return [[xm._logit(x,h[k]) for k in ('E','T','W')] for h in heads]
def _gates(gates,e,t):
    mean=(e+t)*.5
    vals=(0.,e,t,mean,min(0.,mean))
    corrections=[lam*xp._change(vals[k]) for k,lam in MODES]
    return tuple(tuple(gates[j]+c for c in corrections) for j in GATES)
def _actions(sample,model,score):
    state,r,x=sample
    on=tuple(xm.cost.action(state,1,1,True))
    if not on:return (on,)*6
    old=xm._logit(x,model['whole'])
    forest=xp._eval(x,model['forest']['W'])
    whole=xm._whole(state)
    def action(w,options=(7,)):return xp._new(sample,model,whole,w,options)
    return on,*action(old),*action((old+forest)*.5),*action((old+forest+score)/3.),*action(score,(7,9))
def profile64(sample,model,signal):
    heads=_prepare(sample,model,signal)
    gates=xm.gate64(sample,model)
    off=tuple(xm.cost.action(sample[0],1,1,False))
    return tuple((_gates(gates,e,t),off,_actions(sample,model,w)) for e,t,w in heads)
def generate64(answer,storage,model,teacher=None):
    blocks,op=storage
    return [profile64(xm.sample64(answer,pair,e,model),model,None if teacher is None else teacher[i])
            for i,(pair,e) in enumerate(blocks)],op
def decide64(profiles,op,recipe):
    j,*rest=recipe
    return xp.decide64([line[j] for line in profiles],op,rest)
def _action(sample,model):
    j,g,m,cut,mode=model['recipe']
    state,r,x=sample
    key,amount=xm.RANGES[g]
    if amount:
        r+=amount*xm._delta(key,{k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)})
    if m:
        n,c=MODES[m]
        e=xm._logit(x,model['student'][j]['E']) if n!=2 else 0.
        t=xm._logit(x,model['student'][j]['T']) if n!=1 else 0.
        mean=.5*(e+t)
        r+=c*xp._change((0.,e,t,mean,min(0.,mean))[n])
    flag=r>=cut
    on=tuple(xm.cost.action(state,1,1,flag))
    if not flag or not on or not mode:return on
    whole=xm._whole(state)
    if mode<=3:
        old=xm._logit(x,model['whole'])
        if mode==1:value=old
        else:
            tree=xp._eval(x,model['forest']['W'])
            value=.5*(old+tree) if mode==2 else (old+tree+xm._logit(x,model['student'][j]['W']))/3.
    else:value=xm._logit(x,model['student'][j]['W'])
    return xp._new(sample,model,whole,value,(9 if mode==5 else 7,))[0]
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op=prep64(doc,answer)
    if op[0]=='clear':return ()
    return xm.sem_apply(sum((_action(xm.sample64(answer,pair,e,model),model) for pair,e in blocks),()),op)
