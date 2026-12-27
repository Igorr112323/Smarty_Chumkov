"""AG. Correct the single placement of the additional axis in the batch selector."""
from fitAG63 import *
from pathlib import Path
import inspect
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
            ids[j]=np.where(active[...,None],on,off)
        codes=ids.ravel()
    else:codes=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[codes]

def run():
    assert plan(STAGE)==PLAN
    import fitAG63 as old
    assert inspect.getsource(old.row_grid).replace('active[:,:,:,None]','active[...,None]')==inspect.getsource(row_grid)
    assert plan('axis')=='5ec9df4b0b82c913f4b3b759a3992549ded2596f132499947020960b09fad021'
    lock(RUN/STAGE/'axis.json',dict(utc=now(),plan=plan('axis'),code=sha(Path(__file__)),parent=sha(CODE/'fitAG63.py')))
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
    if not (folder/'signals.z').exists():pack(folder/'signals.z',data)
    assert jbytes(unpack(folder/'signals.z'))==jbytes(data)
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
