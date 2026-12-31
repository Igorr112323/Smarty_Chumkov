"""XR. Shared features and 3-way discriminant in the Python standard library."""
from . import xp64 as xp, xm64 as xm, relation64 as rel
import math
from collections import Counter
GATES=xp.GATES
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((k,c) for k in range(1,4) for c in (.35,.70))
def _sections(d):
    counts=Counter()
    cache={}
    for loc,groups in xm.cost.base._segments(d):
        for l,h in groups:
            keys=set()
            for i in range(l,h):
                _,root,_,content,num,name=xm.cost.base._norm(loc[i][2],cache)
                if content or num or name:keys.add(root)
            counts.update(keys)
    return counts
def prep64(doc,answer):
    d=xm.clean_document(doc)
    blocks,prior=xm.prep64(d,answer)
    act,scope=rel.probe64(d,answer)
    return blocks,act if scope else prior,_sections(d),prior,scope
def _summ(q):
    k=tuple(q)
    return (math.fsum(k)/len(k),max(k)-min(k))
def _features(a,pair,events,model,seen):
    b,words=pair
    state,channels=xm.cost.inputs(a,b,words,events,model)
    bounds,m,rates,local,laws,ev,scale,extra=state
    r=rates[1]-.10*scale[5]+extra[4]
    x=xm._features(a,b,words,state,channels,r)
    n=len(words);lm=b['lm']
    groups=[];lengths=[];styles=[];flags=[]
    used=[i for i,q in enumerate(words) if q[3] or q[4] or q[5]]
    names=[i for i in used if words[i][5] and not words[i][4]]
    numbers=[i for i in used if words[i][4]]
    for j,(l,h,start,end,copied) in enumerate(bounds):
        z=h-l
        valid=[i for i in range(l,h) if words[i][3] or words[i][4] or words[i][5]]
        relevant=[i for i in valid if words[i][4] or words[i][5] and i!=l]
        absent=sum(not lm[i][5] for i in valid)/max(1,len(valid))
        quantity=sum(not lm[i][5] for i in relevant)/max(1,len(relevant))
        gap=sum(not lm[i][6] for i in range(l+1,h))/max(1,z-1)
        close=sum(lm[i][-1] for i in range(l,h))/z
        exposed=sum(seen[words[i][1]]>1 for i in valid)/max(1,len(valid))
        groups.append((absent,quantity,gap,close,exposed,1-len(valid)/z,local[j],sum(lm[i][5]>0 for i in range(l,h))/z,z/n))
        lengths.append(z/n)
        text=a[start:end+1]
        styles.append(xm.style.style(text)[:10])
        flags.append((bool(xm.DISCOURSE.search(text.lower())),bool(xm.REF.search(text.lower())),bool(xm.BULLET.search(text))))
    k=len(bounds)
    active=a[bounds[0][2]:bounds[-1][3]+1]
    first=(r,*m[:3],math.log1p(n),math.log1p(lm[0][0]),sum(value[4]*(value[1]-value[0]) for value in bounds)/n,
           xm._longest([row[6]>0 for row in lm])/n,xm._longest([row[5]==0 for row in lm])/n,
           *(t for c in zip(*channels) for t in _summ(c)),sum(t[7]>0 for t in lm)/n)
    dev=[.4*u[0]+.22*u[1]+.17*u[2]-.12*u[3]+.21*u[6] for u in groups]
    pos=dev.index(max(dev))
    adjacent=[dev[j] for j in (pos-1,pos+1) if 0<=j<k]
    mass=sum(nv*math.exp(3.*max(-3.,min(3.,v))) for nv,v in zip(lengths,dev))
    second=(*(v for c in zip(*groups) for v in (math.fsum(q*z for q,z in zip(c,lengths)),max(c)-min(c))),
          math.exp(3.*max(-3.,min(3.,dev[pos])))/mass,dev[pos]-xm._mean(adjacent or [dev[pos]]),
          lengths[pos],pos/max(1,k-1),max(dev)-min(dev))
    def summary(idx):
        den=max(1,len(idx))
        return (len(idx)/n,sum(lm[i][8]>0 for i in idx)/den,sum(lm[i][5]==1 for i in idx)/den)
    style_change=sum(a!=b for a,b in zip(styles,styles[1:]))/max(1,k-1)
    third=(math.log1p(k),sum(v*v for v in lengths),max(lengths),lengths[0],lengths[-1],active.count('\n')/n,
           int('\n' in active),active.count(':')/n,int('«' in active),int('—' in active),
           *summary(used),*summary(numbers),*summary(names),int(pos==0),int(pos==k-1),
           *[sum(c)/k for c in zip(*flags)],*map(int,flags[0]),style_change,
           *[int(t!=u) for t,u in zip(styles[0][:4],styles[-1][:4])])
    return (state,r,x),tuple(tuple(round(y*4096.) for y in line) for line in (first,second,third))
