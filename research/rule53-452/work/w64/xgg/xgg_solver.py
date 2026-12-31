"""Matched conditional ranking. No upper-layer prediction is an input to this training."""
import math
import numpy as np
from flow64 import digest
from xggcore import xgg64 as gg

def _normalize(raw,w,integer):
    mass=w/w.sum()
    center=mass@raw
    scale=np.sqrt(mass@((raw-center)**2))
    scale=np.maximum(128.,scale)
    if integer:
        center=np.rint(center)
        scale=np.rint(scale)
    values=np.clip((raw-center)/scale,-(2.5 if integer else 3.),2.5 if integer else 3.)
    return values,center,scale

def balance(cost,positive,negative,admit):
    """Positive and negative document masses are both preserved after matching."""
    assert np.min(positive)>0 and np.min(negative)>0
    assert np.all(admit.any(axis=1)) and np.all(admit.any(axis=0))
    assert cost.shape==admit.shape and np.isfinite(cost).all() and cost.min()>=0.
    kernel=np.exp(-np.minimum(cost,12.))*admit
    a=positive/positive.sum()
    b=negative/negative.sum()
    col=np.ones_like(b)
    for it in range(4000):
        row=a/(kernel@col)
        col=b/(kernel.T@row)
        current=(row[:,None]*kernel)*col[None,:]
        err=float(max(np.max(abs(current.sum(1)-a)),np.max(abs(current.sum(0)-b))))
        if err<1e-11:break
    assert err<1e-9 and np.all(current[~admit]==0.)
    assert abs(current.sum()-1)<1e-10
    report=dict(iterations=it+1,error=err,connections=int(admit.sum()),excluded=int((~admit).sum()),
        effective_count=float(1./np.sum(current**2)),pair_cost=float(np.sum(current*cost)))
    return current,report

def solve(x,y,intercept,coeff,lam):
    """Strictly convex. Analytic gradient and Hessian verified against explicit differences."""
    dim=x.shape[1]
    assert x.shape[1]==y.shape[1] and coeff.shape==intercept.shape==(x.shape[0],y.shape[0])
    identity=np.eye(dim)
    def value(w,derivatives):
        gap=intercept+(x@w)[:,None]-(y@w)[None,:]
        risk=float(np.sum(coeff*np.logaddexp(0.,-gap))+.5*lam*(w@w))
        if not derivatives:return risk
        s=np.exp(-np.logaddexp(0.,gap))
        m=coeff*s
        grad=lam*w-(x.T@m.sum(axis=1))+(y.T@m.sum(axis=0))
        curvature=m*(1.-s)
        cross=x.T@(curvature@y)
        hess=(x.T@(curvature.sum(axis=1)[:,None]*x)+y.T@(curvature.sum(axis=0)[:,None]*y)
              -cross-cross.T+lam*identity)
        return risk,grad,hess
    w=np.zeros(dim)
    initial=value(w,False)
    for it in range(60):
        risk,grad,h=value(w,True)
        if np.max(abs(grad))<1.e-9:break
        step=np.linalg.solve(h,grad)
        fraction=1.
        while fraction>2.**-40:
            candidate=w-fraction*step
            loss=value(candidate,False)
            if loss<=risk-.0001*fraction*(step@grad)+1e-13:
                w=candidate
                break
            fraction*=.5
        else:raise RuntimeError('Armijo step failed')
    risk,grad,hh=value(w,True)
    residual=float(np.max(abs(grad)))
    assert np.isfinite(w).all() and residual<1.e-7 and risk<=initial+1.e-10
    # Independent explicit sum over paired differences.
    direct=0.;check=lam*w.copy()
    for j in range(0,len(x),32):
        diffs=x[j:j+32,None,:]-y[None,:,:]
        a=intercept[j:j+32]+np.sum(diffs*w,axis=2)
        q=coeff[j:j+32]
        direct+=float(np.sum(q*np.logaddexp(0.,-a)))
        check-=np.sum((q*np.exp(-np.logaddexp(0.,a)))[:,:,None]*diffs,axis=(0,1))
    direct+=.5*lam*float(w@w)
    error=max(abs(direct-risk),float(np.max(abs(check-grad))))
    assert error<1.e-9
    return w.tolist(),dict(initial=initial,final=risk,steps=it,gradient=residual,independent=error)

