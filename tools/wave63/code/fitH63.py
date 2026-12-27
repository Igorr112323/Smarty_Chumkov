"""H, a bounded additive fit on the training documents of each outer split."""
from common63 import *
from continuity63 import source
import ground63 as base,lean63 as lean,density63 as den,resolve63 as res,residual63 as rt
from fitA63 import labels
from scipy.optimize import minimize
from scipy.special import expit
PLAN='1eab7dca904a985125210fc601de6bba2c9176833fa7e01b990e8c58f33e2e68'
GATES=tuple(k/1000 for k in range(400,801,25))
CUTS=(.20,.30,.40,.50,.60)
MENU=list(itertools.product(range(52),GATES,CUTS,range(2)))
DIAG=[MENU.index((0,.575,.50,1)),MENU.index((3,.625,.3,1))]
assert len(MENU)==8840 and len(rt.BRANCH)==52

def prepare(g):
    events=unpack(RUN/'G/events.z')
    reg=read(RUN/'G/training.json')
    assert sha(RUN/'G/training.json')==read(RUN/'G/lock.json')['training']
    assert digest(events)==reg['events'] and len(g)==len(events)
    samples=[]
    for row,ev in zip(g,events):
        a=row['model_output']
        blocks=list(lean.prepare(a,row['document_text']))
        z=res.slices(ev,[b['bounds'] for b,words in blocks])
        samples.append([(a,b,words,local) for (b,words),local in zip(blocks,z,strict=True)])
    return samples

def design(samples,theta):
    return [[rt.representation(*spec,theta)[0] for spec in pair] for pair in samples]
def features(raw):
    vals=[np.asarray(col,dtype=float) for col in zip(*(x[1] for x in raw))]
    lengths=[a.shape[1] for a in vals]
    combined=np.column_stack(vals)
    mu=combined.mean(0)
    sd=combined.std(0)
    inv=1./np.where(sd>1.e-8,sd,1.)
    scale=np.sqrt(np.repeat(lengths,lengths))
    design=np.clip((combined-mu)*inv,-3.,3.)/scale
    return np.column_stack([design,np.ones(len(design))]),mu.tolist(),inv.tolist(),lengths

def fit(g,data,ds,ix,theta):
    raw=[q for i in ix for q in ds[i]]
    x,mu,inv,lens=features(raw)
    center=np.array([p[0][3] for p in raw])
    a,t=np.array([labels(b,g[i])[0] for i in ix for _,b,_,_ in data[i]]).T
    wt=np.array([(len(b['lm'])/40)**.5 for i in ix for _,b,_,_ in data[i]])
    targets=[(a,np.ones(len(t))),(t,wt),(.45*a+.55*t,.5+.5*wt)]
    trained={}
    coef={}
    converged=[]
    for k,(key,task,pen,alpha) in enumerate(rt.BRANCH):
        if not alpha:continue
        group=(key,task,pen)
        if group not in trained:
            y,w=targets[task]
            prior=3.6*(center[:,key]-.66)-.4
            def objective(beta):
                score=prior+x@beta
                loss=w@(np.logaddexp(0.,score)-y*score)+.5*pen*(beta@beta)
                grad=x.T@(w*(expit(score)-y))+pen*beta
                return loss,grad
            result=minimize(objective,np.zeros(x.shape[1]),jac=True,method='L-BFGS-B',
                            options={'maxiter':300,'ftol':1e-13,'gtol':1e-9})
            err=float(np.max(np.abs(result.jac)))
            assert result.success and err<.0002,(result.message,err)
            c=(mu,inv,result.x.tolist(),lens)
            replay=np.asarray([rt.correct(form,c) for _,form in raw])
            wanted=np.clip(x@result.x/3.6,-.3,.3)
            exact=float(abs(wanted-replay).max())
            assert exact<1.e-12
            trained[group]=c
            converged.append(dict(group=group,iters=result.nit,grad=err,max_error=exact,loss=float(result.fun),sha=digest(c)))
        coef[str(k)]=trained[group]
    model=dict(theta=theta,coef=coef)
    return model,dict(n=len(ix),matrix_digest=hashlib.sha256(x.tobytes()+a.tobytes()+t.tobytes()).hexdigest(),
          model=digest(model),theta=digest(theta),fits=converged,train=digest(ix))
def full(g,old):
    data=prepare(g)
    theta=old['theta']
    return fit(g,data,design(data,theta),list(range(len(g))),theta)

def coords(pred,x):return sum((rt.decide(d,x) for d in pred),())
def row_grid(memo,pred):
    encode,materialize=memo
    if len(pred)==1:
        b,m,v,risk=pred[0]
        empty=encode(res.harmonize((),m,0))
        proposals=[]
        for values in v:
            out=[]
            for local in CUTS:
                out.append([encode(res.harmonize(base.offsets(b,x),m,0)) for x in den.options(b,values,local)[:2]])
            proposals.append(out)
        raw=np.asarray(proposals)[[q[0] for q in rt.BRANCH]]
        mask=np.asarray([risk[str(i)] for i in range(len(rt.BRANCH))])[:,None]>=np.asarray(GATES)[None,:]
        keys=np.where(mask[:,:,None,None],raw[:,None,:,:],empty).reshape(-1)
    else:keys=np.asarray([encode(coords(pred,x)) for x in MENU])
    return materialize()[keys]

def run():
    assert PLAN==plan('H')
    stage_start('H',['fitH63.py','residual63.py','resolve63.py','lean63.py','facts63.py','ground63.py',
        'monotone63.py','density63.py','fitA63.py','continuity63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    samples=prepare(g)
    parent=read(RUN/'A/training.json')
    assert parent['schemes']==rec['schemes'] and read(RUN/'A/lock.json')['training']==sha(RUN/'A/training.json')
    training={}
    signals={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            p=parent['training'][s+str(k)]
            assert p['fit_rows']==digest(a)
            theta=p['theta']
            values=design(samples,theta)
            model,receipt=fit(g,samples,values,a,theta)
            receipt.update(upstream=p['sha'])
            for side,rows in [('C',c),('T',t)]:
                for i in rows:signals[s][side][i]=[rt.infer(v,model) for v in values[i]]
                receipt[side]=digest([signals[s][side][i] for i in rows])
            training[s+str(k)]=receipt
            print('H',s,k,'fits',len(receipt['fits']),receipt['model'][:14],now(),flush=True)
    pack(RUN/'H/signals.z',signals)
    lock(RUN/'H/training.json',dict(utc=now(),schemes=rec['schemes'],training=training,signals=digest(signals),
         predecessor=sha(RUN/'A/training.json'),events=sha(RUN/'G/events.z')))
    arrays={}
    for s,f in splits.items():
        grid=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):grid[(f[i]-1)%5]+=row_grid(table(r),signals[s]['C'][i])
        arrays[s]=grid
    chosen=freeze_grid('H',arrays,MENU,DIAG,True)
    result=evaluate_fold('H',g,splits,MENU,arrays,lambda s,side,n,x:coords(signals[s][side][n],x),chosen)
    reference=read(RUN/'G/results.json')['metrics']
    for region,rows in result['metrics'].items():
        assert jbytes(rows[str(DIAG[0])])==jbytes(reference[region]['4527']),region
    print('H complete, reference identical',now(),flush=True)
if __name__=='__main__':run()
