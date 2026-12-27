"""W. Selective single-unit contrast on an otherwise unchanged open procedure."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
import ground63 as base,lean63 as lean,resolve63 as res,scope63 as sc,edge63 as rt
STAGE='W'
PLAN='f196c87d0663b8dba72cfc659f7be48c5b5668946ed20108f04c2308560d4d7c'
GATES=tuple(x/1000 for x in range(500,801,25))
CUTS=(.2,.3,.4,.5,.6)
MENU=list(itertools.product(range(4),range(10),GATES,CUTS,range(7)))
DIAG=[MENU.index((0,1,.70,.3,j)) for j in range(7)]
assert len(MENU)==18200
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        b,g,a,v,p,m=pred[0]
        ids=np.empty((4,10,len(GATES),len(CUTS),7),dtype=np.int32)
        start=encode(res.harmonize((),m,0))
        for k in range(4):
            rate=g[k]+np.asarray(a)
            mask=rate[:,None]>=np.asarray(GATES)[None,:]
            if not mask.any():ids[k]=start;continue
            options=[rt.options(b,v[k],p[k],c,m) for c in CUTS]
            items=[[encode(res.harmonize(base.offsets(b,z),m,0)) for z in opt] for opt in options]
            ids[k]=np.where(mask[:,:,None,None],np.asarray(items)[None,None,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitW63.py','edge63.py','reach63.py','residual63.py','resolve63.py','scope63.py','facts63.py','lean63.py','density63.py',
        'monotone63.py','ground63.py','continuity63.py','factory63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    f0=read(RUN/'A/training.json')
    assert f0['schemes']==rec['schemes'] and sha(RUN/'A/training.json')==read(RUN/'A/lock.json')['training']
    blocks=[list(lean.prepare(r['model_output'],r['document_text'])) for r in g]
    events=[sc.statements(r['model_output'],r['document_text']) for r in g]
    assert digest(events)==read(RUN/'O/training.json')['events']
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
