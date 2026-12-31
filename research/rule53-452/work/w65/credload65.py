"""Load a registered context and bind a stack trained with the identical A and excluded keys."""
from start65 import *
import ctxload65 as parent
GP=parent.GP
GDIR=parent.GDIR
TRAIN=U/'credit/a1'
REG='ebcdcb20bf8eabb5d35d21635883a6d9d963af7cafed68de2dbe17f16f9bed45'
CODE='b29bdc548d2abc4556438d175f49ccec21c4bee8fd7a6f660760ba1c2970a374'
CRE='e0c7bb3c54ee7deb81ed854bfb52c28bba54a0b07b7a03c1efe772f0035013fa'
BASE='8e8f327b065fba8ecf9185d53077c51299e883854f2172f6763510d04bbfdf0d'
def context_init(key,tag):
    assert key==BASE and tag=='a1'
    previous=parent.context_init(key,tag)
    assert sha(TRAIN.parent/'registration.json')==REG
    assert sha(TRAIN.parent/'entry.json')==CODE
    assert sha(TRAIN.parent/'plan.md')==read(TRAIN.parent/'registration.json')['plan']
    for f,h in read(TRAIN.parent/'entry.json')['programs'].items():assert sha(U/f)==h
    assert sha(TRAIN/'complete.json')==CRE
    r=read(TRAIN/'complete.json')
    assert not r['metrics'] and r['trained']==11 and r['inputs']['gfit']==key
    assert sha(TRAIN/'start.json')==r['start']
    assert r['inputs']['entry']==CODE and r['inputs']['reg']==REG
    assert set(r['proof'])==set(FOLDNAMES+['full'])
    return previous
def attachment(label,ref):
    assert label==ref['label'] and label in FOLDNAMES+['full']
    out=TRAIN/label
    assert sha(TRAIN/'complete.json')==CRE
    signed=read(TRAIN/'complete.json')
    assert sha(out/'complete.json')==signed['proof'][label]
    proof=read(out/'complete.json')
    assert proof['verified']==sha(TRAIN/'verified.json')
    assert proof['start']==sha(out/'start.json')
    start=read(out/'start.json')
    assert proof['fit']==start['fit']==ref['fit_rows']
    assert start['fast']==ref['part']['fast'] and start['parent']==sha(U/'refit/first'/label/'complete.json')
    assert start['launch']==signed['start']
    assert proof['training']==start['n']==ref['training_lengths'][0]
    assert start['active']==proof['gp']==sha(GDIR/'a1'/label/'active.json')
    assert proof['prior_equal'] and proof['fit_twice']
    assert len(proof['fast'])==(5 if label=='full' else 3)
    assert all(q['overlap']==0 and sum(q['count'])==proof['training']for q in proof['fast'])
    assert sum(q['count'][1]for q in proof['fast'])==proof['training']
    assert proof['loss']['n']+sum(proof['excluded'].values())==proof['training']
    assert max(q['error']for q in proof['loss']['fits'])<1.e-4
    assert sha(out/'weights.json')==proof['weights']
    model=read(out/'weights.json')
    assert model['scale']==1000000 and len(model['heads'])==4
    assert [n for n,_,_ in model['heads']]==[42,42,98,98]
    for n,(mu,s),b in model['heads']:
        assert len(mu)==len(s)==n and len(b)==5 and all(len(row)==n+1 for row in b)
    return model
def load(fold,info,reg,tag):
    assert reg==BASE and tag=='a1'
    prior=parent.load(fold,info,reg,tag)
    assert 'credit65' not in prior
    return dict(prior,credit65=attachment(fold,info))
