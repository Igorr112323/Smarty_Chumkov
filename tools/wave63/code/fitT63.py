"""Relative ranking within and between responses, with an independent A for every training."""
from common63 import *
from continuity63 import source
from fitS63 import prepare
from fitA63 import labels
from factory63 import readmodel
from scipy.optimize import minimize
from scipy.special import expit
import ground63 as base,resolve63 as res,reach63 as reach,contrast63 as rt
PLAN='7c3bce530f127cee9a7869c6d76e74b2aee7a423b0403c87c17afe3c7a865d45'
STAGE='T'
MIX=(.25,.50,1.)
ADJ=(0,-1,1)
GATES=tuple(x/1000 for x in range(500,751,25))
CUTS=(.25,.35,.45,.55)
FORMS=(0,1,3)
MENU=list(itertools.product(range(3),range(3),MIX,ADJ,GATES,CUTS,FORMS))
DIAG=[MENU.index((i,1,.5,0,.65,.35,0)) for i in range(3)]
assert len(MENU)==10692
FOLDER=RUN/STAGE/'models'
def load(key):
    p=FOLDER
    raw=unpack(p/(key+'.z'))
    assert digest(raw)==read(p/(key+'.json'))['model']
    return raw
def matrix(vectors):
    x=np.array(vectors,float)/4096
    mu=np.mean(x,0)
    inv=1./np.maximum(np.std(x,axis=0),.05)
    n=x.shape[1]
    table=np.clip((x-mu)*inv,-3.,3.)/math.sqrt(n)
    moments=np.column_stack([mu*4096,inv/4096]).tolist()
    return table,moments
def pairs(kind,rows):
    u,y,n,d,k=map(np.asarray,zip(*rows))
    if kind==0:y=u
    if kind==2:y=(y+u)*.5
    if kind==3:
        idx=[]
        for j in sorted(set(k)):
            a=np.where(k==j)[0]
            if len(a)<2:continue
            i,h=np.where(y[a,None]>y[None,a])
            if i.size:idx.append((a[i],a[h]))
        left,right=[np.concatenate(c) for c in zip(*idx)]
    else:
        left,right=np.where(y[:,None]>y[None,:])
    w=y[left]-y[right]
    if kind==1:w=w*(n[left]*n[right])**.25
    elif kind==2:
        w=w/(1+np.abs(np.log2((n[left]+1)/(n[right]+1)))+np.abs(np.log2((d[left]+1)/(d[right]+1))))
    assert np.all(w>0) and len(w)
    return left,right,w*(len(y)/w.sum())
def objective(x,prior,indices,pen):
    left,right,w=indices
    def f(b):
        score=prior+x@b
        margin=score[right]-score[left]
        loss=w@np.logaddexp(0.,margin)+.5*pen*(b@b)
        q=w*expit(margin)
        shift=np.bincount(right,weights=q,minlength=len(score))-np.bincount(left,weights=q,minlength=len(score))
        return loss,x.T@shift+pen*b
    return f
