"""Cross-fitted offsets for XW. None of this module is required for inference."""
import math
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from flow64 import contribution,digest
from xw_portable import xw64 as rt
from xw_laws import targets

REG=dict(A=64.,B=64.,J=96.,H=96.,W=48.)

def row_for(i,g,prep,story,model,weight,component):
    answer=g[i]['model_output']
    blocks,op=prep
    assert len(blocks)==len(story)==1
    pair,events=blocks[0]
    sample=rt.xm.sample64(answer,pair,events,model)
    gate=rt.gate64(sample,model,12)
    width=rt.mf.clip(rt.xp_width(sample,model),2.5)
    obs=rt.mf.observations(story[0],model['laws'],('E','T','W'))
    features=rt.mf.features(story[0],obs,gate,REG)
    off=contribution(g[i],())
    n=len(pair[1])
    labels=targets(g[i],story[0][2])
    count=sum(labels['T'])
    assert n==sum(off[12:16]) and count==off[14] and bool(labels['E'][0])==bool(off[18])
    return dict(m=gate,width=width,x=features,y=labels['E'][0],frac=count/n,n=n,
                weight=weight,component=component,wide=labels.get('W',[0])[0])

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
    coeff=result.x.tolist()
    head=mean,inv,coeff
    assert len(mean)==len(inv)==len(coeff)-1
    replay=np.array([rt.xm._logit(xi,head) for xi in raw])
    delta=float(np.max(np.abs(x@result.x-replay)))
    assert delta<=1.e-9
    proof=dict(kind=kind,lambda2=REG[kind],n=len(raw),columns=len(mean),finite_difference=errors,
        replay=delta,iterations=int(result.nit),initial=float(initial),final=float(result.fun),
        success=True,weights=digest(head),**meta)
    return head,proof

def estimate(rows,kind):
    if kind=='W':rows=[r for r in rows if r['y']]
    y=np.array([r['y'] for r in rows],float)
    w=np.array([r['weight'] for r in rows],float)
    m=np.array([r['m'] for r in rows],float)
    b=np.clip(9.*(m-.70)-.55,-3.,3.)
    raw=[r['x']['J' if kind=='H' else kind] for r in rows]
    mass=w.sum()
    if kind=='J':
        y=.70*y+.30*np.array([r['frac'] for r in rows])
        w*=np.clip(np.sqrt(np.asarray([r['n'] for r in rows])/40.),.6,1.75)
        w*=mass/w.sum()
    if kind=='H':
        original=w.copy()
        fp=(y==0)&(m>=.70)
        fn=(y==1)&(m<.70)
        w*=np.where(fp,3.5,np.where(fn,1.75,1.))
        for mask in (y==0,y==1):
            w[mask]*=original[mask].sum()/w[mask].sum()
            assert abs(original[mask].sum()-w[mask].sum())<1.e-9
    if kind=='W':
        y=np.array([r['wide'] for r in rows],float)
        b=np.array([r['width'] for r in rows],float)
    assert y.min()<y.max() and abs(mass-w.sum())<1.e-8 and np.isfinite(b).all()
    x,mean,inv=design(raw,w,True)
    def loss(theta):
        z=b+x@theta
        value=w@(np.logaddexp(0.,z)-y*z)
        grad=(w*(expit(z)-y))@x
        grad[:-1]+=REG[kind]*theta[:-1]
        return value+REG[kind]*.5*(theta[:-1]@theta[:-1]),grad
    return optimize(kind,x,mean,inv,raw,loss,dict(mass=float(w.sum()),weighted_y=float(w@y),
                      base=digest(b.tolist()),labels=digest(y.tolist())))

def train(rows):
    heads={};proof={}
    for name in REG:heads[name],proof[name]=estimate(rows,name)
    return heads,dict(rows=len(rows),features=digest(rows),components=len({r['component'] for r in rows}),
                      models=proof,weights=digest(heads))
