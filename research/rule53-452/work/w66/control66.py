"""Offline. Only approved training observations can be read by the quality work."""
from pathlib import Path
import os,sys,time,hashlib,datetime,json,collections,re,math,io,csv
R=Path(__file__).resolve().parent
U=R.parent/'w65'
OUT=Path(os.environ['OUT66'])
BASE=R/'origin'
BASESHA='aa3c39077a47cb7afc2863575370ff299808eb98fa85e214e471c08b15964bbb'
PREV='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'
TRAIN=Path(os.environ['OLD_DEV'])/'out/data/train.jsonl'
assert R==Path('F:/Smarty_Chumkov_work/work/w66')==Path(os.environ['WORK66'])
assert OUT==Path('F:/Smarty_Chumkov_work/outputs/wave66') and sys.dont_write_bytecode and __debug__
def guard(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)):
        loc=os.fsdecode(args[0]).lower().replace(chr(92),'/')
        if any(t in loc for t in ('/qualification/open/','/quality/public/','/diagnostics/generate','/qualification/only/','/open150/','/validation/','/semantic_acceptance.','/held351','/m7/','/m8/','/extra/','/test301','/protected_fingerprint','/splits.json','/spanver-0.2.3.zip')):
            raise RuntimeError('Reserved role')
        if loc.endswith(('.jsonl','.parquet','.ndjson')) and loc!=TRAIN.as_posix().lower():raise RuntimeError('Not open training')
        if args[2]&(os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_APPEND):
            if loc not in ('nul','nul:')and not loc.startswith('f:/'):raise RuntimeError('Only F')
    if event in ('os.remove','os.rmdir','os.rename','os.system','os.startfile','socket.connect','socket.getaddrinfo','socket.bind'):
        raise RuntimeError('Offline and append-only')
sys.addaudithook(guard)
def sha(p):
    with Path(p).open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def pin(p,s):
    q=Path(p);assert q.resolve()==q and q.is_file() and not q.is_symlink() and sha(q)==s, q.name
    return q
def read(p,s=None):
    return json.loads(pin(p,s).read_bytes()if s else Path(p).read_bytes())
def encode(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def H(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,b):
    assert p.resolve()==p and (R in p.parents or OUT in p.parents) and not p.exists()
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as h:h.write(b);h.flush();os.fsync(h.fileno())
    assert sha(p)==H(b)
    return H(b)
def seal(p,x):return save(p,encode(x)+b'\n')
def table(rows):
    f=io.StringIO()
    w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return f.getvalue().encode('utf-8-sig')
def basis():
    meta=read(R/'origin.json',BASESHA)
    pin(R/'Session66.ps1',meta['session']);pin(R/'plan.md',meta['plan'])
    assert meta['decision']==PREV and meta['zip']==read(U/'qualification/release.json',PREV)['zip_sha256']
    assert len(meta['files'])==136
    for n,h in meta['files'].items():pin(BASE/n,h)
    return meta
pin(U/'start65.py','d7868d5145e68e691758bc0fa98a57e96fb3a00b52fcd10a54916d1afc389ef1')
pin(U/'registration.json','3496afa14da348d0ef30d655e6a9efc3c4f3cc09a8092e9dd1e9426e31d0f5fc')
sys.path.insert(0,str(U))
import start65 as init
assert init.U==U and init.DATA==TRAIN and Path(init.__file__)==U/'start65.py'
def source():
    meta=basis()
    r=init.registered()
    g,t,f,groups,info=init.train_only()
    assert info['schemes']==r['schemes']
    return g,t,f,groups,r
