"""XGF training: ordered annotation projection and exact set likelihood."""
import numpy as np
import math,itertools
from flow64 import digest
from lossxx import solve

def projection(row,rec,layout,stats):
    m,edges=layout[:2]
    lo,hi=rec[0][0][0],rec[0][-1][1]
    spans=sorted((max(lo,s['start']),min(hi,s['end'])) for s in row['spans'] if s['end']>=lo and s['start']<=hi)
    count=len(row['spans'])
    stats['positive']+=1
    stats['annotations']+=count
    if count>1:stats['multi']+=1
    v=np.zeros(len(edges))
    if len(spans)==count==1 and spans[0][1]-spans[0][0]>=hi-lo-2:
        v[m*(m-1)//2]=1.
        stats['whole']+=1;stats['all_mapped']+=1
        return v
    possible=[]
    for x,y in spans:
        links=[]
        for j,(u,b,_,_,l,h) in enumerate(edges):
            common=min(h,y)+1-max(l,x)
            if common>0:
                fraction=common/(max(h,y)+1-min(l,x))
                links.append((j,u,b,fraction**6))
        possible.append(links)
    path=[]
    for k in range(min(m,len(spans)),0,-1):
        mass=0.
        for subset in itertools.combinations(possible,k):
            def walk(i,start,weight):
                nonlocal mass
                if i==k:
                    mass+=weight
                    for j in path:v[j]+=weight
                    return
                for index,left,right,mult in subset[i]:
                    if left>=start and m-right>=k-i-1:
                        path.append(index)
                        walk(i+1,right,weight*mult)
                        path.pop()
            walk(0,0,1.)
        if mass>0.:
            v/=mass
            assert abs(v.sum()-k)<1.e-8 and min(v)>=0 and max(v)<=1.+1.e-8
            stats['all_mapped' if k==count else 'partial']+=1
            stats['unmapped']+=count-k
            return v
    stats['unmapped']+=count
    stats['missed_rows']+=1
    return None

def batch(m,logits,whole,prior):
    """Log-semiring forward recurrence and adjoint of its normalized final node."""
    n=len(whole);rows=np.arange(n)
    a=m*(m+1)//2
    assert logits.shape==(n,a)
    z=logits.copy()
    z[rows,whole]=-np.inf
    f=np.full((n,m+1,m+1),-np.inf)
    f[:,:,0]=0.
    for j in range(1,m+1):
        offset=j*(j-1)//2
        scores=f[:,:j,:m]+z[:,offset:offset+j,None]
        f[:,j,1:]=np.logaddexp(f[:,j-1,1:],np.logaddexp.reduce(scores,axis=1))
    last=np.column_stack((logits[rows,whole],f[:,m,1:]+prior))
    peak=last.max(axis=1)
    mass=np.exp(last-peak[:,None])
    norm=mass.sum(axis=1)
    p=mass/norm[:,None]
    adj=np.zeros_like(f)
    adj[:,m,1:]=p[:,1:]
    mu=np.zeros_like(z)
    mu[rows,whole]=p[:,0]
    for j in range(m,0,-1):
        offset=j*(j-1)//2
        value=f[:,j,1:]
        node=np.where(np.isfinite(value),value,0.)
        skip=adj[:,j,1:]*np.exp(f[:,j-1,1:]-node)
        transition=adj[:,j,None,1:]*np.exp(f[:,:j,:m]+z[:,offset:offset+j,None]-node[:,None,:])
        adj[:,j-1,0]+=adj[:,j,0]
        adj[:,j-1,1:]+=skip
        adj[:,:j,:m]+=transition
        mu[:,offset:offset+j]+=transition.sum(axis=2)
    assert max(abs(adj[:,0,0]+p[:,0]-1.))<1.e-8
    assert np.max(abs(mu.sum(axis=1)-(p[:,0]+p[:,1:]@np.arange(1,m+1))))<1.e-8
    return peak+np.log(norm),mu,p

def fit(rt,training):
    n=len(training)
    sizes=np.asarray([row[0] for row in training],int)
    w=np.asarray([row[2] for row in training],float)
    count=sizes*(sizes+1)//2
    whole=sizes*(sizes-1)//2
    m=int(max(sizes));a=m*(m+1)//2
    assert 1<=m<=10 and n>0 and min(w)>0
    prior=np.full((n,m),-np.inf)
    x=np.zeros((n,a,42))
    y=np.zeros((n,a))
    valid=np.arange(a)[None,:]<count[:,None]
    frac=np.zeros((n,a))
    for i,(length,values,weight,gold) in enumerate(training):
        q=int(length);end=count[i]
        prior[i,:q]=[rt.prior(q,k) for k in range(1,q+1)]
        x[i,:end]=values
        y[i,:end]=gold
        frac[i,:end]=.5*weight/max(1,end-1)
        frac[i,whole[i]]=weight*(.5 if end>1 else 1.)
    assert np.isfinite(x).all() and np.max(abs(w-frac.sum(axis=1)))<1.e-10
    assert min(y.sum(axis=1))>=1.-1.e-8 and np.max(y.sum(axis=1)-sizes)<=1.e-8
    mu=np.average(x[valid],axis=0,weights=frac[valid])
    inv=1./np.maximum(.08,np.sqrt(np.average((x[valid]-mu)**2,axis=0,weights=frac[valid])))
    mu[[0,28]]=0.;inv[[0,28]]=1.
    X=np.clip((x-mu)*inv,-3.,3.)
    X[~valid]=0.
    flat=X.reshape(-1,42)
    def estimates(v):
        raw=(flat@v).reshape(n,a)
        z=np.where(valid,raw,-np.inf)
        norm,p,pk=batch(m,z,whole,prior)
        return raw,norm,p,pk
    models=[];checks=[]
    for ridge in rt.RIDGE:
        def objective(v):
            raw,norm,p,pk=estimates(v)
            loss=w@(norm-(raw*y).sum(axis=1))+.5*ridge*(v@v)
            grad=flat.T@((p-y)*w[:,None]).ravel()+ridge*v
            return loss,grad
        beta,proof=solve(objective,42)
        params=(mu.tolist(),inv.tolist(),beta.tolist())
        raw,norm,p,pk=estimates(beta)
        err=0.;zerr=0.;merr=0.
        for i,(q,values,_,target) in enumerate(training):
            direct=[rt.xx._dot(row,params) for row in values]
            dist,logden,pc=rt.posterior(q,direct,rt.forward(q,direct),0.,0.)
            err=max(err,float(np.max(abs(raw[i,:count[i]]-direct))))
            zerr=max(zerr,abs(logden-float(norm[i])))
            merr=max(merr,float(np.max(abs(p[i,:count[i]]-dist))),float(np.max(abs(pk[i,:q+1]-pc))))
        assert max(err,zerr,merr)<1.e-8
        proof.update(ridge=ridge,check=err,norm_check=zerr,marginal_check=merr,model=digest(params))
        models.append(params);checks.append(proof)
    return models,dict(details=checks,rows=n,dim=42,intervals=int(count.sum()),positive_mass=float(w.sum()),
                expected_marks=float(y.sum()),target=digest(y.tolist()),features=digest(x[valid].tolist()),
                max_parts=m,coefficients=digest(models))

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
        stats=dict(positive=0,annotations=0,all_mapped=0,partial=0,unmapped=0,missed_rows=0,whole=0,multi=0)
        kept=[]
        for i in held:
            row=aux.g[i]
            if not row['spans']:continue
            rec=aux.prep[i][2][0]
            pair,events=aux.prep[i][0][0]
            layout=rt._layout(row['model_output'],pair,rec)
            target=projection(row,rec,layout,stats)
            if target is None:continue
            x=rt.features(rec,layout,rank,pair,events)
            training.append((layout[0],x,aux.weights[i],target))
            kept.append(i)
        assert len(kept)==stats['positive']-stats['missed_rows']==stats['all_mapped']+stats['partial']
        inner.append(dict(excluded=digest(held),k=k,rank=digest(rank),fit=digest(fit_ids),
                    rank_proof=digest(proof),intersection=0,kept=digest(kept),**stats))
    assert observed==set(subset)
    models,report=fit(rt,training)
    return models,dict(inner=inner,fit=report,source='open core only, v26 presence confined to XX contrasts')
