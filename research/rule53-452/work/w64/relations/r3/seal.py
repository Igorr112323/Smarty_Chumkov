"""Append new study cases without modifying the regression suites."""
import pathlib,sys,collections
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from prepare import h,new,read,now,module,P
assert D==P/'r3' and h(D/'plan.md')==read(D/'registration.json')['plan']
g=module(D/'examples.py')
table=dict(cases=g.examples(),timing=g.time_examples(),invalid=g.limits())
allcases=table['cases']
counts=collections.Counter(x['expect'][0] for x in allcases)
groups=len({x['tag'] for x in allcases})
assert len(allcases) >=120 and counts['add']>=30 and counts['keep']>=40 and counts['clear']>=25 and groups>=10
def keys(xs):
    return {(x['doc'],x['answer']) for x in xs}
fresh=keys(allcases)
assert len(fresh)==len(allcases)
for p in (P,P/'challenge',P/'r2'):
    assert not keys(read(p/'synthetic.json')['cases'])&fresh
for x in allcases:
    label,i,j=x['expect']
    assert 0<=i<j<=len(x['answer']) if label=='add' else i==j==0
    assert len(x['doc'])<=65536 and len(x['answer'])<=4096
meta=dict(utc=now(),plan=h(D/'plan.md'),registration=h(D/'registration.json'),generator=h(D/'examples.py'),
          compiler=h(D/'seal.py'),counts=counts,total=len(allcases),groups=groups,
          synthetic_sha=new(D/'synthetic.json',table),synthetic_only=True)
print(new(D/'cases.json',meta),meta)
