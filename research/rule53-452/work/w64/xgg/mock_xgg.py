"""Smoke checks on purely synthetic numerical data, without a call to source_train()."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg')
for p in list(D.glob('*.py'))+list((D/'core/spanver').glob('*.py')):
    compile(p.read_bytes(),str(p),'exec')
import fit_xgg as f
import numpy as np
assert not (D/'start.json').exists()
f.train.checks()
f.privileged.verify(f.reg)
n=130
gen=np.random.default_rng(20261229)
g=[{'spans':([{'start':0,'end':8 if i%4==0 else 2}] if not i%2 else [])} for i in range(n)]
ids={j:j//2 for j in range(n)}
w={j:.5 for j in ids}
extended=[(None,None,[([(0,0),(2,9)],)]) for _ in ids]
rows={j:(float(gen.uniform(.5,.9)),gen.integers(-2500,12000,32).tolist()) for j in ids}
evidence=gen.integers(-2000,5000,(n,2,10)).tolist()
model,log=f.solver.learn(list(ids),g,w,ids,extended,rows,evidence)
assert len(model[2])==10 and log['classes']==[65,33,32]
copy,other=f.solver.learn(list(ids),g,w,ids,extended,rows,evidence)
assert f.jbytes((model,log))==f.jbytes((copy,other))
assert all(x['balances']['excluded']>0 for g in log['objectives'].values() for x in g['branches'])
assert len(f.inputs())>50
print('Validated inputs',len(f.inputs()),'synthetic tasks',len(model[2])*3,'exact numerical replay',log['replay'])
