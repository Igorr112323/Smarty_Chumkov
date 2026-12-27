"""Conditional log likelihood of a complete token-state sequence. No val or endpoint selection here."""
from common63 import *
from continuity63 import source
import resolve63 as res,chain63 as rt
import fitH63 as previous
from scipy.optimize import minimize
from scipy.special import expit

PLAN='714c88e03f277e6ffe0b4ad73f4e1ac8d0516abab7c18a80ac50b9aed1a49362'
GATES=tuple(k/1000 for k in range(425,751,25))
CUTS=tuple(k/100 for k in range(15,86,10))
MENU=list(itertools.product(range(5),GATES,range(3),CUTS,range(4)))
DIAG=[MENU.index((0,.575,0,.45,2)),MENU.index((2,.625,2,.55,1))]
assert len(MENU)==6720

def matrix(rows):
    rows=sorted(rows,key=lambda r:-len(r[0][0]))
    lengths=np.asarray([len(x[0]) for x,y,c in rows])
    nx=len(rows[0][0][0][0])
    ne=len(rows[0][0][1][0])
    n=lengths.sum()
    x=np.empty((n,nx))
    v=np.empty((n,ne))
    t=np.empty(n)
    u=np.empty(n)
    w=np.empty(n)
    jump=np.zeros(n)
    ends=np.empty(len(rows),np.int32)
    shape=np.asarray([int((lengths>j).sum()) for j in range(int(lengths[0]))])
    base=np.r_[0,np.cumsum(shape[:-1])]
    for i,((a,b,c,*_),y,weight) in enumerate(rows):
        f=base[:len(y)]+i
        x[f]=a;v[f]=b;t[f]=c
        u[f]=y
        jump[f[1:]]=np.abs(np.diff(y))
        w[f]=weight
        ends[i]=f[-1]
    mask=[(slice(int(l),int(l+k)),slice(int(p),int(p+k))) for p,l,k in zip(base[:-1],base[1:],shape[1:])]
    def split(beta):return beta[:nx].tolist(),beta[nx:].tolist()
    def fn(beta,want_preds=False):
        logit=x@beta[:nx]
        cost=v@beta[nx:]+t
        par=logit.copy()
        offset=np.zeros(n)
        la=np.logaddexp
        for cur,prev in mask:
            offset[cur]=la(0.,par[prev]+cost[cur])
            par[cur]+=la(par[prev],cost[cur])-offset[cur]
        lz=w@offset+w[ends]@la(0.,par[ends])
        loss=lz-w@(logit*u+cost*jump)
        post=np.zeros(n)
        delta=np.zeros(n)
        for cur,prev in reversed(mask):
            z=logit[cur]+post[cur]
            left=par[prev]
            tr=cost[cur]
            d=la(left,z)+tr
            delta[cur]=expit(d-la(0.,left+z))
            post[prev]=la(tr,z)-la(0.,tr+z)
        probs=expit(par+post)
        if want_preds:return probs,delta,lz
        return loss,np.r_[x.T@(w*(probs-u)),v.T@(w*(delta-jump))]
    def agreement(beta):
        predicted,_,lz=fn(beta,True)
        total=err=0.
        model=split(beta)
        for i,(q,y,weight) in enumerate(rows):
            pp,val=rt.forward(*rt.potentials(*q[:3],model))
            err=max(err,max(abs(np.array(pp)-predicted[base[:len(y)]+i])))
            total+=weight*val
        assert err<1.e-10 and abs(total-lz)<=1.e-7
        return float(err)
    signature=hashlib.sha256(b''.join(a.tobytes() for a in [x,v,t,u,w,ends])).hexdigest()
    return fn,split,nx+ne,agreement,signature

def sanity():
    rng=np.random.default_rng(6319)
    rows=[]
    for n in (1,2,3,5,8,9):
        x=rng.normal(0.,.2,(n,6)).tolist()
        v=rng.normal(0.,.25,(n,3)).tolist()
        t=rng.uniform(-4.,0.,n).tolist()
        rows.append(((x,v,t),rng.integers(0,2,n),.3+n*.2))
    f,split,size,agree,key=matrix(rows)
    beta=rng.normal(size=size)
    loss,der=f(beta)
    h=1.e-5
    check=np.asarray([(f(beta+d*h)[0]-f(beta-d*h)[0])/(h*2.) for d in np.eye(size)])
    grad_err=float(max(abs(check-der)))
    assert grad_err<1.e-7
    agree_err=agree(beta)
    total=high=0.
    for sample,y,wt in rows:
        u,t=rt.potentials(*sample,split(beta))
        def logw(states):
            return sum(x*v for x,v in zip(u,states))+sum(t[k] for k in range(1,len(states)) if states[k-1]!=states[k])
        states=list(itertools.product([0,1],repeat=len(y)))
        weights=np.exp([logw(s) for s in states])
        z=weights.sum()
        pred,val=rt.forward(u,t)
        high=max(high,abs(val-math.log(z)),np.max(abs(weights@np.array(states)/z-np.array(pred))))
        total+=wt*(math.log(z)-logw(y))
    assert abs(total-loss)<1.e-10 and high<1.e-10
    return dict(matrix=key,enumerated_rows=len(rows),paths=sum(2**len(y) for q,y,w in rows),
                grad=grad_err,nll_error=float(abs(total-loss)),export=agree_err,enumeration=float(high))
