"""X. Three separately supervised estimators trained with isolated data at every fold."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
from fitA63 import labels,export_forest
from sklearn.ensemble import ExtraTreesRegressor
from fitS63 import prepare
import reach63 as reach,ground63 as base,resolve63 as res,switch63 as rt
PLAN='4f651bfa0088ee5a45ecaa66a121fa7f46d5777cf3aef31eaab61808d6bd8e06'
STAGE='X'
MIX=(0.,.2,.5)
GATES=tuple(x/1000 for x in range(500,801,25))
SHAPES=(0.,.2,.3,.4,.5,.6,1.01)
CUTS=(.25,.45,.55)
MENU=list(itertools.product(range(2),range(3),MIX,GATES,SHAPES,CUTS,range(4)))
DIAG=[MENU.index((0,0,0.,.7,k,.25,1)) for k in SHAPES]
assert len(MENU)==19656
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj

def train(records,j):
    x,y,w=[np.asarray(z,float) for z in zip(*records)]
    assert x.shape[0]==y.shape[0]==w.shape[0] and np.all(np.isfinite(x)) and (abs(x)<2**24).all()
    assert y.shape[1]==2 and min(w)>0
    algo=ExtraTreesRegressor(n_estimators=80,max_depth=5,min_samples_leaf=4,max_features=.45,random_state=63024+j,n_jobs=1)
    algo.fit(x,y,sample_weight=w)
    packed=export_forest(algo)
    err=float(np.max(abs(algo.predict(x)-np.asarray([base.forest(packed,i) for i in x.tolist()]))))
    assert err<=.000001
    return packed,dict(design=hashlib.sha256(x.tobytes()+y.tobytes()+w.tobytes()).hexdigest(),
             shape=x.shape,student=digest(packed),max_export_error=err)
def iou(l,r,z):
    return max(0,min(r,z['end'])+1-max(l,z['start']))/(max(r,z['end'])+1-min(l,z['start']))
def fit(g,docs,values,ix,theta):
    a=[];b=[];c=[]
    for i in ix:
        assert len(docs[i])==len(values[i])==1
        block=docs[i][0][1]
        gold=g[i]['spans']
        bounds,m,u,v,adj,x,xs=values[i][0]
        (risk,f),loc,_=labels(block,g[i])
        assert risk==int(bool(gold))
        a.append((x,(risk,f),1.))
        if not risk:continue
        local=int(f<1. or len(gold)>1)
        b.append((x,(local,1.-f),1.))
        if local:
            for row,(_,_,l,r,_),(h,) in zip(xs,bounds,loc,strict=True):
                j=max(iou(l,r,z) for z in gold)
                c.append((row,(float(j>=.5),h),1./len(xs)))
    obj,meta=zip(*(train(records,j) for j,records in enumerate([a,b,c])))
    model=dict(theta=theta,trees=obj)
    return model,dict(A=digest(ix),model=digest(model),forests=meta)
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
        b,m,g,v,adj,t,p,u=pred[0]
        ids=np.empty((2,3,len(MIX),len(GATES),len(SHAPES),len(CUTS),4),dtype=np.int32)
        start=encode(res.harmonize((),m,0))
        for j in range(2):
            rate=np.array([[(1-w)*(g[j]+z)+w*(.2+t) for w in MIX] for z in adj])
            mask=rate[:,:,None]>=np.asarray(GATES)[None,None,:]
            if not mask.any():ids[j]=start;continue
            def code(regions):return encode(res.harmonize(base.offsets(b,regions),m,0))
            global_=np.array([code(reach.options(b,v[j],cut,m)[0]) for cut in CUTS])
            local=np.array(list(map(code,rt.options(b,v[j],u))))
            condition=(np.asarray(SHAPES)<=p) & (len(b)>1)
            items=np.where(condition[:,None,None],local[None,None,:],global_[None,:,None])
            ids[j]=np.where(mask[:,:,:,None,None,None],items[None,None,None,:,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitX63.py','switch63.py','student63.py','fitS63.py','lean63.py','scope63.py','facts63.py',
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
            values,model,ev=estimate(key,ix,g,docs)
            info=dict(ev,repeat=True)
            for side,ids in [('C',c),('T',t)]:
                for i in ids:data[s][side][i]=[rt.apply(x,model) for x in values[i]]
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
    for key in ('full','repeat'):estimate(key,list(range(len(g))),g,docs)
    assert jbytes(load('full'))==jbytes(load('repeat'))
    assert read(folder/'models/full.json')==read(folder/'models/repeat.json')
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'factory/A.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
