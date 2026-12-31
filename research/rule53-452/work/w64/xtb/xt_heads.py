"""XT residual risk, matched-pair ranking and distribution over contiguous discourse spans."""
import math
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from flow64 import contribution,digest
from xt_portable import xt64 as rt

REG=dict(H=56.,A=64.,J=82.,R=72.,span=24.)

def row_for(i,g,part,prep,story,model,weight,component):
    answer=g[i]['model_output']
    blocks,op=prep
    assert len(blocks)==len(story)==1
    pair,events=blocks[0]
    sample=rt.xm.sample64(answer,pair,events,model)
    gate=rt.one_gate(sample,model,12)
    width=rt.clip_width(sample,model)
    features=rt.acts.features(story[0],gate,width)
    off=contribution(g[i],())
    n=len(pair[1])
    count=int(off[14])
    assert n==sum(off[12:16]) and bool(g[i]['spans'])==bool(off[18])
    alts=[]
    if off[18]:
        on=tuple(rt.xm.cost.action(sample[0],1,1,True))
        for candidate,broad,local in rt.proposals(sample,story[0],on):
            vec=contribution(g[i],rt.xm.sem_apply(candidate,op))
            def f(j):
                t,p,m=map(int,vec[j:j+3])
                return 2.*t/(2*t+p+m) if t+p+m else 0.
            u=.20*f(0)+.10*f(4)+.45*f(8)+.25*f(12)
            alts.append((broad,local,u))
    return dict(m=gate,width=width,x=features,y=int(bool(off[18])),frac=count/n,n=n,
                weight=weight,component=component,alternatives=alts)

def design(raw,w,intercept):
    x=np.asarray(raw,np.float64)
    mean=np.average(x,axis=0,weights=w)
    sigma=np.sqrt(np.average((x-mean)**2,axis=0,weights=w))
    inv=1./np.maximum(.04*4096.,sigma)
    z=np.clip((x-mean)*inv,-3.,3.)
    if intercept:z=np.column_stack((z,np.ones(len(raw))))
    return z,mean.tolist(),inv.tolist()

def direction_test(fn,n):
    j=np.arange(1,n+1,dtype=float)
    start=.02*np.cos(j*.19)
    _,grad=fn(start)
    errors=[]
    for v in (np.sin(.6*j),np.cos(1.41*j)):
        v=v/np.linalg.norm(v)
        h=v*1.e-5
        diff=(fn(start+h)[0]-fn(start-h)[0])/(2.e-5)
        errors.append(float(abs(diff-grad@v)))
    assert max(errors)<1e-5,errors
    return errors

def optimize(kind,x,mean,inv,raw,fn,meta):
    start=np.zeros(x.shape[1],np.float64)
    errors=direction_test(fn,len(start))
    result=minimize(fn,start,jac=True,method='L-BFGS-B',
        options=dict(maxiter=500,maxls=40,ftol=1.e-12,gtol=1.e-7))
    initial=fn(start)[0]
    assert result.success and result.fun<=initial+1.e-10 and np.isfinite(result.x).all(),(kind,result.message)
    coeff=result.x.tolist()+([0.] if kind=='span' else [])
    head=mean,inv,coeff
    assert len(mean)==len(inv)==len(coeff)-1
    replay=np.array([rt.xm._logit(xi,head) for xi in raw])
    delta=float(np.max(np.abs(x@result.x-replay)))
    assert delta<=1.e-9
    proof=dict(kind=kind,lambda2=REG[kind],n=len(raw),columns=len(mean),finite_difference=errors,
        replay=delta,iterations=int(result.nit),initial=float(initial),final=float(result.fun),
        success=True,weights=digest(head),**meta)
    return head,proof

