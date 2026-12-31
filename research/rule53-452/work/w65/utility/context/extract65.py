"""Isolated reader for the five forward contextual channels of a sealed compact package."""
import json,zlib,sys,os,hashlib,re,math,struct
from pathlib import Path
from collections import Counter
def H(b):return hashlib.sha256(b).hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
pwd=Path.cwd().resolve()
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert pwd.drive=='F:' and Path(os.environ['TEMP']).drive=='F:' and pwd.name=='expanded'
opened=set()
def audit(event,args):
    if event.startswith('socket.') or event in ('os.system','subprocess.Popen','os.remove','os.mkdir','os.rmdir','os.rename'):
        raise RuntimeError('offline read-only inference')
    if event=='open':
        path,mode,flags=args
        if flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):raise RuntimeError('output to pipe only')
        if isinstance(path,(str,bytes)):
            p=Path(os.fsdecode(path))
            if p.name.lower() in ('splits.json','semantic_acceptance.json') or p.suffix in ('.jsonl','.parquet'):raise RuntimeError('data forbidden')
            if p.suffix.lower() in ('.json','.dat','.zlib','.z','.pt','.bin','.csv','.npz'):
                p=p.resolve()
                assert pwd in p.parents
                opened.add(p.relative_to(pwd).as_posix())
sys.addaudithook(audit)
manifest=(pwd/'SHA256SUMS.txt').read_bytes()
signature,=sys.argv[1:]
assert H(manifest)==signature
index=dict((n,h)for h,n in (x.split('  ',1) for x in manifest.decode('ascii').splitlines()))
assert set(index)=={p.relative_to(pwd).as_posix() for p in pwd.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
for n,h in index.items():
    p=pwd/n
    assert p.resolve()==p and pwd in p.parents and H(p.read_bytes())==h
sys.path.insert(0,str(pwd))
from spanver import rule53,entry63,xm64
assert Path(rule53.__file__).resolve()==pwd/'spanver/rule53.py'
assert Path(entry63.__file__).resolve()==pwd/'spanver/entry63.py'
assert Path(xm64.__file__).resolve()==pwd/'spanver/xm64.py'
model=rule53._context()
from spanver.decode65 import decode
meta=rule53.HEADS
blob=decode((pwd/'spanver/context65.zlib').read_bytes(),meta['context65'],meta['decoded'],meta['size'])
assert H(blob)==meta['decoded'] and json.loads(blob)==model
expected=['attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass']
assert list(entry63.NAMES)==expected
signals=[]
for answer,document in json.loads(zlib.decompress(sys.stdin.buffer.read())):
    assert type(answer)==type(document)==str
    first=list(entry63.tokens(answer,xm64.clean_document(document),model['theta']))
    blocks,_=xm64.prep64(document,answer)
    second=[]
    for (blk,words),events in blocks:
        _,values=xm64.cost.inputs(answer,blk,words,events,model)
        second.extend((lo,hi,z)for (lo,hi),z in zip(blk['coords'],values,strict=True))
    for (lo,hi,z),m,s in zip(second,re.finditer(r'\S+',answer),first,strict=True):
        assert (lo,hi)==(m.start(),m.end()-1)==(s['start'],s['end'])
        assert list(s['features'])==list(z) and len(z)==5 and all(math.isfinite(x)for x in z)
        assert 0<=s['risk']<=1
    signals.append(second)
sys.stdout.buffer.write(zlib.compress(dump(dict(code=rule53.NAME,theta=H(dump(model['theta'])),signals=signals)),3))
