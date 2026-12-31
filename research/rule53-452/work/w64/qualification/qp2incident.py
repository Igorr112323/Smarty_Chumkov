"""Pin the failed technical experiment. No documents or labels required."""
from pathlib import Path
import os,sys,json,hashlib,ast,math,collections
D=Path(__file__).resolve().parent
W=D.parent
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=D/'portable/techxp01'
assert not (p/'complete.json').exists()
src=p/'package/spanver/product.py'
tree=ast.parse(src.read_text(encoding='utf8'))
fn=[q for q in ast.walk(tree) if isinstance(q,ast.FunctionDef) and q.name=='_eval64']
assert len(fn)==1 and fn[0].lineno==1869
ns=dict(math=math)
exec(compile(ast.Module(body=fn,type_ignores=[]),str(src),'exec'),ns)
summary={}
for key in ['full']+[s+str(i) for s in ('v7','gkf') for i in range(5)]:
    path=W/'xp/models'/(key+'.json')
    net=json.loads(path.read_bytes())['forest']['W']
    shapes=collections.Counter(str((len(a),len(b))) for a,b in net[1])
    verdict=None
    try:ns['_eval64']([0]*512,net)
    except ValueError as e:verdict=str(e)
    assert bool(verdict)==bool(shapes['(1, 2)'])
    summary[key]=dict(weights=h(path),sizes=shapes,failure=verdict)
assert sum(bool(s['failure']) for s in summary.values())==8
j=dict(script=h(Path(__file__)),start=h(p/'start.json'),product=h(src),original_line=fn[0].lineno,
             samples='synthetic x=0',measured=False,original_run='qchild64.py fit_call ValueError',status='failed',
             available_for_qualification=False,observations=summary)
with (p/'incident.json').open('x',encoding='utf8',newline='\n') as f:json.dump(j,f,sort_keys=True,indent=2)
print(h(p/'incident.json'),sum(bool(s['failure']) for s in summary.values()),summary['v71']['failure'])
