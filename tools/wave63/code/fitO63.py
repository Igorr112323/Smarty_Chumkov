"""O. Directional evidence with an explicit five-channel gate."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
import ground63 as base, density63 as den, lean63 as lean, resolve63 as res, scope63 as rt
STAGE='O'
PLAN='9fe8fc4c9226600de41957c69edb3a0b2e3c9ce9938579f2ed1f7a71de2cf82b'
DELTAS=(4,1,0,2)
MODES=(3,1,0,2)
GATES=tuple(x/1000 for x in range(450,701,25))
CUTS=(.25,.35,.45,.5,.55,.6)
MENU=list(itertools.product(range(3),DELTAS,MODES,GATES,CUTS,(1,0),range(3)))
DIAG=[MENU.index((j,4,3,.575,.50,1,0)) for j in range(3)]
assert len(MENU)==19008
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        b,delta,rates,v,m=pred[0]
        ids=np.empty((3,len(DELTAS),4,len(GATES),len(CUTS),2,3),dtype=np.int32)
        starts=[encode(rt.harmonize((),m,i)) for i in range(3)]
        cost=np.asarray(delta)[list(DELTAS)][:,None]+np.asarray(GATES)[None,:]
        for k in range(3):
            mask=np.asarray(rates[k])[list(MODES)][None,:,None]>=cost[:,None,:]
            if not mask.any():ids[k]=starts;continue
            ids1=[]
            for cut in CUTS:
                xs=den.options(b,v[k],cut)
                ids1.append([[encode(rt.harmonize(base.offsets(b,xs[j]),m,i)) for i in range(3)] for j in (1,0)])
            ids[k]=np.where(mask[:,:,:,None,None,None],np.asarray(ids1)[None,None,None,:,:,:],starts)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitO63.py','resolve63.py','scope63.py','facts63.py','lean63.py','density63.py',
        'monotone63.py','ground63.py','continuity63.py','factory63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    f0=read(RUN/'A/training.json')
    assert f0['schemes']==rec['schemes'] and sha(RUN/'A/training.json')==read(RUN/'A/lock.json')['training']
    blocks=[list(lean.prepare(r['model_output'],r['document_text'])) for r in g]
    events=[rt.statements(r['model_output'],r['document_text']) for r in g]
    print(STAGE,'facts',digest(events),now(),flush=True)
    folder=RUN/STAGE
    pack(folder/'events.z',events)
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            ix,c,t=role(f,k)
            key=s+str(k)
            theta=readmodel('A',key)['theta']
            meta=f0['training'][key]
            assert theta==meta['theta'] and digest(ix)==meta['fit_rows']
            info=dict(parent=meta['sha'],theta=digest(theta),n_pairs=len(ix),index=digest(ix))
            for side,ids in [('C',c),('T',t)]:
                for i in ids:
                    a=g[i]['model_output']
                    pieces=res.slices(events[i],[b['bounds'] for b,_ in blocks[i]])
                    data[s][side][i]=[rt.inputs(a,b,words,e,theta)[0] for (b,words),e in zip(blocks[i],pieces,strict=True)]
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,
        predecessor=sha(RUN/'A/training.json'),signals=digest(data),events=digest(events)))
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
    model=dict(theta=readmodel('A','full')['theta'])
    assert model['theta']==readmodel('A','repeat')['theta']
    lock(folder/'full.json',dict(utc=now(),model=digest(model),repeat=True,parent=sha(RUN/'factory/A.json')))
    print(STAGE,'complete',digest(model),now(),flush=True)
if __name__=='__main__':run()
