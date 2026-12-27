"""Fit-local source-locked specialists against the same open C and T folds."""
from common63 import *
from continuity63 import source
from admission63 import admission,GENERATOR
import ground63 as base,lean63 as lean,resolve63 as res,density63 as den,local63 as rt
from fitA63 import labels,export_forest
from functools import lru_cache
from sklearn.ensemble import ExtraTreesRegressor

PLAN='70723ebb6173b15cf7eadbca12d2f8812536bc9fee3c97b7f78150812d92cf8b'
MIX=(.15,.30,.50,1.)
GATES=tuple(k/1000 for k in range(350,751,25))
CUTS=(.2,.3,.4,.5,.6)
WEIGHTS=(0.,.5,1.)
MENU=list(itertools.product(range(2),range(3),MIX,GATES,CUTS,range(2),WEIGHTS))
DIAG=[MENU.index((k,0,.30,.575,.40,1,.5)) for k in range(2)]
assert len(MENU)==12240
@lru_cache(maxsize=24000)
def pairs(a,d):
    ev=res.statements(a,d)
    blocks=list(lean.prepare(a,d))
    z=res.slices(ev,[b['bounds'] for b,words in blocks])
    return [(a,b,words,e) for (b,words),e in zip(blocks,z,strict=True)]
def design(r,theta):
    return [(small,rt.features(a,small,x,ev,theta)[0]) for a,small,x,ev in pairs(r['model_output'],r['document_text'])]

def fit(rows,provenance,theta):
    shape={'gold_v3':1.,'mfava_train_v3':1.,'ru_clause_gen_v19':.25,
           'rushallu_style_v26_regenerated':.35,'approved-train-derived-microclaims':.035}
    x=[];y=[];w=[];core=[]
    for r in rows:
        value=design(r,theta)
        n=sum(len(q['bounds']) for q,_ in value)
        amount=shape[r['source_dataset']]
        for b,packet in value:
            code,actual,wt=labels(b,r)
            for vector,(fraction,) in zip(packet[-1],actual,strict=True):
                x.append(vector)
                y.append((fraction,int(fraction>0)))
                core.append(amount==1.)
                w.append(amount/math.sqrt(n))
    x,y,w=np.asarray(x,float),np.asarray(y,float),np.asarray(w,float)
    assert np.max(abs(x))<2**24 and np.all(np.isfinite(x))
    out={};receipts=[]
    print('matrix',provenance['scheme'],provenance['k'],x.shape,pairs.cache_info(),now(),flush=True)
    for k,selection in enumerate([np.asarray(core),np.ones(len(core),bool)]):
        xx,yy,ww=x[selection],y[selection],w[selection]
        trees=ExtraTreesRegressor(n_estimators=80,max_depth=6,min_samples_leaf=6,max_features=.4,
                                  random_state=63011,n_jobs=1)
        trees.fit(xx,yy,sample_weight=ww)
        packed=export_forest(trees)
        ref=trees.predict(xx)
        exported=np.asarray([base.forest(packed,r) for r in xx.tolist()])
        err=float(abs(ref-exported).max())
        assert err<=1e-6
        out[str(k)]=packed
        receipts.append(dict(rows=len(xx),inputs=xx.shape[1],error=err,model=digest(packed),
                      data=hashlib.sha256(xx.tobytes()+yy.tobytes()+ww.tobytes()).hexdigest()))
    return dict(theta=theta,local=out),dict(fitted=receipts,sources=provenance,theta=digest(theta),model=digest(out))

def full(g,old):
    again,v,t,_,_,_=source()
    assert again==g
    rows,meta=admission(g,v,t,list(range(len(g))),'full',0)
    result=fit(rows,meta,old['theta'])
    pairs.cache_clear()
    return result
def coords(pred,x):return sum((rt.decide(p,x) for p in pred),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred)==1:
        bounds,m,u,v,q=pred[0]
        e=encode(res.harmonize((),m,0))
        ids=np.full((2,3,len(MIX),len(GATES),len(CUTS),2,len(WEIGHTS)),e,dtype=np.int32)
        for k in range(2):
            h,z=q[str(k)]
            for i in range(3):
                mask=np.asarray([rt.score(u[i],h,t) for t in MIX])[:,None]>=np.array(GATES)[None,:]
                if not mask.any():continue
                raw=[]
                for t in WEIGHTS:
                    values=rt.mix(v[i],z,t)
                    raw.append([[encode(res.harmonize(base.offsets(bounds,spans),m,0))
                                 for spans in den.options(bounds,values,cut)[:2]] for cut in CUTS])
                grid=np.asarray(raw).transpose(1,2,0)
                ids[k,i]=np.where(mask[:,:,None,None,None],grid[None,None,:,:,:],e)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,x)) for x in MENU])
    return mat()[ids]
def run():
    assert plan('K')==PLAN
    start=stage_start('K',['fitK63.py','admission63.py','local63.py','fitA63.py','resolve63.py','lean63.py',
            'facts63.py','ground63.py','monotone63.py','density63.py','continuity63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    prev=read(RUN/'A/training.json')
    assert rec['schemes']==prev['schemes'] and read(RUN/'A/lock.json')['training']==sha(RUN/'A/training.json')
    training={}
    signals={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            a,c,o=role(f,k)
            key=s+str(k)
            path=RUN/'K'/('checkpoint_'+key+'.z')
            original=prev['training'][key]
            assert digest(a)==original['fit_rows']
            if path.exists():
                done=unpack(path)
                assert done['start']==digest(start)
                assert done['origin']==original['sha']
                proof=done['proof']
                for side,ix in [('C',c),('T',o)]:
                    assert proof[side]==digest(done[side])
                    for i,q in zip(ix,done[side],strict=True):signals[s][side][i]=q
            else:
                rows,meta=admission(g,v,t,a,s,k)
                print('admission',key,len(rows),meta['used_sha'][:12],now(),flush=True)
                theta=original['theta']
                model,proof=fit(rows,meta,theta)
                done=dict(start=digest(start),origin=original['sha'],proof=proof)
                for side,ix in [('C',c),('T',o)]:
                    for i in ix:
                        signals[s][side][i]=[rt.predict(packet,model) for b,packet in design(g[i],theta)]
                    done[side]=[signals[s][side][i] for i in ix]
                    proof[side]=digest(done[side])
                pack(path,done)
            training[key]=proof
            print('K',s,k,proof['model'][:18],now(),flush=True)
    pairs.cache_clear()
    pack(RUN/'K/signals.z',signals)
    lock(RUN/'K/training.json',dict(utc=now(),schemes=rec['schemes'],training=training,signals=digest(signals),
            predecessor=sha(RUN/'A/training.json'),generator=GENERATOR))
    arrays={}
    for s,f in splits.items():
        grid=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):grid[(f[i]-1)%5]+=row_grid(table(r),signals[s]['C'][i])
        arrays[s]=grid
    chosen=freeze_grid('K',arrays,MENU,DIAG,True)
    evaluate_fold('K',g,splits,MENU,arrays,lambda s,side,n,x:coords(signals[s][side][n],x),chosen)
    print('K complete',now(),flush=True)
if __name__=='__main__':run()
