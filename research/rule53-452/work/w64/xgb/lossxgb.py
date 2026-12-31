"""Conditional location training. Only the explicitly provided inner subsets."""
import numpy as np
from flow64 import digest
from lossxx import solve

def target(rt,row,rec,stats):
    coords=rec[0]
    lo,hi=coords[0][0],coords[-1][1]
    spans=[(max(lo,s['start']),min(hi,s['end'])) for s in row['spans'] if s['end']>=lo and s['start']<=hi]
    if not spans:return None
    if any(2*(y+1-x)>=hi+1-lo for x,y in spans):
        stats['wide']+=1
        return None
    stats['local']+=1
    ids=rt._narrow(rec)
    targets=[]
    for u,v in spans:
        vals=[]
        for i in ids:
            _,_,x,y=rec[2][i]
            hit=max(0,min(y,v)+1-max(u,x))
            vals.append((hit/(max(y,v)+1-min(x,u)))**4)
        q=np.array(vals,dtype=float)
        if q.sum()==0.:
            stats['missed_spans']+=1
            continue
        targets.append(q/q.sum())
    if not targets:
        stats['missed_rows']+=1
        return None
    return ids,np.mean(targets,axis=0)

def fit(rt,training):
    w=np.asarray([v[1] for v in training])
    n=np.asarray([len(v[0]) for v in training],int)
    assert len(w)>0 and min(w)>0 and min(n)>0
    idx=np.repeat(np.arange(len(training)),n)
    start=np.cumsum(n)-n
    frac=np.repeat(w/n,n)
    x=np.asarray([u for t in training for u in t[0]],float)
    y=np.concatenate([v[2] for v in training])
    assert x.shape==(len(y),28) and np.all(np.isfinite(x)) and np.max(abs(np.add.reduceat(y,start)-1.))<1.e-10
    mean=np.average(x,weights=frac,axis=0)
    scale=1./np.maximum(.08,np.sqrt(np.average((x-mean)**2,weights=frac,axis=0)))
    X=np.clip((x-mean)*scale,-3.,3.)
    def objective(beta):
        z=X@beta
        peak=np.maximum.reduceat(z,start)
        unnorm=np.exp(z-peak[idx])
        norm=np.add.reduceat(unnorm,start)
        loss=np.dot(w,peak+np.log(norm)-np.add.reduceat(y*z,start))+3.*np.dot(beta,beta)
        grad=X.T@(w[idx]*(unnorm/norm[idx]-y))+6.*beta
        return loss,grad
    beta,report=solve(objective,X.shape[1])
    params=(mean.tolist(),scale.tolist(),beta.tolist())
    actual=np.array([rt.xx._dot(row,params) for row in x])
    error=float(np.max(abs(X@beta-actual)))
    assert error<1.e-9
    report.update(rows=len(n),intervals=len(y),dim=int(X.shape[1]),mass=float(w.sum()),ridge=6.,
                  direct_error=error,model=digest(params),design=digest(x.tolist()),targets=digest(y.tolist()))
    return params,report

def train(rt,aux,subset,part,notes):
    training=[];observed=set();inner=[]
    for prev in notes['inner']:
        k=prev['k']
        fit_ids=[i for i in subset if part[i]!=k]
        held=[i for i in subset if part[i]==k]
        assert not set(held)&observed and digest(held)==prev['excluded'] and len(held)==prev['excluded_n']
        assert not set(aux.comp[i] for i in held)&set(aux.comp[i] for i in fit_ids)
        assert not set().union(*(aux.keys[i] for i in held))&set().union(*(aux.keys[i] for i in fit_ids))
        observed.update(held)
        (rank0,rank),proof=aux.ranks(fit_ids)
        assert digest(proof)==digest(prev['rank'])
        stats=dict(wide=0,local=0,missed_spans=0,missed_rows=0)
        kept=[]
        for i in held:
            rec=aux.prep[i][2][0]
            yy=target(rt,aux.g[i],rec,stats)
            if yy is None:continue
            idx,y=yy
            x=rt.local_rows(rec,idx,rt.xx.design(rec,rank))
            training.append((x,aux.weights[i],y))
            kept.append(i)
        assert len(kept)==stats['local']-stats['missed_rows']
        inner.append(dict(excluded=digest(held),k=k,rank=digest(rank),fit=digest(fit_ids),
                    rank_proof=digest(proof),intersection=0,kept=digest(kept),**stats))
    assert observed==set(subset)
    model,report=fit(rt,training)
    return model,dict(inner=inner,fit=report,source='open core only, no additional v26 labels or estimates')
