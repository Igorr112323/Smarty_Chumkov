"""Check both documented name fields, and only them, for equivalence on short calls."""
from qpaths64 import D,BASE,read,digest,sha,jbytes,safe_file
from copy import deepcopy
from pathlib import Path
import ast,sys
A=D/'names'
assert sha(A/'plan.md')==read(A/'registration.json')['plan']=='8c7dd4ceb9f8b93172cb602d44a1967ce45a8532d6a4eda44a93ca3df58d1598'
assert sha(A/'initial.json')=='729cb738a705f0ff53e6501225511dfd2b728962f9ef4000359e9326e3f9c456'
labels={'method','detector'}
def structure(product):
    tree=ast.parse(safe_file(product).read_bytes())
    fn,=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='_run_plugin64']
    constructors=[f for f in ast.walk(fn) if isinstance(f,ast.Call) and isinstance(f.func,ast.Name) and f.func.id=='dict' and any(a.arg in labels for a in f.keywords)]
    box,=constructors
    assert {a.arg:ast.unparse(a.value) for a in box.keywords if a.arg in labels}==dict.fromkeys(labels,"cfg['name']")
def bind(pins):
    items=[A/'plan.md',A/'registration.json',A/'initial.json',Path(__file__)]
    for case,q in read(A/'initial.json').items():
        folder=D/'portable'/case
        code=folder/'package/spanver/product.py'
        assert sha(folder/'start.json')==q['start'] and sha(code)==q['product']
        assert read(folder/'start.json')['info']['name']==q['model']
        structure(code)
        items.extend([folder/'start.json',code])
    for p in items:pins[p.relative_to(BASE).as_posix()]=sha(p)
def fields(rows,name):
    assert len(rows)>0
    for row in rows:
        meta=row['meta']
        assert meta['path']=='plugin64' and meta['method']==name==meta['detector']
def compare(rows,actual,reference,expected):
    assert actual!=reference
    fields(rows,actual)
    raw=jbytes(rows)
    assert digest(rows)!=expected
    copy=deepcopy(rows)
    for old,new in [(actual,reference),(reference,actual)]:
        for r in copy:
            for k in labels:
                assert r['meta'][k]==old
                r['meta'][k]=new
        fields(copy,new)
        if new==reference:assert digest(copy)==expected
    assert jbytes(copy)==raw==jbytes(rows)
    return expected
def test():
    pins={};bind(pins)
    a='TECH-XGO-5';b='TECH-XGJ-799'
    original=[dict(meta=dict(path='plugin64',method=b,detector=b,token_feature_means=[.25]),spans=[dict(start=1,end=2,type='quantity',risk=.5)],answer_risk=.5)]
    other=deepcopy(original)
    other[0]['meta'].update(method=a,detector=a)
    h=digest(original)
    assert compare(other,a,b,h)==h
    checks=[(('meta','method'),b),(('meta','detector'),b),(('meta','path'),'E2-'),(('meta','token_feature_means'),[.5]),
        (('spans',0,'type'),'entity'),(('spans',0,'start'),0),(('spans',0,'end'),4),
        (('answer_risk',),.44),(('spans',0,'risk'),.112),(('extra',),False)]
    for path,val in checks:
        copy=deepcopy(other);t=copy[0]
        for f in path[:-1]:t=t[f]
        t[path[-1]]=val
        try:compare(copy,a,b,h)
        except AssertionError:continue
        raise AssertionError(path)
    print('Two names. Audited source files',len(pins),'fault injections rejected',len(checks))
if __name__=='__main__':
    assert sys.argv[1:]==['test'];test()
