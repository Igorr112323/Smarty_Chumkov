"""Cold offline builder. Supply this kit, a local dependency cache and a NEW F: destination.
The two profiles check the same immutable sources and release digests. No CI job or repository needed."""
from pathlib import Path,PurePosixPath
import sys,subprocess,os,json,datetime,zipfile,hashlib,stat,zlib
assert __debug__
ENV='e973e5420944c0d66af1201daa7e2bba21c2c6f0cab0c5805a5f2766c18c3a5f'
NUPKG='7c6f99b160a36a7e09492dfcff2b0a3a60bb5229ca44cdcc3ecb32871a6144d0'
HOST='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
TOOLS={'nativebuild63.py':'dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0',
       'zipbuild63.py':'905827fa232a0afe98435c7a24b119ab37865777b7197fdb789d5abc34ff16b5',
       'exe_entry.py':'1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37',
       'bytecheck63.py':'450ba863b28c119d69ed3110c95f5d9ef4c3bac4475203e1949bb7369689e621'}
APP={'Q-18651.zip':'65d73bcebef1cf9aea93c21d5161e291e99d1c301cd5b18b3f0e85dc19a33707',
     'spanver-0.4.0.zip':'6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa',
     'spanver.exe':'dc7f0a736b6c7f786b30cf749432ed58e096bc716c897ac38f500adf06ce50e3'}