def gate(rows,kind):
    assert kind in ('H','A','J','R')
    y=np.array([r['y'] for r in rows],float)
    w=np.array([r['weight'] for r in rows],float)
    m=np.array([r['m'] for r in rows],float)
    c=np.array([r['component'] for r in rows])
    b=np.clip(9.*(m-.70)-.55,-3.,3.)
    raw=[r['x']['J' if kind=='R' else kind] for r in rows]
    if kind=='J':
        y=.70*y+.30*np.array([r['frac'] for r in rows])
        mass=w.sum()
        w*=np.clip(np.sqrt(np.asarray([r['n'] for r in rows])/40.),.6,1.75)
        w*=mass/w.sum()
    x,mean,inv=design(raw,w,True)
    paired=False
    pcount=0
    if kind=='R':
        pairs=np.outer(w*y,w*(1.-y))*np.maximum(0.,1.-np.abs(m[:,None]-m[None,:])/.14)
        pairs[c[:,None]==c[None,:]]=0.
        left,right=np.nonzero(pairs)
        pcount=len(left)
        if pcount:
            assert np.all(y[left]==1.) and np.all(y[right]==0.) and np.all(c[left]!=c[right])
            matched=pairs[left,right]
            matched*=w.sum()/matched.sum()
            paired=True
    def loss(theta):
        z=b+x@theta
        value=w@(np.logaddexp(0.,z)-y*z)
        grad=w*(expit(z)-y)
        if paired:
            delta=z[right]-z[left]
            value=.5*(value+matched@np.logaddexp(0.,delta))
            derivative=matched*expit(delta)
            grad=.5*(grad+np.bincount(right,derivative,minlength=len(y))-
                        np.bincount(left,derivative,minlength=len(y)))
        out=grad@x
        out[:-1]+=REG[kind]*theta[:-1]
        return value+REG[kind]*.5*(theta[:-1]@theta[:-1]),out
    return optimize(kind,x,mean,inv,raw,loss,dict(pairs=pcount,mass=float(w.sum()),weighted_y=float(w@y)))

def alternatives(rows):
    raw=[];base=[];label=[];weight=[];norm_weight=[]
    first=[]
    for row in rows:
        z=row['alternatives']
        if len(z)<2 or len({q[2] for q in z})==1:continue
        first.append(len(raw))
        class_count=[sum(a==k for a,_,_ in z) for k in (0,1)]
        for wide,local,u in z:
            mass=math.log(class_count[wide])
            raw.append(local)
            base.append(row['width']*wide-mass)
            label.append(7.*u-mass)
            weight.append(row['weight'])
            norm_weight.append(row['weight']/len(z))
    assert first and len(first)==len(set(first))
    x,mean,inv=design(raw,np.asarray(norm_weight,float),False)
    logit=np.asarray(base,float)
    ix=np.asarray(first,np.int64)
    group=np.repeat(np.arange(len(ix)),np.diff(ix.tolist()+[len(raw)]))
    assert len(group)==len(raw)
    w=np.asarray(weight,float)
    def logprob(z):
        peak=np.maximum.reduceat(z,ix)[group]
        centered=z-peak
        norm=np.log(np.add.reduceat(np.exp(centered),ix))[group]
        return centered-norm
    target=np.exp(logprob(np.asarray(label,float)))
    assert np.max(np.abs(np.add.reduceat(target,ix)-1.))<1.e-12
    def loss(theta):
        pred=logprob(logit+x@theta)
        value=-(w*target)@pred+.5*REG['span']*(theta@theta)
        grad=(w*(np.exp(pred)-target))@x+REG['span']*theta
        return value,grad
    return optimize('span',x,mean,inv,raw,loss,
                 dict(cases=len(first),mass=float(sum(norm_weight)),target_hash=digest(target.tolist())))

def train(rows):
    heads={};proof={}
    for name in ('H','A','J','R'):heads[name],proof[name]=gate(rows,name)
    heads['span'],proof['span']=alternatives(rows)
    return heads,dict(rows=len(rows),features=digest(rows),components=len({r['component'] for r in rows}),
                      models=proof,weights=digest(heads))
