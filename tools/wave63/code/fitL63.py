"""L. Sequence witness, preregistered before open scoring."""
from common63 import *
from continuity63 import source
import ground63 as base, density63 as den, resolve63 as res, trace63 as rt
from collections import Counter

PLAN='a3d9a4d23cb1e5ca1e44c66d7e2bbec5eee3dce0e1451294cb48f058d049bcb8'
KEYS='KA'
ALPHAS=(0.,.2,.4,.65)
ADJUST=(4,1,3,0)
MODES=(3,1)
GATES=tuple(x/1000 for x in range(425,726,25))
CUTS=(.2,.3,.4,.5,.6)
MENU=list(itertools.product(KEYS,ALPHAS,ADJUST,MODES,range(3),GATES,CUTS,range(2)))
DIAG=[MENU.index(rec) for rec in [('K',0.,4,3,0,.575,.5,1),('A',.4,1,3,1,.6,.4,0)]]
assert len(MENU)==24960

def full(g,old):return dict(theta=old['theta']),dict(n_pairs=len(g),sha=digest(old['theta']))
def coords(pred,x):return sum((rt.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        entry=pred[0]
        (b,delta,u,v),m,style,y,local=entry
        ids=np.empty((len(KEYS),len(ALPHAS),len(ADJUST),len(MODES),3,len(GATES),len(CUTS),2),np.int32)
        empty=encode(res.harmonize((),m,0))
        allowance=np.asarray(delta)[list(ADJUST)][:,None]
        for j,key in enumerate(KEYS):
            for i,a in enumerate(ALPHAS):
                rates,values=rt.mix(entry,key,a)
                mask=(np.asarray(rates)[list(MODES)][None,:]-allowance)[:,:,None]+style
                mask=mask[:,:,:,None]>=np.asarray(GATES)
                if not mask.any():ids[j,i]=empty;continue
                xs=[[encode(res.harmonize(base.offsets(b,reg),m,0))
                     for reg in den.options(b,values,cut)[:2]] for cut in CUTS]
                ids[j,i]=np.where(mask[:,:,:,:,None,None],np.asarray(xs)[None,None,None,None,:,:],empty)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]

def group_metrics(ev,g,pred):
    out={}
    for layers,row,raw in zip(ev,g,pred,strict=True):
        tags={p[3] for p in layers}
        key='verified' if tags=={4} else 'opposed' if tags&{2,3} else 'mixed' if 4 in tags else 'unresolved'
        vec=out.setdefault(key,[0]*25)
        for k,v in enumerate(contribution(row,raw)):vec[k]+=int(v)
    return out
def run():
    assert plan('L')==PLAN
    stage_start('L',['fitL63.py','trace63.py','resolve63.py','residual63.py','lean63.py','facts63.py',
                      'density63.py','monotone63.py','ground63.py','continuity63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    prior=unpack(RUN/'F/signals.z')
    t0=read(RUN/'F/training.json')
    assert digest(prior)==t0['signals'] and read(RUN/'F/lock.json')['training']==sha(RUN/'F/training.json')
    assert rec['schemes']==t0['schemes']
    e=[rt.material(r['model_output'],r['document_text']) for r in g]
    print('L alignment',digest(e),now(),flush=True)
    pack(RUN/'L/events.z',e)
    def convert(items,i):
        return [rt.features(g[i]['model_output'],q,z) for q,z in zip(items,rt.parts(e[i],[v[0] for v in items]),strict=True)]
    signals={s:{side:[convert(v,i) for i,v in enumerate(xs)] for side,xs in table.items()} for s,table in prior.items()}
    pack(RUN/'L/signals.z',signals)
    lock(RUN/'L/training.json',dict(utc=now(),schemes=rec['schemes'],training=t0['training'],
         predecessor=sha(RUN/'F/training.json'),signals=digest(signals),events=digest(e)))
    arrays={}
    for s,f in splits.items():
        matrix=np.zeros((5,len(MENU),25),dtype=np.int32)
        for i,r in enumerate(g):
            pred=signals[s]['C'][i]
            grid=row_grid(table(r),pred)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(pred,x)
                    if z not in known:known[z]=contribution(r,z)
                    assert known[z]==tuple(grid[idx])
            matrix[(f[i]-1)%5]+=grid
        arrays[s]=matrix
    chosen=freeze_grid('L',arrays,MENU,DIAG,True)
    def predict(s,side,n,x):return coords(signals[s][side][n],x)
    results=evaluate_fold('L',g,splits,MENU,arrays,predict,chosen)
    out=unpack(RUN/'L/coords.z')
    subgroups={scope:{i:group_metrics(e,g,p) for i,p in rows.items()} for scope,rows in out.items()}
    for scope,vals in subgroups.items():
        for key,items in vals.items():
            assert np.array_equal(np.sum(list(items.values()),axis=0),results['metrics'][scope][key]['total'])
    lock(RUN/'L/subgroups.json',subgroups)
    print('L complete',now(),flush=True)
if __name__=='__main__':run()
