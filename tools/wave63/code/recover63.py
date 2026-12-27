"""Rebuild tools locally from pinned package archives, no user-wide installs."""
import os,sys,json,zipfile,hashlib,subprocess,time,platform
from pathlib import Path
w=Path(os.environ['WORK63']);res=w.parents[1]/'resources'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def wheels(d):return {p.name:sha(p) for p in sorted(d.glob('*.whl'))}
expected='23A600C0BB647698802DA679200FF44C08F4D82B939E109933681A59F9F5DD30D2CAF3EE09118A97598019B6E4D07BD79FFDEA2139405A379BC0AB259178F950'
pkg=res/'python.3.10.11.nupkg'
assert hashlib.sha512(pkg.read_bytes()).hexdigest().upper()==expected
directory=res/'build310'
py=directory/'tools/python.exe'
if not directory.exists():
    with zipfile.ZipFile(pkg) as z:
        for name in z.namelist():
            if not name.startswith('tools/') or name.startswith('tools/Lib/site-packages/'):continue
            assert (directory/name).resolve().is_relative_to(directory)
            z.extract(name,directory)
assert py.is_file()
env=dict(os.environ,PYTHONPATH='',PYTHONDONTWRITEBYTECODE='1',PIP_NO_INDEX='1')
def install(exe,target,folder):
    if not target.exists() or not any(target.iterdir()):
        cmds=[sys.executable,'-I','-B','-m','pip','--python',str(exe),'--isolated','--no-input','--disable-pip-version-check','--no-cache-dir','install','--no-compile','--no-index','--no-deps','--only-binary=:all:','--target',str(target)]
        subprocess.run([*cmds,*map(str,sorted(folder.glob('*.whl')))],check=True,env=env)
def inspect(exe,imports,extra=''):
    params=['-I','-B','-X','utf8']
    cmd=extra+'\nimport sys,json\nimport '+','.join(imports)+'\nprint(json.dumps([sys.version.split()[0],'+','.join(a+'.__version__' for a in imports)+']))'
    return json.loads(subprocess.check_output([str(exe),*params,'-c',cmd],env=env))
install(py,directory/'tools/Lib/site-packages',res/'py310wheels')
build=inspect(py,['setuptools','PyInstaller','pytest'])
assert build==['3.10.11','80.10.2','6.11.1','8.4.2'],build
print(build,flush=True)
install(sys.executable,w/'pins/py',w/'pins/wheels')
allml=['numpy','scipy','sklearn','joblib','threadpoolctl']
parity=inspect(sys.executable,allml,'import sys;sys.path.insert(0,'+repr(str(w/'pins/py'))+')')
assert parity==['3.12.14','1.26.4','1.14.1','1.5.2','1.4.2','3.5.0'],parity
main=res/'libraries/pythonlibLocal'
train=inspect(sys.executable,allml,'import sys;sys.path.insert(0,'+repr(str(main))+')')
assert train==['3.12.14','2.5.5','1.18.1','1.10.0','1.6.0','3.8.0'],train
matches=[r['sha256']==sha(main/r['file']) for r in json.loads((w/'audit/compression.json').read_bytes())['verified']]
assert len(matches)==51==sum(matches)
record=dict(protocol_version='1.0.0',verified_preexisting_binaries=sum(matches),nuget_sha512=expected,
             python310_exe=sha(py),python312_exe=sha(Path(sys.executable)),build=build,parity=parity,train=train,os=platform.platform(),
             previous_versions='old build had both setuptools metadata entries, clean NuGet extraction omits site-packages',
             builds=wheels(res/'py310wheels'),training=wheels(res/'wheels'),archive_audit=wheels(w/'pins/wheels'))
path=w/'audit/environmentF.json'
if path.exists():assert json.loads(path.read_bytes())==record
else:path.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
print(sha(path),parity,train)

