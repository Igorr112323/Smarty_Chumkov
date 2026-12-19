"""Train separate answer vetos with nested out-of-sample mining inside each outer train."""
from tools.steady24_fit import OUT,read,rows,store
from tools.pivot_prepare import dump
from spanver.v7_inputs import components
from spanver.veto28_policy import classify
from sklearn.ensemble import ExtraTreesRegressor
import numpy as np,json,gzip
from pathlib import Path

def load():
    with np.load(OUT/'28-features.npz',allow_pickle=False) as f:
        F=[f[k].astype(float) for k in f]
    F.append(np.load(OUT/'28-mask.npy',allow_pickle=False).astype('f4').astype(float))
    return F

def ridge(X,target,w,reg):
    mu=np.average(X,0,weights=w)
    sd=np.maximum(.035,np.sqrt(np.average((X-mu)**2,0,weights=w)))
    v=np.clip((X-mu)/sd,-3.,3.)
    bias=np.average(target,weights=w)
    dual=np.linalg.solve(v@v.T+reg*v.shape[1]*np.diag(1/w),target-bias)
    beta=v.T@dual
    return mu,sd,beta,bias

def inner_mine(F,y,groups,test):
    """Proxy calls from models trained on three blocks. Other outer OOF calls are contaminated."""
    prob={}
    for k,held in enumerate(groups):
        if k==test:continue
        train=[i for j,b in enumerate(groups) if j not in (k,test) for i in b]
        assert (test is None or set(train+held).isdisjoint(groups[test])) and set(train).isdisjoint(held)
        est=[]
        for fields in ([0,1],[2,4],[3]):
            X=np.hstack([F[j] for j in fields])
            mu,sd,beta,bias=ridge(X[train],y[train],np.ones(len(train)),1.6)
            est.append(np.clip((X[held]-mu)/sd,-3.,3.)@beta+bias)
        prob.update(zip(held,np.mean(est,axis=0)))
    return prob

def fit(F,y,ids,hard,method):
    w=np.ones(len(ids))
    if method!='plain':
        w=np.asarray([2.4 if not y[i] and i in hard else 1. for i in ids],float)
    spec=[[0,1],[2],[3],[4],[0,1,2,4]]
    if method=='mask':spec+=[[5],[4,5]]
    heads=[]
    for columns in spec:
        X=np.hstack([F[j][ids] for j in columns])
        mu,sd,beta,bias=ridge(X,y[ids],w,1.75)
        heads.append([columns,mu.tolist(),sd.tolist(),beta.tolist(),float(bias)])
    cols=[0,1,2,4]+([5] if method=='mask' else [])
    X=np.hstack([F[j][ids] for j in cols])
    forest=ExtraTreesRegressor(n_estimators=160,min_samples_leaf=5,max_depth=11,max_features=.075,
          random_state=28017,n_jobs=1)
    forest.fit(X,y[ids],sample_weight=w)
    trees=[]
    for est in forest.estimators_:
        t=est.tree_
        trees.append([[int(t.feature[j]),float(t.threshold[j]),int(t.children_left[j]),int(t.children_right[j])]
                     if t.children_left[j]>=0 else float(t.value[j,0,0]) for j in range(t.node_count)])
    return dict(linear=heads,tree_columns=cols,trees=trees)

def main():
    ds=rows()[:551];y=np.asarray([bool(r['spans']) for r in ds],float)
    F=load()
    groups=[b['t'] for b in read(OUT/'22-split.json')]
    assert sorted(sum(groups,[]))==list(range(551))
    assert all(any(set(g)<=set(b) for b in groups) for g in components(ds))
    scores={};audit=[]
    for k,out in enumerate(groups):
        valid=list(range(551,701))
        train=[i for j,b in enumerate(groups) if j!=k for i in b]
        proxy=inner_mine(F,y,groups,k)
        assert sorted(proxy)==sorted(train)
        # 0.35 is a fixed risk threshold, never an outer-fold quantile.
        hard={i for i,p in proxy.items() if not y[i] and p>=.35}
        assert not hard.intersection(out) and set(train).isdisjoint(out)
        audit.append(dict(fold=k,train=len(train),positive=int(y[train].sum()),hard=len(hard),
                          inner_sizes=[len(train)-len(b) for j,b in enumerate(groups) if j!=k],
                          hard_train_only=sorted(hard)))
        for method in ['plain','hard','mask']:
            model=fit(F,y,train,hard,method)
            for i in out+valid:
                scores.setdefault(str((k,i)),{})[method]=classify([v[i] for v in F],model)
        print(k,len(train),len(hard),len(scores),flush=True)
    assert len(scores)==1301
    dump(OUT/'28-mining.json',audit)
    store('28-veto',scores)
if __name__=='__main__':main()
