"""Create a portable directory for the frozen offline backend on Windows x64.

A stock distlib console launcher runs the packaged modules using its sibling
isolated CPython. Never copy a user's site packages or system PATH wholesale.
The CPython interpreter, primary native libraries and all model hashes are
verified. The runtime is explicitly accounted for separately from the EXE.
"""
import argparse,hashlib,io,json,os,subprocess,sys,sysconfig,zipfile
from pathlib import Path
from tools.scoreboard38 import ROOT,REPORT,export,sha
from tools.build38 import build_archive,read_decision,VERSION
from spanver.fact38 import checksum

WORK=Path(os.environ.get('SPANVER_LAB',str(Path('../s38')))).resolve()
WIN=ROOT/'application'
PYTHON='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
EXE='5e82b52f37291dba7bfeee76eff82c443a96b6f1b0a64d6f83607764797a5408'
LIC='e8a15edd444b9aa17eee890fbbeb03ab3dcb0595b15a067b70a90e7a5db9477a'
TOK='c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4'
MSVC='89f70d1a37bb64164cdb09d02dd82d6b1400e1310be2995b4ed5a9f23efe2222'
SITE=Path(sysconfig.get_path('purelib'))
VENDOR=SITE/'pip'/'_vendor'/'distlib'
ENTRY=r'''# Entry point for the portable verification profile.
import os,sys
from pathlib import Path
base=Path(sys.argv[0]).resolve().parent
os.environ['SPANVER_MSVC']=str(base/'runtime'/'DLLs')
os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
from spanver.cli import main
argv=sys.argv[1:] or ['serve','--open']
if argv[0] in ('serve','verify'):
    def has(s):return any(t==s or t.startswith(s+'=') for t in argv)
    if not has('--backend'):argv.extend(['--backend','model'])
    if not has('--weights')and ('model'in argv or '--backend=model'in argv):
        argv.extend(['--weights',str(base/'weights')])
raise SystemExit(main(argv))
'''

def hashed(p,expected):
    buf=p.read_bytes()
    if sha(buf)!=expected:raise ValueError('unexpected dependency '+p.name)
    return buf

def place(dst,content):
    if dst.is_symlink():raise ValueError('unexpected link')
    if dst.exists():
        if checksum(dst)!=sha(content):raise FileExistsError(dst)
    else:
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb')as f:f.write(content)

def stage(source,dest,links):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if source.is_symlink() or dest.is_symlink():raise ValueError('unexpected link')
    if not dest.exists() and links:
        os.link(source,dest)
    elif not dest.exists():
        place(dest,source.read_bytes())
    if checksum(source)!=checksum(dest):raise ValueError('content mismatch '+str(dest))

def add(ar,name,content):
    tag=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
    tag.create_system=3
    tag.external_attr=0o100644<<16
    ar.writestr(tag,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)

def library(source):
    target=io.BytesIO()
    excluded={'site-packages','ensurepip','venv','idlelib','test','tests','turtledemo','tkinter','lib2to3','__pycache__'}
    with zipfile.ZipFile(target,'w')as ar:
        for p in sorted(source.rglob('*.py')):
            key=p.relative_to(source)
            if excluded.intersection(key.parts)or p.name in ('sitecustomize.py','usercustomize.py'):continue
            add(ar,key.as_posix(),p.read_bytes())
    return target.getvalue()

def environment():
    return dict(SystemRoot=os.environ['SystemRoot'],WINDIR=os.environ['SystemRoot'],
        PATH=str(Path(os.environ['SystemRoot'])/'System32'),TEMP=os.environ['TEMP'],TMP=os.environ['TMP'])

