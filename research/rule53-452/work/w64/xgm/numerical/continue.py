"""Fall back to tighter token-optimizer convergence only for documented round-off stops."""
import os,sys
from pathlib import Path
P=Path(__file__).resolve().parent
D=P.parent
sys.path.insert(0,str(D))
import fitxgm as a
from flow64 import *
assert __debug__ and sys.argv[1:]==['fit'] and D==a.D
assert sha(D/'start.json')=='125ed164a09d2539d498f37bb646d4664e869218c51bafad572d169b5f1e5f58'
assert sha(P/'plan.md')==read(P/'registration.json')['plan']=='36df0742211878673678b0fcbf03a10b1fc1f013c39b043a81efa792e5919859'
assert sha(P/'diagnostic.json')=='17e359d9ae7590d937600c51f22bafddb2cd6ff20086a6dbd183754fab285449'
proof=read(P/'diagnostic.json')
assert proof['begin']==sha(P/'diagnostic-start.json')
assert proof['train_only'] and not proof['evaluation'] and proof['failures']>0 and proof['fits']==46
files=read(P/'diagnostic-start.json')['source']
for p,h in files.items():assert sha(D/p)==h,p
assert all(not (D/p).exists() for p in ('training.json','results.json','lock.json','complete.json','full.json'))
assert set(q.name for q in (D/'models').glob('*.json'))=={'v70.json','v71.json'}
st=read(D/'start.json')
for p,h in st['inputs'].items():assert sha(D.parent/p)==h,p
assert st['menu']==sha(D/'menu.json') and jbytes(read(D/'menu.json')['menu'])==jbytes(a.MENU)
assert sha(D/'plan.md')==st['plan'] and sha(D/'registration.json')==st['registration']
pinned={s.relative_to(D).as_posix():sha(s) for s in [P/'plan.md',P/'registration.json',P/'diagnostic-start.json',P/'diagnostic.json',
         P/'diagnose.py',Path(__file__).resolve(),D/'firstprocess.log',D/'models/v70.json',D/'models/v71.json',D/'fitxgm.py',D/'start.json']}
reg=lock(D/'continuation.json',dict(utc=now(),start=sha(D/'start.json'),reason='token_likelihood_relative_stop',
    inputs=pinned,optimizer='L-BFGS-B',original=1e-12,exception=1e-15,maximum_gradient_exclusive=.002,limit=400,
    unchanged_policy=True,prior_grid_not_finished=True))
stamp=sha(D/'continuation.json')
def check_origin(folder,menu,inputs,meta):
    assert folder==D and jbytes(menu)==jbytes(a.MENU)
    assert jbytes(meta)==jbytes(st['definition'])
    current={p.relative_to(D.parent).as_posix():sha(p) for p in list(inputs)+[D.parent/'flow64.py',D.parent/'data64.py']}
    assert current==st['inputs']
    print('XGM original start, menu and files confirmed',stamp,now(),flush=True)
    return st
steps=[];attempts=[]
orig=a.minimize
def solve(fn,x0,**kw):
    h=orig(fn,x0,**kw)
    if len(x0)!=33:return h
    assert kw['method']=='L-BFGS-B' and kw['options']==dict(maxiter=400,ftol=1e-12,gtol=1.e-7,maxls=40)
    v,g=fn(h.x)
    val=float(np.max(abs(g)))
    assert h.status==0 and h.success and np.isfinite(h.x).all() and v<=fn(x0)[0]+1.e-10
    saved=dict(first=val,before=float(v),step=int(h.nit),ok=val<.002)
    if val>=.002:
        assert 'REL' in h.message.upper()
        assert any(e['maximum']==val and e['after']==float(v) and not e['requirements'] for e in proof['steps'])
        kw['options']['ftol']=1.e-15
        h=orig(fn,x0,**kw)
        v,g=fn(h.x)
        saved.update(tight=float(np.max(abs(g))),after=float(v),n=int(h.nit))
        assert saved['tight']<.002 and h.success and h.status==0 and v<=fn(x0)[0]+1.e-10
        attempts.append(len(steps))
    steps.append(saved)
    return h
def once(p,data):
    if p==D/'isolation.json':
        assert jbytes(data)==jbytes(read(p))
        return read(p)
    if p in (D/'training.json',D/'full.json',D/'complete.json'):
        assert sha(D/'continuation.json')==stamp
        for q,h in pinned.items():assert sha(D/q)==h,q
        data=dict(data,continuation=stamp)
        if p==D/'training.json':
            assert len(steps)==80
            for i in range(0,80,8):assert steps[i:i+4]==steps[i+4:i+8]
            data['token_solver']=dict(steps=steps.copy(),strict_attempts=attempts.copy())
        if p==D/'full.json':
            assert len(steps)==92 and steps[80:86]==steps[86:] and len(attempts)==2*proof['failures']
            data['token_solver']=dict(steps=steps[80:],strict_attempts=[t for t in attempts if t>=80])
    return lock(p,data)
a.begin=check_origin
a.minimize=solve
a.lock=once
a.main()
