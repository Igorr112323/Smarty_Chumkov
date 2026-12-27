"""Publish the two exact source views and their reproducible build commands. Only aggregate lab records."""
from pathlib import Path
import sys,zipfile,hashlib,zlib,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import k,w,ev,code,copy,put,read,forbidden
import zipbuild63 as zz
source=k/'source/compact'
archives={'runtime':k/'runtime/spanver-0.4.0.zip','reference':k/'measured/Q-18651.zip'}
def tree():
    result={}
    for where,p in archives.items():
        assert zz.digest(p.read_bytes())==zz.ARCHIVES[where][3]
        with zipfile.ZipFile(p) as z:
            result[where]={n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.txt' and not n.endswith('.pyc')}
        assert zz.digest(zz.listing(result[where]))==zz.ARCHIVES[where][1]
    a,b=result['runtime'],result['reference']
    assert a.keys()==b.keys() and len(a)==88
    assert {key for key in a if a[key]!=b[key]}=={'spanver/entry63.py','spanver/product.py'}
    for name,data in a.items():
        assert name=='README.txt' or name.startswith('spanver/')
        assert '..' not in name and ':' not in name and '\\' not in name
        if any(t in data for t in forbidden):
            # Source-level field declarations of seven unchanged modules, never attached records.
            assert name in {'spanver/'+n+'.py' for n in ('build','eval_report','lexfeat','lt/evaluator','model_score','span_detector','stage_train')}
            assert data==(Path(os.environ['ROOT_PROJECT'])/name).read_bytes()
            with zipfile.ZipFile(os.environ['W61_ZIP']) as legacy:assert legacy.read(name)==data
        put(source/name,data)
        if b[name]!=data:put(source/'reference'/Path(name).name,b[name])
    put(source/'Q-18651.json',zlib.decompress(a['spanver/compact63.dat']))
    for name,path in archives.items():assert zz.proof(source,path,name)
    copy(code/'zipbuild63.py',k/'tools/zipbuild63.py')
    print('Both source trees:',len(a),'files per archive plus bytecode and manifests')
def install():
    target=ev/'packaging'
    py=w.parent/'rebuild63-01'
    src=w.parent/'source63-01'
    for where,origin in archives.items():
        candidate=src/zz.ARCHIVES[where][0]
        assert candidate.read_bytes()==origin.read_bytes()
    assert (py/'dist/spanver.exe').read_bytes()==(k/'runtime/spanver-0.4.0.exe').read_bytes()
    raw=read(py/'receipt.json')
    assert raw['log']==zz.digest((py/'pyinstaller.log').read_bytes())
    assert raw['sha256']==zz.digest((k/'runtime/spanver-0.4.0.exe').read_bytes())
    copy(py/'receipt.json',target/'exe.json')
    copy(src/'proof.json',target/'zip.json')
    print('ZIP and EXE bytes verified')
if __name__=='__main__':
    if sys.argv[1:]==['tree']:tree()
    elif sys.argv[1:]==['install']:install()
    else:raise SystemExit('tree | install')
