"""AA. Reuse the precise fitting procedure Y. All evidence is local to each request."""
from common63 import *
from continuity63 import source
from fitY63 import load
import proof63 as rt,ground63 as base,lean63 as lean,reach63 as q,resolve63 as res,dual63 as du
PLAN='cedab1b7d442e6e73c06a05d87c3437032d09824c7d7b371905b47c930c4b977'
STAGE='AA'
GATES=tuple(x/1000 for x in range(550,801,25))
MIX=(0.,.25,.5)
CUTS=(.2,.3,.4,.5,.6)
FORMS=(0,3)
MENU=list(itertools.product(range(6),(0,1,-1),GATES,MIX,CUTS,FORMS,range(3)))
DIAG=[MENU.index((0,0,.725,0.,.2,3,k)) for k in range(3)]
assert len(MENU)==17820
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        b,m,g,v,loc,delta,e=pred[0]
        ids=np.empty((6,3,len(GATES),len(MIX),len(CUTS),2,3),np.int32)
        def code(spans):return [encode(rt.agree(spans,m,e,k)) for k in range(3)]
        empty=np.array(code(()))
        for j,(h,_,_) in enumerate(rt.VARIANTS):
            rates=np.asarray([g[j]+k*delta for k in (0,1,-1)])
            mask=rates[:,None]>=np.asarray(GATES)[None,:]
            if not mask.any():ids[j]=empty;continue
            items=[]
            for w in MIX:
                values=du.blend(v,loc[h],w)
                opts=[q.options(b,values,c,m) for c in CUTS]
                items.append([[code(base.offsets(b,z[u])) for u in FORMS] for z in opts])
            ids[j]=np.where(mask[:,:,None,None,None,None],np.asarray(items)[None,None,:,:,:,:],empty)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]
def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAA63.py','proof63.py','fitY63.py','dual63.py','reach63.py','residual63.py','resolve63.py',
        'scope63.py','facts63.py','lean63.py','density63.py','monotone63.py','ground63.py','continuity63.py','factory63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    f0=read(RUN/'Y/training.json')
    assert f0['schemes']==rec['schemes'] and sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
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
