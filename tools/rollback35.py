"""Exercise the real CLI on disposable copies of two trusted distributions."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def inventory(path):
    return {f.relative_to(path).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
            for f in path.rglob('*') if f.is_file()}


def demo(old, new, mode):
    with tempfile.TemporaryDirectory(prefix='spanver-rollback-') as folder:
        base=Path(folder)
        paths=[base/p for p in ('current','new','updater','bad')]
        current,candidate,updater,bad=paths
        for target,source in zip(paths,[old,new,new,old]):
            target.mkdir()
            if mode=='exe':
                shutil.copyfile(source,target/'spanver.exe')
            else:
                with zipfile.ZipFile(source) as z:
                    z.extractall(target)
        def run(path,*args,status=0):
            cmd=[str(path/'spanver.exe')] if mode=='exe' else [sys.executable,'-E','-S','-B','-X','utf8','-m','spanver']
            res=subprocess.run([*cmd,*args],cwd=path,env={k:v for k,v in os.environ.items()
                if k.upper() not in {'PYTHONHOME','PYTHONPATH'}},capture_output=True,
                encoding='utf-8',errors='replace',timeout=85)
            if res.returncode!=status:
                raise RuntimeError((args[0],res.returncode,res.stdout[:160],res.stderr[:160]))
            return res.stdout.strip()
        def probe(path):
            data=json.loads(run(path,'verify','--answer','Цена 130 рублей.','--document','Цена 120 рублей.'))
            assert data['spans'] and 0<=data['ai_share']<=1
            return run(path,'--version')
        original=inventory(current)
        fresh=inventory(candidate)
        assert original!=fresh
        before=probe(current)
        checks=base/'manifest.json'
        checks.write_text(json.dumps(fresh),encoding='utf-8')
        def apply(path,code):
            return run(updater,'update','--current',str(path),'--candidate',str(candidate),
                       '--sha256-manifest',str(checks),status=code)
        assert json.loads(apply(current,0))['updated']
        updated=probe(current)
        assert before!=updated and inventory(current)==fresh and inventory(base/'current.previous')==original
        assert json.loads(run(updater,'rollback','--current',str(current)))['rolled_back']
        after=probe(current)
        assert after==before and inventory(current)==original and inventory(base/'current.rollback-replaced')==fresh
        (candidate/'unexpected.txt').write_text('changed',encoding='ascii')
        assert 'mismatch' in apply(bad,2) and inventory(bad)==original
        digest=lambda inv:hashlib.sha256(json.dumps(inv,sort_keys=True).encode()).hexdigest()
        return dict(versions=[before,updated,after],files=[len(original),len(fresh)],
                    snapshots=[digest(original),digest(fresh),digest(inventory(current))],
                    rollback_exact=True,tamper_rejected=True,restarted=True)


if __name__=='__main__':
    old_exe,new_exe,old_zip,new_zip=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:])
    info={'python':demo(old_zip,new_zip,'python'),'exe':demo(old_exe,new_exe,'exe')}
    print('ROLLBACK35',json.dumps(info))
