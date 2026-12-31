"""Materialize authored cases and stage digests without loading the tested code."""
import sys,os,json,pathlib,hashlib,collections,datetime,importlib.util
P=pathlib.Path(__file__).resolve().parent
assert __debug__ and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.isolated and P.drive=='F:'
assert P==pathlib.Path(os.environ['WORK64'])/'relations'
def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def new(p,x):
    with p.open('xb') as f:
        f.write((json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode('utf8'))
    return h(p)
def read(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def module(p):
    spec=importlib.util.spec_from_file_location(p.stem,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
def main():
    g=module(P/'examples.py')
    examples=g.examples()
    labels=collections.Counter(q['expect'][0] for q in examples)
    assert labels['add']>=40 and labels['clear']>=40 and labels['keep']>=20
    assert len(examples)>=100 and all(isinstance(q['answer'],str) and isinstance(q['doc'],str) for q in examples)
    assert all((d['expect'][1]<d['expect'][2]<=len(d['answer']) if d['expect'][0]=='add' else d['expect'][1:]==[0,0]) for d in examples)
    reg=read(P/'registration.json')
    assert h(P/'plan.md')==reg['plan']
    table=dict(cases=examples,timing=g.time_examples(),invalid=g.limits())
    stats=dict(utc=now(),plan=reg['plan'],registration=h(P/'registration.json'),generator=h(P/'examples.py'),
        compiler=h(P/'prepare.py'),counts=labels,total=len(examples),groups=len({q['tag'] for q in examples}),
        synthetic_sha=new(P/'synthetic.json',table),synthetic_only=True)
    print(new(P/'cases.json',stats),stats)
if __name__=='__main__':main()
