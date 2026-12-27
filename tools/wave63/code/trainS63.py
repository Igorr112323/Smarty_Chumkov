"""Exact likelihoods for two consecutive residual updates of copy attention."""
from common63 import *
from continuity63 import source
import memory63 as rt,ground63 as base,lean63 as lean
from fitA63 import language
from scipy.optimize import minimize
from factory63 import readmodel
PLAN='7d3efd9d6f7e8ed90f39bb3a6ae689914c4b11dbbfac68dde7954a08cc6a93c4'
FOLDER=RUN/'S'/'layers'
def problem(rows,theta):
    mat=np.asarray(rows,dtype=np.float64)
    n=mat[:,:5].copy()
    active=np.column_stack([n>0,np.ones(len(n))])
    values=np.column_stack([mat[:,5:10]/np.maximum(n,1),np.full(len(n),1./65536)])
    z=np.zeros_like(active,dtype=float)
    z[:,:5]=np.array(theta[:5])+np.array(theta[5:10])/(1+n)
    def soft(z):
        val=np.exp(z)*active
        return val/val.sum(1,keepdims=True)
    p0=soft(z)
    def forward(x):
        u,w=x.reshape(2,5,6)
        t=z.copy()
        t[:,:5]+=p0@u.T
        p1=soft(t)
        t[:,:5]+=p1@w.T
        p2=soft(t)
        return p1,p2
    def likelihood(p):
        return (p*values).sum(1,keepdims=True)
    def losses(x):
        return [-np.log(likelihood(p))[:,0] for p in (p0,*forward(x))]
    def obj(x):
        u,w=x.reshape(2,5,6)
        p1,p2=forward(x)
        q1=likelihood(p1);q2=likelihood(p2)
        loss=-.4*np.log(q1).sum()-.6*np.log(q2).sum()+2.*(x@x)
        dz2=.6*p2*(1.-values/q2)
        dw=dz2[:,:5].T@p1
        dp1=dz2[:,:5]@w
        dz1=.4*p1*(1.-values/q1)+dz2+p1*(dp1-(dp1*p1).sum(1,keepdims=True))
        du=dz1[:,:5].T@p0
        grad=np.r_[du.ravel(),dw.ravel()]+4.*x
        return loss,grad
    return obj,losses
def checks():
    pairs=[
        ('Новые ставки отнесли к договорам банка. Условия выполнили.','Банк выполнил условия договора в срок.'),
        ('Начало отчёта. Повтор. Начало отчёта. Конец отчёта.','Повтор. Конец. Начало отчёта.'),
        ('Три окна и три двери.','Три окна, три окна и две двери.'),
        ('Срок прошёл. Срок ответов прошёл.','Срок ответов истёк.')]
    rows=[r for a,d in pairs for b,_ in lean.prepare(a,d) for r in b['lm']]
    rng=np.random.default_rng(63018)
    theta=rng.normal(size=10).tolist()
    x=rng.normal(size=60)*.2
    fn,losses=problem(rows,theta)
    _,gr=fn(x)
    h=1.e-5
    numeric=np.array([(fn(x+i*h)[0]-fn(x-i*h)[0])/(2*h) for i in np.eye(len(x))])
    err=float(np.max(abs(gr-numeric)))
    assert err<1.e-5
    reference=base.channels(rows,theta)
    same=rt.channels(rows,theta+np.zeros((2,5,6)).tolist())
    assert same==reference
    max_probability=0.
    max_score=0.
    for k,target in enumerate(losses(x)):
        q=theta+x.reshape(2,5,6)[:k].tolist()
        vals=rt.channels(rows,q)
        for j,(t,observed) in enumerate(zip(rows,vals,strict=True)):
            _,weights=rt.levels(t,q)
            expanded=[(1.,1./65536,False)]
            for i,n in enumerate(t[:5]):
                if not n:continue
                expanded.extend((weights[i]/n,float(pos<t[i+5]),i<3) for pos in range(n))
            denom=sum(x[0] for x in expanded)
            entropy=sum(-w/denom*math.log(w/denom) for w,v,_ in expanded)/math.log(len(expanded))
            p=sum(w*v for w,v,_ in expanded)
            pred=(entropy,sum(w for w,_,doc in expanded if doc)/denom,t[10],-math.log(p/denom),
                    sum(w*v for w,v,doc in expanded if doc)/p)
            max_score=max(max_score,max(abs(x-y) for x,y in zip(pred,observed,strict=True)))
            max_probability=max(max_probability,float(abs(observed[3]-target[j])))
    assert max_probability<1.e-11 and max_score<1.e-11
    return dict(tokens=len(rows),gradient=err,n_parameters=len(x),expanded=max_score,zero_identical=True,surprise=max_probability)
def train(rows):
    theta,info=language(rows)
    fn,diagnose=problem(rows,theta)
    x=np.zeros(60,dtype=float)
    start=fn(x)[0]
    fit=minimize(fn,x,jac=True,method='L-BFGS-B',options=dict(maxiter=250,ftol=1.e-14,gtol=1.e-8))
    err=float(max(abs(fit.jac)))
    assert fit.success and err<=.005 and fit.fun<=start and np.isfinite(fit.x).all(),(fit.message,err)
    full=theta+fit.x.reshape(2,5,6).tolist()
    nll=[float(a.sum()) for a in diagnose(fit.x)]
    check=[]
    for k in range(3):
        observed=math.fsum(t[3] for t in rt.channels(rows,full[:10+k]))
        check.append(abs(observed-nll[k]))
    assert max(check)<1.e-7
    return dict(theta=full,initial=info,loss=float(fit.fun),steps=int(fit.nit),max_grad=err,nll=nll,
                nll_check=check,parameters=digest(full),n=len(rows))

def load(key):
    r=read(FOLDER/'ready.json')
    p=FOLDER/(key+'.json')
    assert sha(p)==r['proof'][key]
    model=read(p)
    return model
def run():
    assert plan('S')==PLAN
    g,v,t,f,groups,r=source()
    pins={n:sha(CODE/n) for n in ('trainS63.py','memory63.py','common63.py','continuity63.py','fitA63.py',
          'ground63.py','factory63.py','lean63.py')}
    lock(FOLDER/'start.json',dict(utc=now(),plan=PLAN,files=pins,schemes=r['schemes']))
    check=checks()
    lock(FOLDER/'checks.json',check)
    print('S checks',check,flush=True)
    data=[[t for b,_ in lean.prepare(x['model_output'],x['document_text']) for t in b['lm']] for x in g]
    assert sum(map(len,data))==20836
    proof={}
    for key,ix in [(s+str(k),role(h,k)[0]) for s,h in f.items() for k in range(5)]+[('full',list(range(len(g))))]:
        rows=[t for i in ix for t in data[i]]
        p=FOLDER/(key+'.json')
        first=train(rows)
        assert first['theta'][:10]==readmodel('A',key)['theta']
        second=train(rows)
        assert first==second
        rec=dict(first,index=digest(ix),repeat=True,source=sha(FOLDER/'start.json'))
        lock(p,rec)
        if key=='full':
            lock(FOLDER/'repeat.json',rec)
            proof['repeat']=sha(FOLDER/'repeat.json')
        proof[key]=sha(p)
        print('S model',key,first['nll'],first['max_grad'],first['parameters'][:10],now(),flush=True)
    lock(FOLDER/'ready.json',dict(utc=now(),proof=proof,checks=sha(FOLDER/'checks.json'),start=sha(FOLDER/'start.json')))
    print('S weights',sha(FOLDER/'ready.json'),now(),flush=True)
if __name__=='__main__':run()
