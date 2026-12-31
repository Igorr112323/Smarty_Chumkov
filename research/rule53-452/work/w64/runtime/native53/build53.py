"""Two reproducible builds with a pinned build-only compiler. No probe execution."""
from pathlib import Path
import hashlib,json,sys,os,subprocess,datetime,struct,zlib
N=Path(__file__).resolve().parent;W=N.parents[1];F=W.parents[1]
if __debug__ is False:raise RuntimeError('assertions required')
assert W==Path(os.environ['WORK64']) and W.drive=='F:' and Path.cwd()==N
zig=N/'tool/ziglang/zig.exe'
home=Path(os.environ['PY10']).parent
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    with p.open('xb') as out:out.write((json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
    return sh(p)
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def validate():
    assert sh(zig)=='2e44af5bbf7a72ef8cbdae370284687c95d65a19affa469d2ad0364d905b8e84'
    assert sh(N/'tool/ziglang-0.13.0-py3-none-win_amd64.whl')=='b64b2aa936ebbfeecfbb2611df331a5474edebe1246b98c2f56d6ae4d58b71fc'
    assert sh(N/'plan.md')=='9090ae09637d57a4616dcce5be518cfec0c065ad162f31ab1484142c0f772b21'
    assert sh(N/'registration.json')=='b3d8806f410d0d58307680e573a0e19fa90a3b39de27b311290ac3f23bbda9ba'
    assert all(N in Path(os.environ[key]).resolve().parents for key in ('TEMP','TMP','TMPDIR','ZIG_GLOBAL_CACHE_DIR','ZIG_LOCAL_CACHE_DIR'))
    assert home.drive=='F:' and sh(home/'python.exe')=='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
    return {q.relative_to(F).as_posix():sh(q)for q in [zig,N/'kernel.c',N/'math53.def',Path(__file__).resolve(),N/'plan.md',
        N/'registration.json',home/'libs/python3.lib',home/'python3.dll',home/'python.exe',*(sorted((home/'include').rglob('*.h')))]}
def command(d,name,argv):
    p=subprocess.run([str(zig)]+argv,cwd=d,capture_output=True,timeout=240)
    h=save(d/(name+'.json'),dict(cmd=argv,code=p.returncode,stdout=p.stdout.decode('utf8','replace'),stderr=p.stderr.decode('utf8','replace')))
    if p.returncode:
        print(p.stderr.decode('utf8','replace')[:1100],flush=True)
        raise RuntimeError(name+' failed '+str(p.returncode))
    return h
def compile_one(d):
    d.mkdir()
    steps={}
    steps['symbols']=command(d,'symbols',['dlltool','-d',str(N/'math53.def'),'-D','ucrtbase.dll','-m','i386:x86-64','-l','math53.lib'])
    steps['compile']=command(d,'compile',['cc','-target','x86_64-windows-gnu','-c',str(N/'kernel.c'),'-o','kernel.obj','-I',str(home/'include'),
         '-std=c11','-Oz','-g0','-fno-fast-math','-ffp-contract=off','-fno-builtin-log','-fno-builtin-exp','-fno-ident'])
    steps['link']=command(d,'link',['lld-link','/DLL','/NOENTRY','/NODEFAULTLIB','/MACHINE:X64','/OPT:REF','/OPT:ICF','/BREPRO',
         '/OUT:native53.pyd','kernel.obj','math53.lib',str(home/'libs/python3.lib')])
    lib=d/'native53.pyd'
    data=lib.read_bytes()
    assert data[:2]==b'MZ' and b'PyInit_native53' in data
    print('Native',lib.name,sh(lib),len(data),len(zlib.compress(data,9))-6)
    return dict(path=lib.relative_to(N).as_posix(),sha=sh(lib),size=len(data),deflate=len(zlib.compress(data,9))-6,steps=steps)
def main(label):
    assert label.isalnum() and label.isascii()
    area=N/label
    deps=validate()
    area.mkdir()
    initial=save(area/'start.json',dict(utc=stamp(),files=deps))
    try:
        a,b=[compile_one(area/name) for name in ['first','second']]
        assert (N/a['path']).read_bytes()==(N/b['path']).read_bytes() and a['sha']==b['sha']
        assert validate()==deps
        result=dict(utc=stamp(),initial=initial,identical=True,builds=[a,b])
        print('Build proof',save(area/'complete.json',result))
    except Exception as err:
        print('Failure recorded',save(area/'failure.json',dict(utc=stamp(),initial=initial,reason=str(err)[:210])))
        raise
if __name__=='__main__':main(sys.argv[1])
