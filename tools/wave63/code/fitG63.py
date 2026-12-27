"""The grid and solver for late agreement of fact and density decisions."""
from common63 import *
from continuity63 import source
from grid_check63 import tupleify
import ground63 as base, density63 as den, resolve63 as runtime

PLAN='b1d724620775c63f9a061304958e4d4b13a9057869e328c1015c81db3ce51f2c'
NAMES='KAB'
DELTAS=(1,2,4,0)
GATES=tuple(x/1000 for x in range(475,726,25))
CUTS=(.2,.25,.3,.4,.5,.6)
MENU=list(itertools.product(NAMES,DELTAS,range(4),GATES,CUTS,range(2),range(3)))
DIAG=[MENU.index(('A',1,0,.675,.25,0,j)) for j in range(3)]
assert len(MENU)==19008
def full(g,old):return dict(theta=old['theta']),dict(n_pairs=len(g),sha=digest(old['theta']))
def coords(pred,x):return sum((runtime.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        f,m,rates=pred[0]
        b,delta,u,v=f
        ids=np.empty((len(NAMES),len(DELTAS),4,len(GATES),len(CUTS),2,3),dtype=np.int32)
        starts=[encode(runtime.harmonize((),m,i)) for i in range(3)]
        cost=np.asarray(delta)[list(DELTAS)][:,None]+np.asarray(GATES)[None,:]
        for k,name in enumerate(NAMES):
            n=den.KEYS.index(name)
            mask=np.asarray(rates[n])[None,:,None]>=cost[:,None,:]
            if not mask.any():ids[k]=starts;continue
            ids1=[]
            for cut in CUTS:
                xs=den.options(b,v[n],cut)
                ids1.append([[encode(runtime.harmonize(base.offsets(b,reg),m,i)) for i in range(3)] for reg in xs[:2]])
            ids[k]=np.where(mask[:,:,:,None,None,None],np.asarray(ids1)[None,None,None,:,:,:],starts)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]
def run():
    assert plan('G')==PLAN
    stage_start('G',['fitG63.py','resolve63.py','facts63.py','density63.py','monotone63.py','ground63.py','continuity63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    prior=unpack(RUN/'F/signals.z')
    t0=read(RUN/'F/training.json')
    assert digest(prior)==t0['signals'] and read(RUN/'F/lock.json')['training']==sha(RUN/'F/training.json')
    assert rec['schemes']==t0['schemes']
    e=[runtime.statements(r['model_output'],r['document_text']) for r in g]
    print('G facts',digest(e),now(),flush=True)
    pack(RUN/'G/events.z',e)
    def convert(items,i):
        return [runtime.features(q,z) for q,z in zip(items,runtime.slices(e[i],[v[0] for v in items]),strict=True)]
    signals={s:{side:[convert(v,i) for i,v in enumerate(xs)] for side,xs in table.items()} for s,table in prior.items()}
    pack(RUN/'G/signals.z',signals)
    lock(RUN/'G/training.json',dict(utc=now(),schemes=rec['schemes'],training=t0['training'],
         predecessor=sha(RUN/'F/training.json'),signals=digest(signals),events=digest(e)))
    arrays={}
    for s,f in splits.items():
        counts_matrix=np.zeros((5,len(MENU),25),dtype=np.int32)
        for i,r in enumerate(g):
            pred=signals[s]['C'][i]
            grid=row_grid(table(r),pred)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(pred,x)
                    if z not in known:known[z]=contribution(r,z)
                    assert known[z]==tuple(grid[idx])
            counts_matrix[(f[i]-1)%5]+=grid
        arrays[s]=counts_matrix
    chosen=freeze_grid('G',arrays,MENU,DIAG,True)
    def predict(s,side,n,x):return coords(signals[s][side][n],x)
    evaluate_fold('G',g,splits,MENU,arrays,predict,chosen)
    print('G complete',now(),flush=True)
if __name__=='__main__':run()
