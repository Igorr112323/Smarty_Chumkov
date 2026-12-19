"""Out-of-fold answer, extent and token classifiers on frozen attention features."""
from tools.steady24_fit import OUT,read_features,rows,read,store,logistic
from spanver.v7_inputs import components
from sklearn.ensemble import ExtraTreesRegressor
from scipy.special import expit
import numpy as np

def profiles(rec):
    _,x,d=rec
    x=x.astype(float);d=d.astype(float)
    # 4 layers of 8 distances and 4 blocks of 12 attention heads each.
    heads=x[:,2:].reshape(len(x),4,56)
    def stats(t):
        t=t.reshape(len(x),-1)
        return np.concatenate((t.mean(0),t.std(0),t.min(0),t.max(0),t[:4].mean(0),t[-4:].mean(0)))
    return (stats(heads[:,:,8:]),stats(heads[:,:,:8]),d[:3072],d[3072:6144],
            np.r_[d[-6:],d[-6:-3]-d[-3:],np.log1p(len(x)),x[:,0].mean(),x[:,0].min()])

def machine(X,y,w,V):
    mu=np.average(X,0,weights=w)
    sd=np.maximum(.01,np.average((X-mu)**2,0,weights=w)**.5)
    a=np.clip((X-mu)/sd,-3,3);b=np.clip((V-mu)/sd,-3,3)
    bias=np.average(y,0,weights=w)
    mat=a@a.T/a.shape[1]
    proj=b@a.T/a.shape[1]
    kernel=np.exp(-np.maximum(0,np.diag(mat)[None,:]+(b*b).mean(1)[:,None]-2*proj)/2)
    radial=np.exp(-np.maximum(0,np.diag(mat)[None,:]+np.diag(mat)[:,None]-2*mat)/2)
    r=bias+(.6*proj+.4*kernel)@np.linalg.solve(.6*mat+.4*radial+1.25*np.diag(1/w),y-bias)
    return np.clip(r,0.,1.)

def truth(record,lr):
    marks=np.zeros(len(lr),float)
    for s in record['spans']:
        marks[(lr[:,0]<=s['end'])&(lr[:,1]>s['start'])]=1
    return marks

def token_model(ds,rec,ids,weights):
    xs=[];labels=[];ws=[]
    for i,w in zip(ids,weights,strict=True):
        lr,x,_=rec[i];m=truth(ds[i],lr)
        xs.append(x.astype(float));labels.extend(m)
        ws.extend([w*32/len(x)]*len(x))
    return logistic(np.vstack(xs),np.asarray(labels)[:,None],np.asarray(ws),900.)

def main():
    ds=rows()
    rec=list(read_features('32-probe.npz'))
    assert len(ds)==len(rec)==701
    groups=[f['t'] for f in read(OUT/'22-split.json')]
    assert sorted(sum(groups,[]))==list(range(551))
    assert all(any(set(g)<=set(b) for b in groups) for g in components(ds[:551]))
    mining=read(OUT/'28-mining.json')
    packs=[np.stack(c) for c in zip(*(profiles(r) for r in rec))]
    out={}
    for k,block in enumerate(groups):
        train=[i for j,b in enumerate(groups) if j!=k for i in b]
        pred=block+list(range(551,701));hard=set(mining[k]['hard_train_only'])
        assert hard<=set(train) and not set(train)&set(pred)
        assert not any(ds[i]['spans'] for i in hard)
        w=np.asarray([2.4 if i in hard else 1. for i in train])
        Y=np.asarray([[float(bool(ds[i]['spans'])),truth(ds[i],rec[i][0]).mean()] for i in train])
        raw=[machine(x[train],Y,np.ones(len(train)),x[pred]) for x in packs]
        full=np.hstack(packs)
        weighted=machine(full[train],Y,w,full[pred])
        tree=ExtraTreesRegressor(n_estimators=200,min_samples_leaf=5,max_depth=12,max_features=.055,
                                 random_state=32071,n_jobs=1)
        tree.fit(full[train],Y,sample_weight=w)
        prob=tree.predict(full[pred])
        mu,sd,beta,bias=map(np.asarray,token_model(ds,rec,train,w))
        for j,i in enumerate(pred):
            lr,x,_=rec[i]
            tok=expit(np.clip((x-mu)/sd,-4,4)@beta+bias).ravel()
            assert np.isfinite(tok).all()
            values=np.stack([s[j] for s in raw]+[weighted[j],prob[j]])
            out[str((k,i))]=[values.tolist(),lr.tolist(),tok.round(7).tolist()]
        print(k,len(train),len(hard),len(out),flush=True)
    assert len(out)==1301
    store('32-probe',out)
if __name__=='__main__':main()
