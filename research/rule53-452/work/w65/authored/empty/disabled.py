"""Validate the rejection path for the two empty authored inputs."""
import json,zlib,sys,os,hashlib,re,math,struct
from pathlib import Path
from collections import Counter
def H(b):return hashlib.sha256(b).hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
pwd=Path.cwd().resolve()
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert pwd.drive=='F:' and Path(os.environ['TEMP']).drive=='F:' and pwd.name in ('expanded','base')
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
p=pwd/'spanver/product.py'
assert p.resolve()==p and H(p.read_bytes())==sys.argv[1]
sys.path.insert(0,str(pwd))
from spanver import product
assert Path(product.__file__).resolve()==p
bad=json.loads(sys.stdin.buffer.read())
assert len(bad)==2 and bad[0][0]=='' and bad[1][1]==''
results=[]
for pair,side in zip(bad,('Ответ','Документ'),strict=True):
    try:
        product.verify(*pair,backend='compact')
    except ValueError as exc:
        assert str(exc)==side+' должен содержать текст.'
        results.append([side,type(exc).__name__,H(str(exc).encode())])
    else:raise ValueError('missing expected failure')
print(json.dumps(dict(version=sys.version.split()[0],executable=H(Path(sys.executable).read_bytes()),expected=results)))
