"""M. A-only empirical false alarm controls with integer pseudo-counts."""
from common63 import *
from continuity63 import source
from fitH63 import prepare
from fitA63 import labels
import budget63 as rt,ground63 as base,density63 as den,resolve63 as res

PLAN='c12e288349344b78104e6a7c677aec76ed3eb87f5194b9695653190353b17670'
LEVELS=tuple(range(150,401,25))
LOCAL=(.2,.3,.4,.5,.6)
MENU=list(itertools.product(range(8),range(4),range(len(LEVELS)),range(3),LOCAL,range(2)))
DIAG=[MENU.index(rec) for rec in [(0,0,5,0,.5,1),(0,0,6,2,.5,1),(2,3,6,2,.5,1)]]
assert len(MENU)==10560

def raw(data,theta):
    return [[rt.features(*one,theta)[0] for one in records] for records in data]
def learning(g,samples,vector,ix):
    rows=[]
    for i in ix:
        values=vector[i]
        n=sum(t[0] for t in values)
        d=values[0][1]
        neg=sum(len(b['lm'])-round(labels(b,g[i])[0][1]*len(b['lm'])) for _,b,_,_ in samples[i])
        rating=tuple(max(p[4][j] for p in values) for j in range(8))
        rows.append([int(not g[i]['spans']),neg,*rt.labels(n,d),*rating])
    return np.asarray(rows,dtype=np.int64)
def fit(data,theta,ix):
    weights=data[:,:2]
    full=weights.sum(0)
    assert min(full)>0
    priors=np.asarray([40,2000],dtype=np.int64)
    limits={}
    proof={}
    for i in range(8):
        score=data[:,6+i]
        cuts=np.unique(np.r_[-1000000,score+1])
        cuts=cuts[cuts>=-1000000]
        hits=(score[None,:]>=cuts[:,None]).astype(np.int64)
        passed=hits@weights
        for group,dim in enumerate((1,2,2,4)):
            for value in range(dim):
                subset=(data[:,2+group]==value)
                denom=(weights[subset].sum(0)+priors)*full
                nums=(hits[:,subset]@weights[subset])*full+priors*passed
                rates=(1000*nums)[None,:,:]
                aa=np.asarray(LEVELS)[:,None,None]
                satisfied=rates<=aa*denom
                both=(satisfied[:,:,0] & (rates[:,:,1]<=np.minimum(aa[:,:,0]+50,400)*denom[1]))
                opts=np.stack([satisfied[:,:,0],satisfied[:,:,1],both],-1)
                assert opts[:,-1].all()
                found=np.argmax(opts,axis=1)
                for level,row in enumerate(found):
                    for mode,j in enumerate(row):
                        assert bool(opts[level,j,mode]) and (not j or not opts[level,j-1,mode])
                        key=rt.pos(i,group,level,mode)
                        limits.setdefault(key,[]).append(int(cuts[j]))
                        proof.setdefault(key,[]).append([*map(int,nums[j]),*map(int,denom)])
    assert len(limits)==1056
    model=dict(theta=theta,limits=limits)
    report=dict(n_pairs=len(ix),order=digest(ix),model=digest(model),weights=full.tolist(),
        inputs=digest(data.tolist()),theta=digest(theta),proof=digest(proof))
    return model,report,proof

def coords(pred,r):
    values,limits=pred
    n=sum(v[0] for v in values)
    return sum((rt.decide(v,limits,r,n) for v in values),())

def row_grid(memo,pred):
    encode,mat=memo
    rows,limits=pred
    if len(rows)==1:
        n,d,b,m,score,v=rows[0]
        starts=encode(res.harmonize((),m,0))
        examples=[]
        for values in v:
            examples.append([[encode(res.harmonize(base.offsets(b,reg),m,0)) for reg in den.options(b,values,cut)[:2]]
                            for cut in LOCAL])
        bykey=np.asarray(examples)[list(rt.ORIGIN)]
        ids=np.asarray([limits[str(k)][rt.labels(n,d)[k//33%4]] for k in range(1056)]).reshape(8,4,11,3)
        allowed=np.array(score)[:,None,None,None]>=ids
        selected=np.where(allowed[:,:,:,:,None,None],bykey[:,None,None,None,:,:],starts).reshape(-1)
    else:selected=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[selected]

def store(key,model,meta,proof):
    p=RUN/'M/models'/key
    p.mkdir(parents=True,exist_ok=True)
    for f,t in [('model.z',model),('budget.z',proof)]:
        if not (p/f).exists():pack(p/f,t)
        assert digest(unpack(p/f))==digest(t)
    lock(p/'receipt.json',meta)
def load(key):
    p=RUN/'M/models'/key
    x=unpack(p/'model.z')
    assert digest(x)==read(p/'receipt.json')['model']
    return x
def full(g,old):
    docs=prepare(g)
    ix=list(range(len(g)))
    theta=old['theta']
    data=raw(docs,theta)
    return fit(learning(g,docs,data,ix),theta,ix)
def finish():
    from factory63 import readmodel
    g,*_=source()
    for key in ('full','repeat'):
        result=full(g,readmodel('A',key))
        store(key,*result)
    assert load('full')==load('repeat')
    lock(RUN/'M/full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'factory/A.json')))
    print('M full',digest(load('full')),now(),flush=True)
def run():
    assert plan('M')==PLAN
    stage_start('M',['fitM63.py','budget63.py','fitH63.py','fitA63.py','resolve63.py','residual63.py',
             'lean63.py','facts63.py','ground63.py','monotone63.py','density63.py','continuity63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    docs=prepare(g)
    par=read(RUN/'A/training.json')
    assert par['schemes']==rec['schemes'] and read(RUN/'A/lock.json')['training']==sha(RUN/'A/training.json')
    training={}
    tables={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            a,c,o=role(f,k)
            key=s+str(k)
            parent=par['training'][key]
            assert digest(a)==parent['fit_rows']
            theta=parent['theta']
            values=raw(docs,theta)
            out=fit(learning(g,docs,values,a),theta,a)
            again=fit(learning(g,docs,raw(docs,theta),a),theta,a)
            assert jbytes(out)==jbytes(again)
            model,meta,proof=out
            store(key,*out)
            for side,ix in [('C',c),('T',o)]:
                for n in ix:tables[s][side][n]=values[n]
                meta[side]=digest([tables[s][side][n] for n in ix])
            meta.update(parent=parent['sha'],repeat=True)
            training[key]=meta
            print('M',key,meta['model'][:18],now(),flush=True)
    pack(RUN/'M/signals.z',tables)
    lock(RUN/'M/training.json',dict(utc=now(),schemes=rec['schemes'],training=training,signals=digest(tables),
                         parent=sha(RUN/'A/training.json')))
    limits={k:load(k)['limits'] for k in training}
    def pred(s,side,i):return tables[s][side][i],limits[s+str((splits[s][i]-int(side=='C'))%5)]
    arrays={}
    for s,f in splits.items():
        scores=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            arg=pred(s,'C',i)
            grid=row_grid(table(r),arg)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(arg,x)
                    if z not in known:known[z]=contribution(r,z)
                    assert known[z]==tuple(grid[idx])
            scores[(f[i]-1)%5]+=grid
        arrays[s]=scores
    chosen=freeze_grid('M',arrays,MENU,DIAG,True)
    evaluate_fold('M',g,splits,MENU,arrays,lambda s,side,n,r:coords(pred(s,side,n),r),chosen)
    print('M complete',now(),flush=True)
    finish()
if __name__=='__main__':run()