def _discr(z,head):
    mu,scale,models,fraction=head
    a=tuple(max(-3.,min(3.,(v-u)*s)) for v,u,s in zip(z,mu,scale,strict=True))
    log=[]
    for b,w,d in models:
        y=b+math.fsum(t*v for t,v in zip(w,a,strict=True))
        if d:y+=math.fsum(t*v*v for t,v in zip(d,a,strict=True))
        log.append(min(12.,max(-12.,y)))
    h,k=map(math.exp,log)
    norm=1.+h+k
    return (h+k)/norm,(fraction[0]*h+fraction[1]*k)/norm,log[0]-log[1]
def _gate(u,e,t):
    def adjust(p):
        p=max(1e-8,min(1.-1e-8,p))
        return .7+(math.log(p/(1.-p))-math.log(.4/.6))/9.
    vals=(u,adjust(e),adjust(t),adjust((e+t)*.5))
    return tuple(u+c*min(.20,max(-.20,vals[q]-u)) for q,c in MODES)
def _actions(sample,model,score):
    state,r,x=sample
    on=tuple(xm.cost.action(state,1,1,True))
    if not on:return (on,)*7
    old=xm._logit(x,model['whole'])
    value=.5*(old+xp._eval(x,model['forest']['W']))
    whole=xm._whole(state)
    def pick(w,o=(7,)):return xp._new(sample,model,whole,w,o)
    a,b=pick(.5*(value+score),(7,9));c,d=pick(score,(7,9))
    return on,*pick(old),*pick(value),a,c,b,d
def profile64(sample,rows,model):
    features=sum(rows,())
    gates=xm.gate64(sample,model)
    off=tuple(xm.cost.action(sample[0],1,1,False))
    def make(head):
        e,t,w=_discr(features,head)
        return tuple(_gate(gates[j],e,t) for j in GATES),off,_actions(sample,model,w)
    return tuple(make(h) for h in model['disc'])
def generate64(a,storage,model):
    blocks,op,seen,_,_=storage
    return [profile64(*_features(a,pair,ev,model,seen),model) for pair,ev in blocks],op
def decide64(profiles,op,recipe):
    j,*rest=recipe
    return xp.decide64([line[j] for line in profiles],op,rest)
def _action(sample,groups,model):
    j,g,ix,cut,mode=model['recipe']
    state,r,x=sample
    if g:
        key,amount=xm.RANGES[g]
        r+=amount*xm._delta(key,{k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)})
    if ix or mode>2:
        e,t,w=_discr(sum(groups,()),model['disc'][j])
        if ix:r=_gate(r,e,t)[ix]
    flag=r>=cut
    on=tuple(xm.cost.action(state,1,1,flag))
    if not flag or not on or not mode:return on
    if mode in (4,6):q=w
    else:
        q=xm._logit(x,model['whole'])
        if mode>=2:q=.5*(q+xp._eval(x,model['forest']['W']))
        if mode>=3:q=.5*(q+w)
    return xp._new(sample,model,xm._whole(state),q,(7 if mode<=4 else 9,))[0]
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,seen,_,_=prep64(doc,answer)
    if op[0]=='clear':return ()
    result=sum((_action(*_features(answer,pair,e,model,seen),model) for pair,e in blocks),())
    return xm.sem_apply(result,op)
