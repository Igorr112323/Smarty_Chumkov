"""Pure NumPy training, masked convolution and independently checked derivatives."""
import math,hashlib,json
import numpy as np
from scipy.special import expit
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def initial(neigh):
    rng=np.random.default_rng(641043)
    return [rng.standard_normal((a,b))/math.sqrt(a) for a,b in ((24,6),(19 if neigh else 7,6),(7,1),(13,3))]
def dataset(rows):
    x,yt,events,w,g=zip(*rows,strict=True)
    sizes=np.asarray([len(xx) for xx in x],dtype=np.int64)
    assert all(len(a)==len(b)>0 for a,b in zip(x,yt,strict=True))
    ids=np.repeat(np.arange(len(rows)),sizes)
    start=np.cumsum(sizes)-sizes
    last=start+sizes-1
    w=np.asarray(w,dtype=float);w=w/w.sum()
    token=.6*(w/sizes)[ids]
    resp=w[:,None]/3.
    vals=np.asarray(events,dtype=float)
    assert vals.shape==(len(rows),3)
    assert np.all((vals>=0)&(vals<=1)) and np.all(vals[:,2]<=vals[:,0])
    labels=np.concatenate(yt).astype(float)
    assert np.all((labels==1)|(labels==0))
    assert np.max(np.abs(np.add.reduceat(labels,start)/sizes-vals[:,1]))<1.e-10
    priors=np.clip(9.*(np.asarray(g)[:,None]-.7)-[.55,.55,1.],-3.,3.)
    data=np.concatenate(x).astype(float)/4096.
    assert data.shape==(len(ids),24) and np.all(data[:,0]==1.)
    return data,ids,start,last,sizes,labels,vals,token,resp,priors

def evaluate(pre,m,trace=False):
    x,ids,start,last,n,tl,rl,tw,rw,b=pre
    w,h,l,p=m
    v=np.tanh(x@w)
    conv=h.shape[0]==19
    z=np.ones((len(ids),len(h)),dtype=float)
    if conv:
        z[1:,1:7]=v[:-1]
        z[start,1:7]=0.
        z[:,7:13]=v
        z[:-1,13:]=v[1:]
        z[last,13:]=0.
    else:z[:,1:]=v
    u=np.tanh(z@h)
    local=np.ones((len(ids),7));local[:,1:]=u
    ev=np.exp(2.*u)
    norm=np.add.reduceat(ev,start,axis=0)
    global_x=np.ones((len(n),13))
    global_x[:,1:7]=np.add.reduceat(u,start,axis=0)/n[:,None]
    global_x[:,7:]=.5*np.log(norm/n[:,None])
    a=(local@l).ravel()
    y=global_x@p
    if trace:return a,y
    y+=b
    loss=tw@(np.logaddexp(a,0.)-a*tl)+np.sum(rw*(np.logaddexp(y,0.)-y*rl))
    loss+=.0015*sum(float(np.sum(r*r)) for r in m)
    da=tw*(expit(a)-tl)
    dy=rw*(expit(y)-rl)
    dl=local.T@da[:,None]
    dp=global_x.T@dy
    dpool=dy@p.T
    du=da[:,None]*l[1:,0]+(dpool[:,1:7]/n[:,None])[ids]
    du+=ev*(dpool[:,7:]/norm)[ids]
    du*=1.-u*u
    dh=z.T@du
    dz=du@h.T
    if conv:
        dz[start,1:7]=0.
        dz[last,13:]=0.
        dv=dz[:,7:13].copy()
        dv[:-1]+=dz[1:,1:7]
        dv[1:]+=dz[:-1,13:]
    else:dv=dz[:,1:]
    dv*=1.-v*v
    dw=x.T@dv
    return float(loss),[a+.003*t for a,t in zip((dw,dh,dl,dp),m,strict=True)]
def quantize(m):
    return [np.rint(t.T*4096.).astype(np.int64).tolist() for t in m]
def verify(rows,head,rt):
    m=[np.asarray(t,dtype=float).T/4096. for t in head]
    a,y=evaluate(dataset(rows),m,True)
    p=0;errors=0;maxerr=0.
    for r,row in enumerate(rows):
        x=row[0]
        pooled,local=rt.apply_head(x,head)
        calc=list(pooled)+list(local)
        exact=y[r].tolist()+a[p:p+len(x)].tolist()
        for u,v in zip(calc,exact,strict=True):
            maxerr=max(maxerr,abs(u-v*4096.))
            errors+=int(u!=round(v*4096.))
        p+=len(x)
    assert p==len(a) and errors==0,(errors,maxerr)
    return dict(tokens=p,blocks=len(rows),compared=p+3*len(rows),difference=errors,worst_grid_distance=maxerr)
def fit(rows,rt):
    data=dataset(rows)
    weights=[];log=[]
    for neigh in (False,True):
        model=initial(neigh)
        first=evaluate(data,model)[0]
        means=[np.zeros_like(x) for x in model]
        vars=[np.zeros_like(x) for x in model]
        for i in range(1,101):
            v,grad=evaluate(data,model)
            assert math.isfinite(v)
            for t,g,m,s in zip(model,grad,means,vars,strict=True):
                m*=.9;m+=.1*g
                s*=.999;s+=.001*g*g
                t-=.025*(m/(1.-.9**i))/(np.sqrt(s/(1.-.999**i))+1.e-8)
            if i not in (40,100):continue
            loss,dv=evaluate(data,model)
            assert math.isfinite(loss) and all(np.isfinite(x).all() for x in model+dv)
            pack=quantize(model)
            proof=verify(rows,pack,rt)
            weights.append(pack)
            log.append(dict(neighbors=neigh,steps=i,initial=first,final=loss,maxgrad=max(float(np.max(abs(x))) for x in dv),
                    count=sum(t.size for t in model),verified=proof,sha=digest(pack)))
    return weights,log

def synthetic(rt):
    rng=np.random.default_rng(9891)
    rows=[]
    for i,n in enumerate([1,7,2,20,3,11,1,8]):
        x=rng.integers(-4096,4097,(n,24));x[:,0]=4096
        y=rng.integers(0,2,n)
        e=int(y.any())
        rows.append((x.tolist(),y.tolist(),(e,float(y.mean()),e*(i%2)),i+1.,.35+.05*i))
    pre=dataset(rows)
    for use in (False,True):
        m=initial(use);val,analytic=evaluate(pre,m)
        worst=0.;tally=0
        for h,grad in zip(m,analytic,strict=True):
            for key in np.linspace(0,h.size-1,7,dtype=int):
                save=h.flat[key]
                h.flat[key]=save+1.e-5;pos=evaluate(pre,m)[0]
                h.flat[key]=save-1.e-5;neg=evaluate(pre,m)[0]
                h.flat[key]=save
                err=abs((pos-neg)/2.e-5-grad.flat[key])
                worst=max(worst,float(err));tally+=1
        assert worst<=2.e-7 and tally>=24
        t,r=evaluate(pre,m,True);seen=0
        for i,row in enumerate(rows):
            sub=dataset([row])
            ti,ri=evaluate(sub,m,True)
            assert np.allclose(ti,t[seen:seen+len(ti)],atol=1.e-13,rtol=0.)
            assert np.allclose(ri[0],r[i],atol=1.e-13,rtol=0.)
            seen+=len(ti)
        assert seen==len(t)
        print('Finite differences',use,tally,worst,'blocks',len(rows),flush=True)
    fitted,proof=fit(rows,rt)
    again,p2=fit(rows,rt)
    assert fitted==again and proof==p2
    return fitted