def runtime(links=False):
    if sys.platform!='win32'or sys.version_info[:2]!=(3,12):raise RuntimeError('need 64-bit CPython 3.12 for Windows')
    assert checksum(sys.executable)==PYTHON
    target=WIN/'runtime'
    py=Path(sys.base_prefix)
    base=Path(os.environ.get('SPANVER_LIB',str(Path('../lib38')))).resolve()
    for name in ['python.exe','python312.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt']:
        stage(py/name,target/name,False)
    place(target/'python312._pth',b'python312.zip\n.\nDLLs\nLib/site-packages\n')
    place(target/'python312.zip',library(py/'Lib'))
    for p in sorted((py/'DLLs').glob('*')):
        if p.suffix not in ('.dll','.pyd')or p.stem.startswith(('_test','_tkinter','tk86','tcl86','_ctypes_test')):continue
        stage(p,target/'DLLs'/p.name,False)
    for p in sorted((WORK/'vc').glob('msvcp140*.dll')):
        stage(p,target/'DLLs'/p.name,False)
    dest=target/'Lib'/'site-packages'
    for source,name in ((SITE,'numpy'),(SITE,'numpy.libs'),(base,'onnxruntime'),(base,'tokenizers')):
        for p in sorted((source/name).rglob('*')):
            key=p.relative_to(source)
            if p.suffix not in ('.dll','.pyd','.py')or set(key.parts)&{'__pycache__','tests','test','conftest'}:continue
            if name=='onnxruntime'and len(key.parts)>2 and key.parts[1]!='capi':continue
            stage(p,dest/key,links and source==base)
    notices=target/'notices'
    place(notices/'tokenizers-license.txt',hashed(WORK/'tokenizers-license.txt',TOK))
    place(notices/'launcher-license.txt',hashed(WORK/'launcher-license.txt',LIC))
    stage(VENDOR/'LICENSE.txt',notices/'distlib.txt',False)
    stage(SITE/'numpy-2.3.5.dist-info'/'LICENSE.txt',notices/'numpy.txt',False)
    stage(base/'onnxruntime'/'LICENSE',notices/'onnxruntime.txt',False)
    stage(base/'onnxruntime'/'ThirdPartyNotices.txt',notices/'ort-third-party.txt',False)
    vc=WORK/'msvc_runtime-14.51.36231-cp312-cp312-win_amd64.whl'
    with zipfile.ZipFile(io.BytesIO(hashed(vc,MSVC)))as z:
        place(notices/'msvc.txt',z.read(next(x for x in z.namelist()if x.endswith('/LICENSE'))))
    root=target.resolve()
    check="""import sys,os
from pathlib import Path
base=Path(sys.executable).resolve().parent
ctx=os.add_dll_directory(str(base/'DLLs'))
import numpy,onnxruntime,tokenizers
assert sys.flags.isolated and sys.flags.no_site
assert (numpy.__version__,onnxruntime.__version__,tokenizers.__version__)==('2.3.5','1.23.2','0.21.4')
assert all(Path(s).resolve().is_relative_to(base)for s in sys.path)
assert all(Path(mod.__file__).resolve().is_relative_to(base)for mod in (numpy,onnxruntime,tokenizers))
print('isolated',sys.version.split()[0],numpy.__version__,onnxruntime.__version__,tokenizers.__version__)
"""
    subprocess.run([str(root/'python.exe'),'-I','-B','-X','utf8','-c',check],env=environment(),cwd=root,check=True)
    tree={p.relative_to(target).as_posix():checksum(p)for p in sorted(target.rglob('*'))if p.is_file()}
    size=sum((target/k).stat().st_size for k in tree)
    print('runtime',len(tree),size,export(ROOT/'runtime-hashes.json',dict(files=tree,bytes=size,interpreter=PYTHON)),flush=True)

def launcher(package):
    # Only __main__.py is added. Every module is byte-identical to the bundle.
    stub=hashed(VENDOR/'t64.exe',EXE)
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(package))as source,zipfile.ZipFile(out,'w')as ar:
        for key in sorted(source.namelist()):add(ar,key,source.read(key))
        add(ar,'__main__.py',ENTRY.encode())
    return stub+b'#!<launcher_dir>\\runtime\\python.exe -I -B -X utf8\n'+out.getvalue()

def executable(tag,links):
    plan=read_decision(tag)
    content=(ROOT/'bundles'/(tag+'.zip')).read_bytes()
    assert content==build_archive(plan)
    binary=launcher(content)
    assert binary==launcher(content)
    dest=WIN/('spanver-'+tag+'.exe')
    place(dest,binary)
    with zipfile.ZipFile(io.BytesIO(content))as pack,zipfile.ZipFile(dest)as image:
        assert set(image.namelist())==set(pack.namelist())|{'__main__.py'}
        assert all(image.read(k)==pack.read(k)for k in pack.namelist())
        config=json.loads(pack.read('spanver/release38.json'))
    src=Path(os.environ['SPANVER_NLI_HOME'])
    hashes=config['assets']
    for k in ('LICENSE','guard-base-LICENSE','guard-base-NOTICE'):
        hashes[k]=checksum(src/k)
    for k,v in hashes.items():
        assert Path(k).name==k and checksum(src/k)==v
        stage(src/k,WIN/'weights'/k,links)
    meta=dict(launcher=EXE,tag=tag,bundle=sha(content),bytes=len(binary),exe=sha(binary),assets=hashes,
        asset_bytes=sum((src/k).stat().st_size for k in hashes),runtime=checksum(ROOT/'runtime-hashes.json'),
        build=checksum(__file__),deterministic=True)
    build=export(REPORT/('portable-'+tag+'.json'),meta)
    print('launcher',tag,len(binary),sha(binary),build,flush=True)
    subprocess.run([str(dest.resolve()),'--version'],cwd=WIN,env=environment(),check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('target')
    p.add_argument('--links',action='store_true',help='Stage large immutable workspace dependencies on NTFS without duplicating bytes')
    arg=p.parse_args()
    if arg.target=='runtime':runtime(arg.links)
    else:executable(arg.target,arg.links)