REDUCED={'altgraph','packaging','pefile','pyinstaller','pyinstaller_hooks_contrib','pywin32_ctypes','setuptools'}
D='Ночная смена приняла 27 ящиков. Старт в 10 часов. Журнал проверен в пятницу.'
A='Ночная смена приняла 35 ящиков. Старт в 10 часов.'
def sha(b):return hashlib.sha256(b).hexdigest()
def file(p):return sha(Path(p).read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def wire(q):return json.dumps(q,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
def write(p,blob):
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb') as handle:handle.write(blob)
def lock(p,d):write(p,wire(d)+b'\n')
def read(p):return json.loads(p.read_bytes())
def plain(path,root):
    assert path.is_file() and path.resolve()==path and root in path.parents and not path.is_symlink(),path.name
    return path
def wheels(meta,mode):
    assert mode in ('full','reduced')
    selected={n:h for n,h in meta['builds'].items() if mode=='full' or n.split('-')[0] in REDUCED}
    assert len(selected)==(15 if mode=='full' else 7)
    return selected
def prepare(assets,meta,mode,target):
    from io import BytesIO
    sources={'python.3.10.11.nupkg':NUPKG,**{'py310wheels/'+n:h for n,h in wheels(meta,mode).items()}}
    archives={}
    for rel,h in sources.items():
        bits=plain(assets/rel,assets).read_bytes()
        assert sha(bits)==h,rel
        if rel.endswith('.nupkg'):assert hashlib.sha512(bits).hexdigest()==meta['nuget_sha512'].lower()
        archives[rel]=bits
    todo={};seen=set()
    for rel,blob in archives.items():
        with zipfile.ZipFile(BytesIO(blob)) as z:
            assert z.testzip() is None
            for item in z.infolist():
                n=item.filename
                parts=n.rstrip('/').split('/')
                assert n and ':' not in n and '\\' not in n and '\0' not in n and not PurePosixPath(n).is_absolute()
                assert all(t not in ('','.','..') and t==t.rstrip(' .') for t in parts)
                assert not stat.S_ISLNK(item.external_attr>>16)
                if item.is_dir():continue
                if rel.endswith('.nupkg'):
                    if not n.startswith('tools/') or n.lower().startswith('tools/lib/site-packages/'):continue
                    location=n
                else:
                    assert '.data/' not in n
                    location='tools/Lib/site-packages/'+n
                assert location.casefold() not in seen
                seen.add(location.casefold())
                q=target/location
                assert q.resolve()==q and target in q.parents and not q.exists()
                todo[location]=z.read(item)
    assert len([p for p in todo if '/site-packages/' not in p])==960
    hashes={}
    for loc,bits in todo.items():
        p=target/loc
        write(p,bits)
        hashes[loc]=sha(bits)
    py=target/'tools/python.exe'
    assert file(py)==meta['python310_exe']
    return py,dict(items=len(hashes),setup=sha(wire(hashes)),archives=sources,interpreter=file(py))
def trial(home,mode,meta,kit,assets,stamp,native,archives):
    home.mkdir()
    lock(home/'start.json',dict(mode=mode,utc=now(),start=stamp))
    py,build=prepare(assets,meta,mode,home/'env')
    lock(home/'environment.json',build)
    print('Prepared',mode,len(build['archives']),build['items'],now(),flush=True)
    source=kit/'source/compact'
    where=home/'packs'
    archives.build(py,source,where)
    release=where/'spanver-0.4.0.zip'
    exe,meta_app=native.one(py,release,APP[release.name],kit/'tools/exe_entry.py',home/'platform')
    outputs={f.name:file(f) for f in (where/'Q-18651.zip',release,exe)}
    assert outputs==APP,outputs
    checks={}
    for name in APP:
        work=home/('test-'+name)
        work.mkdir()
        env=native.clean(work)
        env['PATH']=str(py.parent)+os.pathsep+str(Path(os.environ['SYSTEMROOT'])/'System32')
        if name.endswith('.zip'):
            native.expand(where/name,work/'modules')
            cmd=[str(py),'-I','-B','-S','-X','utf8','-c',
              "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));sys.argv[0]='spanver';runpy.run_module('spanver',run_name='__main__')",str(work/'modules')]
        else:cmd=[str(exe)]
        cmd.extend(['verify','--answer-text',A,'--document-text',D,'--backend','compact','--json'])
        result=subprocess.run(cmd,env=env,cwd=work,capture_output=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        reply=json.loads(result.stdout)
        assert reply['meta'].pop('elapsed_ms')>=0
        assert reply['meta']['method']=='Q-18651' and reply['meta']['backend']=='compact'
        assert len(A)==reply['meta']['answer_len'] and len(D)==reply['meta']['doc_len']
        assert reply['meta']['n_spans']==len(reply['spans']) and 0<=reply['answer_risk']<=1
        checks[name]=reply
    assert len({sha(wire(z)) for z in checks.values()})==1
    done=dict(utc=now(),mode=mode,started=file(home/'start.json'),setup=file(home/'environment.json'),
              packages=file(where/'proof.json'),exe=file(home/'platform/receipt.json'),
              versions=meta_app['versions'],outputs=outputs,responses=checks,output_sha256=sha(wire(checks[exe.name])))
    lock(home/'complete.json',done)
    print('Verified',mode,outputs,done['output_sha256'],now(),flush=True)
    return file(home/'complete.json')
def guard(event,args):
    if event.startswith('socket.'):raise PermissionError('Local inputs only')
def main(kit,assets,out):
    if not __debug__:raise RuntimeError('Do not use -O')
    assert os.name=='nt' and sys.version_info[:3]==(3,12,14)
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert file(sys.executable)==HOST and zlib.ZLIB_RUNTIME_VERSION=='1.3.2'
    sys.addaudithook(guard)
    kit=Path(kit).resolve(strict=True)
    assets=Path(assets).resolve(strict=True)
    root=Path(out).absolute()
    assert root.resolve()==root and not root.exists() and root.parent.is_dir()
    assert root.drive.upper()==Path(os.environ['TEMP']).drive.upper()=='F:' and len(str(root))<=78
    assert not any(root.is_relative_to(p) for p in (kit,assets))
    assert file(plain(kit/'evidence/audit/environmentF.json',kit))==ENV
    meta=read(kit/'evidence/audit/environmentF.json')
    assert all(file(plain(kit/'tools'/n,kit))==h for n,h in TOOLS.items())
    sys.path.insert(0,str(kit/'tools'))
    import nativebuild63,zipbuild63
    for label in ['reference','runtime']:zipbuild63.source(kit/'source/compact',label)
    root.mkdir()
    lock(root/'start.json',dict(utc=now(),program=file(__file__),inputs=ENV,tools=TOOLS,host=HOST,zlib=zlib.ZLIB_RUNTIME_VERSION,
         source=zipbuild63.ARCHIVES,baseline=APP,modes=['full','reduced'],smoke=sha(wire([D,A]))))
    stamp=file(root/'start.json')
    receipts={};errors={}
    for mode,sub in [('full','all'),('reduced','Сборка 7')]:
        try:receipts[mode]=trial(root/sub,mode,meta,kit,assets,stamp,nativebuild63,zipbuild63)
        except Exception as e:
            import traceback
            traceback.print_exc()
            errors[mode]=type(e).__name__
    if errors:
        lock(root/'incomplete.json',dict(utc=now(),started=stamp,receipts=receipts,failed=errors))
        raise RuntimeError(errors)
    lock(root/'complete.json',dict(utc=now(),started=stamp,receipts=receipts))
    print('Complete',file(root/'complete.json'),now(),flush=True)
if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('cleanbuild63.py KIT ASSETS NEW_DIR_ON_F')
    main(*sys.argv[1:])