def gradient():
    rng=np.random.default_rng(63019)
    mat=rng.normal(size=(27,16))
    prior=rng.normal(size=27)
    rows=[(int(y>0),y,i+1,3*i+20,i//9) for i,y in enumerate(rng.integers(0,4,27)/3.)]
    errors=[]
    for task in range(4):
        ix=pairs(task,rows)
        f=objective(mat,prior,ix,10)
        b=rng.normal(size=16)
        eps=1.e-5
        numeric=np.array([(f(b+e*eps)[0]-f(b-e*eps)[0])/(2*eps) for e in np.eye(len(b))])
        errors.append(float(max(abs(numeric-f(b)[1]))))
    assert max(errors)<1.e-6
    return errors
def layer(vectors,prior,targets,tasks):
    models={};stats={}
    x,scale=matrix(vectors)
    p=4*np.asarray(prior,float)
    for task in tasks:
        ix=pairs(task,targets)
        for j,pen in enumerate((1.,10.,100.)):
            fn=objective(x,p,ix,pen)
            fit=minimize(fn,np.zeros(x.shape[1]),jac=True,method='L-BFGS-B',options=dict(maxiter=300,ftol=1.e-13,gtol=1.e-9))
            grad=float(max(abs(fit.jac)))
            assert fit.success and grad<=.001,(fit.message,task,pen,grad)
            beta=(fit.x/(4.*math.sqrt(x.shape[1]))).tolist()
            head=(scale,beta)
            true=np.clip(x@fit.x/4.,-.25,.25)
            out=np.array([rt.predict(z,head) for z in vectors])
            err=float(np.max(abs(true-out)))
            assert err<1.e-11
            key=str(3*task+j if task!=3 else j)
            models[key]=head
            stats[key]=dict(pairs=len(ix[0]),loss=float(fit.fun),steps=int(fit.nit),max_grad=grad,
                export_error=err,model=digest(head))
    return models,dict(n=len(vectors),dim=x.shape[1],sha=digest([vectors,prior,targets]),estimates=stats)
def fit(g,docs,values,ix,theta):
    XX=[];pp=[];yy=[];X=[];p=[];y=[]
    for i in ix:
        for (_,block,_,_),packet in zip(docs[i],values[i],strict=True):
            n,d,bounds,m,w,v,r,x,units=packet
            (u,f),l,_=labels(block,g[i])
            XX.append(x);pp.append(w);yy.append((u,f,n,d,i))
            for j,(fraction,) in enumerate(l):
                X.append(units[j]);p.append(v[j]);y.append((int(fraction>0),fraction,n,d,i))
    a,top=layer(XX,pp,yy,(0,1,2))
    b,parts=layer(X,p,y,(3,))
    model={'theta':theta,'global':a,'local':b}
    return model,dict(model=digest(model),theta=digest(theta),top=top,parts=parts,fit=digest(ix))
def estimate(key,ix,g,docs):
    theta=readmodel('A',key)['theta']
    values=[[rt.sample(*entry,theta)[0] for entry in sample] for sample in docs]
    model,meta=fit(g,docs,values,ix,theta)
    if key not in ('full','repeat'):assert jbytes((model,meta))==jbytes(fit(g,docs,values,ix,theta))
    p=FOLDER/(key+'.z')
    p.parent.mkdir(exist_ok=True)
    if not p.exists():pack(p,model)
    lock(p.with_suffix('.json'),meta)
    assert jbytes(load(key))==jbytes(model)
    return values,model,meta
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        b,m,w,v,r,corr,h=pred[0]
        ids=np.empty((3,3,3,len(ADJ),len(GATES),len(CUTS),len(FORMS)),dtype=np.int32)
        start=encode(res.harmonize((),m,0))
        for pen in range(3):
            for i,a in enumerate(MIX):
                u=tuple(y+a*z for y,z in zip(v,h[str(pen)],strict=True))
                levels=[]
                for cut in CUTS:
                    options=reach.options(b,u,cut,m)
                    levels.append([encode(res.harmonize(base.offsets(b,options[j]),m,0)) for j in FORMS])
                for task in range(3):
                    values=np.array([w+a*corr[str(3*task+pen)]+sign*.04*r for sign in ADJ])
                    enabled=values[:,None]>=np.asarray(GATES)[None,:]
                    ids[task,pen,i]=np.where(enabled[:,:,None,None],np.asarray(levels)[None,None,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitT63.py','contrast63.py','student63.py','fitS63.py','scope63.py','facts63.py','lean63.py',
        'reach63.py','residual63.py','density63.py','ground63.py','monotone63.py','resolve63.py','continuity63.py',
        'factory63.py','fitA63.py'],MENU,DIAG)
    err=gradient()
    print(STAGE,'gradient',err,now(),flush=True)
    assert plan('O')==read(RUN/'O/start.json')['plan']
    g,v,t,splits,groups,rec=source()
    docs=prepare(g)
    folder=RUN/STAGE
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,part in splits.items():
        for k in range(5):
            ix,c,t=role(part,k)
            key=s+str(k)
            values,model,ev=estimate(key,ix,g,docs)
            info=dict(ev,repeat=True)
            for side,ids in [('C',c),('T',t)]:
                for i in ids:data[s][side][i]=[rt.apply(x,model) for x in values[i]]
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
            print(STAGE,key,info['model'][:16],now(),flush=True)
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,gradient=err,
        predecessor=sha(RUN/'A/training.json'),signals=digest(data)))
    arrays={}
    for s,f in splits.items():
        counts_matrix=np.zeros((5,len(MENU),25),dtype=np.int32)
        for i,r in enumerate(g):
            pred=data[s]['C'][i]
            grid=row_grid(table(r),pred)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(pred,x)
                    if z not in known:known[z]=contribution(r,z)
                    assert known[z]==tuple(grid[idx])
            counts_matrix[(f[i]-1)%5]+=grid
        arrays[s]=counts_matrix
    chosen=freeze_grid(STAGE,arrays,MENU,DIAG,True)
    def predict(s,side,n,x):return coords(data[s][side][n],x)
    evaluate_fold(STAGE,g,splits,MENU,arrays,predict,chosen)
    for key in ('full','repeat'):estimate(key,list(range(len(g))),g,docs)
    assert jbytes(load('full'))==jbytes(load('repeat'))
    assert read(folder/'models/full.json')==read(folder/'models/repeat.json')
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'factory/A.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
