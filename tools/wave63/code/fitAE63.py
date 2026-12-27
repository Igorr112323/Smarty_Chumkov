"""AE. Answer length and marginal FPR."""
from common63 import *
from continuity63 import source
from fitY63 import load
import proof63 as pr,cost63 as rt,lean63 as lean,resolve63 as res
PLAN='2f03dc23964e6ebfd8912e756098b58e7537fbe87ca57696de34f86991f4ff57'
STAGE='AE'
GATES=tuple(x/1000 for x in range(575,801,25))
PENALTY=(.015,.03,.06,.10)
MENU=list(itertools.product(range(4),range(8),PENALTY,range(6),GATES,range(3)))
DIAG=[MENU.index((0,2,h,0,.725,1)) for h in PENALTY]
assert len(MENU)==23040
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        s=pred[0]
        ids=np.empty((4,8,4,6,10,3),dtype=np.int32)
        off=np.array([encode(rt.action(s,0,f,False)) for f in range(3)])
        for j in range(4):
            on=np.array([encode(rt.action(s,j,f,True)) for f in range(3)])
            adj=np.asarray(s[6])[:,None]*np.asarray(PENALTY)[None,:]
            g=s[2][j]-adj[:,:,None]+np.asarray(s[7])[None,None,:]
            mask=g[:,:,:,None]>=np.asarray(GATES)[None,None,None,:]
            ids[j]=np.where(mask[:,:,:,:,None],on,off)
        ids=ids.reshape(-1)
    else:ids=np.array([encode(coords(pred,x)) for x in MENU])
    return mat()[ids]
def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAE63.py','cost63.py','proof63.py','fitY63.py','dual63.py','reach63.py','residual63.py','resolve63.py',
        'scope63.py','facts63.py','lean63.py','density63.py','monotone63.py','ground63.py','continuity63.py','factory63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    f0=read(RUN/'Y/training.json')
    assert f0['schemes']==rec['schemes'] and sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
    blocks=[list(lean.prepare(r['model_output'],r['document_text'])) for r in g]
    events=[pr.statements(r['model_output'],r['document_text']) for r in g]
    print(STAGE,'facts',digest(events),now(),flush=True)
    folder=RUN/STAGE
    pack(folder/'events.z',events)
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            ix,c,t=role(f,k)
            key=s+str(k)
            model=load(key)
            meta=f0['training'][key]
            assert digest(model)==meta['model'] and digest(ix)==meta['A'] and meta['repeat']
            info=dict(parent=digest(model),n_pairs=len(ix),index=digest(ix),repeat=True)
            for side,ids in [('C',c),('T',t)]:
                for i in ids:
                    a=g[i]['model_output']
                    pieces=res.slices(events[i],[b['bounds'] for b,_ in blocks[i]])
                    data[s][side][i]=[rt.inputs(a,b,words,e,model)[0] for (b,words),e in zip(blocks[i],pieces,strict=True)]
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,
        predecessor=sha(RUN/'Y/training.json'),signals=digest(data),events=digest(events)))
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
    assert jbytes(load('full'))==jbytes(load('repeat'))
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'Y/full.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)
if __name__=='__main__':run()
