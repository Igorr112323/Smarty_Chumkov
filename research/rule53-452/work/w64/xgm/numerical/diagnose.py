"""Audit token-solver termination. Does not use evaluation metrics."""
from pathlib import Path
import os,sys,inspect
P=Path(__file__).resolve().parent
D=P.parent
sys.path.insert(0,str(D))
import fitxgm as a
from flow64 import *
assert sha(D/'start.json')=='125ed164a09d2539d498f37bb646d4664e869218c51bafad572d169b5f1e5f58'
assert sha(P/'plan.md')==read(P/'registration.json')['plan']
assert not any((D/p).exists() for p in ('results.json','training.json','full.json','lock.json'))
for k,h in read(D/'start.json')['inputs'].items():assert sha(D.parent/k)==h
TRAIL=[]
key=None
def measured(fun,x0,**kw):
    assert len(x0)==33 and kw['method']=='L-BFGS-B' and kw['options']['ftol']==1.e-12
    def assess():
        h=orig(fun,x0,**kw)
        before=float(fun(x0)[0]);loss,grad=fun(h.x)
        maxgrad=float(np.max(abs(grad)))
        assert h.success and h.status==0 and np.isfinite(h.x).all() and loss<=before+1e-10
        item=dict(target=key,before=before,after=float(loss),status=int(h.status),message=str(h.message),
                iterations=int(h.nit),maximum=maxgrad,ftol=kw['options']['ftol'],requirements=maxgrad<.002)
        TRAIL.append(item)
        if not item['requirements']:print(item,flush=True)
        return h,item
    h,item=assess()
    if not item['requirements']:
        assert 'REL' in item['message'].upper()
        kw['options']['ftol']=1.e-15
        h,second=assess();assert second['requirements']
        print('continued',second,flush=True)
    return h
if __name__=='__main__':
    files=[P/'plan.md',P/'registration.json',Path(__file__),D/'fitxgm.py',D/'firstprocess.log',D/'models/v70.json',D/'models/v71.json',D/'start.json',D/'isolation.json',D/'auxiliary.json']
    init={p.relative_to(D).as_posix():sha(p) for p in files}
    lock(P/'diagnostic-start.json',dict(utc=now(),source=init))
    orig=a.minimize;a.minimize=measured
    g,_,_,splits,groups,receipt=source_train()
    weights={i:1./len(cell) for cell in groups for i in cell}
    ids={i:k for k,cell in enumerate(groups) for i in cell}
    keys=[a.data_keys(r) for r in g]
    prep=[a.rt.xm.prep64(r['document_text'],r['model_output']) for r in g]
    for tag,part in splits.items():
        for k in range(5+int(tag=='v7')):
            idx=role(part,k)[0] if k<5 else list(range(len(g)))
            for z in sorted(set(part[i] for i in idx))+[-1]:
                inside=[i for i in idx if part[i]!=z]
                rest=[i for i in idx if part[i]==z]
                if rest:a.disjoint(inside,rest,ids,keys)
                key=(tag+str(k),z,len(inside))
                a.teach(inside,weights,g,prep)
    affected=sum(not t['requirements'] for t in TRAIL)
    assert affected and len(TRAIL)==46+affected and next(t for t in TRAIL if not t['requirements'])['target'][0]=='v72'
    body=dict(utc=now(),begin=sha(P/'diagnostic-start.json'),fits=46,failures=affected,steps=TRAIL,train_only=True,evaluation=False)
    print('diagnosed',affected,write_json(P/'diagnostic.json',body))
