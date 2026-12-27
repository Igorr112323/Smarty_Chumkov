"""AH. Competing full and local error hypotheses, each localized probabilistically."""
from common63 import *
from continuity63 import source
from fitY63 import load as previous
from scipy.special import expit
import latent63 as rt,temporal63 as af,lean63 as lean,resolve63 as res
PLAN='31453bfebf781d62e9433f325c654e64598125f593b753c7ccfa29b8357f35f7'
STAGE='AH'
GATES=tuple(x/1000 for x in range(625,776,25))
MIX=(.25,.50,.75,1.)
TEMPER=(-1,0,1,2,3)
GAP=(0.,.2,.5,100.)
BASES=(0,2,3)
COST=(.015,.03)
EXTRA=(0,4)
MENU=list(itertools.product(BASES,COST,EXTRA,GATES,TEMPER,MIX,GAP))
DIAG=[MENU.index((0,.015,0,.725,t,.75,0.)) for t in TEMPER]
assert len(MENU)==6720
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def prepare(g):
    events=[af.statements(r['model_output'],r['document_text']) for r in g]
    assert digest(events)==read(RUN/'AF/training.json')['events']
    rows=[]
    for e,r in zip(events,g,strict=True):
        a=r['model_output']
        blocks=list(lean.prepare(a,r['document_text']))
        parts=res.slices(e,[b['bounds'] for b,_ in blocks])
        assert len(blocks)==1
        rows.append([(a,b,x,u) for (b,x),u in zip(blocks,parts,strict=True)])
    return rows

def solve(records,shape):
    rows=[row for x,_ in records for row in x]
    y=np.asarray([v for _,z in records for v in z],float)
    x=np.asarray(rows,float)/4096.
    u=x.mean(0)
    d=np.maximum(.05,x.std(0))
    Z=np.clip((x-u)/d,-3.,3.)
    if shape:Z=np.column_stack((Z,np.ones(len(Z))))
    penalty=np.full(Z.shape[1],8.)
    if shape:penalty[-1]=0.
    groups=np.concatenate([np.full(len(x),i) for i,(x,z) in enumerate(records)])
    heads=np.where(np.r_[True,np.diff(groups)!=0])[0]
    if not shape:assert np.max(abs(np.add.reduceat(y,heads)-1.))<1.e-10
    def loss(beta,second):
        a=Z@beta
        if shape:
            value=np.logaddexp(a,0.).sum()-y@a
            p=expit(a)
        else:
            maxima=np.maximum.reduceat(a,heads)
            h=np.exp(a-maxima[groups])
            sizes=np.add.reduceat(h,heads)
            value=(maxima+np.log(sizes)).sum()-y@a
            p=h/sizes[groups]
        value+=.5*beta@(penalty*beta)
        grad=Z.T@(p-y)+penalty*beta
        if not second:return value,grad
        basis=p[:,None]*Z
        H=Z.T@basis+np.diag(penalty)
        means=basis if shape else np.add.reduceat(basis,heads,axis=0)
        H-=means.T@means
        return value,grad,H
    beta=np.zeros(Z.shape[1])
    for it in range(64):
        val,grad,H=loss(beta,True)
        if max(abs(grad))<1.e-8:break
        step=np.linalg.solve(H,grad)
        rate=1.
        for trial in range(50):
            cand=beta-rate*step
            f,t=loss(cand,False)
            if f<=val-1.e-4*rate*(step@grad)+1.e-12:break
            rate*=.5
        else:raise ArithmeticError('newton line')
        beta=cand
    value,grad=loss(beta,False)
    assert np.max(abs(grad))<1.e-6
    coef=(u.tolist(),d.tolist(),(beta[:-1] if shape else beta).tolist(),float(beta[-1]) if shape else 0.)
    err=float(np.max(abs(Z@beta-np.array([rt.dot(row,coef) for row in rows]))))
    assert err<1.e-9
    return coef,dict(n=len(records),rows=len(rows),dim=Z.shape[1],iters=it+1,value=float(value),
                gradient=float(np.max(abs(grad))),error=err,train=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest())
def fit(ix,g,states,anchor):
    first=[];second=[]
    counts=0
    for i in ix:
        r=g[i]
        gold=[(z['start'],z['end']) for z in r['spans']]
        if not gold:continue
        ispartial=int(gold!=[(0,len(r['model_output'])-1)])
        state,choices,x,z=states[i][0]
        first.append(([x],[ispartial]))
        if not ispartial or len(choices)<2:continue
        tally=[0.]*len(z)
        for p,q in gold:
            def iou(j):
                l,h=choices[j][:2]
                return F(max(0,min(h,q)+1-max(l,p)),max(h,q)+1-min(l,p))
            k=max(range(len(choices)),key=iou)
            tally[k]+=1./len(gold)
            counts+=1
        second.append((z,tally))
    shape,a=solve(first,True)
    place,b=solve(second,False)
    model=dict(anchor,shape=shape,place=place)
    return model,dict(A=digest(ix),anchor=digest(anchor),model=digest(model),shape=a,place=b,partial_references=counts)
def estimate(key,ix,g,docs):
    anchor=previous(key)
    states=[[rt.collect(*entry,anchor)[0] for entry in d] for d in docs]
    model,meta=fit(ix,g,states,anchor)
    if key not in ('full','repeat'):assert jbytes((model,meta))==jbytes(fit(ix,g,states,anchor))
    p=FOLDER/(key+'.z')
    p.parent.mkdir(exist_ok=True)
    if not p.exists():pack(p,model)
    lock(p.with_suffix('.json'),meta)
    assert jbytes(load(key))==jbytes(model)
    return states,model,meta
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        status=pred[0]
        off,g,t,adj,_,table,_=status
        ids=np.empty((3,2,2,7,5,4,4),dtype=np.int32)
        empty=encode(off)
        for i,j in enumerate(BASES):
            ref=encode(table[i][0])
            raw=g[j]-np.array(COST)[:,None]*t+np.array([adj[k] for k in EXTRA])[None,:]
            mask=raw[:,:,None]>=np.asarray(GATES)[None,None,:]
            alts=np.empty((5,4,4),dtype=np.int32)
            for p,a in enumerate(TEMPER):
                for k,u in enumerate(MIX):
                    z,score=rt.prefer(status,j,a,u)
                    alts[p,k]=np.where(score>np.asarray(GAP),encode(z),ref)
            ids[i]=np.where(mask[:,:,:,None,None,None],alts,empty)
        codes=ids.ravel()
    else:codes=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[codes]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAH63.py','temporal63.py','latent63.py','proof63.py','fitY63.py','dual63.py',
        'reach63.py','residual63.py','resolve63.py','scope63.py','facts63.py','lean63.py','density63.py',
        'monotone63.py','ground63.py','fitA63.py','continuity63.py','factory63.py'],MENU,DIAG)
    assert sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
    assert sha(RUN/'AF/training.json')==read(RUN/'AF/lock.json')['training']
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
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,
        predecessor=sha(RUN/'Y/training.json'),signals=digest(data)))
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
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'Y/full.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
