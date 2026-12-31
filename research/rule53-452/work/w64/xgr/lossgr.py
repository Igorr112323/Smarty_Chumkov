"""Paired kernels on compact integer features. Fitting only."""
import math
import numpy as np
def solve(x,y,w,reg):
    u=np.average(x,axis=0,weights=w)
    v=np.average(y,axis=0,weights=w)
    a=(x-u)*np.sqrt(w[:,None])
    b=(y-v)*np.sqrt(w[:,None])
    K=a@a.T
    K.flat[::len(w)+1]+=reg
    dual=np.linalg.solve(K,b)
    primal=a.T@dual
    intercept=v-u@primal
    err=float(abs(a.T@(a@primal-b)+reg*primal).max())
    tie=float(abs(K@dual-b).max())
    assert max(err,tie)<1.e-8 and np.isfinite(primal).all()
    full=np.vstack([intercept,primal])
    fixed=np.rint(full.T*2048).astype(np.int64)
    delta=float(abs(fixed.T/2048.-full).max())
    assert delta<=1./4096.
    base=np.column_stack([np.ones(len(x)),x])
    return fixed.tolist(),dict(rows=len(w),features=x.shape[1],penalty=reg,max_gradient=err,
         max_dual=tie,rounding=delta,range=int(abs(fixed).max()),change=float(abs(base@(full-fixed.T/2048.)).max()))
def design(views,k,rt):
    x=np.zeros((len(views),rt.N*(2 if k==2 else 1)),dtype=float)
    for i,v in enumerate(views):
        f=v[k]
        assert len(set(j for j,h in f))==len(f) and all(0<=j<x.shape[1] and -4096<=h<=4096 for j,h in f)
        for j,h in f:x[i,j]=h/4096.
    return x
def fit(data,rt):
    views,target,w=zip(*data,strict=True)
    w=np.asarray(w,dtype=float)
    y=np.asarray(target,dtype=float)
    assert len(w)>0 and y.shape==(len(w),6) and np.all(w>0) and np.isfinite(y).all()
    heads=[];evidence=[]
    for k in range(3):
        x=design(views,k,rt)
        out=[];proof=[]
        for r in rt.REG:
            h,log=solve(x,y,w,r)
            fast=np.column_stack([np.ones(len(x)),x])@np.asarray(h).T/2048.
            exact=np.asarray([[rt.score(v[k],a) for a in h] for v in views])
            assert np.array_equal(fast,exact)
            out.append(h);proof.append(log)
        heads.append(out);evidence.append(proof)
    return heads,evidence
def synthetic(rt):
    rng=np.random.default_rng(64043)
    def one():
        def value(n):
            return [(int(j),int(rng.integers(-4000,4097))) for j in rng.choice(n,size=35,replace=False)]
        return [value(rt.N),value(rt.N),value(2*rt.N)]
    data=[(one(),rng.uniform(-1,1,6).tolist(),1./(i%3+1)) for i in range(57)]
    return fit(data,rt)[0]
