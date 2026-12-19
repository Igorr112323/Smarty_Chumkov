"""Fit a clean/local/global classifier, then learn placement on localized positives only."""
import json,gzip
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from tools.cross23_meter import OUT,read,rows,store
from spanver.cross23_cond import compute,matrix
from spanver.claim_policy import overlap

def linear(X,Y,w,C):
    mu=np.average(X,weights=w,axis=0)
    sd=np.maximum(np.sqrt(np.average((X-mu)**2,weights=w,axis=0)),.12)
    Z=np.clip((X-mu)/sd,-4.,4.)
    heads=[LogisticRegression(solver='liblinear',C=C,intercept_scaling=15,random_state=2307,max_iter=180).fit(Z,col,sample_weight=w) for col in Y.T]
    return [sd.tolist(),mu.tolist(),[h.intercept_[0] for h in heads],[h.coef_[0].tolist() for h in heads]]
def main():
    ds=rows();records=[]
    with np.load(OUT/'23-regions.npz') as f:
        ids=f['i'];lr=f['lr'];X=f['X'].astype(float)
    for i,d in enumerate(ds):
        js=np.flatnonzero(ids==i)
        assert len(js)
        z,v=matrix(X[js])
        g=[(s['start'],s['end']) for s in d['spans']]
        n=len(d['model_output']);target=int(bool(g))+int(any(2*(h-l+1)>=n for l,h in g))
        targets=[]
        for edge in lr[js]:
            q=max([overlap(edge,p) for p in g]+[0.])
            targets.append([q>=.5,q>=.80])
        records.append((z,v,target,np.asarray(targets),js))
    split=read(OUT/'22-split.json');pred={}
    for j,train in enumerate([b['train']+b['c'] for b in split]+[list(range(551))]):
        if j<5:assert not set(train)&set(split[j]['t'])
        W=np.stack([records[i][0] for i in train])
        labs=np.array([records[i][2] for i in train])
        prior=linear(W,np.stack([labs>0,labs==1,labs==2],axis=1),np.ones(len(train)),.003)
        clf=ExtraTreesClassifier(n_estimators=84,max_depth=8,min_samples_leaf=7,bootstrap=True,max_features=.15,random_state=2307,n_jobs=1)
        clf.fit(W,labs)
        trees=[]
        for member in clf.estimators_:
            t=member.tree_
            trees.append([[int(t.feature[k]),float(t.threshold[k]),int(t.children_left[k]),int(t.children_right[k])]
                     if t.children_left[k]>=0 else list(t.value[k,0]/t.value[k,0].sum()) for k in range(t.node_count)])
        parts=[];golds=[];weights=[]
        for i in train:
            z,v,target,y,_=records[i]
            if target!=1:continue
            parts.append(v);golds.append(y)
            weights.append(np.where(y[:,0],2./max(1,y[:,0].sum()),1./len(v)**.5))
        rank=linear(np.vstack(parts),np.vstack(golds),np.concatenate(weights),.004)
        model=dict(prior=prior,trees=trees,rank=rank)
        print(j,len(train),np.bincount(labs),len(parts),flush=True)
        if j==5:
            with gzip.GzipFile('tools/cross23_cond.json.gz','wb',mtime=0) as f:f.write(json.dumps(model,separators=(',',':')).encode())
            continue
        for i in split[j]['t']+list(range(551,701)):
            js=records[i][-1]
            pred[str((j,i))]=compute(X[js],lr[js],model)
    store('cond23',pred)
if __name__=='__main__':main()
