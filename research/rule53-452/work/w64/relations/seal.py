"""Freeze additional original probes. All paths relative to this study directory."""
import sys,pathlib,collections
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from prepare import P,h,new,read,now,module
name=sys.argv[1]
assert name.isidentifier() and name.isascii()
d=P/name
assert d.resolve()==d
g=module(d/'examples.py')
cases=g.examples()
def pairs(xs):return {(q['doc'],q['answer']) for q in xs}
orig=read(P/'synthetic.json')['cases']
assert len(pairs(cases))==len(cases)
assert not pairs(cases)&pairs(orig)
count=collections.Counter(q['expect'][0] for q in cases)
assert count['add']>=25 and count['clear']>=25 and count['keep']>=40 and len(cases)>=100
for q in cases:
    op,a,b=q['expect']
    assert 0<=a<b<=len(q['answer']) if op=='add' else a==b==0
reg=read(d/'registration.json')
assert h(d/'plan.md')==reg['plan']
table=dict(cases=cases,timing=g.time_examples(),invalid=g.limits())
meta=dict(utc=now(),plan=reg['plan'],registration=h(d/'registration.json'),generator=h(d/'examples.py'),
          compiler=h(P/'seal.py'),counts=count,total=len(cases),groups=len({q['tag'] for q in cases}),
          synthetic_sha=new(d/'synthetic.json',table),synthetic_only=True)
print(new(d/'cases.json',meta),meta)
