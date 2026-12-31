"""Isolated reader for the five public token statistics of a sealed compact package."""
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
from spanver import feat65
assert Path(feat65.__file__).resolve()==pwd/'spanver/feat65.py'
assert feat65.SCHEMA=='compact-align65-whitespace-v1'
assert tuple(feat65.FEATURE_NAMES)==('entropy','attention','cosine','novelty','paired')
values=[]
for answer,document in json.loads(zlib.decompress(sys.stdin.buffer.read())):
    assert type(answer)==type(document)==str
    tokens=list(feat65.iter_tokens(answer,document))
    for (lo,hi,s),m in zip(tokens,re.finditer(r'\S+',answer),strict=True):
        assert (lo,hi)==(m.start(),m.end()-1) and len(s)==5 and all(math.isfinite(x)for x in s)
    values.append(tokens)
sys.stdout.buffer.write(zlib.compress(dump(values),3))
