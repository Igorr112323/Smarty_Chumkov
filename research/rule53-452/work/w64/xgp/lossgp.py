"""XGP exact weighted solves. Numeric fitting uses training-only inputs."""
import math
import numpy as np
def ridge(rt,rows,penalty,intercept):
    x=np.array([u[0] for u in rows],dtype=np.float64)/4096.
    y=np.array([u[1] for u in rows],dtype=np.float64)
    w=np.array([u[2] for u in rows],dtype=np.float64)
    assert len(rows) and x.ndim==2 and y.ndim==2 and (w>0).all()
    mu=np.average(x,axis=0,weights=w)
    scale=1./np.maximum(.035,np.sqrt(np.average((x-mu)**2,axis=0,weights=w)))
    if intercept:
        assert (x[:,0]==1.).all()
        mu[0]=0.;scale[0]=1.
    d=np.clip((x-mu)*scale,-3.,3.)
    h=d.T*w
    lhs=h@d+np.eye(x.shape[1])*penalty
    rhs=h@y
    ans=np.linalg.solve(lhs,rhs)
    err=float(abs(lhs@ans-rhs).max())
    assert err<1.e-8 and np.isfinite(ans).all()
    model=mu.tolist(),scale.tolist(),ans.T.tolist()
    fast=d@ans
    scalar=np.asarray([rt.predict(row[0],model) for row in rows])
    diff=float(np.max(abs(fast-scalar)))
    assert diff<5.1e-11,(diff,err)
    return model,dict(n=len(w),cols=x.shape[1],total=float(w.sum()),penalty=penalty,normal=err,difference=diff)
def fit(samples,rt):
    heads=[];reports=[]
    for i in range(3):
        detect=[];tokens=[]
        for eligible,values,truth,w,residual in samples:
            x,seq=values[i]
            if eligible:detect.append((x,residual,w))
            if any(truth):
                m=math.fsum(truth)/len(truth)
                tokens.extend((q,[label-m],w/len(truth)) for q,label in zip(seq,truth,strict=True))
        assert all(len(e[0])==(88 if i==2 else 46) for e in detect)
        assert all(len(e[0])==(24 if i==2 else 12) for e in tokens)
        per=[ridge(rt,detect,k,True) for k in rt.PENALTIES[:2]]
        per.append(ridge(rt,tokens,rt.PENALTIES[2],False))
        heads.append([x for x,r in per])
        reports.append([r for x,r in per])
    return heads,reports
def synthetic(rt):
    rng=np.random.default_rng(64042)
    sample=[]
    for i in range(95):
        n=5+i%15
        fields=tuple(([4096]+rng.integers(-12000,12000,7*q+3).tolist(),rng.integers(-5000,5000,(n,2*q)).tolist()) for q in [6,6,12])
        y=rng.integers(0,2,n).tolist()
        sample.append((i%3!=1,fields,y,1.,rng.uniform(-2.,2.,3).tolist()))
    return fit(sample,rt)[0]
