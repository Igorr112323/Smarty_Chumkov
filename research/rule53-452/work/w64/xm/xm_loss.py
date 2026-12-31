"""Three corrections to a fixed evidence score. Fit only on the inner hold-out rows."""
import math
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp,expit

PENALTY={'E':42.,'H':55.,'R':55.,'W':32.}

def design(rows,weights):
    a=np.asarray(rows,dtype=float)
    mu=np.average(a,axis=0,weights=weights)
    inv=1./np.maximum(82.,np.sqrt(np.average((a-mu)**2,axis=0,weights=weights)))
    x=np.clip((a-mu)*inv,-3.,3.)
    return np.column_stack((x,np.ones(len(a)))),mu.tolist(),inv.tolist()

def inputs(items,name):
    keep=[t for t in items if name!='W' or t['gold']]
    r=np.array([t['r'] for t in keep])
    n=np.array([t['n'] for t in keep],float)
    m=np.array([t['part'] for t in keep])
    y=np.array([int(bool(t['gold'])) for t in keep],float)
    w=np.array([t['weight'] for t in keep],float)
    assert (w>0.).all() and np.isfinite(w).all()
    x,mu,inv=design([t['x'] for t in keep],w)
    b=np.clip(9.*(r-.7)-.55,-3.,3.)
    original=w.copy()
    if name=='W':
        y=np.array([int(t['wide']) for t in keep],float)
        b=np.zeros(len(y))
    elif name=='R':
        u=np.array([t['frac'] for t in keep],float)
        y=.65*y+.35*u
    elif name=='H':
        hard_fp=(y==0)&(r>=.70)
        hard_fn=(y==1)&(r<.70)
        w=w*np.clip(np.sqrt(n/40.),.6,1.75)*np.where(hard_fp,3.5,np.where(hard_fn,1.75,1.))
        for flag in (y==0,y==1):
            assert flag.any()
            w[flag]*=original[flag].sum()/w[flag].sum()
            assert abs(original[flag].sum()-w[flag].sum())<1.e-10
    assert y.min()<y.max() and 0.<=y.min()<=y.max()<=1.
    return (x,b,y,w,m),mu,inv

def objective(data,name):
    x,b,y,w,m=data
    penalty=PENALTY[name]
    if name=='R':
        A=np.vstack([w*(m==label) for label in np.unique(m)])
        full=w.sum()
        A/=A.sum(1)[:,None]
    def value(t):
        z=x@t+b
        err=np.logaddexp(0.,z)-y*z
        if name=='R':
            logits=4.*(A@err)
            normalizer=logsumexp(logits)
            term=full*.25*(normalizer-math.log(len(logits)))
            factors=full*(np.exp(logits-normalizer)@A)
        else:
            term=w@err
            factors=w
        grad=(factors*(expit(z)-y))@x
        grad[:-1]+=penalty*t[:-1]
        loss=term+penalty*.5*(t[:-1]@t[:-1])
        return loss,grad
    return value

def train(items,kind,replay):
    data,mu,inv=inputs(items,kind)
    x,b,y,w,m=data
    fn=objective(data,kind)
    start=np.zeros(x.shape[1])
    res=minimize(fn,start,jac=True,method='L-BFGS-B',
                 options={'maxiter':500,'ftol':1.e-12,'gtol':1.e-7,'maxls':40})
    initial=fn(start)[0]
    assert res.success and res.fun<=initial and np.isfinite(res.x).all(),str(res.message)
    head=(mu,inv,res.x.tolist())
    samples=[t for t in items if kind!='W' or t['gold']]
    check=np.array([replay(t['x'],head) for t in samples])
    diff=float(abs(x@res.x-check).max())
    assert diff<1.e-10
    return head,dict(n=len(x),width=x.shape[1],initial=float(initial),final=float(res.fun),
        gradient=float(abs(res.jac).max()),iterations=int(res.nit),replay=diff,
        groups=int(len(np.unique(m))),mass=float(w.sum()),penalty=PENALTY[kind])

def histogram(items):
    agg={}
    nlocal=0
    for t in items:
        if not t['gold'] or t['wide']:continue
        nlocal+=1
        left=t['minimum'];n=t['maximum']-left+1
        mass=t['weight']/len(t['gold'])
        for x,y in t['gold']:
            a=(12*(x-left))//n
            b=(12*(y-left+1)+n-1)//n
            if b-a>6:
                a=max(0,min(6,(a+b-6)//2))
                b=a+6
            assert 0<=a<b<=12 and b-a<=6
            agg[a,b]=agg.get((a,b),0.)+mass
    den=math.fsum(agg.values())
    rows=[(a,b,t/den) for (a,b),t in sorted(agg.items())]
    if nlocal:assert abs(math.fsum(j[2] for j in rows)-1.)<1.e-12
    return rows,dict(weight=den,local=nlocal,cells=len(rows))

def corrections(items,replay):
    data={};report={}
    for k in PENALTY:
        data[k],report[k]=train(items,k,replay)
    hist,stats=histogram(items)
    report['positions']=stats
    report['hard_fp']=sum(not bool(t['gold']) and t['r']>=.7 for t in items)
    report['hard_fn']=sum(bool(t['gold']) and t['r']<.7 for t in items)
    full=data.pop('W')
    return dict(heads=data,whole=full,hist=hist),report

def gradient_check():
    rng=np.random.default_rng(6419)
    n=60
    x=rng.standard_normal((n,6));x[:,-1]=1.
    w=rng.random(n)+.2;b=rng.uniform(-1,1,size=n)
    t=rng.standard_normal(x.shape[1])*.15
    y=rng.random(n)
    tests={}
    for key in PENALTY:
        fn=objective((x,b,y,w,np.arange(n)%3),key)
        d=np.eye(len(t))*1.e-5
        ref=[(fn(t+u)[0]-fn(t-u)[0])/(2.e-5) for u in d]
        err=float(abs(fn(t)[1]-np.asarray(ref)).max())
        assert err<1.e-7
        tests[key]=err
    return tests
