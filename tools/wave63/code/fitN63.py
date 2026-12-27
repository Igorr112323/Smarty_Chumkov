"""Joint multi-task projection, with gradient and export tests. No external teacher."""
from common63 import *
from continuity63 import source
from fitH63 import prepare
from fitI63 import truth
from scipy.special import expit
import joint63 as rt,ground63 as base,resolve63 as res,density63 as den

PLAN='1fb95755b8892fde0f3df2c27e53bd37e3b5d62c7bcb16f6841b25a5e64df2f2'
MIX=(.15,.30,.50,.75,1.)
GATES=tuple(z/1000 for z in range(350,751,25))
WEIGHTS=(0.,.5,1.)
CUTS=(.2,.3,.4,.5,.6)
MENU=list(itertools.product(range(3),range(3),MIX,GATES,WEIGHTS,CUTS,range(2)))
DIAG=[MENU.index((i,0,.30,.575,.5,.4,1)) for i in range(3)]
assert len(MENU)==22950

def init(nx,ng,k):
    rng=np.random.default_rng(63014+k)
    return np.r_[rng.normal(0.,.14,8*nx),rng.normal(0.,.04,8+2*(16+ng))]
def objective(rows,k):
    X=np.vstack([s[4] for s,t in rows]).astype('float64')
    G=np.asarray([s[5] for s,t in rows],float)
    nt=np.array([len(s[4]) for s,t in rows])
    ix=np.repeat(np.arange(len(nt)),nt)
    start=np.r_[0,np.cumsum(nt)[:-1]]
    inv=1./nt[:,None]
    target=np.concatenate([t for s,t in rows]).astype(float)
    y=np.asarray([int(any(t)) for s,t in rows],float)
    pa=np.asarray([4.*(s[2][0]-.675)-.25 if k else -.7 for s,t in rows])
    pt=np.asarray([z if k else -.7 for s,t in rows for z in s[6]])
    assert len(X)==len(ix)==len(target)
    coef=.55 if k else .45
    token=1./np.sqrt(nt[ix]) if k else np.ones(len(target))
    token*=((1.-coef)/token.sum())
    answer=coef/len(y)
    nx=X.shape[1]
    ng=G.shape[1]
    seed=init(nx,ng,k)
    def slices(v):
        W,h,q,w=np.split(v,[8*nx,8*nx+8,8*nx+8+16+ng])
        return W.reshape(8,nx),h,q,w
    def export(v):
        return tuple(t.tolist() for t in slices(v))
    def fg(v,test=False):
        W,gain,shift,head=slices(v)
        h=np.tanh(X@W.T)
        g=np.hstack([np.add.reduceat(h,start,axis=0)*inv,np.add.reduceat(h*h,start,axis=0)*inv,G])
        a=g@head+pa
        t=h@gain+(g@shift)[ix]+pt
        a0=expit(a);t0=expit(t)
        if test:
            return a0,t0
        loss=(answer*np.sum(np.logaddexp(0.,a)-y*a)+token@(np.logaddexp(0.,t)-target*t)+.001*(v@v))
        da=answer*(a0-y)
        dt=token*(t0-target)
        counts=np.add.reduceat(dt,start)
        dh_weight=h.T@dt
        ds=g.T@counts
        dw=g.T@da
        dg=(da[:,None]*head[None,:16]+counts[:,None]*shift[None,:16])*inv
        dh=dt[:,None]*gain+dg[ix,:8]+(2.*h)*dg[ix,8:16]
        dW=(dh*(1.-h*h)).T@X
        grad=np.concatenate((dW.ravel(),dh_weight,ds,dw))+.002*v
        return float(loss),grad
    fingerprint=hashlib.sha256(b''.join(q.tobytes() for q in [X,G,nt,target,y,pa,pt,token])).hexdigest()
    return seed,fg,export,fingerprint

def check():
    rng=np.random.default_rng(2263014)
    rows=[]
    for j,n in enumerate([2,8,4]):
        x=rng.normal(0.,.55,(n,24))
        glob=rng.normal(0.,1.,15)
        rows.append(((None,None,(.53+j*.08,),None,x,glob,rng.normal(0.,1.,n)),[int(j==2 or j==1 and i%2) for i in range(n)]))
    result={}
    for k in [0,1]:
        weights,fn,export,_=objective(rows,k)
        _,grad=fn(weights)
        errors=[]
        eps=1e-5
        for j in range(len(weights)):
            d=np.zeros_like(weights)
            d[j]=eps
            diff=(fn(weights+d)[0]-fn(weights-d)[0])/(2.*eps)
            errors.append(abs(diff-grad[j]))
        assert max(errors)<1e-6,max(errors)
        result[str(k)]=dict(checked=len(weights),max_abs=float(max(errors)))
    return result
def optimize(rows,k):
    w,fn,export,sig=objective(rows,k)
    initial=fn(w)[0]
    m=np.zeros_like(w);v=m.copy()
    for j in range(1,121):
        loss,g=fn(w)
        m=.9*m+.1*g
        v=.999*v+.001*g*g
        w-=.025*(m/(1-.9**j))/(np.sqrt(v/(1-.999**j))+1.e-8)
    loss,grad=fn(w)
    assert np.isfinite(w).all() and np.isfinite(loss)
    a,t=fn(w,True)
    param=export(w)
    observed=[rt.predict_token(s,param,k) for s,q in rows]
    xa=np.array([x for x,y in observed])
    xt=np.concatenate([y for x,y in observed])
    err=float(max(np.abs(xa-a).max(),np.abs(xt-t).max()))
    assert err<1e-10,err
    return param,dict(seed=63014+k,steps=120,matrix=sig,params=len(w),training_units=len(a),
        tokens=len(t),model=digest(param),initial=initial,final=loss,gradient=float(max(abs(grad))),export_error=err)
