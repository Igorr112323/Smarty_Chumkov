"""Preregistered open-only assessment. This module never resolves an acceptance dataset."""
import os,sys,hashlib,itertools,math,struct,zlib,json
from pathlib import Path
from fractions import Fraction as F
import numpy as np

CODE=Path(__file__).resolve().parent
ROOT=Path(os.environ['ROOT_PROJECT']).resolve()
RUN=Path(os.environ['WORK63']).resolve()
PLANS=Path(os.environ.get('PLANS63',RUN/'plans')).resolve()
sys.path[:0]=[str(CODE),str(ROOT),str(ROOT/'tools/wave62')]
from common62 import (registry,partitions,evaluate,counts,vec,unvec,brief,compute,scores,margins,
                      passes,digest,jbytes,read,sha,now,save,pack,unpack)
from grid62 import mockup,contribution,test_set,table

SCHEMES=('v7','gkf')
GLOBAL='5103c65290d3c66981c2f9bdfc1a26f57c77a6b29fd4feca2656467e2a16fb2b'
SELECTION='8b26cdf4ce962fff5ebad4aa4c9a7a7e9a4c3631afa636ff8ad9f0530c71478f'
def plan(stage):
    for k in ('','selection',stage):
        p=PLANS/k
        reg=read(p/'registration.json')
        assert sha(p/'plan.md')==reg['plan_sha256']
        assert reg['global_sha256']==GLOBAL
        if k=='selection':assert reg['plan_sha256']==SELECTION
    return reg['plan_sha256']
