"""Evaluate the registered length-cost families on exactly the original folds."""
from common63 import *
import ground63 as base,density63 as runtime
PLAN='8311cfbaa74b8e4c44f3d06b3ab02c4dd1b39bad327b92c13ed8f7eee684f9d6'
GATES=tuple(n/1000 for n in range(425,826,25))
CUTS=tuple(n/100 for n in range(15,76,5))
MENU=list(itertools.product(runtime.KEYS,range(6),GATES,CUTS,range(4)))
DIAG=[MENU.index((k,1,.65,.35,0)) for k in 'EF']
assert len(MENU)==31824
def full(g,old):
    return dict(theta=old['theta']),dict(n_pairs=len(g),sha=digest(old['theta']))
def infer(g,blocks,splits,old):
    tables={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    training={}
    for s,part in splits.items():
        for k in range(5):
            a,c,t=role(part,k)
            before=old['training'][s+str(k)]
            assert digest(a)==before['fit_rows']
            theta=before['theta']
            rec=dict(stage_a=before['sha'],index=digest(a),n_pairs=len(a),theta=digest(theta))
            for side,rows in [('C',c),('T',t)]:
                for i in rows:
                    tables[s][side][i]=[runtime.data(g[i]['model_output'],b,theta)[0] for b in blocks[i]]
                rec[side]=digest([tables[s][side][i] for i in rows])
            print('F features',s,k,rec['theta'][:16],now(),flush=True)
            training[s+str(k)]=rec
    return training,tables
def coords(pred,x):return sum((runtime.decide(v,x) for v in pred),())
def row_grid(memo,pred):
    encode,materialize=memo
    empty=encode(())
    if len(pred)==1:
        bounds,deltas,risks,loc=pred[0]
        ids=np.full((6,6,len(GATES),len(CUTS),4),empty,dtype=np.int32)
        gate=np.array(deltas)[:,None]+np.array(GATES)[None,:]
        for i,(u,v) in enumerate(zip(risks,loc)):
            if u<gate.min():continue
            wide=encode(base.offsets(bounds,runtime.wide(bounds,v)))
            regions=np.asarray([[encode(base.offsets(bounds,x)) for x in runtime.options(bounds,v,b)] for b in CUTS])
            ids[i]=np.where((u>=gate)[:,:,None,None],regions[None,None,:,:],empty)
            ids[i,:,:,:,3]=np.where((u>=gate+.1)[:,:,None],wide,ids[i,:,:,:,3])
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return materialize()[ids]
def run(keep=False):
    assert PLAN==plan('F')
    stage_start('F',['fitF63.py','density63.py','ground63.py','monotone63.py'],MENU,DIAG)
    g,v,t,splits,groups,receipt=source()
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    old=read(RUN/'A/training.json')
    assert old['schemes']==receipt['schemes'] and sha(RUN/'A/training.json')==read(RUN/'A/lock.json')['training']
    assert len({digest(a['theta']) for a in old['training'].values()})==10
    training,tables=infer(g,blocks,splits,old)
    lock(RUN/'F/training.json',dict(utc=now(),schemes=receipt['schemes'],training=training,
                                   predecessor=sha(RUN/'A/training.json'),signals=digest(tables)))
    if '--signals' in sys.argv:pack(RUN/'F/signals.z',tables)
    arrays={}
    for s,f in splits.items():
        grid=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            grid[(f[i]-1)%5]+=row_grid(table(r),tables[s]['C'][i])
        arrays[s]=grid
    chosen=freeze_grid('F',arrays,MENU,DIAG,keep)
    def predict(s,side,n,x):return coords(tables[s][side][n],x)
    evaluate_fold('F',g,splits,MENU,arrays,predict,chosen)
    print('F complete',now(),flush=True)
if __name__=='__main__':run('--store' in sys.argv)
