"""Load a read-only contextual aid with the same A membership as this rule53 instance."""
from start65 import *
import importlib.util
GP=W/'xgp'
GDIR=U/'gfit'
def context_init(reg,tag):
    assert sha(GDIR/'registration.json')=='f315d4524ba32b695d0a2eac3f3d313b03b3f69c5880f7d0bcacd5ba7b182d8c'
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    loc=GDIR/tag
    assert sha(loc/'complete.json')==reg
    pro=read(loc/'complete.json')
    assert pro['source']==sha(loc/'start.json') and pro['recipe']==196 and not pro['metrics']
    assert read(loc/'start.json')['source']['reg']==sha(GDIR/'registration.json')
    assert set(pro['proof'])==set(FOLDNAMES+['full'])
    for n,h in read(GDIR/'registration.json')['xgp'].items():assert sha(GP/n)==h
    assert read(GP/'lock.json')['chosen']['M']==196
    folder=GP/'core/spanver'
    manifest=read(GP/'start.json')['inputs']
    files={sub:h for sub,h in manifest.items()if sub.startswith('xgp/core/spanver/')}
    assert len(files)==19 and all(sha(W/n)==h for n,h in files.items())
    assert all(f.relative_to(W).as_posix() in files for f in folder.glob('*.py'))
    path=folder/'__init__.py'
    if 'xgpcore' not in sys.modules:
        spec=importlib.util.spec_from_file_location('xgpcore',path)
        package=importlib.util.module_from_spec(spec)
        sys.modules['xgpcore']=package
        spec.loader.exec_module(package)
    assert Path(sys.modules['xgpcore'].__file__).resolve()==path
    from xgpcore import xgp64
    assert Path(xgp64.__file__).resolve()==folder/'xgp64.py'
    assert list(xgp64.menu64()[196])==read(GP/'lock.json')['definitions']['196']
    for mod,item in list(sys.modules.items()):
        if mod.startswith('xgpcore.'):assert Path(item.__file__).resolve().relative_to(W).as_posix() in files
    return files
def load(fold,info,reg,tag):
    assert fold==info['label'] and fold in (FOLDNAMES+['full'])
    dest=GDIR/tag
    assert sha(dest/'complete.json')==reg
    manifest=read(dest/'complete.json')
    p=dest/fold
    assert sha(p/'complete.json')==manifest['proof'][fold]
    rec=read(p/'complete.json')
    assert rec['start']==sha(p/'start.json') and rec['prior_equal'] and rec['fit_rows']==info['fit_rows']
    t=read(p/'start.json')
    assert t['launch']==manifest['source'] and t['prior']==sha(U/'refit/first'/fold/'complete.json')
    assert t['counts']==info['training_lengths'] and t['fit_rows']==rec['fit_rows']
    assert sha(p/'weights.json')==rec['model']==sha(GP/'models'/(fold+'.json'))
    assert sha(p/'active.json')==rec['active']
    data=read(p/'active.json')
    assert data==dict(read(p/'weights.json'),recipe=read(GP/'lock.json')['definitions']['196'])
    if fold=='full':assert sha(GP/'models/XGP-196.json')==rec['active']
    return data
