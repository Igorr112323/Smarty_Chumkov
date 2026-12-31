"""Differentiable objective for the XK linear chain and paired document interventions."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from itertools import product
import math
LEVELS_K=(.25,1.,0.)

def _contrast(b,delta,weight,alpha):
    if not alpha:return 0.,np.zeros_like(b)
    margins=delta@b[:-1]
    w=weight*alpha
    loss=w@np.logaddexp(0.,-margins)
    return loss,np.r_[-(w*expit(-margins))@delta,0.]

def _global(beta,x,y,w,diff,pairw,level):
    raw=x@beta[:-1]+beta[-1]
    loss=w@(np.logaddexp(0.,raw)-y*raw)+37.5*(beta[:-1]@beta[:-1])
    res=w*(expit(raw)-y)
    grad=np.r_[res@x+75*beta[:-1],res.sum()]
    extra,d=_contrast(beta,diff,pairw,level)
    return loss+extra,grad+d

def _chain_core(z,c,w,mask,idx):
    step,last,queryw=idx
    f=z.copy()
    for q in step:
        prev=f[q-1]
        f[q]+=np.logaddexp(0.,prev+c)-c-np.logaddexp(0.,prev-c)
    logZ=w@np.logaddexp(0.,f[last])
    for q in step:logZ+=queryw[q]@np.logaddexp(0.,f[q-1]-c)
    back=np.zeros_like(z)
    for q in reversed(step):
        h=back[q]+z[q]
        back[q-1]=np.logaddexp(0.,h+c)-c-np.logaddexp(0.,h-c)
    posterior=expit(f+back)
    switches=expected=0.
    for q in step:
        p=posterior[q];v=f[q-1]
        switches+=queryw[q]@np.abs(mask[q]-mask[q-1])
        expected+=queryw[q]@(p*expit(-v-c)+(1.-p)*expit(v-c))
    loss=logZ-queryw@(z*mask)+c*switches
    return loss,queryw*(posterior-mask),switches-expected

def _index(sizes,w):
    n=np.asarray(sizes)
    first=n.cumsum()-n
    transitions=[first[n>j]+j for j in range(1,int(n.max()))]
    return transitions,first+n-1,np.repeat(w,n)
def _chain(beta,x,y,w,idx,diff,pairw,level):
    b=beta[:-1];c=beta[-1]
    z=x@b[:-1]+b[-1]
    cost,dz,dc=_chain_core(z,c,w,y,idx)
    val=cost+20.*(b[:-1]@b[:-1])+(c-1.)**2
    db=np.r_[dz@x+40.*b[:-1],dz.sum()]
    extra,d=_contrast(b,diff,pairw,level)
    return val+extra,np.r_[db+d,dc+2.*(c-1.)]

def test_math(rt):
    # Exhaustive two-state partition, marginals, Viterbi path and gradient checks.
    lengths=[1,2,4,6,8]
    w=np.array([.2,.5,1.,.3,.125])
    k=np.arange(sum(lengths))
    z=np.cos(k*.589)-np.sin(k*.735)
    y=(k%3==0).astype(float)
    count=0;largest=0.
    for c in (-.5,0.,1.,3.):
        start=0;objective=switch_gradient=0.;grad=[]
        for wt,n in zip(w,lengths):
            sub=z[start:start+n];truth=y[start:start+n]
            M=np.array(list(product((0.,1.),repeat=n)))
            shifts=np.abs(M[:,1:]-M[:,:-1]).sum(1)
            scores=M@sub-c*shifts
            p=np.exp(scores)/np.exp(scores).sum()
            a,u,b=rt._states(sub.tolist(),c)
            oracle=p@M
            distance=max(abs(a-(1.-p[0])),abs(u-p[-1]),np.max(np.abs(oracle-b)))
            choice=rt._opt(sub.tolist(),c)
            actual=scores[int(''.join(str(int(i in choice)) for i in range(n)),2)]
            largest=max(largest,distance,np.max(scores[1:])-actual)
            grad.extend(wt*(oracle-truth))
            ref=np.abs(np.diff(truth)).sum()
            switch_gradient+=wt*(ref-shifts@p)
            objective+=wt*(np.log(np.exp(scores).sum())-truth@sub+c*ref)
            count+=len(scores);start+=n
        v,g,dc=_chain_core(z,c,w,y,_index(lengths,w))
        largest=max(largest,abs(v-objective),abs(dc-switch_gradient),np.max(np.abs(g-grad)))
    assert largest<2.e-12
    return dict(exhaustive=int(count),largest=float(largest))

def _solve(objective,start):
    b=start+np.sin(np.arange(len(start))*.753)*.012
    _,g=objective(b)
    errors=[]
    eps=1.e-5
    for j in range(4):
        q=np.cos(np.arange(len(start))*(j+1)*.271+.37*j)
        u=q/np.linalg.norm(q)
        num=(objective(b+eps*u)[0]-objective(b-eps*u)[0])/(2*eps)
        exact=g@u
        errors.append(abs(float(num-exact))/max(1.,abs(float(exact))))
    assert max(errors)<=1.e-6,max(errors)
    init=objective(start)[0]
    res=minimize(objective,start,method='L-BFGS-B',jac=True,options={'maxiter':500,'ftol':1.e-12,'gtol':1.e-7,'maxls':50})
    assert res.success and np.all(np.isfinite(res.x)) and res.fun<=init,(res.message,res.nit)
    assert np.max(np.abs(res.jac))<.01,np.max(np.abs(res.jac))
    return res.x.tolist(),dict(start=float(init),final=float(res.fun),iters=int(res.nit),gradient=float(abs(res.jac).max()),check=max(errors))

def _stats(x,w):
    v=np.array(x,float)
    mu=np.average(v,weights=w,axis=0)
    sd=np.sqrt(np.average((v-mu)**2,weights=w,axis=0))
    return [mu.tolist(),(1./np.maximum(sd,4096.*.05)).tolist()]

def fit64(real,aug,theta,rt):
    # real: [(feature pair, target (presence,fraction,wide,units), group weight)]
    # aug: [(paired higher risk row, paired lower risk row, unit index, source weight)]
    count=[len(z) for (x,z),y,w in real]
    pair_w=np.array([w for _,_,w in real])
    unit_w=pair_w/np.sqrt(count)
    gscale=_stats([x for (x,z),y,w in real],pair_w)
    lscale=_stats([r for (x,z),y,w in real for r in z],np.repeat(unit_w,count))
    def convert(f,j):
        return np.array(rt._scale(f[0],gscale)),np.array(rt._scale(f[1][j],lscale))
    gx=np.array([rt._scale(x,gscale) for (x,z),y,w in real])
    lx=np.array([rt._scale(a,lscale) for (x,z),y,w in real for a in z])
    gy=np.array([y[:3] for f,y,w in real])
    ly=np.array([p for f,y,w in real for p in y[3]],float)
    idx=_index(count,unit_w)
    delta_g=[];delta_l=[];contrast=[]
    for high,low,j,w in aug:
        xx,zz=convert(high,j)
        x,z=convert(low,j)
        delta_g.append(xx-x);delta_l.append(zz-z);contrast.append(w)
    dg,dl,wt=map(np.asarray,(delta_g,delta_l,contrast))
    assert len(aug)>0
    z0=np.zeros(gx.shape[1]+1);v0=np.r_[np.zeros(lx.shape[1]+1),1.]
    def fitg(i,level):
        return _solve(lambda b:_global(b,gx,gy[:,i],pair_w,dg,wt,level),z0)
    v,v_log=fitg(1,0.)
    h,h_log=fitg(2,0.)
    log=dict(pair=int(len(real)),contrast=int(len(aug)),contrast_weight=float(sum(contrast)),units=int(len(lx)),
        dims=[int(gx.shape[1]),int(lx.shape[1])],fraction=v_log,whole=h_log,presence={},chain={})
    heads={}
    for key,level in enumerate(LEVELS_K):
        p,log['presence'][str(key)]=fitg(0,level)
        params,proof=_solve(lambda b:_chain(b,lx,ly,unit_w,idx,dl,wt,level),v0)
        log['chain'][str(key)]=proof
        heads[str(key)]={'global':[p,v,h],'local':params[:-1],'switch':params[-1]}
    return dict(theta=theta,gscale=gscale,lscale=lscale,heads=heads,schema='xk64.1'),log
