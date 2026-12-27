"""AD. Learn the differences in utility of the broad and corrected spans."""
from common63 import *
from continuity63 import source
from fitY63 import load as previous
from fitA63 import export_forest
from fitAC63 import prepare
from sklearn.ensemble import ExtraTreesRegressor
import ground63 as base, gain63 as rt
PLAN='38fb35b879ebce492f60b5db5c55d4306ca3203be635577ab2b3af9ec687b83c'
STAGE='AD'
GATES=tuple(x/1000 for x in range(550,801,25))
MIX=(0.,.5,1.)
RATES=(0.,.25,.5,.75,1.)
MINIMA=tuple(x/100 for x in (-30,-20,-15,-10,-5,0,5,10,15,20,30,50,10000))
MENU=list(itertools.product(range(4),GATES,MIX,RATES,MINIMA))
DIAG=[MENU.index((0,.725,.5,.5,t)) for t in (-.2,-.1,0.,.1,100.)]
assert len(MENU)==8580
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def train(records,j):
    x,y,w=[np.asarray(z,float) for z in zip(*records)]
    assert x.shape[0]==y.shape[0]==w.shape[0] and np.all(np.isfinite(x)) and (abs(x)<2**24).all()
    assert y.shape[1]==2 and min(w)>0
    algo=ExtraTreesRegressor(n_estimators=60,max_depth=5,min_samples_leaf=5,max_features=.45,random_state=63031+j,n_jobs=1)
    algo.fit(x,y,sample_weight=w)
    packed=export_forest(algo)
    err=float(np.max(abs(algo.predict(x)-np.asarray([base.forest(packed,i) for i in x.tolist()]))))
    assert err<=.000001
    return packed,dict(design=hashlib.sha256(x.tobytes()+y.tobytes()+w.tobytes()).hexdigest(),
             shape=x.shape,student=digest(packed),max_export_error=err)
def values(r,z):
    x=total25(evaluate([r],[mockup(z)]))
    assert x==contribution(r,z)
    n=sum(x[12:16])
    def reward(j,cut):
        return ((2.-cut)*x[j]-cut*x[j+1])/(n if j==12 else 1)
    return (.38*reward(0,.55)+.12*reward(8,.55)+.50*reward(12,.55),
            .15*reward(0,.5)+.60*reward(8,.5)+.25*reward(12,.5))
def fit(ix,g,states,anchor):
    all_=[],[]
    total=0
    for i in ix:
        assert len(states[i])==1
        off,on,rates,options=states[i][0]
        if not options:continue
        reference=values(g[i],on)
        total+=1
        for alt,x in options:
            change=tuple(a-b for a,b in zip(values(g[i],alt),reference))
            rec=(x,change,1./len(options))
            all_[0].append(rec)
            if g[i]['spans']:all_[1].append(rec)
    (f,g2),details=zip(*(train(v,j) for j,v in enumerate(all_)))
    model=dict(anchor,first=f,second=g2)
    return model,dict(A=digest(ix),anchor=digest(anchor),model=digest(model),counts=total,forests=details)
def estimate(key,ix,g,docs):
    anchor=previous(key)
    states=[[rt.state(*entry,anchor)[0] for entry in d] for d in docs]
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
        off,on,g,options=pred[0]
        empty=encode(off);old=encode(on)
        ids=np.empty((len(MIX),len(RATES),len(MINIMA)),dtype=np.int32)
        for j,w in enumerate(MIX):
            for k,h in enumerate(RATES):
                z,u=rt.rank(pred[0],w,h)
                ids[j,k]=np.where(np.array(MINIMA)<=u,encode(z),old)
        active=np.asarray(g[:4])[:,None]>=np.asarray(GATES)[None,:]
        codes=np.where(active[:,:,None,None,None],ids[None,None],empty).ravel()
    else:codes=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[codes]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAD63.py','gain63.py','fitAC63.py','control63.py','proof63.py','fitY63.py','dual63.py',
        'reach63.py','residual63.py','resolve63.py','scope63.py','facts63.py','lean63.py','density63.py',
        'monotone63.py','ground63.py','fitA63.py','continuity63.py','factory63.py'],MENU,DIAG)
    assert sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
    assert sha(RUN/'AA/training.json')==read(RUN/'AA/lock.json')['training']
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
