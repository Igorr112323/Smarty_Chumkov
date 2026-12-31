"""Technical equivalence of L2. Parent L1 and the timing controller stay frozen."""
from system65 import *
import lazy65 as l1
from lean import lean65 as l2
D=U/'lazy2'
REG='72102f0ec54f3c4b9fb9a6344b6ea17e043a9a6ec432bc09eba1c9f910c84b3a'
PRG=Path(__file__).resolve()
def verify():
    assert sha(D/'registration.json')==REG
    r=read(D/'registration.json')
    for n,h in r['pins'].items():assert sha(U/n)==h
    assert Path(l2.__file__).resolve()==U/'lean/lean65.py' and Path(l1.__file__).resolve()==U/'lazy65.py'
    assert sha(D/'plan.md')==r['plan']
    return dict(script=sha(PRG),reg=REG,lazy=l1.verify(),core=l2.registered())
def stage(files,meta):
    return complete(*l1.stage(files,meta),more=('balance',))
def complete(files,meta,more):
    note=verify()
    name='spanver/rule53.py'
    if meta['family'] in more and meta['index']!=0:
        assert name not in meta['lazy']['changes'] and b'def _direct(' not in files[name]
        transformed=l1.early_rule(files)
        meta['lazy']['changes'][name]=dict(before=H(files[name]),after=H(transformed))
        files[name]=transformed
    previous=files.copy()
    out,recipe=l2.apply(files,meta)
    assert set(out)-set(previous)==set(l2.ADDITIONS) and set(previous)<=set(out)
    assert set(k for k in previous if previous[k]!=out[k])=={l2.EV,l2.CAL}
    assert out[l2.CURVE]==previous[l2.CURVE]
    assert recipe['route']=='index+request+lazy1+lean2'
    assert all(H(out[k])==r['after']for k,r in recipe['lean']['changes'].items())
    recipe['lean_version']=note['reg'];recipe['lean_program']=note['script']
    return out,recipe
extra_data=l1.extra_data
def build(tag):
    assert re.fullmatch('l2[a-z0-9]*',tag)
    start=verify();out=D/tag
    old=CACHE/'i2';box=old/'copy-1'
    previous=read(old/'complete.json')['receipt']
    assert previous==read(box/'receipt.json') and previous['zip']==sha(box/'spanver-0.2.3+rule53.zip')
    pairs=extra_data()
    launch=once(out/'start.json',dict(utc=now(),control=start,baseline=previous['zip'],synthetic=True,cases=len(pairs),data=digest(pairs)))
    new=two_copies(out,'width',347,'index',stage)
    assert all(new['recipe'][n]==previous['recipe'][n]for n in ('method','index','settings','fold','model','D1','gate','fast','history'))
    assert new['web']==previous['web']
    results={};values={}
    for ver in VERSIONS:
        actual=candidate(out/'copy-1',ver,pairs,new)
        ref=candidate(box,ver,pairs,previous)
        x=actual.pop('outputs');y=ref.pop('outputs')
        assert actual['scalar_features']==ref['scalar_features']
        assert jbytes(x)==jbytes(y) and actual['paths']==ref['paths']
        results[ver]=once(out/(ver+'.json'),dict(utc=now(),input=launch,pre=ref,post=actual,digest=digest(x),equal=True))
        values[ver]=x
        print('Verified L2',ver,len(x),digest(x),flush=True)
    paired=compare_env(values)
    assert verify()==start
    print('Proof',once(out/'complete.json',dict(utc=now(),receipt=new,start=launch,proof=results,comparison=paired)),paired,flush=True)
if __name__=='__main__':build(*sys.argv[1:])
