"""Execute a private, fold-bound, local SpanVer directory. Only pairs of strings are passed."""
import sys,os,hashlib,math,json,zlib
from pathlib import Path
from collections import Counter
def sha(x):return hashlib.sha256(x).hexdigest()
def raw(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
pwd=Path.cwd().resolve()
assert pwd.drive==Path(os.environ['TEMP']).drive=='F:' and pwd.name in ('base','D','Q','E2')
opened=set()
def guard(event,args):
    if event.startswith('socket.') or event in ('os.system','subprocess.Popen','os.remove','os.mkdir','os.rmdir','os.rename'):
        raise RuntimeError('offline inference only')
    if event=='open':
        path,mode,flags=args
        if flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):
            raise RuntimeError('no writes')
        if isinstance(path,str):
            p=Path(path)
            if p.suffix.lower() in ('.dat','.zlib','.json','.jsonl','.b85','.pt','.bin','.npz','.csv','.z'):
                assert p.resolve().is_relative_to(pwd),'unexpected resource'
                opened.add(p.resolve().relative_to(pwd).as_posix())
sys.addaudithook(guard)
manifest=(pwd/'OOF-SHA256.txt').read_bytes()
assert sys.argv[1]==sha(manifest)
for line in manifest.decode('ascii').splitlines():
    h,n=line.split('  ',1)
    p=pwd/n
    assert p.is_file() and p.resolve()==p and p.is_relative_to(pwd)
    assert sha(p.read_bytes())==h
opened.clear()
sys.path.insert(0,str(pwd))
from spanver import product
assert Path(product.__file__).resolve()==pwd/'spanver/product.py'
if pwd.name=='base':
    from spanver import evidence34
    assert product.select is evidence34.select
    fitted=json.loads((pwd/'fast.json').read_bytes())
    assert [len(row) for row in fitted]==list(map(len,evidence34._FAST_PARAMS))
    evidence34._FAST_PARAMS=tuple(tuple(row) for row in fitted)
    assert sha(raw(evidence34._FAST_PARAMS))==sys.argv[2]
else:assert sys.argv[2]=='-'
batch=json.loads(zlib.decompress(sys.stdin.buffer.read()))
outputs=[]
paths=Counter()
for a,d in batch:
    assert type(a)==type(d)==str
    result=product.verify(a,d,backend='compact')
    info=result['meta']
    assert info['backend']=='compact' and info['answer_len']==len(a) and info['doc_len']==len(d)
    assert info['n_spans']==len(result['spans'])
    assert all(0<=result[x]<=1 for x in ('answer_risk','ai_share'))
    assert math.isfinite(info.pop('elapsed_ms'))
    for span in result['spans']:
        l,h=span['start'],span['end']
        assert type(l)==type(h)==int and 0<=l<=h<len(a)
        assert span.get('text',a[l:h+1])==a[l:h+1]
    paths[info.get('method','compact')+'|'+info.get('path','default')]+=1
    outputs.append(result)
for name,module in list(sys.modules.items()):
    if name=='spanver' or name.startswith('spanver.'):
        assert Path(module.__file__).resolve().is_relative_to(pwd/'spanver')
assert not any(n.endswith('.jsonl') for n in opened)
if pwd.name in ('Q','E2'):assert 'spanver/compact63.dat' in opened
elif pwd.name=='D':assert 'spanver/compact62.dat' in opened
else:assert 'fast.json' in opened
sys.stdout.buffer.write(zlib.compress(raw(dict(version=sys.version.split()[0],executable=sha(Path(sys.executable).read_bytes()),
    outputs=outputs,count=len(outputs),paths=paths,files=sorted(opened),manifest=sys.argv[1])),3))