def task(positive,negative,ids,weights,inputs,x,gate,teacher):
    assert not (positive&negative).any() and positive.any() and negative.any()
    group=ids[positive,None]!=ids[None,negative]
    def dist(v):
        return np.mean((v[positive,None]-v[None,negative])**2,axis=2)
    def square(v):return (v[positive,None]-v[None,negative])**2
    d0=.5*(square(gate/.09)+square(inputs[:,0]/4096.)+square(inputs[:,9]/(.27*4096.)))
    dq,dm=(dist(q) for q in teacher)
    costs=[np.zeros_like(d0),d0,d0+1.5*dq,d0+1.5*dm,d0+.75*(dq+dm)]
    z=np.clip(9.*(gate-.70),-4.,4.)
    prior=z[positive,None]-z[None,negative]
    p=weights[positive];n=weights[negative]
    mass=float(p.sum()*n.sum()/(p.sum()+n.sum()))
    rows=[];proof=[]
    for k,c in enumerate(costs):
        plan,info=balance(c,p,n,group)
        for lam in gg.RIDGE:
            w,observed=solve(x[positive],x[negative],prior,mass*plan,lam)
            rows.append(w)
            proof.append(dict(k=k,lam=lam,balances=info,solver=observed,weight=digest(w)))
    return rows,dict(positive=int(positive.sum()),negative=int(negative.sum()),mass=mass,branches=proof)

def learn(idx,g,weights,components,extended,inputs,teacher):
    assert sorted(inputs)==sorted(idx) and len(set(idx))==len(idx)
    outcomes=[]
    for i in idx:
        spans=g[i]['spans']
        coords=extended[i][2][0][0]
        length=coords[-1][1]-coords[0][0]+1
        whole=any(2*(u['end']-u['start']+1)>=length for u in spans)
        outcomes.append(0 if not spans else 1 if whole else 2)
    targets=np.array(outcomes,int)
    ids=np.array([components[i] for i in idx],int)
    w=np.array([weights[i] for i in idx],float)
    assert abs(w.sum()-len(set(ids.tolist())))<1e-8
    v=np.array([inputs[i][1] for i in idx],float)
    gate=np.array([inputs[i][0] for i in idx],float)
    assert v.shape==(len(idx),32) and np.isfinite(v).all() and np.isfinite(gate).all()
    x,center,scale=_normalize(v,w,True)
    external=np.array([teacher[i] for i in idx],float)
    assert external.shape==(len(idx),2,10)
    summary=[_normalize(z,w,False)[0] for z in external.transpose(1,0,2)]
    heads={};checks={}
    for name,positive in [('E',targets>0),('W',targets==1),('L',targets==2)]:
        heads[name],checks[name]=task(positive,targets==0,ids,w,v,x,gate,summary)
    models=list(map(list,zip(heads['E'],heads['W'],heads['L'],strict=True)))
    assert len(models)==10
    state=[center.astype(int).tolist(),scale.astype(int).tolist(),models]
    replay=0.
    for j,(e,b,l) in enumerate(models):
        projection=gg._head(state,j)
        computed=np.array([gg.project(inputs[i][1],projection) for i in idx])
        direct=np.clip(np.column_stack((x@e,(x@b)-(x@l))),-1.5,1.5)
        replay=max(replay,float(np.max(abs(direct-computed))))
    assert replay<1e-9
    log=dict(indices=digest(idx),n=len(idx),components=len(set(ids.tolist())),
         original=digest([inputs[i] for i in idx]),teacher=digest([teacher[i] for i in idx]),
         independent=True,targets=digest(outcomes),classes=np.bincount(targets,minlength=3).tolist(),
         weights=digest(state),replay=replay,objectives=checks)
    return state,log

def selftest():
    x=np.array([[0.,1.,3.],[2.,-1.,1.],[.2,.3,.8]])
    y=np.array([[1.,2.,3.],[.5,.5,.5],[2.,0.,-1.]])
    active=np.ones((3,3),dtype=bool);active[0,0]=False
    c=np.array([[3.,2.,1.],[4.,0.,.1],[.3,.5,1.]])
    p,r=balance(c,np.ones(3),np.ones(3),active)
    v,check=solve(x,y,np.zeros((3,3)),8.*p,4.)
    other,second=solve(y,x,np.zeros((3,3)),8.*p.T,4.)
    assert np.max(np.abs(np.array(v)+np.array(other)))<1e-9
    assert check['final']<check['initial'] and abs(second['final']-check['final'])<1e-11
    assert np.max(abs(p.sum(0)-1./3))<1e-10 and p[0,0]==0
    return r['error'],check['gradient']
