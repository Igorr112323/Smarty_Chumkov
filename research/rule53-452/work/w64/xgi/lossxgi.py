"""XGI. Convex loss-augmented sparsemax on internally excluded examples."""
import numpy as np
from flow64 import digest,contribution
from lossxx import solve
RIDGE=(24.,128.)
TAU=.20

def util(v):
    # Work in integer units of one ten-thousandth when breaking label ties.
    j,p,a,q,r=v[8],v[8]+v[9],v[16],v[12],v[12]+v[13]
    assert p==1 and v[16]+v[17]==1
    return 20000*j-5500*p+16000*a-5200+3*max(-4000,min(4000,100*q-29*r))

def sparsemax(x):
    shifted=(x-x.max(axis=1,keepdims=True))/TAU
    ranked=np.sort(shifted,axis=1)[:,::-1]
    threshold=(ranked.cumsum(axis=1)-1.)/np.arange(1,ranked.shape[1]+1)
    count=(ranked>threshold).sum(axis=1)
    assert np.all(count>0)
    tau=threshold[np.arange(len(x)),count-1]
    p=np.maximum(0.,shifted-tau[:,None])
    assert abs(p.sum(1)-1.).max()<1.e-10
    return p

def fit(rt,train):
    assert train
    n=len(train);m=max(len(t[0]) for t in train)+1
    assert m<=9
    dims=train[0][1]
    g,x,h,y=dims
    assert dims==(22,18,47,24)
    all_x=np.zeros((n,m,sum(dims)),dtype=float)
    valid=np.zeros((n,m),dtype=bool)
    baseline=np.zeros((n,m))
    u=np.zeros((n,m))
    for i,(vec,width,r,low,weight,utility) in enumerate(train):
        assert width==dims and len(vec)==len(utility)
        k=len(vec)+1
        valid[i,:k]=True
        all_x[i,1:k,:]=np.asarray(vec)
        u[i,1:k]=np.asarray(utility,dtype=float)/10000.
        baseline[i,1:k]=r;baseline[i,2:k]-=.09
    ix=np.arange(n)
    target=np.where(valid,u,-1000.).argmax(1)
    delta=.35*np.minimum(2.6,u[ix,target,None]-u)
    anchor=all_x[:,1,:]
    wt=np.asarray([e[4] for e in train])
    low=np.asarray([e[3] for e in train])
    assert low.dtype==np.bool_
    alt=valid.copy();alt[:,0]=False
    mass=wt[:,None]*(alt/alt.sum(1,keepdims=True))
    assert np.max(np.abs(mass.sum(1)-wt))<1.e-10
    mu=np.average(anchor,axis=0,weights=wt)
    local=np.r_[np.arange(g,g+x),np.arange(g+x+h,g+x+h+y)]
    assert np.all(mu[local]==0.)
    dev=np.sqrt((((all_x-mu)**2)*mass[...,None]).sum((0,1))/wt.sum())
    mu[0]=0.;dev[0]=rt.SCALE
    scale=1./np.maximum(.05*rt.SCALE,dev)
    design=np.clip((all_x-mu)*scale,-3.,3.)
    design[~alt]=0.
    assert np.all(design[alt][:,0]==1.)
    report=[];params={}
    for view in range(3):
        dim=g+x if view==0 else sum(dims)
        w=wt*(1.+low.astype(float)) if view==2 else wt
        feats=design[:,:,:dim].copy()
        flat=feats.reshape(-1,dim)
        for h_idx,ridge in enumerate(RIDGE):
            def objective(coef):
                raw=baseline+(flat@coef).reshape(n,m)
                z=raw+delta
                z[~valid]=-1.e7
                p=sparsemax(z)
                assert np.all(p[~valid]==0.)
                value=((p*(z-.5*TAU*p)).sum(1)-raw[ix,target]+.5*TAU)
                assert np.min(value)>-1.e-9 and np.isfinite(value).all()
                loss=w@value+.5*ridge*(coef@coef)
                p[ix,target]-=1.
                grad=flat.T@(p*w[:,None]).ravel()+ridge*coef
                return loss,grad
            coef,history=solve(objective,dim)
            model=[mu[:dim].tolist(),scale[:dim].tolist(),coef.tolist()]
            fast=(flat@coef).reshape(n,m)
            ref=[rt.rawscore(row,model) for rows,*_ in train for row in rows]
            error=float(np.max(np.abs(fast[alt]-np.array(ref))))
            assert error<1.e-9 and history['loss']<=history['initial']+1.e-8
            k=2*view+h_idx
            history.update(model=digest(model),ridge=ridge,check=error,view=view,n_features=dim,weight=float(w.sum()),index=k)
            params[str(k)]=model;report.append(history)
    return params,dict(rows=n,actions=int(alt.sum()),max_positive=m-1,dimensions=dims,
                details=report,low=int(low.sum()),targets=np.bincount(target,minlength=9).tolist(),
                targets_digest=digest(target.tolist()),features=digest(all_x[alt].tolist()),coefficients=digest(params))

class Capture:
    def __init__(self,rt,idx,g,weights,marks):
        self.rt=rt;self.idx=idx;self.g=g;self.weights=weights;self.marks=marks
        self.seen=set();self.excluded=[];self.kept=[];self.train=[];self.receipts=[]
    def __call__(self,i,sample,pair,rec,model,op):
        assert i in self.idx and i not in self.seen
        self.seen.add(i)
        assert 'xz' not in model and 'locator' in model
        obs=self.rt.training(sample,rec,model,op,self.marks[i][0])
        if obs is None:
            self.excluded.append(i);return
        choices,vec,dims,r,low=obs
        row=self.g[i]
        utility=[util(contribution(row,self.rt.xm.sem_apply(x,op))) for x in choices]
        self.train.append((vec,dims,r,low,self.weights[i],utility))
        self.kept.append(i)
        self.receipts.append(digest((i,choices,vec,dims,r,low,utility)))
    def learn(self,history):
        assert len(self.seen)==len(self.idx) and set(self.idx)==self.seen
        assert set(self.idx)==set(self.excluded)|set(self.kept)
        assert not set(self.kept)&set(self.excluded)
        assert all(h['overlap']==0 for h in history['first_level'])
        assert sum(h['held'] for h in history['first_level'])==len(self.seen)
        models,report=fit(self.rt,self.train)
        report.update(all_rows=len(self.idx),skipped=len(self.excluded),all_indices=digest(self.idx),
                    included=digest(self.kept),excluded=digest(self.excluded),columns=digest(self.receipts))
        return models,report
