"""Y. Class-conditional copy laws. Independent, repeated likelihood optimization."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
from fitA63 import language
from fitS63 import prepare
from entry63 import token_risk
from scipy.stats import rankdata
import reach63 as reach,ground63 as base,resolve63 as res,dual63 as rt
PLAN='59ce19c40cb0b0d65202373f5ff30d174a622ee0f90c77ea03970ea7dddb3ef5'
STAGE='Y'
MIX=(.1,.25,.5,1.)
GATES=tuple(x/1000 for x in range(450,801,25))
WEIGHTS=(0.,.5,1.)
CUTS=(.2,.35,.45,.55,.65)
FORMS=(0,3)
MENU=list(itertools.product(range(4),(0,3,9),MIX,GATES,WEIGHTS,CUTS,FORMS))
DIAG=[MENU.index((j,0,1.,.6,1.,.45,0)) for j in range(4)]+[MENU.index((0,3,.25,.7,.5,.35,0))]
assert len(MENU)==21600
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def mask(row,b):
    return [int(any(p['start']<=l<=p['end'] or p['start']<=r<=p['end'] for p in row['spans'])) for l,r in b['coords']]
def fit(g,docs,ix,theta):
    data=[[],[]]
    models=[];facts=[]
    for i in ix:
        for _,b,_,_ in docs[i]:
            for row,y in zip(b['lm'],mask(g[i],b),strict=True):data[y].append(row)
    for sample in data:
        t,proof=language(sample)
        p=base.channels(sample,t)
        q=[rt.logprob(r,t) for r in sample]
        err=max(abs(z+x[3]) for z,x in zip(q,p,strict=True))
        loss=.5*sum(v*v for v in t)-math.fsum(q)
        assert err<1e-6 and abs(loss-proof['final'])<1e-6
        proof.update(sha=digest(t),worst=err,loss_error=abs(loss-proof['final']))
        models.append(t);facts.append(proof)
    out=dict(theta=theta,conditional=models)
    return out,dict(A=digest(ix),model=digest(out),proof=facts)
def estimate(key,ix,g,docs):
    theta=readmodel('A',key)['theta']
    model,meta=fit(g,docs,ix,theta)
    if key not in ('full','repeat'):assert jbytes((model,meta))==jbytes(fit(g,docs,ix,theta))
    p=FOLDER/(key+'.z')
    p.parent.mkdir(exist_ok=True)
    if not p.exists():pack(p,model)
    lock(p.with_suffix('.json'),meta)
    assert jbytes(load(key))==jbytes(model)
    return model,meta
def describe(rows):
    y,u,v=np.asarray(rows,float).T
    n=int(y.sum());m=len(y)-n
    result={}
    for kind,score in [('logratio',u),('risk',v)]:
        rank=rankdata(score,method='average')
        top=int(2*sum(rank[y==1]))-n*(n+1)
        result[kind]=dict(auc_num=top,auc_den=2*n*m)
    result['sign']=[int(np.sum((y==t)&((u>=0)==p))) for t,p in [(1,1),(0,1),(1,0),(0,0)]]
    return result
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        b,m,g,v,mean,local=pred[0]
        ids=np.empty((4,3,len(MIX),len(GATES),len(WEIGHTS),len(CUTS),2),dtype=np.int32)
        start=encode(res.harmonize((),m,0))
        for j in range(4):
            rates=np.asarray([[(1-w)*x+w*mean[j] for w in MIX] for x in g])
            mask=rates[:,:,None]>=np.asarray(GATES)[None,None,:]
            if not mask.any():ids[j]=start;continue
            items=[]
            for u in WEIGHTS:
                values=rt.blend(v,local[j],u)
                ways=[]
                for cut in CUTS:
                    opts=reach.options(b,values,cut,m)
                    ways.append([encode(res.harmonize(base.offsets(b,opts[h]),m,0)) for h in FORMS])
                items.append(ways)
            ids[j]=np.where(mask[:,:,:,None,None,None],np.asarray(items)[None,None,None,:,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitY63.py','dual63.py','entry63.py','fitS63.py','lean63.py','scope63.py','facts63.py',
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
            model,ev=estimate(key,ix,g,docs)
            info=dict(ev,repeat=True)
            for side,ids in [('C',c),('T',t)]:
                for i in ids:data[s][side][i]=[rt.inputs(*x,model)[0] for x in docs[i]]
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
            print(STAGE,key,info['model'][:16],now(),flush=True)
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
    reporting={}
    for s,f in splits.items():
        allrows=[]
        by=[]
        for k in range(5):
            model=load(s+str(k))
            measure=[]
            for i in role(f,k)[2]:
                for _,b,_,_ in docs[i]:
                    ch=base.channels(b['lm'],model['theta'])
                    rr=rt.ratio(b['lm'],model['conditional'])
                    measure.extend(zip(mask(g[i],b),rr,map(token_risk,ch),strict=True))
            by.append(describe(measure))
            allrows.extend(measure)
        assert len(allrows)==20836
        reporting[s]=dict(folds=by,total=describe(allrows))
    lock(folder/'auc.json',dict(utc=now(),locked=sha(folder/'lock.json'),stats=reporting))
    for key in ('full','repeat'):estimate(key,list(range(len(g))),g,docs)
    assert jbytes(load('full'))==jbytes(load('repeat'))
    assert read(folder/'models/full.json')==read(folder/'models/repeat.json')
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'factory/A.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
