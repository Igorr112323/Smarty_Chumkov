"""Static inspection of trusted local PyInstaller output, without starting the executable."""
from pathlib import Path,PurePosixPath
import sys,os,struct,zipfile,io,json,collections
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,read,receipt,listing,check,CP310
from budget128 import task_limits
PLAN='becd954968479ac170cd0d643c7ac786b905ea658ff40ffd7927daa1ade014ef'
T3='d0c65b11855b9f8a9a05a107cfe2385817757d9f6a95cb7da9fd42e8102fb2d1'
T3_MANIFEST='28bfdc72c8bae7537c73a02cd60bad9ba3ba2a3740ffa7abab1859667c7032f3'
T3_AREA=HOME/'technical-13-exe/build'
SITE=CP310.parent/'Lib/site-packages'
READER=SITE/'PyInstaller/archive/readers.py'
PYZ=SITE/'PyInstaller/loader/pyimod01_archive.py'
VERSIONS={'PyInstaller':'6.11.1','setuptools':'80.10.2','pyinstaller-hooks-contrib':'2026.11',
    'packaging':'26.4','altgraph':'0.17.5','pefile':'2023.2.7','pywin32-ctypes':'0.2.3'}
REQUIRED=('spanver','spanver.api','spanver.cli','spanver.product','spanver.module','spanver.web','spanver.entry63',
    'spanver.model_score','spanver.model_features','spanver.share_calibration','spanver.ranker','spanver.update')
PROHIBITED={'torch','sklearn','numpy','transformers','pyarrow'}
def require():
    check()
    assert shafile(HOME/'plan-release.md')==PLAN
    assert shafile(READER)=='71cf3e02ff3c3617e0663920bf924cdc314dc93a4d8d04f41bba2a292d99eddd'
    assert shafile(PYZ)=='730dde64bc0589d9122f30ab6da1a316e7af9718f14808b4d8483f4b67ae6d6c'
    assert sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
    if str(SITE) not in sys.path:sys.path.append(str(SITE))
    from importlib.metadata import distribution
    for name,expected in VERSIONS.items():
        package=distribution(name)
        assert package.version==expected and Path(package.locate_file('')).resolve()==SITE
    from PyInstaller.archive import readers
    from PyInstaller.loader import pyimod01_archive
    assert Path(readers.__file__)==READER and Path(pyimod01_archive.__file__)==PYZ
    return readers.CArchiveReader
def safe(name):
    key=name.replace('\\','/')
    path=PurePosixPath(key)
    assert not path.is_absolute() and ':' not in key and '..' not in path.parts and path.as_posix()==key
    return key
def blob(data):return dict(bytes=len(data),sha256=sha(data))
def script(k):
    if k.endswith('/__init__.py'):return k[:-12].replace('/','.')
    return k[:-3].replace('/','.')
def inventory(exe,expected,files):
    """Call only from rehearsal() or with hashes just returned by the local dual builder."""
    reader=require()
    sources={n:sha(b) for n,b in files.items() if n.startswith('spanver/') and n.endswith('.py')}
    packages={script(n):n for n in sources}
    assert len(packages)==len(sources) and set(REQUIRED)<=set(packages)
    assets={n:b for n,b in files.items() if n.startswith('spanver/') and not n.endswith(('.py','.pyc'))}
    assert 'spanver/ranker_weights_v26.zlib' in assets and 'spanver/model64.json.z' in assets
    assert 'spanver/splits.json' not in files and 'spanver/compact63.dat' not in files
    raw=read(exe)
    assert sha(raw)==expected and raw[:2]==b'MZ' and HOME in exe.resolve().parents
    if exe==T3_AREA/'dist/spanver.exe':
        assert expected==T3 and sha(files['SHA256SUMS.txt'])==T3_MANIFEST
    else:
        assert exe.name=='spanver.exe' and exe.parent.name=='dist' and exe.parent.parent.name in ('build-1','build-2')
        assert 'spanver/runtime64.z' in assets
    start=struct.unpack_from('<I',raw,0x3c)[0]
    assert raw[start:start+4]==b'PE\0\0' and struct.unpack_from('<H',raw,start+4)[0]==0x8664
    cookie=struct.unpack(reader._COOKIE_FORMAT,raw[-reader._COOKIE_LENGTH:])
    magic,archive_size,offset,length,pycode,pylib=cookie
    dll=pylib.split(b'\0',1)[0].decode('ascii')
    assert magic==reader._COOKIE_MAGIC_PATTERN and pycode==310 and dll.lower()=='python310.dll'
    package=reader(str(exe))
    assert package._start_offset==len(raw)-archive_size>0
    names={}
    modules={}
    resources={}
    core={}
    base_zip={}
    for n,item in sorted(package.toc.items()):
        off,count,out,compressed,kind=item
        key=safe(n)
        assert key not in names and off+count<=offset
        data=package.extract(n)
        assert len(data)==out
        names[key]=dict(**blob(data),type=kind,compression=compressed,packed=count)
        if key.startswith('spanver/'):
            if key not in assets or assets[key]!=data:raise ValueError('Resource mismatch '+key)
            resources[key]=sha(data)
        if kind=='z':
            embedded=package.open_embedded_archive(n)
            for unit,(code,position,amount) in sorted(embedded.toc.items()):
                assert unit not in modules and unit.split('.')[0] not in PROHIBITED
                data=embedded.extract(unit,raw=True)
                modules[unit]=dict(**blob(data),kind=code,packed=amount)
                if unit=='spanver' or unit.startswith('spanver.'):
                    source=packages[unit]
                    core[unit]=dict(source=source,sha256=sources[source],compiled=sha(data))
        if key=='base_library.zip':
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                assert z.testzip() is None
                for path in z.namelist():
                    assert safe(path) not in base_zip
                    base_zip[path]=blob(z.read(path))
    assert len(names)==len({k.casefold() for k in names})
    assert set(resources)==set(assets) and set(REQUIRED)<=set(core)
    assert names['exe_entry']['type']=='s' and dll in names and modules and base_zip
    assert names[dll]['sha256']==shafile(CP310.parent/dll)
    assert shafile(exe)==expected
    return dict(schema='archive-reader.1',exe=expected,bytes=len(raw),source_manifest=sha(files['SHA256SUMS.txt']),
        machine='AMD64',version=pycode,dll=dll,loader_sha=sha(raw[:package._start_offset]),
        options=package.options,carchive=names,pyz=modules,base_library=base_zip,resources=resources,
        core=core,unpacked_source_modules=sorted(set(packages)-set(core)),no_external_ml=True,
        counts=dict(carchive=len(names),pyz=len(modules),base_library=len(base_zip),core=len(core),resources=len(resources)),
        code_executed=False,semantic_validation=False)
def rehearsal():
    """The only external sample is the owner's already checked T3, never started."""
    src=T3_AREA/'src'
    manifest=read(src/'SHA256SUMS.txt')
    if sha(manifest)!=T3_MANIFEST:raise ValueError('Unrecognized T3 manifest')
    files={}
    for line in manifest.decode('ascii').splitlines():
        h,key=line.split('  ',1)
        assert safe(key)==key and key not in files and key!='spanver/splits.json'
        content=read(src/key)
        assert sha(content)==h
        files[key]=content
    assert listing(files)==manifest
    files['SHA256SUMS.txt']=manifest
    return inventory(T3_AREA/'dist/spanver.exe',T3,files)
if __name__=='__main__':
    cap=task_limits()
    result=rehearsal()
    print(json.dumps(dict(counts=result['counts'],exe=result['exe'],digest=sha(receipt(result)),job=cap())))
