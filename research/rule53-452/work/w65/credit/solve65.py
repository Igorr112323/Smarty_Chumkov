"""Two fixed feature spaces and two fixed penalties. Training rows are always inner predictions."""
import numpy as np
from credit import contrast65 as c
def logistic(d,y,w,penalty):
    reg=np.full(d.shape[1],float(penalty));reg[0]=0.
    def value(b):
        s=d@b
        return float(w@(np.logaddexp(0.,s)-y*s)+.5*reg@(b*b))
    def slope(b):
        p=1./(1.+np.exp(-np.clip(d@b,-35,35)))
        return d.T@(w*(p-y))+reg*b, (d.T*(p*(1.-p)*w))@d+np.diag(reg)
    b=np.zeros(d.shape[1])
    v=np.cos(np.arange(len(b))+.5);v/=np.linalg.norm(v)
    g0,_=slope(b)
    error=abs(g0@v-(value(b+1.e-5*v)-value(b-1.e-5*v))/2.e-5)
    assert error<5e-6
    losses=[]
    for it in range(50):
        g,h=slope(b)
        if np.max(np.abs(g))<1.e-8:break
        cost=value(b)
        change=np.linalg.solve(h,g)
        assert np.isfinite(change).all() and g@change>0.
        t=1.
        while value(b-t*change)>cost+1e-12 and t>1.e-6:t*=.5
        losses.append(cost)
        b-=t*change
    g,_=slope(b)
    assert np.max(np.abs(g))<3.e-6 and all(a+1.e-10>=z for a,z in zip(losses,losses[1:]))
    assert np.isfinite(b).all()
    return b,dict(iterations=it,gradient=float(np.max(np.abs(g))),loss=value(b),numerical=float(error))
def solve(rows):
    x=np.array([z[0]for z in rows],np.float64)
    y=np.array([z[1]for z in rows],np.float64)
    w=np.array([z[2]for z in rows],np.float64)
    assert len(x)>50 and x.shape==(len(rows),98) and np.isfinite(x).all()
    assert y.shape==(len(rows),5) and (y>=0).all() and (y<=1).all() and (w>0).all()
    assert all(v.min()<v.max()for v in y.T)
    mu=np.average(x,axis=0,weights=w)
    s=1./np.maximum(.05,np.sqrt(np.average((x-mu)**2,axis=0,weights=w)))
    d=np.clip((x-mu)*s,-3,3)
    q=1_000_000
    result=dict(scale=q,heads=[])
    log=[]
    def pack(v):return np.rint(v*q).astype(np.int64).tolist()
    for n in (42,98):
        mat=np.column_stack((np.ones(len(d)),d[:,:n]))
        for strength in (16.,64.):
            each=[logistic(mat,target,w,strength)for target in y.T]
            alpha=np.array([b for b,t in each])
            truth=1./(1.+np.exp(-np.clip(mat@alpha.T,-35.,35.)))
            result['heads'].append((n,(pack(mu[:n]),pack(s[:n])),pack(alpha)))
            fitted=np.array([c.posterior(row,result,len(log))for row in x.tolist()])
            delta=float(np.max(abs(fitted-truth)))
            assert delta<1.e-4
            log.append(dict(n=n,penalty=strength,stats=[t for b,t in each],error=delta))
    return result,dict(fits=log,n=len(x),mass=float(w.sum()),targets=(w@y).tolist())
