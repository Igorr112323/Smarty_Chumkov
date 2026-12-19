"""Distinct probabilities for no error, a localized error, and a broad error."""
import numpy as np
def matrix(X):
    frac=X[:,2]
    idx=int(frac.argmax())
    sub=(frac<.5)
    if not np.any(sub):sub=np.ones(len(X),bool)
    z=X[sub]
    summary=np.r_[X[idx],z.mean(axis=0),z.max(axis=0)-z.min(axis=0)]
    return summary,np.column_stack((X,X-X[idx],X-z.mean(axis=0)))
def apply(x,head):
    scale,mu,b,w=head
    z=np.clip((x-mu)/scale,-4,4)@np.asarray(w).T+b
    return 1/(1+np.exp(-np.clip(z,-30,30)))
def probability(row,trees):
    out=[]
    for t in trees:
        ix=0
        while len(t[ix])==4:
            k,a,l,r=t[ix];ix=l if row[k]<=a else r
        out.append(t[ix])
    return list(np.mean(out,axis=0))
def compute(X,lr,model):
    summary,v=matrix(X)
    parents=apply(summary,model['prior'])
    vote=probability(summary,model['trees'])
    score=apply(v,model['rank'])
    return [list(parents),list(vote),[[list(map(int,r)),list(a)] for r,a in zip(lr,score)]]
