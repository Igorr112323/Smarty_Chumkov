"""Compatibility and operation counts. No product import, no timing APIs."""
from pathlib import Path
from collections import Counter
import ast
import hashlib
import json
import os
import re
import sys
import traceback
import zlib

HERE=Path(__file__).resolve().parent
assert HERE==Path('F:/Smarty_Chumkov_work/work/w65/facts/fast')
assert Path(os.environ['TEMP']).resolve()==HERE/'scratch'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.flags.utf8_mode and not sys.flags.optimize
assert len(sys.argv)==2 and re.fullmatch('[a-z][a-z0-9]{1,20}',sys.argv[1])
ABI=sys.version.split()[0]
assert ABI in ('3.10.11','3.12.14')
OUT=HERE/'runs'/sys.argv[1]/ABI
OUT.mkdir(parents=True)
sys.path.insert(0,str(HERE))

def digest(data):
    return hashlib.sha256(data).hexdigest()
def encode(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(f,v):
    b=encode(v)+b'\n'
    with (OUT/f).open('xb')as fd:
        fd.write(b)
    return digest(b)
def packed(b):
    z=zlib.compressobj(9,zlib.DEFLATED,-15)
    d=z.compress(b)+z.flush()
    assert zlib.decompress(d,-15)==b
    return dict(raw=len(b),deflate9=len(d),sha256=digest(b))
def load(source,old):
    tree=ast.parse(source)
    names=[]
    for n in tree.body:
        if isinstance(n,ast.Assign):ast.literal_eval(n.value)
        elif isinstance(n,ast.FunctionDef):
            assert not n.decorator_list and not n.args.defaults
            names.append(n.name)
        elif isinstance(n,ast.Import):
            assert [i.name for i in n.names]==['re']
        else:assert isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant)
    assert names==['evidence','conflict','_evaluate' if old else 'prepare']
    assert not any(isinstance(n,(ast.Global,ast.ImportFrom))for n in ast.walk(tree))
    box={'__name__':'previous' if old else 'accelerated'}
    exec(compile(source,box['__name__']+'.py','exec'),box)
    return box
def cases(files):
    for suite,rows in json.loads(files['../r3/oracle.json']).items():
        assert len(rows)==dict(original=461,additional=232,new=642,conflict=79)[suite]
        for key,a,d,w in rows:
            yield suite,key,a,d,[],('same' if suite=='conflict' else w),(w if suite=='conflict' else 'same')
    node,=[v for v in ast.parse(files['../r3/follow.py']).body if isinstance(v,ast.FunctionDef) and v.name=='cases']
    box={}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'previous_follow.py','exec'),box)
    for key,a,d,w in box['cases']():
        yield 'supplement',key,a,d,[],w,'same'
    for case in json.loads(files['../../factcheck/oracle.json']):
        yield 'paired',case['id'],case['answer'],case['document'],[],'same','same'
    import fresh
    for record in fresh.rows():
        yield 'new_local',*record

def pair(v,c):
    assert type(c)is bool
    if v is not None:
        assert type(v)is tuple
        last=-1
        for cell in v:
            assert type(cell)is tuple and len(cell)==3
            l,r,k=cell
            assert type(l)is type(r)is int and last<l<=r and type(k)is str
            last=r
    return v,c
def controls(old,new):
    import fresh
    a,d,parts=fresh.workload()
    def collect(optimized,answer,doc,pieces):
        calls=Counter(document=0,answer=0,fragment=0)
        def hook(frame,event,arg):
            if event=='call' and frame.f_code.co_name=='sentence':
                s=frame.f_locals['text']
                calls['document' if s is doc else 'answer' if s is answer else 'fragment']+=1
        assert sys.getprofile() is None
        sys.setprofile(hook)
        try:
            if optimized:
                probe=new['prepare'](doc)
                assert not sum(calls.values())
                out=[probe(answer),probe(answer,True)]
                out.extend(probe(s)for s in pieces)
            else:
                out=[old['evidence'](answer,doc),old['conflict'](answer,doc)]
                out.extend(old['evidence'](s,doc)for s in pieces)
        finally:
            sys.setprofile(None)
        return calls,out
    stats={}
    for name,ans,doc,pieces in [('regular',a,d,parts),('bad_document',a,d+' Смена в 31:99.',parts),
                                ('invalid_answer','Возможно?',d,parts),('long_answer','я'*2501,d,[]),
                                ('long_document',a,'я'*24001,[])]:
        c,x=collect(False,ans,doc,pieces)
        e,y=collect(True,ans,doc,pieces)
        assert x==y
        stats[name]=dict(old=dict(c),new=dict(e))
    assert stats['regular']['old']==dict(document=540,answer=8,fragment=4)
    assert stats['regular']['new']==dict(document=90,answer=4,fragment=4)
    assert stats['bad_document']['new']['document']==91
    assert stats['invalid_answer']['new']['document']==90
    assert not any(sum(stats[w]['new'].values())for w in ('long_answer','long_document'))
    return stats

