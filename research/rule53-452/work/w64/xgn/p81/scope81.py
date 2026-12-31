"""Frozen local scope and immutable receipts for XGN-81. No inference on import."""
import os,sys,math,json,hashlib,datetime,zlib
from pathlib import Path
D=Path(__file__).resolve().parent;N=D.parent;W=N.parent
assert __debug__ and sys.dont_write_bytecode
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgn/p81')==Path.cwd()
assert all(Path(os.environ[k]).resolve().is_relative_to(D) for k in ('TMP','TEMP','TMPDIR'))
assert all(os.environ[k]=='1' for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'))
def boundary(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system','socket.sendto'):
        raise PermissionError('XGN81 offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):
            raise PermissionError('XGN81 scope')
sys.addaudithook(boundary)
def read(name):return json.loads((D/name).read_bytes())
def blob(data):return hashlib.sha256(data).hexdigest()
def sha(name):return blob((D/name).read_bytes())
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8')
def digest(x):return blob(enc(x))
def filehash(x):return blob(enc(x)+b'\n')
def save_bytes(name,b):
    path=(D/name).resolve()
    assert path.is_relative_to(D)
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with path.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==b,name
    return sha(path)
def save(name,obj):return save_bytes(name,enc(obj)+b'\n')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
RECIPE=[0,0,0,1,2,0,0]
OLD=[1,2,1,1,2,0]
TAGS=['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]
RUNTIME=['3.10.11','3.12.14']
PINS={
    "xgn/plan.md": "b8941126d6ece810817ed1415150c97cbad8f0cee7b2104948a81d443976fb52",
    "xgn/registration.json": "430fe8a9c31a4d6ca7f492626dbdeb86d0f6877ce378e78b76dddf3229519995",
    "xgn/start.json": "53a8e9e4a92e7ca185fa955c63fa706f53b3d8076589be30e2bf4cdc9cb3d004",
    "xgn/lock.json": "e8699b609b64560603c32de50e4ccc9a812aca8809f81f3a4f048fedb42715c2",
    "xgn/training.json": "f899b378bc43d0906bf01c08b6807136a583b3313539aa43f78c2b79ad1263eb",
    "xgn/full.json": "304530814946fec0746b52ef802e2bc2fc26969e66795dbee8b8e60dc4bb173d",
    "xgn/models/XGN-81.json": "742520203bc8352afc708950733f0c3527ff7e20476f9be6a3a89f9b0a216147",
    "xgn/models/full.json": "3306414c5950d9e204bc41b05e663125ff4a1d167471df4bd3457b02efa21a04",
    "xgn/results.json": "4435b7d3f34fbd66331d65ae6e52554267bb94fbdecd578b5af706b67358a1a9",
    "xgn/xgn64.py": "b0f84b03ccc72c959fa09bc2ae94ff491de9338088e7dbd929b0ecfb0610700f",
    "xgn/slot64.py": "1acd64f552d9b274cfb38cba835bdb4a3e0870eff2c91514c96a978d8cfaa6ea",
    "xgn/complete.json": "d83927279eefed3e40556b70eb74a909840418b6d8c2a5caa955ca34b3d242a2",
    "xgn/RECEIPT.json": "e068a26f6270877833e992b32de1095927e876b3a1581ebf969c40be80cdcab9",
    "transport799/short799.py": "84d671362958dbec08d3c717da2b34751307ab0440eaa863ec2834de5c1a7a5d",
    "transport799/projection.py": "c3e3c2d18cfe3f52909ce4721e0ec7249efcb8adca2d9b9a9e98cb4f670a8fb5",
    "transport799/projections.json": "96aa6565e8507fb1fd940b35b18547c3887b02977d2802134959363b27cbb654",
    "transport799/active/full.json": "6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3",
    "data64.py": "112bb8673abb05b1478424662b9de0de13f493a757bc3966c8a206e939469145"
}
def local_inputs():
    for p,h in PINS.items():assert sha(W/p)==h,p
    x=read(N/'start.json')
    for p,h in x['inputs'].items():assert sha(W/p)==h,p
    for p,h in read(N/'RECEIPT.json')['files'].items():assert sha(N/p)==h,p
    old=read(W/'transport799/projections.json')
    assert old['script']==sha(W/'transport799/projection.py') and old['source']=='XGJ-799'
    assert read(W/'xgj/lock.json')['chosen']['M']==799
    lock=read(N/'lock.json');res=read(N/'results.json');complete=read(N/'complete.json')
    assert lock['chosen']['M']==81 and lock['definitions']['81']==RECIPE
    assert lock['training']==sha(N/'training.json') and lock['start']==sha(N/'start.json')
    assert res['local_coords']==sha(N/'local/coords.json') and res['lock']==sha(N/'lock.json')
    assert complete['cross_version'] and complete['models']==sha(N/'full.json')
    assert complete['results']==sha(N/'results.json') and complete['start']==sha(N/'start.json')
    assert not complete['held_access'] and not complete['val_access']
    assert read(N/'full.json')['models']['XGN-81']==sha(N/'models/XGN-81.json')
    assert x['definition']['controls'][5]==['xgj',799] and x['definition']['control_recipes'][5]==OLD
    for tag in TAGS:
        prior=W/'transport799/active'/(tag+'.json')
        assert old['rows'][tag]['active']==sha(prior) and read(prior)['recipe']==OLD
    return x
def identity():
    x=local_inputs()
    a=read('registration.json');b=read('start.json')
    assert a['pins']==PINS and a['recipe']==RECIPE
    assert sha('plan.md')==a['plan']==b['plan']
    assert sha('registration.json')==b['registration']
    for p,h in b['scripts'].items():assert sha(p)==h,p
    assert sys.version.split()[0] in RUNTIME
    assert sha(Path(sys.executable))==x['definition']['versions'][RUNTIME.index(sys.version.split()[0])]
    return sha('start.json')
