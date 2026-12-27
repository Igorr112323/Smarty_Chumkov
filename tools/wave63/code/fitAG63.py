"""AG. Direct and dual checks of the regularized estimators."""
from common63 import *
from continuity63 import source
from fitY63 import load as previous
from fitA63 import labels
from fitAC63 import prepare
from collections import Counter
import cost63 as direct,quadratic63 as rt
PLAN='dcacd5ba45fbbe104ffe36130a6c86257e3606fa428c4fb3d94654502e287e65'
STAGE='AG'
GATES=tuple(x/1000 for x in range(500,851,25))
MIX=(.1,.25,.5,1.)
LAM=(5,25,125)
MENU=list(itertools.product(range(3),range(3),LAM,MIX,GATES,range(3)))
DIAG=[MENU.index((0,i,25,.5,.725,1)) for i in range(3)]
assert len(MENU)==4860
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def fit(ix,g,states,docs,anchor,groups):
    X=np.asarray([states[i][0][2] for i in ix],float)/4096.
    assert (abs(X)<2048).all()
    norm=(np.mean(X,0).tolist(),(1./np.maximum(.05,np.std(X,0))).tolist())
    Z=np.asarray([rt.features(states[i][0][2],norm) for i in ix],float)
    phi=np.asarray([rt.expand(x) for x in Z.tolist()])
    kernel=Z@Z.T
    kernel=1.+kernel+kernel**2
    gram_error=float(np.max(abs(kernel-phi@phi.T)))
    assert gram_error<1.e-10
    raw=np.array([states[i][0][1] for i in ix])
    baseline=.40+.38*np.tanh(2.8*(raw-.6))
    y=np.array([labels(docs[i][0][1],g[i])[0] for i in ix])
    n=np.array([len(docs[i][0][2]) for i in ix])
    group_sizes=Counter(groups[i] for i in ix)
    weights=np.asarray([1./group_sizes[groups[i]] for i in ix])
    coef={};check={}
    ident=np.eye(len(ix))
    for j,(target,mass) in enumerate([(y[:,0],weights),(y[:,1],weights*np.clip(n/40.,.25,2.)),(y.mean(1),weights)]):
        Y=target[:,None]-baseline
        mass=mass[:,None]
        for power in LAM:
            alpha=np.linalg.solve(kernel+power*(ident/mass),Y)
            beta=phi.T@alpha
            output=phi@beta
            gap=float(np.max(abs(kernel@alpha-output)))
            grad=float(np.max(abs(2*phi.T@((output-Y)*mass)+2*power*beta)))
            assert max(gap,grad)<1.e-7
            for h in range(3):
                name=rt.code(h,j,power)
                coef[name]=beta[:,h].tolist()
                check[name]=dict(gradient=grad,error=gap,norm=float(np.linalg.norm(beta[:,h])))
    model=dict(anchor,norm=norm,coef=coef)
    worst=0.
    for i in ix:
        inp=states[i][0]
        x=np.array(rt.expand(rt.features(inp[2],norm)))
        for k,z in rt.corrections(inp,model).items():
            worst=max(worst,abs(z-max(-.3,min(.3,float(x@coef[k])))))
    assert worst<1.e-7
    return model,dict(A=digest(ix),groups=len(group_sizes),anchor=digest(anchor),model=digest(model),
            shape=X.shape,poly=phi.shape,gram=gram_error,export=worst,solver=check)
def estimate(key,ix,g,docs,groups):
    anchor=previous(key)
    states=[[rt.collect(*entry,anchor)[0] for entry in d] for d in docs]
    model,meta=fit(ix,g,states,docs,anchor,groups)
    if key not in ('full','repeat'):assert jbytes((model,meta))==jbytes(fit(ix,g,states,docs,anchor,groups))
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
        s,g,d=pred[0]
        off=np.array([encode(direct.action(s,0,f,False)) for f in range(3)])
        ids=np.empty((3,3,3,4,15,3),dtype=np.int32)
        for j in range(3):
            on=np.array([encode(direct.action(s,rt.CHANNELS[j],f,True)) for f in range(3)])
            res=np.array([[d[rt.code(j,t,p)] for p in LAM] for t in range(3)])
            rate=g[j]+res[:,:,None]*np.asarray(MIX)[None,None,:]
            active=rate[:,:,:,None]>=np.asarray(GATES)[None,None,None,:]
            ids[j]=np.where(active[:,:,:,None],on,off)
        codes=ids.ravel()
    else:codes=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[codes]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAG63.py','quadratic63.py','cost63.py','fitAC63.py','control63.py','proof63.py','fitY63.py','dual63.py',
        'reach63.py','residual63.py','resolve63.py','scope63.py','facts63.py','lean63.py','density63.py',
        'monotone63.py','ground63.py','fitA63.py','continuity63.py','factory63.py'],MENU,DIAG)
    assert sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
    assert sha(RUN/'AA/training.json')==read(RUN/'AA/lock.json')['training']
    g,v,t,splits,groups,rec=source()
    docs=prepare(g)
    components={i:j for j,group in enumerate(groups) for i in group}
    folder=RUN/STAGE
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,part in splits.items():
        for k in range(5):
            ix,c,t=role(part,k)
            key=s+str(k)
            values,model,ev=estimate(key,ix,g,docs,components)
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
    for key in ('full','repeat'):estimate(key,list(range(len(g))),g,docs,components)
    assert jbytes(load('full'))==jbytes(load('repeat'))
    assert read(folder/'models/full.json')==read(folder/'models/repeat.json')
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'Y/full.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
