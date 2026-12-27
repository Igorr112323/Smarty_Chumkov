"""V. Repeated group samples inside the training blocks, frozen plurality weights."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
from fitA63 import language
from fitS63 import prepare
from collections import Counter
import reach63 as reach,ground63 as base,resolve63 as res,vote63 as rt
PLAN='9031e52d5500ca2d25e314eaaef062c5a00e08b10e89aa788d4830215bfd230f'
STAGE='V'
KINDS=((0,0,0),(0,0,1),(0,3,3),(1,3,3),(1,3,5),(1,2,3),(1,1,2),(1,0,0))
BANK=[(*k,x/1000,y,z) for k,x,y,z in itertools.product(KINDS,range(475,726,25),(.25,.4,.55),(0,3))]
BATCH=len(BANK)//8
GATES=tuple(x/100 for x in range(20,81,5))
CUTS=(.15,.25,.35,.45,.55,.65)
FORMS=(0,1,3)
MENU=list(itertools.product(range(6),GATES,range(2),CUTS,FORMS))
DIAG=[MENU.index((n,.5,1,.45,0)) for n in range(6)]
assert len(BANK)==528 and len(MENU)==2808
FOLDER=RUN/STAGE/'models'
def load(key):
    values=unpack(FOLDER/(key+'.z'))
    assert digest(values)==read(FOLDER/(key+'.json'))['model']
    return values
def prediction(p,item):
    return sum((reach.decide(x,item) for x in p),())
def signals(docs,i,theta):
    return [reach.inputs(*x,theta)[0] for x in docs[i]]
def inner(ix,part,g,docs,groups):
    local={i:p for p,i in enumerate(ix)}
    labels=[j for j,q in enumerate(groups) if q and q[0] in local]
    inverse={i:j for j,a in enumerate(labels) for i in groups[a]}
    assert set(local)==set(inverse)
    blocks=sorted(set(part[i] for i in ix))
    assert len(blocks) in (3,5)
    D=np.zeros((len(ix),len(BANK),25),dtype=np.int32)
    check=[]
    data=[None]*len(ix)
    for k in blocks:
        tr=[i for i in ix if part[i]!=k]
        va=[i for i in ix if part[i]==k]
        assert not set(inverse[i] for i in tr)&set(inverse[i] for i in va)
        theta,meta=language([t for i in tr for a,b,_,_ in docs[i] for t in b['lm']])
        check.append(dict(k=k,n=len(tr),h=digest(tr),heldout_in_A=len(va),score=digest(va),
                          intersection=0,model=digest(theta),summary=meta))
        for i in va:
            pr=signals(docs,i,theta)
            data[local[i]]=pr
            encode,mat=table(g[i])
            ids=[encode(prediction(pr,z)) for z in BANK]
            D[local[i]]=mat()[ids]
    assert all(x is not None for x in data)
    group_ix=np.asarray([inverse[i] for i in ix])
    block_ix=np.asarray([part[i] for i in ix])
    votes=[[] for _ in range(5)]
    rng=np.random.default_rng(63021)
    for trial in range(33):
        weights=(np.ones(len(labels),int) if not trial else np.bincount(
            rng.integers(0,len(labels),size=len(labels)),minlength=len(labels)))
        assert weights.sum()==len(labels)
        freq=weights[group_ix]
        byk=[np.einsum('i,ijk->jk',freq*(block_ix==k),D,dtype=np.int64) for k in blocks]
        full=sum(byk)
        for j,q in enumerate('SWM'):votes[j].append(pick([full],q))
        first=(trial%8)*BATCH
        votes[3].append(first+pick([full[first:first+BATCH]]))
        votes[4].append(pick([full-y for y in byk]))
    votes.append(sum(votes[:3],[]))
    used=sorted(set(sum(votes,[])))
    banks=[[(n,BANK[j]) for j,n in sorted(Counter(ls).items())] for ls in votes]
    for j in used:
        pred=[mockup(prediction(p,BANK[j])) for p in data]
        assert tuple(total25(evaluate([g[i] for i in ix],pred)))==tuple(D[:,j,:].sum(axis=0))
    return banks,dict(A=digest(ix),inner=check,groups=len(labels),samples=33,distinct=len(used),
                      votes=votes,counters=hashlib.sha256(D.tobytes()).hexdigest())

def estimate(key,ix,part,g,docs,groups):
    raw,summary=inner(ix,part,g,docs,groups)
    if key not in ('full','repeat'):assert jbytes((raw,summary))==jbytes(inner(ix,part,g,docs,groups))
    theta=readmodel('A',key)['theta']
    full,_=language([t for i in ix for a,b,_,_ in docs[i] for t in b['lm']])
    assert theta==full
    model=dict(theta=theta,banks=raw)
    summary.update(model=digest(model),parent=digest(theta))
    p=FOLDER/(key+'.z')
    p.parent.mkdir(exist_ok=True)
    if not p.exists():pack(p,model)
    lock(p.with_suffix('.json'),summary)
    assert jbytes(load(key))==jbytes(model)
    return model,summary
def coords(pred,x):return sum((rt.decide(p,x) for p in pred[x[0]]),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred[0])==1:
        ids=np.empty((6,len(GATES),2,len(CUTS),len(FORMS)),np.int32)
        for n,records in enumerate(pred):
            b,yes,v,m=records[0]
            start=encode(res.harmonize((),m,0))
            mask=np.asarray(GATES)<=yes
            if not mask.any():ids[n]=start;continue
            items=[]
            for u in v:
                groups=[]
                for cut in CUTS:
                    opts=reach.options(b,u,cut,m)
                    groups.append([encode(res.harmonize(base.offsets(b,opts[f]),m,0)) for f in FORMS])
                items.append(groups)
            ids[n]=np.where(mask[:,None,None,None],np.asarray(items)[None,:,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitV63.py','vote63.py','fitS63.py','lean63.py','scope63.py','facts63.py',
        'reach63.py','residual63.py','density63.py','ground63.py','monotone63.py','resolve63.py','continuity63.py',
        'factory63.py','fitA63.py'],MENU,DIAG)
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
            model,ev=estimate(key,ix,part,g,docs,groups)
            info=dict(ev,repeat=True)
            for side,ids in [('C',c),('T',t)]:
                for i in ids:
                    h=signals(docs,i,model['theta'])
                    data[s][side][i]=[[rt.aggregate(p,bank) for p in h] for bank in model['banks']]
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
            print(STAGE,key,info['model'][:16],info['distinct'],now(),flush=True)
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,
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
    for key in ('full','repeat'):estimate(key,list(range(len(g))),splits['v7'],g,docs,groups)
    assert jbytes(load('full'))==jbytes(load('repeat'))
    assert read(folder/'models/full.json')==read(folder/'models/repeat.json')
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'factory/A.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
