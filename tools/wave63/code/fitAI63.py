"""AI. A deterministic sequence of six complementary random document partitions."""
from common63 import *
from continuity63 import source
from fitY63 import load as previous,fit as conditional
from fitAH63 import load as posterior,prepare
from fitAG63 import load as kernel
import quadratic63 as ag,committee63 as rt
PLAN='9c32ae89e6e9e07dcb134a1e69275d11f7b86601bc3034c9ad6052000683d7e5'
STAGE='AI'
GATES=tuple(x/10000 for x in range(6250,7751,125))
BANK=[(j,v) for j,v in itertools.product(range(5),(0.,.25,.5,.75)) if j!=4 or not v]
KAPPA=(-.50,-.25,0.,.25,.50,.75,1.)
MENU=[(j,v,k,c,f) for (j,v),k,c,f in itertools.product(BANK,KAPPA,GATES,range(6))]
DIAG=[MENU.index((j,0.,0.,.70,1)) for j in range(5)]
assert len(MENU)==9282
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def halves(g,docs,ix,ids,theta):
    groups=sorted({ids[i] for i in ix})
    rng=np.random.Generator(np.random.PCG64(63040))
    subsets=[];laws=[];proof=[]
    for _ in range(6):
        draw=rng.permutation(groups).tolist()
        keep=set(draw[:len(draw)//2])
        x=[i for i in ix if ids[i] in keep]
        y=[i for i in ix if ids[i] not in keep]
        assert not set(ids[i] for i in x)&set(ids[i] for i in y)
        assert sorted(x+y)==sorted(ix)
        subsets.extend([x,y])
    for sample in subsets:
        params,record=conditional(g,docs,sample,theta)
        laws.append(params['conditional'])
        proof.append(dict(rows=len(sample),groups=len(set(ids[i] for i in sample)),details=record))
    return laws,proof
def estimate(key,ix,g,docs,ids):
    p=FOLDER/(key+'.json')
    if p.exists():
        rec=read(p)
        assert rec['A']==digest(ix) and rec['repeat']
        return load(key),rec
    anchor=previous(key)
    quad=kernel(key)
    shape=posterior(key)
    for state in (quad,shape):
        for k,v in anchor.items():assert jbytes(v)==jbytes(state[k])
    for s in ('Y','AG','AH'):
        assert read(RUN/s/'models'/(key+'.json'))['A']==digest(ix)
    name=ag.code(1,1,5)
    laws,proof=halves(g,docs,ix,ids,anchor['theta'])
    assert jbytes((laws,proof))==jbytes(halves(g,docs,ix,ids,anchor['theta']))
    model=dict(shape,norm=quad['norm'],coef={name:quad['coef'][name]},halves=laws)
    record=dict(A=digest(ix),rows=len(ix),separation=0,repeats=2,repeat=True,halves=proof,model=digest(model),
             parents=[digest(v) for v in (anchor,quad,shape)])
    p.parent.mkdir(exist_ok=True)
    if not p.with_suffix('.z').exists():pack(p.with_suffix('.z'),model)
    lock(p,record)
    assert jbytes(load(key))==jbytes(model)
    return model,record
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        status=pred[0]
        _,sigma,variants,off=status
        raw=np.asarray([rt.criterion(status,j,v) for j,v in BANK])
        rates=raw[:,None]-np.asarray(KAPPA)[None,:]*sigma
        mask=rates[:,:,None]>=np.asarray(GATES)[None,None,:]
        actions=np.asarray([[encode(z) for z in x] for x in variants])
        codes=np.asarray([actions[int(j in (1,2))] for j,_ in BANK])
        ids=np.where(mask[...,None],codes[:,None,None,:],encode(off)).ravel()
    else:ids=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAI63.py','committee63.py','fitAH63.py','temporal63.py','latent63.py','fitAG63.py','fitAGrepair63.py','cost63.py','quadratic63.py','proof63.py','fitY63.py','dual63.py',
        'reach63.py','residual63.py','resolve63.py','scope63.py','facts63.py','lean63.py','density63.py',
        'monotone63.py','ground63.py','fitA63.py','continuity63.py','factory63.py'],MENU,DIAG)
    assert sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
    assert sha(RUN/'AF/training.json')==read(RUN/'AF/lock.json')['training']
    g,v,t,splits,groups,rec=source()
    for s in ('AG','AH'):
        assert sha(RUN/s/'training.json')==read(RUN/s/'lock.json')['training']
        assert read(RUN/s/'full.json')['repeat']
    docs=prepare(g)
    components={i:j for j,group in enumerate(groups) for i in group}
    folder=RUN/STAGE
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,part in splits.items():
        for k in range(5):
            ix,c,t=role(part,k)
            key=s+str(k)
            model,ev=estimate(key,ix,g,docs,components)
            info=dict(ev,repeat=True)
            for side,ids in [('C',c),('T',t)]:
                for i in ids:data[s][side][i]=[rt.collect(*x,model)[0] for x in docs[i]]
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
