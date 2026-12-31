"""Rebuild the self-contained EXE from a separately authenticated SpanVer ZIP (Windows)."""
from pathlib import Path
import os,sys,hashlib,subprocess,datetime,json,zipfile,stat
EPOCH=int(datetime.datetime(2026,12,26,tzinfo=datetime.timezone.utc).timestamp())
ENTRY_SHA='1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37'
def hashfile(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def clean(stage):
    keys={'WINDIR','SYSTEMROOT','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE',
          'PROCESSOR_IDENTIFIER','PROGRAMFILES','PROGRAMFILES(X86)','SYSTEMDRIVE','PATHEXT'}
    env={k:v for k,v in os.environ.items() if k.upper() in keys}
    env.update(TEMP=str(stage),TMP=str(stage),TMPDIR=str(stage),PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1',
       PYTHONUTF8='1',PYTHONNOUSERSITE='1',PYINSTALLER_CONFIG_DIR=str(stage/'cache'),SOURCE_DATE_EPOCH=str(EPOCH),
       APPDATA=str(stage/'app'),LOCALAPPDATA=str(stage/'local'),XDG_CACHE_HOME=str(stage/'extra'),
       USERPROFILE=str(stage),HOME=str(stage))
    return env
def expand(source,folder):
    folder.mkdir()
    with zipfile.ZipFile(source) as z:
        assert len(set(x.lower() for x in z.namelist()))==len(z.namelist()) and not z.testzip()
        for name in z.namelist():
            assert folder in (folder/name).resolve().parents and '\\' not in name and ':' not in name
            assert not stat.S_ISLNK(z.getinfo(name).external_attr>>16)
            if name.startswith('tools/'):
                assert hashfile(source)=='3fd853931158bc83710c85508dcbf4de94d0e42f99730d8b28490091f98869e5'
                assert name in {'tools/'+k+'.py' for k in ('__init__','rule42','rule42b','rule43b','rule44','rule46','rule47','rule48','rule53')}
            else:assert name.startswith('spanver/') or name in ('SHA256SUMS.txt','README.txt')
            assert not name.endswith(('.exe','.dll','.pyd'))
            assert not (folder/name).exists()
            z.extract(name,folder)
    actual={p.relative_to(folder).as_posix():hashfile(p) for p in folder.rglob('*') if p.is_file()}
    manifest={n:v for v,n in [s.split('  ',1) for s in (folder/'SHA256SUMS.txt').read_text('ascii').splitlines()]}
    assert manifest=={k:v for k,v in actual.items() if k!='SHA256SUMS.txt'}
    return actual
def one(py,source,expected,original,stage):
    assert __debug__ and os.name=='nt'
    py=Path(py).resolve(strict=True)
    source=Path(source).resolve(strict=True)
    stage=Path(stage).resolve()
    original=Path(original).resolve(strict=True)
    assert hashfile(source)==expected and hashfile(original)==ENTRY_SHA
    stage.mkdir(parents=True,exist_ok=False)
    folder=stage/'src'
    app=expand(source,folder)
    env=clean(stage)
    env['PATH']=str(py.parent)+os.pathsep+os.path.join(os.environ['SystemRoot'],'System32')
    entry=stage/'exe_entry.py'
    entry.write_bytes(original.read_bytes())
    get_versions='import sys,PyInstaller,importlib.metadata as md; print(sys.version.split()[0],PyInstaller.__version__,md.version("setuptools"),md.version("pyinstaller-hooks-contrib"))'
    versions=subprocess.check_output([py,'-I','-B','-X','utf8','-c',get_versions],env=env,cwd=stage).decode().split()
    assert versions==['3.10.11','6.11.1','80.10.2','2026.11'],versions
    flags=['--noconfirm','--onefile','--console','--noupx','--name','spanver',
           '--paths','.','--collect-data','spanver','--hidden-import','spanver.plugin64']
    for key in ('torch','transformers','numpy','sklearn','pyarrow'):flags.extend(['--exclude-module',key])
    args=[py,'-s','-B','-X','utf8','-m','PyInstaller',*flags,
          '--specpath',str(stage/'spec'),'--distpath',str(stage/'dist'),'--workpath',str(stage/'build'),str(entry)]
    with (stage/'pyinstaller.log').open('xb') as log:
        proc=subprocess.run(args,env=env,cwd=folder,stdout=log,stderr=subprocess.STDOUT,timeout=900,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if proc.returncode:raise RuntimeError((stage,'PyInstaller',proc.returncode))
    exe=stage/'dist/spanver.exe'
    with exe.open('rb') as f:assert f.read(2)==b'MZ'
    assert app=={p.relative_to(folder).as_posix():hashfile(p) for p in folder.rglob('*') if p.is_file()}
    info=dict(sha256=hashfile(exe),bytes=exe.stat().st_size,zip=expected,manifest=app['SHA256SUMS.txt'],entry=hashfile(entry),
         source_date_epoch=EPOCH,versions=versions,flags=flags,python_exe=hashfile(py),builder=hashfile(__file__),
         log=hashfile(stage/'pyinstaller.log'),utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (stage/'receipt.json').write_text(json.dumps(info,sort_keys=True,indent=2)+'\n',encoding='utf8',newline='\n')
    return exe,info
if __name__=='__main__':
    if len(sys.argv)!=6 or not __debug__:
        raise SystemExit('python -B nativebuild63.py PY310 ZIP TRUSTED_SHA256 EXE_ENTRY_PY NEW_STAGING_DIR')
    print(one(*sys.argv[1:])[1])
