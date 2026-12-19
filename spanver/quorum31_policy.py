"""Turn three sets of differently scaled outputs into calibrated, protected lower ranks."""
import numpy as np
def fit(X,y,w):
    mu=np.average(X,0,weights=w)
    sd=np.maximum(.025,np.sqrt(np.average((X-mu)**2,0,weights=w)))
    M=np.clip((X-mu)/sd,-3.,3.)
    bias=np.average(y,weights=w)
    beta=np.linalg.solve(M.T@(w[:,None]*M)+np.eye(M.shape[1])*90.,M.T@(w*(y-bias)))
    return mu,sd,bias,beta
def train(X,hit,dirty,w):
    return (X[hit>0],X,fit(X,.75*hit+.25*dirty,w),fit(X,dirty,w))
def score(x,model):
    P,S,loss,any_error=model
    def predict(m):
        mu,sd,bias,beta=m
        return float(bias+np.clip((x-mu)/sd,-3.,3.)@beta)
    # Keep the lower-tail ranking continuous between empirical steps.
    def percentile(ref):
        count=np.sum(ref<x,axis=0)+.5*np.sum(ref==x,axis=0)
        mu=np.mean(ref,0);std=np.maximum(.02,np.std(ref,0))
        return (count+np.clip(.5+.12*(x-mu)/std,0.,1.))/(len(ref)+1.)
    def summary(v):
        parts=(v[:8],v[8:19],v[19:])
        m=sorted(float(np.median(t)) for t in parts)
        b=sorted(float(np.min(t)) for t in parts)
        return [min(b),b[1],max(b),m[0],m[1],m[2],float(np.mean(np.log(np.maximum(.0001,v))))]
    a=summary(percentile(P));b=summary(percentile(S))
    u=predict(loss);q=predict(any_error)
    return dict(union=a[0],two=a[1],three=a[2],family=a[3],majority=a[4],unanimous=a[5],
       fisher=a[6],alert=b[1],balanced=b[4],protect=max(a[1],b[1]),
       linear=u,clean=q,pooled=.5*a[4]+.25*q+.25*u,agreement=.4*a[1]+.4*b[1]+.2*u)
