"""Z. Reproducible cross-fitted distillation on developer-approved inputs."""
from common63 import *
from continuity63 import source
from fitS63 import prepare
from fitA63 import labels
from fitR63 import tree
from fitY63 import load as previous
import guide63 as rt, teacherZ63 as teacher, ground63 as base,resolve63 as res,dual63 as du,reach63 as reach
PLAN=teacher.PLAN
STAGE='Z'
MIX=(.1,.25,.5,1.)
GATES=tuple(x/1000 for x in range(475,801,25))
WEIGHTS=(0.,.5,1.)
CUTS=(.2,.3,.4,.5,.6,.7)
FORMS=(0,3)
MENU=list(itertools.product((0,1),range(4),MIX,GATES,WEIGHTS,CUTS,FORMS))
DIAG=[MENU.index((j,*r)) for j in (0,1) for r in [(0,.25,.70,.5,.30,3),(0,1.,.55,1.,.4,0)]]
assert len(MENU)==16128
FOLDER=RUN/STAGE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def train(ix,g,docs,features,soft,initial):
    global_=[];local=[]
    for i in ix:
        b=docs[i][0][1]
        pair,units=soft[str(i)]
        _,_,_,_,x,u=features[i][0]
        real,targets,_=labels(b,g[i])
        assert len(features[i])==1
        global_.append((x,real,pair,1.))
        for z,(f,),h in zip(u,targets,units,strict=True):
            local.append((z,(int(f>0),f),h,1./math.sqrt(len(units))))
    trees={'0':[],'1':[]}
    proof={'0':[],'1':[]}
    for task in (global_,local):
        x,y,t,w=[np.array(col,float) for col in zip(*task)]
        for j,target in enumerate((t,(t+y)*.5)):
            obj,info=tree(x,target,w)
            trees[str(j)].append(obj)
            proof[str(j)].append(info)
    model=dict(initial,learner=trees)
    return model,dict(A=digest(ix),estimates=proof,model=digest(model),previous=digest(initial))
def estimate(key,ix,g,docs):
    parent='full' if key=='repeat' else key
    initial=previous(key)
    soft,source=teacher.load(parent)
    assert source['fit']==digest(ix)
    assert sha(teacher.P/parent/'proof.json')==read(teacher.P/'ready.json')['groups'][parent]
    values=[[rt.sample(*x,initial)[0] for x in sample] for sample in docs]
    model,meta=train(ix,g,docs,values,soft,initial)
    if key not in ('full','repeat'):assert jbytes((model,meta))==jbytes(train(ix,g,docs,values,soft,initial))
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
        b,m,z,v,y=pred[0]
        ids=np.empty((2,4,len(MIX),len(GATES),len(WEIGHTS),len(CUTS),2),dtype=np.int32)
        start=encode(res.harmonize((),m,0))
        for j in range(2):
            t,h=y[j]
            rates=np.array([[(1-w)*q+w*(.2+t) for w in MIX] for q in z])
            mask=rates[:,:,None]>=np.asarray(GATES)[None,None,:]
            if not mask.any():ids[j]=start;continue
            items=[]
            for u in WEIGHTS:
                values=du.blend(v,h,u)
                ways=[]
                for cut in CUTS:
                    opts=reach.options(b,values,cut,m)
                    ways.append([encode(res.harmonize(base.offsets(b,opts[jj]),m,0)) for jj in FORMS])
                items.append(ways)
            ids[j]=np.where(mask[:,:,:,None,None,None],np.asarray(items)[None,None,None,:,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitZ63.py','guide63.py','teacherZ63.py','fitR63.py','fitS63.py','fitY63.py','dual63.py','rebuildB63.py','student63.py','scope63.py','facts63.py','lean63.py',
        'reach63.py','residual63.py','density63.py','ground63.py','monotone63.py','resolve63.py','continuity63.py',
        'factory63.py','fitA63.py','admission63.py'],MENU,DIAG)
    ready=read(teacher.P/'ready.json')
    assert ready['plan']==PLAN and len(ready['groups'])==11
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
