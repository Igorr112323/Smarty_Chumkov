"""Independent regressions for reactivation gain and pairwise geometry utility."""
import numpy as np
from flow64 import digest,contribution

def utility(v):
    j,p,a,q,f=v[8],v[8]+v[9],v[16],v[12],v[13]
    assert p==1 and v[16]+v[17]==1
    return ((2*j-.55*p)+.75*(2*a-.65)+(.65*(2*q-.58*(q+f))-.15*f)/40.)/2.

def solve(rt,rows,lam,gate):
    xx,yy,ww=zip(*rows,strict=True)
    x=np.asarray(xx,dtype=np.float64)
    y=np.asarray(yy,dtype=np.float64)
    w=np.asarray(ww,dtype=np.float64)
    assert np.min(w)>0. and x.ndim==2 and len(y)==len(x)
    mean=np.average(x,weights=w,axis=0) if gate else np.zeros(x.shape[1])
    if gate:
        assert np.all(x[:,0]==4096)
        mean[0]=0.
    dev=np.sqrt(np.average((x-mean)**2,weights=w,axis=0))
    if gate:dev[0]=4096.
    scale=1./np.maximum(.08*4096.,dev)
    design=np.clip((x-mean)*scale,-3.,3.)
    normal=(design.T*w)@design+lam*np.eye(x.shape[1])
    rhs=design.T@(w*y)
    coeff=np.linalg.solve(normal,rhs)
    response=design@coeff
    residual=design.T@(w*(response-y))+lam*coeff
    before=float(w@(y*y));after=float(w@((response-y)**2)+lam*(coeff@coeff))
    assert np.all(np.isfinite(coeff)) and np.max(abs(residual))<1.e-7
    assert after<=before+1.e-8
    h=mean.tolist(),scale.tolist(),coeff.tolist()
    error=float(np.max(abs(response-np.array([rt.predict(v,h) for v in xx]))))
    assert error<5.1e-11
    return h,dict(n=len(y),d=x.shape[1],mass=float(w.sum()),coeff=digest(h),loss=after,before=before,
                  scalar_error=error,gradient=float(np.max(abs(residual))),examples=digest(rows))

def fit(rt,records):
    assert records
    heads=[];proof=[]
    for axis in range(3):
        qs=[];pairs=[]
        for g,x,delta,w,u in records:
            qs.append((x[axis],u[0]-g,w))
            for d,b in zip(delta[axis],u[1:],strict=True):
                pairs.append((d,b-u[0],w/(len(u)-1)))
        assert qs and pairs
        assert abs(sum(r[2] for r in pairs)-sum(w for g,x,delta,w,u in records if len(u)>1))<1.e-7
        family=[];checks=[]
        for lam in rt.REG:
            gate,gp=solve(rt,qs,lam,True)
            alt,ap=solve(rt,pairs,lam,False)
            family.append((gate,alt));checks.append(dict(gate=gp,geometry=ap,ridge=lam))
        heads.append(tuple(family));proof.append(checks)
    return heads,dict(training=proof,rows=len(records),features=digest(records),
           starts=sum(int(len(row[-1])>1) for row in records),alternatives=sum(len(row[-1])-1 for row in records))

class Capture:
    def __init__(self,rt,expected,g,weights,prepared):
        self.rt=rt;self.expected=set(expected);self.g=g;self.weights=weights
        self.prepared=prepared;self.seen=set();self.rows=[];self.flags=[]
    def __call__(self,i,sample,pair,rec,model,op):
        rt=self.rt
        assert i in self.expected and i not in self.seen and 'xz' not in model and 'letters' not in model
        self.seen.add(i)
        prob,w,_,on,_,_=rt.z.observed(sample,pair[0]['coords'],op,model)
        h=rt.z.localize(sample,rec,model,on)
        z=rt.design(sample,pair,rec,op,prob,w,on,h,self.prepared[i][0])
        self.flags.append((bool(z),bool(h),bool(on)))
        if z is None:return
        actions,g,x,delta=z
        assert 1<=len(actions)<=17 and len(set(actions))==len(actions)
        assert all(len(a)==1 and rt.xm.sem_apply(a,op)==a for a in actions)
        if h:assert h==actions[0]
        u=tuple(utility(contribution(self.g[i],a)) for a in actions)
        self.rows.append((g,x,delta,self.weights[i],u))
    def learn(self):
        assert self.seen==self.expected
        model,log=fit(self.rt,self.rows)
        return model,dict(log,seen=len(self.seen),fallback=sum(ok and not h for ok,h,_ in self.flags),
                          excluded=len(self.seen)-len(self.rows),sequence=digest(self.flags))