def truth(g,data):
    return [[[int(any(s['start']<=l<=s['end'] or s['start']<=r<=s['end'] for s in row['spans']))
              for l,r in b['coords']] for a,b,words,ev in sample] for row,sample in zip(g,data)]
def design(samples,theta):return [[rt.structure(*q,theta) for q in row] for row in samples]

def fit(data,labels,ix,theta):
    trained=[]
    proof=[]
    for mode,pen in enumerate((3.,6.)):
        rows=[]
        for i in ix:
            for q,y in zip(data[i],labels[i]):
                area=sum(y)/len(y)
                if mode==0 and not area:continue
                wt=1. if not mode or area>=.9 else 2. if area else .25
                rows.append((q,y,wt*math.sqrt(40./len(y))))
        objective,split,dim,agree,h=matrix(rows)
        def reg(b):
            v,d=objective(b)
            return v+.5*pen*(b@b),d+pen*b
        result=minimize(reg,np.zeros(dim),method='L-BFGS-B',jac=True,
            options={'maxiter':300,'ftol':2.e-13,'gtol':1.e-9,'maxls':50})
        norm=float(max(abs(result.jac)))
        assert result.success and norm<=.005,(result.message,norm,result.nit)
        err=agree(result.x)
        param=split(result.x)
        trained.append(param)
        proof.append(dict(n=len(rows),tokens=sum(len(y) for q,y,w in rows),penalty=pen,iters=result.nit,loss=float(result.fun),
                          gradient=norm,matrix=h,model=digest(param),export_error=err))
    model=dict(chain=trained,theta=theta)
    return model,dict(models=proof,n=len(ix),A=digest(ix),theta=digest(theta),sha=digest(model))
def full(g,old):
    samples=previous.prepare(g)
    labels=truth(g,samples)
    theta=old['theta']
    return fit(design(samples,theta),labels,list(range(len(g))),theta)

def coords(pred,x):return sum((rt.decide(p,x) for p in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        p=pred[0]
        e=encode(res.harmonize((),p[5],0))
        active=np.asarray(p[0])[:,None]>=np.asarray(GATES)[None,:]
        if not active.any():ids=np.full(len(MENU),e)
        else:
            proposals=np.asarray([[[encode(res.harmonize(z,p[5],0)) for z in rt.choices(p,i,c)] for c in CUTS]
                                  for i in range(3)])
            ids=np.where(active[:,:,None,None,None],proposals[None,None,:,:,:],e).reshape(-1)
    else:ids=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[ids]

def run():
    assert plan('I')==PLAN
    stage_start('I',['fitI63.py','chain63.py','fitH63.py','resolve63.py','lean63.py','facts63.py','ground63.py',
        'monotone63.py','density63.py','continuity63.py'],MENU,DIAG)
    small=sanity()
    print('tiny exact enumeration',small,flush=True)
    g,v,t,splits,groups,rec=source()
    samples=previous.prepare(g)
    parent=read(RUN/'A/training.json')
    assert parent['schemes']==rec['schemes'] and read(RUN/'A/lock.json')['training']==sha(RUN/'A/training.json')
    labels=truth(g,samples)
    assert sum(sum(y) for row in labels for y in row)==7498
    training={}
    signals={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            old=parent['training'][s+str(k)]
            assert old['fit_rows']==digest(a)
            theta=old['theta']
            values=design(samples,theta)
            model,receipt=fit(values,labels,a,theta)
            receipt.update(parent=old['sha'])
            for side,rows in [('C',c),('T',t)]:
                for i in rows:signals[s][side][i]=[rt.data(sample,model) for sample in values[i]]
                receipt[side]=digest([signals[s][side][i] for i in rows])
            training[s+str(k)]=receipt
            print('I',s,k,'fits',[(r['iters'],r['gradient']) for r in receipt['models']],now(),flush=True)
    pack(RUN/'I/signals.z',signals)
    lock(RUN/'I/training.json',dict(utc=now(),schemes=rec['schemes'],training=training,signals=digest(signals),
          predecessor=sha(RUN/'A/training.json'),events=sha(RUN/'G/events.z'),sanity=small))
    arrays={}
    for s,f in splits.items():
        counts=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):counts[(f[i]-1)%5]+=row_grid(table(r),signals[s]['C'][i])
        arrays[s]=counts
    frozen=freeze_grid('I',arrays,MENU,DIAG,True)
    evaluate_fold('I',g,splits,MENU,arrays,lambda s,side,n,x:coords(signals[s][side][n],x),frozen)
    print('I complete',now(),flush=True)
if __name__=='__main__':run()
