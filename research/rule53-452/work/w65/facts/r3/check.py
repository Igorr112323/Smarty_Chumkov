"""Offline validation of only the registered, independently authored examples."""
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

ROOT = Path(__file__).resolve().parent
assert ROOT==Path('F:/Smarty_Chumkov_work/work/w65/facts/r3')
assert Path(os.environ['TEMP']).resolve()==ROOT/'scratch'
assert sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode and sys.flags.no_site and not sys.flags.optimize
assert len(sys.argv)==3 and all(re.fullmatch('[a-z][a-z0-9]{0,20}',x)for x in sys.argv[1:])
ABI=sys.version.split()[0]
assert ABI in ('3.10.11','3.12.14')
edition,tag=sys.argv[1:]
OUT=ROOT/'runs'/tag/ABI
OUT.mkdir(parents=True)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def read(path,pin):
    b=path.read_bytes()
    assert sha(b)==pin,path.name
    return b
def canon(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(name,v):
    b=canon(v)+b'\n'
    with (OUT/name).open('xb')as f:f.write(b)
    return sha(b)
def module(src,old):
    funcs=[]
    tree=ast.parse(src)
    for n in tree.body:
        if isinstance(n,ast.FunctionDef):
            assert not n.decorator_list and not n.args.defaults
            funcs.append(n.name)
        elif isinstance(n,ast.Import):
            assert [a.name for a in n.names]==['re']
        elif isinstance(n,ast.Assign):
            ast.literal_eval(n.value)
        else:assert isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant)
    assert not any(isinstance(n,(ast.ImportFrom,ast.Global))for n in ast.walk(tree))
    assert funcs==(['evidence']if old else ['evidence','conflict','_evaluate'])
    space={'__name__':'facts65'}
    exec(compile(src,'facts65.py','exec'),space)
    return space
def run():
    reg=(ROOT/edition/'registration.json').read_bytes()
    start=save('begin.json',dict(abi=ABI,registration=sha(reg),edition=edition,tag=tag))
    rec=json.loads(reg)
    assert rec['variant']==edition and rec['sha']['oracle.json']=='e4f9efeb8210d2ef3be90ff4f141cc6c12e94003900395b45c42b490d0f703d8'
    assert rec['sha']['plan.md']=='23736b30b3fa44ce02873c2d825ee0389a4a40431d37b426f89f478df3508d48'
    assert rec['sha']['../r2/facts65.py']=='d128965c65f0c3f03107ef008a8dd47ba31bd9ca38e375e05b55476342eb2c0f'
    for f,h in rec['sha'].items():read(ROOT/f,h)
    test=json.loads(read(ROOT/'oracle.json',rec['sha']['oracle.json']))
    assert {k:len(x)for k,x in test.items()}==dict(original=461,additional=232,new=642,conflict=79)
    new=read(ROOT/edition/'facts65.py',rec['sha'][edition+'/facts65.py'])
    old=read(ROOT.parent/'r2/facts65.py',rec['sha']['../r2/facts65.py'])
    functions=module(new,False)
    original=module(old,True)
    status={}
    codes=['number','temporal','entity','contradiction','scope','omission','unsupported_addition']
    errors=[]
    observed={}
    for group,rows in test.items():
        paths=[('new',functions)]
        if group in ('original','additional'):paths.append(('r2',original))
        for label,space in paths:
            key=label+'.'+group
            call=space['conflict' if group=='conflict' else 'evidence']
            summary=Counter()
            actual=[]
            target=[]
            for i,(name,a,d,want) in enumerate(rows):
                summary['n']+=1
                target.append([name,want])
                if group!='conflict' and want is not None:want=tuple(tuple(x)for x in want)
                try:
                    out=call(a,d)
                    if group=='conflict':
                        assert type(out) is bool
                        summary['true' if out else 'false']+=1
                    elif out is not None:
                        assert type(out) is tuple
                        last=-1
                        for item in out:
                            assert type(item)is tuple and len(item)==3
                            l,r,t=item
                            assert type(l)is type(r)is int and last<l<=r<len(a) and t in codes
                            assert a[l:r+1].strip()==a[l:r+1]
                            last=r
                        summary['positive' if out else 'supported']+=1
                    else:summary['abstain']+=1
                    summary['valid']+=1
                    assert call(a,d)==out
                    summary['repeat']+=1
                    actual.append([name,out])
                    if out==want:summary['exact']+=1
                    else:errors.append(dict(key=key,item=i,group=name,expect=want,actual=out))
                except Exception:
                    errors.append(dict(key=key,item=i,group=name,error=traceback.format_exc()))
            observed[key]=actual
            status[key]=dict(summary,expected=sha(canon(target)),actual=sha(canon(actual)))
    compress={}
    for key,data in [('r2',old),('r3',new)]:
        de=zlib.compressobj(9,zlib.DEFLATED,-15)
        blob=de.compress(data)+de.flush()
        assert zlib.decompress(blob,-15)==data
        compress[key]=dict(source_bytes=len(data),deflate9=len(blob),sha256=sha(data))
    rowsum=save('observations.json',observed)
    totals=dict(stages=status,issues=errors,zip=compress,registration=sha(reg),rows=rowsum,synthetic=True)
    agg=save('totals.json',totals)
    receipt=save('complete.json',dict(begin=start,abi=ABI,edition=edition,tag=tag,
               totals=agg,issues=len(errors),rows=rowsum,synthetic=True))
    print(ABI,receipt,'totals',agg,'issues',len(errors))
    print('matches',[(k,v.get('exact',0),v['n'])for k,v in status.items()])
    print('deflate',compress['r2']['deflate9'],compress['r3']['deflate9'])
    if errors:print('sample',json.dumps(errors[:10],ensure_ascii=False))
    return int(bool(errors))

if __name__=='__main__':
    try:code=run()
    except BaseException:
        save('fatal.json',dict(trace=traceback.format_exc()))
        raise
    raise SystemExit(code)