def lock(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        prev=read(p)
        if 'utc' in obj:obj=dict(obj,utc=prev['utc'])
        if prev!=json.loads(jbytes(obj)):
            raise RuntimeError('different from existing lock '+str(p))
        return prev
    with p.open('xb') as f:
        f.write(jbytes(obj))
        f.flush()
        os.fsync(f.fileno())
    return read(p)
def stage_start(stage,files,menu,diag):
    base=RUN/stage
    h=plan(stage)
    hashes={p:sha(CODE/p) for p in sorted(set(files)|{'common63.py'})}
    return lock(base/'start.json',dict(utc=now(),files=hashes,global_sha=GLOBAL,plan=h,selection=SELECTION,
                                      combinations=len(menu),menu=digest(menu),diagnostics=diag))
def source():
    g,v,t,prov=registry()
    splits,groups,receipt=partitions(g,v,t,prov)
    return g,v,t,splits,groups,receipt
def role(f,k):
    tr=[i for i,v in enumerate(f) if v!=k and v!=(k+1)%5]
    cal=[i for i,v in enumerate(f) if v==(k+1)%5]
    test=[i for i,v in enumerate(f) if v==k]
    assert len(set(tr+cal+test))==len(tr+cal+test)==len(f)
    return tr,cal,test

def rank63(slices,strategy='S'):
    z=[scores(c) for c in slices]
    dm=[margins(a) for a in z]
    mm=[(j-F(11,20),g-F(29,50),h-F(13,20),F(7,20)-q,F(3,10)-r,F(1,5)-s) for f,g,h,q,r,s,j,b in z]
    def shortfall(ms):return min(sum(min(u,0) for u in m) for m in ms)
    t=shortfall(dm)
    e=min(map(min,dm))
    w=min(3*f+4*g+h+2*j+b-q-r for f,g,h,q,r,s,j,b in z)
    j=min(u[6] for u in z)
    tail=(-max(u[3] for u in z),-max(u[4] for u in z))
    if strategy=='W':return (t,w,e,j,*tail)
    if strategy=='M':return (t,shortfall(mm),min(map(min,mm)),w,e)
    assert strategy=='S'
    return (t,e,w,j,min(u[7] for u in z),min(u[2] for u in z),*tail)
def approx(a):
    n=a.shape[0]
    t=a[:,:24].astype(np.float64).reshape(n,6,4)
    tp,fp,fn,tn=t.transpose(2,1,0)
    f,b,j,g,h,_=2*tp/np.maximum(1,2*tp+fp+fn)
    q,r,s=(fp/np.maximum(1,fp+tn))[3:]
    dm=np.array((f-.5,g-.5,h-.5,.4-q,.4-r,.4-s))
    mm=np.array((j-.55,g-.58,h-.65,.35-q,.30-r,.20-s))
    w=3*f+4*g+h+2*j+b-q-r
    return (np.minimum(dm,0).sum(0),dm.min(0),w,j,b,h,-q,-r,np.minimum(mm,0).sum(0),mm.min(0))
def pick(arrays,policy='S',conservative=False,fast=True):
    indices=np.arange(len(arrays[0]))
    if conservative:
        for a in arrays:
            indices=indices[(20*a[indices,13]<=7*(a[indices,13]+a[indices,15]))&
                            (10*a[indices,17]<=3*(a[indices,17]+a[indices,19]))]
    if fast and len(indices)>12:
        keys=np.min(np.array([approx(a[indices]) for a in arrays]),axis=0)
        for k in {'S':[0,1,2,3,4,5,6,7],'W':[0,2,1,3,6,7],'M':[0,8,9,2,1]}[policy]:
            line=keys[k]
            high=np.max(line)
            mask=line>=high-1e-9
            # Re-rank all near-ties exactly. Do not use secondary keys for
            # entries whose primary components could differ by less than eps.
            if not np.all(mask):
                assert high-float(line[~mask].max())>1e-10
                indices=indices[mask]
                keys=keys[:,mask]
            if len(indices)<=12 or np.ptp(keys[k])>0:break
            # For exact ratios with floating collisions, return to rationals
            # unless the underlying raw rows are identical on this key.
            if k!=0 or high!=0.:break
    best=None
    decision=None
    seen=set()
    for i in indices:
        row=tuple(a[i,:24].tobytes() for a in arrays)
        if row in seen:continue
        seen.add(row)
        rank=rank63([unvec(a[i]) for a in arrays],policy)
        if best is None or rank>best:best=rank;decision=int(i)
    return decision
def select(arrays,menu,diag):
    sums=[a.sum(axis=0,dtype=np.int64) for a in arrays.values()]
    chosen={k:pick(sums,k) for k in ('S','W','M')}
    chosen['filtered']=pick(sums,'S',True)
    frozen=list(dict.fromkeys(i for i in [*chosen.values(),*diag] if i is not None))
    nested={s:[pick([a[k]]) for k in range(5)] for s,a in arrays.items()}
    defs={str(i):menu[i] for i in sorted(set(frozen+sum(nested.values(),[])))}
    return dict(utc=now(),chosen=chosen,nested=nested,frozen=frozen,definitions=defs,menu=digest(menu),
                size=len(menu),C={s:{str(i):list(map(int,a[:,i].sum(0))) for i in frozen} for s,a in arrays.items()})
def grid_sha(a):
    return {s:hashlib.sha256(x.astype('<i4',copy=False).tobytes('C')).hexdigest() for s,x in a.items()}
def storegrid(stage,arrays,keep=False):
    from storage62 import packgrid,unpackgrid
    base=RUN/stage
    chk=grid_sha(arrays)
    if keep:
        binary=packgrid(arrays)
        assert grid_sha(unpackgrid(binary))==chk
        out=base/'grid.g63'
        if out.exists():
            assert out.read_bytes()==binary
        else:out.write_bytes(binary)
    return chk
def total25(m):
    return vec(counts(m))+(m['fragment_candidate_level']['out_of_universe_predictions'],)
def slim(one):
    return dict(total=total25(one['total']),folds=[total25(x) for x in one['folds']],
                coords=one['coords'],passed_folds=one['passed_folds'])
def evaluate_fold(stage,g,splits,menu,arrays,predict,locked):
    """Always use the source evaluator for every frozen recipe and every fold."""
    base=RUN/stage
    metrics={}
    forecasts={}
    for s,f in splits.items():
        for side in ('C','T'):
            assigned=[(k-(side=='C'))%5 for k in f]
            scope=s+'.'+side
            metrics[scope]={}
            forecasts[scope]={}
            for i in locked['frozen']+['nested']:
                ids=locked['nested'][s] if i=='nested' else [i]*5
                pred=[predict(s,side,n,menu[ids[k]]) for n,k in enumerate(assigned)]
                rec=slim(test_set(g,pred,assigned))
                if side=='C':
                    for k,v in enumerate(rec['folds']):
                        assert v==tuple(arrays[s][k,ids[k],:]),(stage,s,k,i)
                metrics[scope][str(i)]=rec
                forecasts[scope][str(i)]=pred
                if side=='T':print(stage,scope,i,brief(unvec(rec['total'])),rec['passed_folds'],flush=True)
    report=dict(utc=now(),protocol_version='1.0.0',lock=sha(base/'lock.json'),metrics=metrics)
    lock(base/'results.json',report)
    pack(base/'coords.z',forecasts)
    return report
def freeze_grid(stage,arrays,menu,diag,keep=False):
    base=RUN/stage
    chk=storegrid(stage,arrays,keep)
    decision=select(arrays,menu,diag)
    decision.update(grid_sha=chk,start=sha(base/'start.json'),training=sha(base/'training.json'))
    locked=lock(base/'lock.json',decision)
    print(stage,'frozen before T',sha(base/'lock.json'),locked['chosen'],now(),flush=True)
    return locked

