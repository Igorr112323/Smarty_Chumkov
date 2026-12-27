"""Reproduce both published archives from source without importing SpanVer or reading study data."""
from pathlib import Path
import hashlib,io,json,os,subprocess,sys,zipfile,zlib
def digest(x):return hashlib.sha256(x).hexdigest()
def listing(files):return ''.join(digest(v)+'  '+k+'\n' for k,v in sorted(files.items())).encode('ascii')
ARCHIVES={
 'reference':('Q-18651.zip','e43580bbe7fbe7b3cb3ca3548be28006134eeeefb9957e4e73be9a548cac7bac',
     'f3e2e7be9e9a7f513efb669e9776ef787702940cb5a2d10e1b3525676674f2d8','65d73bcebef1cf9aea93c21d5161e291e99d1c301cd5b18b3f0e85dc19a33707'),
 'runtime':('spanver-0.4.0.zip','0fbcf1e5dda58e00d799a9cf28aa30aa1e33df5569a617ed538c18a0653f4ac8',
     '925a8b44a93dde36f9809708d969f6c7ccaad207c8aabd7948113e70b2aa1a07','6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa')}
MODULES=('entry63','product')
BASE_INPUT='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
NUMERIC='d398c3acaa8d500b5368f9f957982f22bbf2ca37776b72d139003c02c3dbc970'
def source(root,where):
    root=Path(root).resolve(strict=True)
    def secure(p):
        assert p.is_file() and root in p.resolve().parents and not p.is_symlink() and p.resolve()==p
        return p.read_bytes()
    numeric=secure(root/'Q-18651.json')
    assert digest(numeric)==NUMERIC and json.loads(numeric)['name']=='Q-18651'
    obj={'README.txt':secure(root/'README.txt')}
    for p in (root/'spanver').rglob('*'):
        if not p.is_file() or '__pycache__' in p.parts:continue
        key=p.relative_to(root).as_posix()
        assert key.isascii() and '..' not in key and ':' not in key and '\\' not in key and key not in obj
        obj[key]=secure(p)
    if where=='reference':
        for item in MODULES:obj['spanver/'+item+'.py']=secure(root/'reference'/(item+'.py'))
    packed=zlib.compress(numeric,9)
    assert packed==obj['spanver/compact63.dat']
    obj['spanver/compact63.dat']=packed
    assert len(obj)==88 and digest(listing(obj))==ARCHIVES[where][1]
    return obj
def assemble(stuff,where):
    contents=dict(stuff)
    contents['SHA256SUMS.txt']=listing(stuff)
    assert digest(contents['SHA256SUMS.txt'])==ARCHIVES[where][2]
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for name,data in sorted(contents.items()):
            info=zipfile.ZipInfo(name,(2026,12,26,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o100644<<16
            info.create_system=3
            z.writestr(info,data,compresslevel=9)
    value=out.getvalue()
    assert digest(value)==ARCHIVES[where][3],('Unexpected ZIP. Check CPython and zlib versions.',digest(value))
    return value
def proof(root,zipfile_path,where):
    items=source(root,where)
    blob=Path(zipfile_path).read_bytes()
    assert digest(blob)==ARCHIVES[where][3]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        extra={'spanver/__pycache__/'+part+'.cpython-310.pyc' for part in MODULES}
        assert not z.testzip() and len(z.namelist())==91
        assert set(z.namelist())==set(items)|extra|{'SHA256SUMS.txt'}
        for name,value in items.items():assert z.read(name)==value
        items.update({n:z.read(n) for n in extra})
        assert listing(items)==z.read('SHA256SUMS.txt') and digest(listing(items))==ARCHIVES[where][2]
    return True
def write(path,content):
    with path.open('xb') as f:f.write(content)
    assert path.read_bytes()==content
def build(python,root,target):
    py=Path(python).resolve(strict=True)
    assert digest(py.read_bytes())==BASE_INPUT
    folder=Path(target).resolve()
    assert folder.drive.lower()=='f:' and not folder.is_relative_to(Path(root).resolve())
    files={k:source(root,k) for k in ARCHIVES}
    folder.mkdir(parents=True,exist_ok=False)
    results={}
    for where,content in files.items():
        stage=folder/where
        stage.mkdir()
        worker=Path(__file__).resolve().with_name('bytecheck63.py')
        assert digest(worker.read_bytes())=='450ba863b28c119d69ed3110c95f5d9ef4c3bac4475203e1949bb7369689e621'
        import base64
        src={'spanver/'+n+'.py':base64.b64encode(content['spanver/'+n+'.py']).decode('ascii') for n in MODULES}
        env={k:v for k,v in os.environ.items() if k.upper() in ('WINDIR','SYSTEMROOT','COMSPEC','SYSTEMDRIVE','PATHEXT')}
        env.update(PATH=str(py.parent)+os.pathsep+str(Path(os.environ['SYSTEMROOT'])/'System32'),PYTHONHASHSEED='0',
                   TMP=str(stage),TEMP=str(stage),TMPDIR=str(stage),USERPROFILE=str(stage),PYTHONNOUSERSITE='1',
                   PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',XDG_CACHE_HOME=str(stage/'cache'))
        res=subprocess.run([str(py),'-B','-S','-X','utf8',str(worker)],input=json.dumps(src).encode('ascii'),
                           check=True,cwd=worker.parent,env=env,timeout=60,stdout=subprocess.PIPE)
        data=json.loads(res.stdout)
        assert len(data)==2
        for part in MODULES:
            name='spanver/__pycache__/'+part+'.cpython-310.pyc'
            buf=base64.b64decode(data[name],validate=True)
            assert buf[4:8]==b'\x03\0\0\0'
            content[name]=buf
        data=assemble(content,where)
        dest=folder/ARCHIVES[where][0]
        write(dest,data)
        assert proof(root,dest,where)
        results[where]=dict(size=len(data),sha256=digest(data),source=ARCHIVES[where][1],
                            manifest=ARCHIVES[where][2],bytecode=[digest(content[n]) for n in sorted(content) if n.endswith('.pyc')])
        print(where,len(data),digest(data))
    receipt=dict(results=results,python310=BASE_INPUT,script=digest(Path(__file__).read_bytes()),config=NUMERIC,
                 python=sys.version.split()[0],zlib=zlib.ZLIB_RUNTIME_VERSION)
    write(folder/'proof.json',json.dumps(receipt,sort_keys=True,indent=2).encode()+b'\n')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O')
    if len(sys.argv)==4:build(*sys.argv[1:])
    else:raise SystemExit('python -I -B -S -X utf8 zipbuild63.py CP310_EXE SOURCE_COMPACT NEW_STAGE_ON_F')
