"""Train local corrections from A using the held-out inner XM signal only."""
import math
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

PENALTY=dict(L=30.,K=32.,T=30.,B=24.)

def design(rows,weights):
    x=np.asarray(rows,dtype=float)
    mu=np.average(x,axis=0,weights=weights)
    inv=1./np.maximum(82.,np.sqrt(np.average((x-mu)**2,axis=0,weights=weights)))
    return np.clip((x-mu)*inv,-3.,3.),mu.tolist(),inv.tolist()

def setup(items,name):
    keep=[t for t in items if t['obs'] is not None and (name!='B' or t['gold'])]
    y=np.asarray([float(t['wide'] if name=='B' else bool(t['gold'])) for t in keep])
    if len(np.unique(y))<2:return None
    w=np.asarray([t['weight'] for t in keep],dtype=float)
    n=np.asarray([t['n'] for t in keep],dtype=float)
    r=np.asarray([t['r'] for t in keep])
    x,mu,inv=design([t['obs'][0] for t in keep],w)
    assert (w>0.).all() and np.isfinite(x).all()
    group=np.asarray([t['obs'][1] for t in keep])
    b=np.clip(9.*(r-.7)-.55,-3.,3.)
    original=w.copy()
    unpaired=x.copy()
    if name=='K':
        rx=[];rb=[];rw=[]
        for key in range(4):
            pos=np.flatnonzero((group==key)&(y>0.))
            neg=np.flatnonzero((group==key)&(y==0.))
            if not len(pos) or not len(neg):continue
            ii=np.repeat(pos,len(neg));jj=np.tile(neg,len(pos))
            rx.append(x[ii]-x[jj]);rb.append(b[ii]-b[jj])
            w0=w[ii]*w[jj]
            rw.append(w0*w[group==key].sum()/w0.sum())
        if not rw:return None
        x=np.concatenate(rx);w=np.concatenate(rw);b=np.concatenate(rb)
        y=np.ones(len(w))
    else:
        x=np.column_stack((x,np.ones(len(x))))
        if name=='T':
            y=.5*y+.5*np.array([t['frac'] for t in keep])
            w*=np.clip(np.sqrt(n/40.),.5,2.)
            w*=original.sum()/w.sum()
        if name=='B':b=np.zeros(len(y))
    assert len(x)==len(y)==len(w)==len(b)
    return dict(x=x,y=y,w=w,b=b,width=unpaired.shape[1],source=keep,
                unpaired=unpaired,mu=mu,inv=inv,classes=np.bincount(group,minlength=4).tolist())

def objective(stage,name):
    x,b,y,w,dim=(stage[k] for k in ('x','b','y','w','width'))
    penalty=PENALTY[name]
    def fn(t):
        z=x@t+b
        loss=w@(np.logaddexp(0.,z)-y*z)+(.5*penalty)*(t[:dim]@t[:dim])
        grad=(w*(expit(z)-y))@x
        grad[:dim]+=penalty*t[:dim]
        return loss,grad
    return fn

def solve(items,kind,replay):
    stage=setup(items,kind)
    if stage is None:return None,dict(absent=True)
    x=stage['x']
    fn=objective(stage,kind)
    start=np.zeros(x.shape[1])
    res=minimize(fn,start,jac=True,method='L-BFGS-B',
                 options={'maxiter':500,'ftol':1.e-12,'gtol':1.e-7,'maxls':40})
    initial=fn(start)[0]
    assert res.success and res.fun<=initial and np.isfinite(res.x).all(),str(res.message)
    params=res.x.tolist()+([0.] if kind=='K' else [])
    head=stage['mu'],stage['inv'],params
    ref=stage['unpaired']@np.array(params[:-1])+params[-1]
    actual=np.array([replay(t['obs'][0],head) for t in stage['source']])
    err=float(abs(ref-actual).max())
    assert err<1.e-10
    return head,dict(rows=len(actual),n=len(x),width=x.shape[1],mass=float(stage['w'].sum()),
            classes=stage['classes'],penalty=PENALTY[kind],initial=float(initial),final=float(res.fun),
            grad=float(abs(res.jac).max()),iterations=int(res.nit),replay=err)

def fit_evidence(items,replay):
    heads={};measure={}
    for name in PENALTY:
        head,measure[name]=solve(items,name,replay)
        if head is not None:heads[name]=head
    return heads,measure

def test_gradients():
    rng=np.random.default_rng(64015)
    records=[]
    for i in range(80):
        values=rng.standard_normal(6).tolist()
        records.append(dict(obs=([round(v*4096.) for v in values],i%4,.04),weight=.5 if i%7==0 else 1.,
             n=4+i,r=float(.55+.4*rng.random()),gold=(i//4)%2==1,wide=(i//8)%2==1,frac=float(rng.random())))
    errors={}
    for name in PENALTY:
        stage=setup(records,name)
        loss=objective(stage,name)
        t=rng.standard_normal(stage['x'].shape[1])*.1
        eps=1e-5
        fn=np.array([(loss(t+d)[0]-loss(t-d)[0])/(2*eps) for d in np.eye(len(t))*eps])
        err=float(np.max(abs(fn-loss(t)[1])))
        assert err<1e-7
        errors[name]=err
    return errors
