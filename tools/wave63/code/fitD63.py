"""Conditional listwise training from open A only, then fixed C-selected localization."""
from common63 import *
import ground63 as base,locate63 as runtime,fitA63 as earlier
from sklearn.ensemble import ExtraTreesRegressor
from scipy.optimize import minimize
from spanver.evaluate import iou
PLAN='ec36d1012eb9943e21d09a9f702a13bf9b250993a482277913fdb3f7b1d151da'
GATES=tuple(i/1000 for i in range(400,851,25))
CUTS=tuple(i/100 for i in range(35,86,5))
MENU=list(itertools.product('DKVP',GATES,'LEJ',CUTS,range(3)))
DIAG=[MENU.index((k,.65,'J',.60,1)) for k in 'DP']
assert len(MENU)==7524
def rank_fit(examples):
    x=np.asarray([f for m,p in examples for f in m],float)
    y=np.asarray([q for m,p in examples for q in p],float)
    mu=x.mean(axis=0)
    std=x.std(axis=0)
    inv=1./np.where(std>1.e-12,std,1.)
    z=np.clip((x-mu)*inv,-4.,4.)
    sizes=np.array([len(m) for m,p in examples])
    offsets=np.r_[0,sizes.cumsum()[:-1]]
    def fn(w):
        raw=z@w
        mx=np.maximum.reduceat(raw,offsets)
        f=np.exp(raw-np.repeat(mx,sizes))
        sums=np.add.reduceat(f,offsets)
        prob=f/np.repeat(sums,sizes)
        loss=(np.log(sums)+mx).sum()-y@raw+6.*(w@w)
        grad=z.T@(prob-y)+12.*w
        return loss,grad
    res=minimize(fn,np.zeros(z.shape[1]),jac=True,method='L-BFGS-B',options=dict(maxiter=250,ftol=1.e-11))
    assert res.success
    export=(mu.tolist(),inv.tolist(),res.x.tolist())
    value=z@res.x
    nr=np.exp(value-np.repeat(np.maximum.reduceat(value,offsets),sizes))
    prob=nr/np.repeat(np.add.reduceat(nr,offsets),sizes)
    replay=np.array([p for m,_ in examples for p in runtime.logits(export,m)])
    err=np.max(np.abs(prob-replay))
    assert err<1.e-11
    return export,dict(num_groups=len(examples),shape=x.shape,iters=res.nit,loss=res.fun,err=float(err),
                        digest=hashlib.sha256(x.tobytes()+y.tobytes()+sizes.tobytes()).hexdigest())
def fit(g,blocks,inputs,order,theta):
    xx=[];yy=[];groups=[]
    misses=0
    for i in order:
        row=g[i]
        for b,design in zip(blocks[i],inputs[i],strict=True):
            (_,ratio),_,_=earlier.labels(b,row)
            if ratio<=0.:continue
            whole=int(ratio>=.90)
            xx.append(design['block'])
            yy.append(whole)
            if whole:continue
            spans=design['spans']
            target=[0]*len(spans)
            for s in row['spans']:
                if s['end']<b['coords'][0][0] or s['start']>b['coords'][-1][1]:continue
                overlaps=[iou(l,r,s['start'],s['end']) for l,r in spans]
                if not overlaps or max(overlaps)==0:
                    misses+=1
                    continue
                k=max(range(len(spans)),key=lambda j:(overlaps[j],spans[j][0]-spans[j][1],-spans[j][0]))
                target[k]+=1
            if sum(target):groups.append((design['candidates'],[v/sum(target) for v in target]))
    x=np.asarray(xx,float)
    y=np.asarray(yy,float)
    linear=earlier.regression(x,y[:,None],np.ones(len(x)),48.)
    et=ExtraTreesRegressor(n_estimators=96,max_depth=5,min_samples_leaf=5,max_features=.35,
                           random_state=6331,n_jobs=1).fit(x,y)
    forest=earlier.export_forest(et)
    check=np.array([base.forest(forest,t)[0] for t in xx])
    err=np.max(abs(check-et.predict(x)))
    assert err<=5.0001e-7
    rank,info=rank_fit(groups)
    model=dict(theta=theta,L=linear,E=forest,rank=rank)
    meta=dict(n_pairs=len(order),index=digest(order),n_positive=len(yy),n_whole=sum(yy),unseen=misses,
              features=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest(),rank=info,
              export_error=float(err),model=digest(model))
    return model,meta
def inputs(g,blocks,theta):
    return [[runtime.design(r['model_output'],b,theta)[0] for b in row] for r,row in zip(g,blocks,strict=True)]
def full(g,old):
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    theta=old['theta']
    return fit(g,blocks,inputs(g,blocks,theta),list(range(len(g))),theta)
def infer(g,blocks,splits,old):
    tables={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    training={}
    for s,part in splits.items():
        for k in range(5):
            a,c,t=role(part,k)
            before=old['training'][s+str(k)]
            assert digest(a)==before['fit_rows']
            theta=before['theta']
            examples=inputs(g,blocks,theta)
            model,rec=fit(g,blocks,examples,a,theta)
            rec['stage_a']=before['sha']
            for side,rows in [('C',c),('T',t)]:
                for i in rows:
                    tables[s][side][i]=[runtime.predict(d,model) for d in examples[i]]
                rec[side]=digest([tables[s][side][i] for i in rows])
            print('D fit',s,k,rec['model'][:16],rec['rank']['num_groups'],now(),flush=True)
            training[s+str(k)]=rec
    return training,tables
def coords(pred,x):return sum((runtime.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,materialize=memo
    empty=encode(())
    if len(pred)==1:
        v=pred[0]
        if v is None:return np.broadcast_to(materialize()[0],(len(MENU),25))
        u,f,whole,choices=v
        a=np.array(u)[:,None]>=np.array(GATES)
        b=np.array(f)[:,None]>=np.array(CUTS)
        options=np.where(b[:,:,None],encode((whole,)),np.array([encode((c,)) for c in choices]))
        ids=np.where(a[:,:,None,None,None],options,empty).reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return materialize()[ids]
def run(keep=False):
    assert PLAN==plan('D')
    stage_start('D',['fitD63.py','locate63.py','fitA63.py','ground63.py','monotone63.py'],MENU,DIAG)
    g,v,t,splits,groups,receipt=source()
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    old=read(RUN/'A/training.json')
    assert old['schemes']==receipt['schemes']
    print('D features',len(blocks),now(),flush=True)
    training,tables=infer(g,blocks,splits,old)
    lock(RUN/'D/training.json',dict(utc=now(),schemes=receipt['schemes'],training=training,
                                   predecessor=sha(RUN/'A/training.json'),signals=digest(tables)))
    if '--signals' in sys.argv:pack(RUN/'D/signals.z',tables)
    arrays={}
    for s,f in splits.items():
        matrix=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            matrix[(f[i]-1)%5]+=row_grid(table(r),tables[s]['C'][i])
        arrays[s]=matrix
    chosen=freeze_grid('D',arrays,MENU,DIAG,keep)
    def predict(s,side,n,x):return coords(tables[s][side][n],x)
    evaluate_fold('D',g,splits,MENU,arrays,predict,chosen)
    print('D complete',now(),flush=True)
if __name__=='__main__':run('--store' in sys.argv)