def main():
    r=(HERE/'registration.json').read_bytes()
    begin=save('begin.json',dict(abi=ABI,registration=digest(r),tag=sys.argv[1]))
    pins=json.loads(r)['sha']
    assert pins['plan.md']=='4cea6dc60cdfd672e2aa550771215d898419921369c0133c5ff3adcd2d6f752c'
    assert pins['../r3/oracle.json']=='e4f9efeb8210d2ef3be90ff4f141cc6c12e94003900395b45c42b490d0f703d8'
    assert pins['../r3/follow.py']=='7ca4e9faef5613ef026f0ec79522f8a665875ad407bbe4d4a4e4f306266dd588'
    assert pins['../../factcheck/oracle.json']=='3977563a1fe561f05ae0cc58626510186d50453446a1abf72a1e28f456fe0427'
    files={}
    for f,h in pins.items():
        b=(HERE/f).read_bytes()
        assert digest(b)==h,f
        files[f]=b
    import build
    r3=files['../r3/b/facts65.py']
    fast=files['facts65.py']
    original=files['../../clauses/resolve65b.py']
    assert build.source(r3)==fast
    after=build.patch(original)
    assert digest(after)=='04ca624056144674651169b144b09a24a44d42fb9ff32755c4ad3571f2a5f674'
    for fn,data in ((build.source,r3),(build.patch,original)):
        try:fn(data+b' ')
        except ValueError:pass
        else:raise AssertionError('changed source was accepted')
    # Validate syntactic roundtrip and ensure no other call sites or edits.
    text=after.decode()
    back=text.replace('    probe=facts65.prepare(document)\n    verified=probe(answer)',
                      '    verified=facts65.evidence(answer,document)').replace(
        'if probe(answer,True):','if facts65.conflict(answer,document):').replace(
        'else probe(t)','else facts65.evidence(t,document)')
    assert back.encode()==original
    assert 'spanver' not in sys.modules
    old=load(r3,True)
    new=load(fast,False)
    issues=[]
    group=Counter()
    details=Counter()
    values=[]
    calls=Counter()
    signatures=hashlib.sha256()
    for i,(suite,key,a,d,parts,expected,conf) in enumerate(cases(files)):
        group[suite]+=1
        if suite=='new_local':details[key.split('-')[0]]+=1
        signatures.update(encode([suite,key,a,d,parts,expected,conf]))
        try:
            prepare=new['prepare'](d)
            def one(t):
                v=pair(old['evidence'](t,d),old['conflict'](t,d))
                u=pair(new['evidence'](t,d),new['conflict'](t,d))
                z=pair(prepare(t),prepare(t,True))
                assert z==u==v, ('differ',z,u,v)
                assert all(r<len(t)for _,r,_ in v[0]or())
                calls['comparisons']+=1
                return v
            result=one(a)
            if expected!='same':assert encode(result[0])==encode(expected),(result[0],expected)
            if conf!='same':assert result[1] is conf,(result[1],conf)
            if not parts and type(a)is str and len(a)<=2500:
                parts=[p for p in re.split(r'(?<=[;.!?])\s+|[\r\n]+',a) if p.strip() and p!=a]
            sub=[one(t)for t in parts]
            calls['pieces']+=len(sub)
            if suite=='new_local':
                other=new['prepare']('Смена началась в среду.')
                assert other('Смена началась в субботу.')==((17,23,'temporal'),)
                assert other('Смена началась в среду.')==()
                calls['interleaved']+=1
            again=prepare(a,True)
            assert pair(prepare(a),again)==result
            values.append((suite,key,result,sub))
        except Exception:
            issues.append(dict(i=i,suite=suite,key=key,error=traceback.format_exc()))
    assert group['supplement']==78 and group['paired']==99
    assert not any(name.startswith(('clauses.','spanver.')) for name in sys.modules)
    samples=save('results.json',values)
    stats=controls(old,new)
    agg=dict(synthetic=True,registration=digest(r),inputs=signatures.hexdigest(),observations=samples,
             count=dict(group),new=dict(details),probes=dict(calls),counts=stats,issues=issues,
             bytes={k:packed(b)for k,b in [('old',r3),('fast',fast),('caller',original),('preview',after)]})
    seal=save('totals.json',agg)
    done=save('complete.json',dict(abi=ABI,start=begin,synthetic=True,n=sum(group.values()),issues=len(issues),totals=seal))
    print(ABI,done,'totals',seal,'cases',sum(group.values()),'issues',len(issues))
    if issues:print(issues[:2])
    print('profiles',dict(calls),'work',stats['regular'])
    print('sizes',{k:x['deflate9']for k,x in agg['bytes'].items()})
    return int(bool(issues))

if __name__=='__main__':
    try:ret=main()
    except BaseException:
        save('failure.json',dict(error=traceback.format_exc()))
        raise
    raise SystemExit(ret)
