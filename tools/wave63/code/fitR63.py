"""R. Fit small independent regressors on gold, inner D1 targets or a convex combination."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
from fitA63 import labels,export_forest
from sklearn.ensemble import ExtraTreesRegressor
import lean63 as lean,ground63 as base,resolve63 as res,reach63 as reach,student63 as rt
import teacherR63 as teacher
from functools import lru_cache
PLAN=teacher.PLAN
STAGE='R'
BRANCHES='DYB'
STRENGTH=(.125,.25,.5,1.)
GATES=tuple(x/1000 for x in range(450,776,25))
MIX=(0.,.5,1.)
CUTS=(.25,.35,.45,.55)
MENU=list(itertools.product(BRANCHES,range(3),STRENGTH,GATES,MIX,CUTS,(0,3)))
DIAG=[MENU.index((i,0,.25,.675,.5,.35,3)) for i in BRANCHES]
assert len(MENU)==12096
ROOT_R=RUN/STAGE
def load(key):
    p=ROOT_R/'models'
    obj=unpack(p/(key+'.z'))
    assert digest(obj)==read(p/(key+'.json'))['model']
    return obj
def prep(g):
    events=unpack(RUN/'O/events.z')
    assert read(RUN/'O/training.json')['events']==digest(events)
    assert sha(RUN/'O/training.json')==read(RUN/'O/lock.json')['training']
    results=[]
    for r,ev in zip(g,events,strict=True):
        a=r['model_output']
        blocks=list(lean.prepare(a,r['document_text']))
        parts=res.slices(ev,[b['bounds'] for b,v in blocks])
        results.append([(a,b,v,z) for (b,v),z in zip(blocks,parts,strict=True)])
    return results

def tree(x,y,w):
    assert x.shape[0]==y.shape[0]==w.shape[0] and np.all(np.isfinite(x)) and (abs(x)<2**24).all()
    assert y.shape[1]==2 and min(w)>0
    algo=ExtraTreesRegressor(n_estimators=96,max_depth=6,min_samples_leaf=5,max_features=.4,random_state=63017,n_jobs=1)
    algo.fit(x,y,sample_weight=w)
    packed=export_forest(algo)
    err=float(np.max(abs(algo.predict(x)-np.asarray([base.forest(packed,i) for i in x.tolist()]))))
    assert err<=.000001
    meta=dict(design=hashlib.sha256(x.tobytes()+y.tobytes()+w.tobytes()).hexdigest(),
             shape=x.shape,student=digest(packed),max_export_error=err)
    return packed,meta
def teach(raw,ix,g,docs,values,theta):
    assert set(raw)==set(map(str,ix))
    X=[];Y=[];D=[];W=[]
    x=[];y=[];d=[];w=[]
    for i in ix:
        for pack1,sample,soft in zip(docs[i],values[i],raw[str(i)],strict=True):
            a,b,words,ev=pack1
            N=len(words)
            bnd,_,_,_,block,units=sample
            answer,lo,wt=labels(b,g[i])
            gp,peak,local=soft
            X.append(block);Y.append(answer);D.append((gp,.55*gp+.45*peak));W.append(math.sqrt(N/40))
            for (l,r,*_),q,teacherlocal,(frac,) in zip(bnd,units,local,lo,strict=True):
                x.append(q);y.append((frac,float(frac>0)));d.append((teacherlocal,.45*gp+.55*teacherlocal))
                w.append(math.sqrt((r-l)/N))
    models={s:[] for s in BRANCHES}
    checks={s:[] for s in BRANCHES}
    for task in ((X,Y,D,W),(x,y,d,w)):
        feat,label,soft,weight=map(lambda z:np.asarray(z,dtype=float),task)
        for branch,target in zip(BRANCHES,[soft,label,(label+soft)*.5]):
            forest,metrics=tree(feat,target,weight)
            models[branch].append(forest)
            checks[branch].append(metrics)
    return dict(theta=theta,pairs=models),checks
def estimate(key,ix,g,docs):
    parent='full' if key=='repeat' else key
    theta=readmodel('A',key)['theta']
    proof=teacher.P/parent/'proof.json'
    assert sha(proof)==read(teacher.P/'ready.json')['groups'][parent]
    soft,meta=teacher.load(parent)
    assert meta['fit']==digest(ix)
    values=[[rt.student_input(*q,theta)[0] for q in pair] for pair in docs]
    model,receipt=teach(soft,ix,g,docs,values,theta)
    if key not in ('full','repeat'):
        second=teach(soft,ix,g,docs,values,theta)
        assert jbytes((model,receipt))==jbytes(second)
    ev=dict(theta=digest(theta),checks=receipt,teacher=sha(proof),fit_rows=digest(ix),n_pairs=len(ix),model=digest(model))
    p=ROOT_R/'models'
    path=p/(key+'.z')
    p.mkdir(exist_ok=True)
    if not path.exists():pack(path,model)
    lock(path.with_suffix('.json'),ev)
    assert jbytes(load(key))==jbytes(model)
    return values,model,ev
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        b,m,z,v,y=pred[0]
        ids=np.empty((3,3,len(STRENGTH),len(GATES),len(MIX),len(CUTS),2),dtype=np.int32)
        start=encode(res.harmonize((),m,0))
        for k,branch in enumerate(BRANCHES):
            t,h=y[branch]
            for j in range(3):
                mask=np.asarray([(1-a)*z[j]+a*(t+.2) for a in STRENGTH])[:,None]>=np.asarray(GATES)[None,:]
                if not mask.any():ids[k,j]=start;continue
                items=[]
                for f in MIX:
                    u=rt.combine(v[j],h,f)
                    opts=[]
                    for cut in CUTS:
                        regions=reach.options(b,u,cut,m)
                        opts.append([encode(res.harmonize(base.offsets(b,regions[p]),m,0)) for p in (0,3)])
                    items.append(opts)
                ids[k,j]=np.where(mask[:,:,None,None,None],np.asarray(items)[None,None,:,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitR63.py','teacherR63.py','student63.py','scope63.py','facts63.py','lean63.py',
        'reach63.py','residual63.py','density63.py','ground63.py','monotone63.py','resolve63.py','continuity63.py',
        'factory63.py','fitA63.py','admission63.py'],MENU,DIAG)
    ready=read(teacher.P/'ready.json')
    assert ready['plan']==PLAN and len(ready['groups'])==11
    assert plan('O')==read(RUN/'O/start.json')['plan']
    g,v,t,splits,groups,rec=source()
    docs=prep(g)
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
                for i in ids:data[s][side][i]=[rt.outputs(x,model) for x in values[i]]
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
            print(STAGE,key,info['model'][:16],now(),flush=True)
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,teacher=sha(teacher.P/'ready.json'),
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
