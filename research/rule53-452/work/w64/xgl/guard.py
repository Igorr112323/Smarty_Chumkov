"""XGL: validate the signed, train-only upstream work and create no files outside XGL."""
from pathlib import Path
import os,sys,json,hashlib,importlib.util,itertools,math
D=Path(__file__).resolve().parent
W=D.parent;J=W/'xgj';Z=W/'xz'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgl') and Path(os.environ['WORK64'])==W
assert __debug__ and sys.dont_write_bytecode and sys.version.split()[0]=='3.12.14'
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):raise RuntimeError('Network disabled')
sys.addaudithook(offline)
for k in ('TEMP','TMP','TMPDIR','XDG_CACHE_HOME','HF_HOME','TORCH_HOME','PYTHONPYCACHEPREFIX'):
    assert Path(os.environ[k]).resolve()==D/'tmp'
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS','HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE'):
    assert os.environ[k]=='1'
assert os.environ['TOKENIZERS_PARALLELISM']=='false'
sys.path[:0]=[str(D),str(W),str(Z)]
def filehash(p):
    h=hashlib.sha256()
    with p.open('rb') as src:
        while block:=src.read(1<<20):h.update(block)
    return h.hexdigest()
def load(p):return json.loads(p.read_bytes())
def check(p,h):
    assert p.resolve()==p and p.is_file() and filehash(p)==h,p.name
    return p
def checked(rel,h):
    p=W/rel
    assert p.resolve().is_relative_to(W)
    return check(p,h)
check(D/'registration.json','b177a4d982aafa4e07bc3084fdb7de0407f2f308ec0e996d065cf334e7a87648')
reg=load(D/'registration.json')
assert reg['plan']=='630f3c4fd4ae8c19db7bd75bcaa84c4701327924cc06f232a4542dc464c1b464'
assert reg['read_splits']==['train'] and reg['count']==707
pinned={
 'xgl/plan.md':'plan','plan.md':'base','review/plan.md':'review','qualification/plan.md':'qualification',
 'registration.json':'registration','flow64.py':'flow','data64.py':'loader','xgj/complete.json':'xgj',
 'xgj/start.json':'xgj_start','xgj/fitxgj.py':'xgj_fit','xgj/lock.json':'xgj_lock',
 'transport799/projections.json':'projection','xl/extract-start.json':'xl_source',
 'review/allnext64.py':'allnext','review/standing64.py':'standing'}
known={checked(path,reg[key]) for path,key in pinned.items()}
orig=load(J/'complete.json');startj=load(J/'start.json')
assert orig['start']==reg['xgj_start'] and orig['cross_version'] and orig['splits']==['train']
assert not orig['val_access'] and not orig['held_access'] and not startj['val'] and not startj['final']
assert startj['count']==1364
known.update(checked(path,h) for path,h in startj['inputs'].items())
for name,h in {'plan.md':startj['plan'],'registration.json':startj['registration'],'menu.json':startj['menu'],
               'training.json':load(J/'lock.json')['training'],'results.json':orig['results'],'full.json':orig['models']}.items():
    known.add(check(J/name,h))
old_training=load(J/'training.json');old_full=load(J/'full.json')
assert old_full['lock']==reg['xgj_lock'] and old_training['start']==reg['xgj_start']
assert load(J/'menu.json')['menu'][799]==[1,2,1,1,2,0]
assert load(J/'lock.json')['chosen']['M']==799
parents={**old_training['folds'],'full':old_full['complete_train']}
projections=load(W/'transport799/projections.json')['rows']
assert set(parents)==set(projections) and len(parents)==11
for tag,p in parents.items():
    assert p['twice']
    known.add(check(J/'models'/(tag+'.json'),p['sha256']))
    known.add(check(W/'transport799/active'/(tag+'.json'),projections[tag]['active']))
for key in ('isolation','auxiliary'):
    known.add(check(J/(key+'.json'),old_training[key]))
known.add(check(J/'models/XGJ-799.json',old_full['models']['XGJ-799']))
from flow64 import *
from common62 import data_keys
assert read(W/'registration.json')['base_plan']==sha(W/'plan.md')
def bootstrap():
    # Only the frozen numerical runtime from the open XGJ experiment.
    copied=0
    for rel,h in startj['inputs'].items():
        if rel.startswith('xgj/core/spanver/') or rel=='xgj/observe.py':
            src=checked(rel,h);out=D/src.relative_to(J)
            assert out.resolve()==out and out.is_relative_to(D)
            assert save_bytes(out,src.read_bytes())==h
            copied+=1
    assert copied>=15
    return copied
def paths():
    return sorted(known|{D/'registration.json'}|set(D.glob('*.py'))|set(D.glob('*.ps1'))|
                  set((D/'core/spanver').glob('*.py'))|set((D/'audit').glob('preflight*.*')))
def verified():
    log=read(D/'start.json')
    assert log['count']==reg['count'] and not log['val'] and not log['final']
    assert log['registration']==sha(D/'registration.json') and log['plan']==reg['plan']
    assert log['menu']==sha(D/'menu.json')
    for path,h in log['inputs'].items():checked(path,h)
    assert paths()==sorted(W/rel for rel in log['inputs'])
    return log
def portable():
    for rel,h in startj['inputs'].items():
        if rel.startswith('xgj/core/spanver/') or rel=='xgj/observe.py':check(D/(W/rel).relative_to(J),h)
    spec=importlib.util.spec_from_file_location('xglcore',D/'core/spanver/__init__.py')
    pkg=importlib.util.module_from_spec(spec);sys.modules['xglcore']=pkg
    spec.loader.exec_module(pkg)
    from xglcore import xgl64
    assert Path(xgl64.__file__).resolve()==D/'core/spanver/xgl64.py'
    assert Path(xgl64.j.__file__).resolve()==D/'core/spanver/xgj64.py'
    return xgl64
def bytesha(x):return hashlib.sha256(jbytes(x)+b'\n').hexdigest()
if __name__=='__main__':
    assert sys.argv[1:]==['bootstrap']
    print('XGL immutable parent checks',len(known),'runtime files',bootstrap(),'plan',reg['plan'],flush=True)