def design(samples,theta):
    return [[rt.sample(*x,theta)[0] for x in doc] for doc in samples]
def fit(docs,labels,theta,ix):
    rows=[(x,t) for i in ix for x,t in zip(docs[i],labels[i],strict=True)]
    networks={};fits={}
    for i in range(2):networks[str(i)],fits[str(i)]=optimize(rows,i)
    model=dict(theta=theta,nets=networks)
    return model,dict(n=len(ix),train=digest(ix),theta=digest(theta),nets=fits,model=digest(model))
def load(item):
    base_=RUN/'N/models'
    model=unpack(base_/(item+'.z'))
    assert digest(model)==read(base_/(item+'.json'))['model']
    return model
def savefit(item,model,info):
    folder=RUN/'N/models'
    path=folder/(item+'.z')
    if not path.exists():pack(path,model)
    lock(folder/(item+'.json'),info)
    assert jbytes(load(item))==jbytes(model)
def estimate(item,theta,docs,labels,ix):
    features=design(docs,theta)
    model,meta=fit(features,labels,theta,ix)
    repeated=fit(design(docs,theta),labels,theta,ix)
    assert jbytes((model,meta))==jbytes(repeated)
    meta['repeat']=True
    savefit(item,model,meta)
    return features,model,meta
def full(g,old):
    samples=prepare(g)
    theta=old['theta']
    return fit(design(samples,theta),truth(g,samples),theta,list(range(len(g))))
def coords(pred,r):return sum((rt.decide(q,r) for q in pred),())
def row_grid(memo,pred):
    encode,materialize=memo
    if len(pred)==1:
        b,m,u,v,data=pred[0]
        empty=encode(res.harmonize((),m,0))
        idx=np.full((3,3,5,17,3,5,2),empty,dtype=np.int32)
        for k in range(3):
            p,x=data[str(k)]
            for i in range(3):
                mask=np.asarray([rt.risk(u[i],p,a) for a in MIX])[:,None]>=np.array(GATES)[None,:]
                if not mask.any():continue
                table=[]
                for delta in WEIGHTS:
                    values=rt.mix(v[i],x,delta)
                    table.append([[encode(res.harmonize(base.offsets(b,area),m,0)) for area in den.options(b,values,low)[:2]]
                                    for low in CUTS])
                idx[k,i]=np.where(mask[:,:,None,None,None],np.asarray(table)[None,None,:,:,:],empty)
        return materialize()[idx.reshape(-1)]
    idx=[encode(coords(pred,r)) for r in MENU]
    return materialize()[idx]

def run():
    assert plan('N')==PLAN
    stage_start('N',['fitN63.py','joint63.py','fitI63.py','fitH63.py','resolve63.py','residual63.py',
        'lean63.py','ground63.py','monotone63.py','density63.py','facts63.py','continuity63.py'],MENU,DIAG)
    proof=check()
    print('gradient',proof,flush=True)
    g,_,_,splits,groups,rec=source()
    docs=prepare(g)
    labels=truth(g,docs)
    assert sum(sum(t) for x in labels for t in x)==7498
    initial=read(RUN/'A/training.json')
    assert initial['schemes']==rec['schemes'] and sha(RUN/'A/training.json')==read(RUN/'A/lock.json')['training']
    training={}
    signals={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            ix,c,t=role(f,k)
            key=s+str(k)
            src=initial['training'][key]
            theta=src['theta']
            assert digest(ix)==src['fit_rows']
            values,model,report=estimate(key,theta,docs,labels,ix)
            for side,rows in [('C',c),('T',t)]:
                for i in rows:signals[s][side][i]=[rt.partial(x,model) for x in values[i]]
                report[side]=digest([signals[s][side][i] for i in rows])
            report.update(parent=src['sha'])
            training[key]=report
            print('N',key,report['model'][:18],now(),flush=True)
    pack(RUN/'N/signals.z',signals)
    lock(RUN/'N/training.json',dict(utc=now(),schemes=rec['schemes'],training=training,signals=digest(signals),
                                          source=sha(RUN/'A/training.json'),gradient=proof))
    arrays={}
    for s,f in splits.items():
        totals=np.zeros((5,len(MENU),25),np.int32)
        for i,row in enumerate(g):
            pred=signals[s]['C'][i]
            grid=row_grid(table(row),pred)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(pred,x)
                    if z not in known:known[z]=contribution(row,z)
                    assert known[z]==tuple(grid[idx])
            totals[(f[i]-1)%5]+=grid
        arrays[s]=totals
    chosen=freeze_grid('N',arrays,MENU,DIAG,True)
    evaluate_fold('N',g,splits,MENU,arrays,lambda s,u,i,r:coords(signals[s][u][i],r),chosen)
    from factory63 import readmodel
    for key in ('full','repeat'):savefit(key,*full(g,readmodel('A',key)))
    assert load('full')==load('repeat')
    lock(RUN/'N/full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'factory/A.json')))
    print('N complete',digest(load('full')),now(),flush=True)
if __name__=='__main__':run()
