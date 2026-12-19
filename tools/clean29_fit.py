"""Out-of-group learning on actual false alarms, excluding the outer target from the teachers."""
import numpy as np
from tools.veto28_fit import load,ridge,rows,read,OUT,store,dump,Path
from tools.shape25_measure import execute as before
from tools.veto28_select import cache
from tools.vote27_fit import grouped
from tools.cross23_meter import assign
from spanver.clean29_policy import profile,response

def head(F,fields,y,ids,w,r):
    X=np.hstack([F[j][ids] for j in fields])
    mu,sd,beta,b=ridge(X,y,w,r)
    return [fields,mu.tolist(),sd.tolist(),beta.tolist(),float(b)]
def teacher(ds,prior):
    alarms=np.zeros((5,len(ds)));hits=np.zeros_like(alarms)
    for tag in ['v','mirror']:
        bags=cache('24-state-'+tag)
        pred=before(ds,bags,prior)
        assert sorted((u,i) for k,i,u,z in bags)==[(u,i) for u in range(5) for i in range(551,701)]
        for (k,i,u,z),pp in zip(bags,pred,strict=True):
            alarms[u,i]+=.5*int(bool(pp))
            hits[u,i]+=.5*int(bool(assign([dict(start=l,end=h) for l,h in pp],ds[i]['spans'])))
    return alarms,hits
def fit(F,y,train,dev,fired,hits):
    actual=[i for i in dev if fired[i]>0]
    w=fired[actual]
    # Infer the probability that series 25 would warn on each allowed training row.
    p=[]
    for fields in ([6],[7,0],[1,2,4]):
        X=np.hstack([F[j] for j in fields])
        mu,sd,beta,b=ridge(X[dev],fired[dev],np.ones(len(dev)),1.15)
        p.append(np.clip((X[train]-mu)/sd,-3.,3.)@beta+b)
    alarm=np.clip(np.mean(p,axis=0),0,1)
    accepted=[i for i,v in zip(train,alarm) if v>=.45]
    model=[head(F,fields,y[actual],actual,w,2.3) for fields in ([6],[7],[0,4,5],[1,2,3])]
    idx=train+actual
    extra=np.r_[.02+alarm**2,1.35*w]
    for fields in ([6],[7],[0,1],[2,4,5],[3]):
        model.append(head(F,fields,y[idx],idx,extra,2.6))
    utility=(y[actual]+2.*hits[actual]/w)/3.
    model.append(head(F,[6,7,4],utility,actual,w,2.3))
    log=dict(actual=len(actual),clean=int(sum(not y[i] for i in actual)),estimated=len(accepted),
             estimated_clean=int(sum(not y[i] for i in accepted)))
    return model,log
def main():
    ds=rows();y=np.array([bool(r['spans']) for r in ds],float)
    prior=read(Path('tools/shape25_lock.json'))['prior']
    extra=list(map(np.stack,zip(*(profile(r['model_output'],r['document_text']) for r in ds))))
    F=load()+extra
    group,sizes,ng=grouped(ds)
    active,hits=teacher(ds,prior)
    records={};audit=[]
    for k,part in enumerate(read(OUT/'22-split.json')):
        train=part['train']+part['c']
        assert not set(train)&set(part['t'])
        for v in range(6):
            dev=[j for j in group if group[j]!=v]
            test=[j for j in group if group[j]==v] if v<5 else part['t']
            assert set(test).isdisjoint(train+dev)
            m,info=fit(F,y,train,dev,active[k],hits[k])
            for i in test:records[str((k,i))]=response([x[i] for x in F],m)
            audit.append(dict(outer=k,validation=v if v<5 else None,train=len(train),extra=len(dev),**info))
        print(k,info,flush=True)
    assert len(records)==1301
    dump(OUT/'29-training.json',dict(groups=ng,sizes=sizes,models=audit))
    store('29-veto',records)
if __name__=='__main__':main()
