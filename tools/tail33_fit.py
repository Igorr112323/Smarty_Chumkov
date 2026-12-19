"""Selective suppression. High risk keeps a warning. No outer alarm or label is a feature."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from tools.veto28_fit import load,rows,read,store,OUT,components

def distance(F,train,test):
    x=F[train]
    mu=np.mean(x,axis=0);sd=np.maximum(.035,x.std(0))
    a=np.clip((F[train+test]-mu)/sd,-3,3)
    g=a@a.T/a.shape[1]
    d=np.maximum(0,np.diag(g)[:,None]+np.diag(g)[None,:]-2*g)
    n=len(train)
    scale=max(.01,float(np.median(d[:n,:n])))
    return d[:,:n]/scale

def objective(a,K,positive,negative,w,portion):
    # Lower predicted risk among actual errors => more likely to be wrongly suppressed.
    f=K@a
    size=max(1,int(np.ceil(len(positive)*portion)))
    gaps=np.maximum(0.,1-f[positive,None]+f[None,negative])
    cost=w[negative]/w[negative].sum()
    row=(gaps*gaps)@cost
    # Smooth the discontinuity at tied errors. Limit any row to 1/size of the mass.
    if size==len(positive):
        weight=np.full(size,1./size)
        loss=row.mean()
    else:
        tau=.05
        lo=row.min()-3.;hi=row.max()+3.
        for _ in range(42):
            cut=(lo+hi)/2.
            if expit((row-cut)/tau).sum()>size:lo=cut
            else:hi=cut
        weight=expit((row-cut)/tau)/size
        share=size/len(positive)
        offset=-tau*(np.log(share)+(1-share)/share*np.log1p(-share))
        loss=cut+tau*np.logaddexp(0,(row-cut)/tau).sum()/size-offset
    penalty=.12
    value=loss+penalty*(a@f)/2
    grad=np.zeros_like(f)
    grad[positive]=-2*weight*(gaps@cost)
    grad[negative]=2*cost*(weight@gaps)
    return value,K@grad+penalty*f

def ranking(d,y,w,portion):
    n=len(y);p=np.flatnonzero(y);q=np.flatnonzero(~y)
    kernel=.55*np.exp(-.65*d)+.45*np.exp(-2.5*d)
    fit=kernel[:n]
    result=minimize(objective,np.zeros(n),args=(fit,p,q,w,portion),method='L-BFGS-B',
                    jac=True,options={'maxiter':900,'ftol':1e-8,'maxls':45})
    assert result.success and np.isfinite(result.fun) and result.fun<1.
    score=kernel@result.x
    # A common train-only reference scale for different folds and feature views.
    mu=score[:n].mean();sd=max(.05,score[:n].std())
    return expit((score[n:]-mu)/sd),[int(result.nit),bool(result.success),float(result.fun)]

def neighbors(d,y,w):
    n=len(y)
    parts=[]
    for mask in (y,~y):
        dist=d[n:,mask]
        near=np.sort(dist,axis=1)
        weights=w[mask]
        parts.append((near[:,0],near[:,:8].mean(1),np.exp(-5*dist)@weights/weights.sum()))
    a,b=parts
    vote=np.mean(y[np.argsort(d[n:],axis=1,kind='stable')[:,:21]],axis=1)
    return np.stack([expit(5*(b[0]-a[0])),expit(5*(b[1]-a[1])),a[2]/(a[2]+b[2]+1e-15),vote],axis=1)

def main():
    from tools.pivot_prepare import dump
    ds=rows()[:551];blocks=[f['t'] for f in read(OUT/'22-split.json')]
    assert sorted(sum(blocks,[]))==list(range(551))
    assert all(any(set(g)<=set(b) for b in blocks) for g in components(ds))
    F=load()
    hard=read(OUT/'28-mining.json')
    output={};log=[]
    for k,group in enumerate(blocks):
        train=[i for j,b in enumerate(blocks) if j!=k for i in b]
        test=group+list(range(551,701))
        assert set(train).isdisjoint(test)
        difficult=set(hard[k]['hard_train_only'])
        assert difficult<=set(train) and all(not ds[i]['spans'] for i in difficult)
        y=np.asarray([bool(ds[i]['spans']) for i in train],bool)
        w=np.asarray([2.4 if i in difficult else 1. for i in train])
        dist=[distance(x,train,test) for x in F]
        shared=np.mean(dist,axis=0)
        predictors=[];runs=[]
        for d,w0,portion in [(shared,w,1.),(shared,np.ones(len(train)),.10),(shared,w,.10),
                             ((dist[0]+dist[1])/2,w,.10),((dist[2]+dist[3])/2,w,.10),
                             ((dist[4]+dist[5])/2,w,.10)]:
            p,info=ranking(d,y,w0,portion)
            predictors.append(p);runs.append(info)
        local=neighbors(shared,y,w)
        values=np.column_stack([*predictors,local])
        assert np.isfinite(values).all() and values.shape==(len(test),10)
        for i,r in zip(test,values):output[str((k,i))]=r.tolist()
        log.append(dict(fold=k,train=len(train),errors=int(y.sum()),hard=len(difficult),fits=runs))
        print(k,len(train),len(difficult),[r[0] for r in runs],flush=True)
    assert len(output)==1301
    store('33-tail',output)
    dump(OUT/'33-training.json',log)
if __name__=='__main__':main()
