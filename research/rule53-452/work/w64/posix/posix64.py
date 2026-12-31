"""F-only extra POSIX synthetic check. CPython 3.14.11 host, CPython 3.11.18 guest."""
import os,sys,json,stat,zipfile,hashlib,shutil,subprocess,datetime,re,time
from pathlib import Path
P=Path(__file__).resolve().parent
W=P.parent;F=W.parents[1];V=F/'work/w63/code'
R=W/'regression';K=W/'qualification'
T=F/'work/repo'
assert P==Path('F:/Smarty_Chumkov_work/work/w64/posix')
assert __debug__ and sys.version_info[:3]==(3,14,11) and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def raw(t):return (json.dumps(t,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
def save(p,t):
    assert p.resolve()==p and P in p.parents
    with p.open('xb') as s:s.write(raw(t));s.flush();os.fsync(s.fileno())
    print(p.name,sha(p),flush=True)
def pick(p,expected):
    assert p.resolve(strict=True)==p and F in p.parents and p.is_file() and sha(p)==expected,p.name
    return p
def filespec():
    paths={V/'jammy63.py':'21f77a506c658ade94a3c2752b459b2e3a6067f92d44cb8d79aca04c2caf8fa1',
           F/'resources/linux-matrix/lab01/environment.json':'0072b94417c778338c50aab7595d6571db6bb9b6ae86d4cb97b6024071e84b5d',
           R/'manifest3.json':'364883c81d3aeb66cacae7f09ba01086a94857df6c534922d3df6152ceca81bf',
           P/'plan.md':'bed55e0448c4c86128181fd65f93a867d8a73c3c51a901f3aad24f043b430ebd',
           Path(sys.executable):'fc50e7da042c5afdf66de615ddeb8aeea12bbfe098edd81b82340dbd9d8d0da6'}
    for p,s in paths.items():pick(p,s)
    reg=read(P/'registration.json')
    assert reg['base']==sha(W/'plan.md') and reg['plan']==paths[P/'plan.md']
    additions={P/n:sha(P/n) for n in ('registration.json','message.py','check.py','posix64.py')}
    return {p.relative_to(F).as_posix():v for p,v in {**paths,**additions}.items()}
def checked_sources(setup):
    for p,v in setup['files'].items():pick(F/p,v)
    assert setup['files']==filespec()
    sys.path.insert(0,str(V))
    import jammy63 as lab
    assert Path(lab.__file__)==V/'jammy63.py'
    base=lab.check_env('lab01')
    return lab,base
def parameters(lab,base):
    args=lab.args()
    assert args[args.index('-nic')+1]=='none' and args[args.index('-display')+1]=='none'
    args[args.index('-L')+1]=str(base.parent/'qemu-bin/share')
    args[args.index('-kernel')+1]=str(base/'kernel')
    assert not any(z in args for z in ['-drive','-device','-net','-netdev','-hda','-virtfs','-fsdev','-incoming'])
    return args
def reference():
    manifest=read(R/'manifest3.json')
    assert len(manifest['inputs'])==19 and len(manifest['nodes'])==70 and len(manifest['vendor'])==470
    assert [s for s in manifest['nodes'] if s.startswith('tests/test_cli.py::')]==manifest['nodes'][:4]
    assert manifest['pytest']=='9.2.0' and manifest['real_inputs']==0
    result={}
    for base,k,path in [(T,'inputs','repo/'),(R/'vendor','vendor','tools/')]:
        for name,expected in manifest[k].items():
            assert name.endswith('.py') or name=='pytest.ini'
            result[path+name]=pick(base/name,expected).read_bytes()
    for fn,local in [('entry.py','message.py'),('check.py','check.py')]:result[fn]=(P/local).read_bytes()
    return result,manifest
DEMO=F/'work/w64/runtime/p6-artifacts/XP-2982/P6/standard/spanver-0.4.1.zip'
SH='c79e0e77464cef0ab478bc49193432573ed2471db66d39f96680740f60890632'
def assembled(z,expected,confirm):
    files,manifest=reference()
    with zipfile.ZipFile(pick(z,expected)) as tg:
        assert sorted(tg.namelist())==sorted(manifest['allowlist']) and len(set(tg.namelist()))==86
        assert not tg.testzip()
        for q in tg.infolist():
            assert not stat.S_ISLNK(q.external_attr>>16) and not q.is_dir()
            files['repo/'+q.filename]=tg.read(q)
    verify={k:h(data) for k,data in files.items()}
    assert not any(any(i in name.lower() for i in ('/dataset/','/artifacts/','/fixtures/','held','.jsonl','.parquet','/train.','/val.')) for name in files)
    listing=files['repo/SHA256SUMS.txt'].decode('utf8').splitlines()
    assert len(listing)==85 and len(set(line.split('  ',1)[1] for line in listing))==85
    for t in listing:
        txt,name=t.split('  ',1)
        assert txt==verify['repo/'+name]
    nodes=manifest['nodes'] if confirm else manifest['nodes'][:4]
    spec=dict(archive=expected,entries=verify,pytest=manifest['pytest'],nodes=nodes,confirmation=confirm)
    return files,spec
def start():
    metadata=dict(files=filespec(),utc=now(),protocol_version='1.0.0',train=False,val=False,held=False,m7=False)
    lab,base=checked_sources(metadata)
    files,spec=assembled(DEMO,SH,False)
    for n in ('entry.py','check.py'):compile(files[n],n,'exec')
    metadata.update(arguments=parameters(lab,base),first=h(raw(spec)),sample=SH)
    save(P/'pin.json',metadata)
def archive(dest,files,lab,base):
    with (dest/'session.cpio').open('xb') as out:
        with (base/'root.cpio').open('rb') as f:shutil.copyfileobj(f,out,1<<20)
        c=lab.Cpio(out)
        c.add('init',lab.BOOT.encode(),stat.S_IFREG|0o755)
        for name,data in files.items():c.add('experiment/'+name,data)
        c.finish()
def examine(log,spec,manifest):
    rows={}
    for line in log.splitlines():
        if not line.startswith(b'POS64 '):continue
        _,t,d,q=line.split(b' ',3)
        assert h(q)==d.decode() and t.decode() not in rows
        rows[t.decode()]=json.loads(q)
    assert list(rows)==['START','RESULT'] and rows['START']['source']==manifest
    assert rows['START']['archive']==spec['archive'] and rows['START']['network_devices']==0
    res=rows['RESULT']
    probe=res['payload']
    if probe is None:return dict(complete=False,passed=False,records=rows)
    assert probe['collected']==spec['nodes'] and probe['pytest']==spec['pytest']
    assert probe['guard'] and probe['child_guard'] and probe['contents_unchanged']
    assert probe['conftests']==['conftest.py','tests/conftest.py']
    for key,eff in probe['origins'].items():
        path='repo/'+key.replace('.','/')
        assert eff in [spec['entries'].get(path+'.py'),spec['entries'].get(path+'/__init__.py')]
    assert res['rc']==probe['exit']
    allok=[['setup','passed',False],['call','passed',False],['teardown','passed',False]]
    passed=sum(probe['events'].get(node)==allok for node in spec['nodes'])
    assert passed==probe['passes']
    return dict(complete=set(probe['events'])==set(spec['nodes']),passed=(res['rc']==0 and passed==len(spec['nodes'])),
                successes=passed,tests=len(spec['nodes']),records=rows)
def main(confirm,seal):
    dest=P/('confirmed' if confirm else 'technical')
    init=read(P/'pin.json')
    lab,base=checked_sources(init)
    if confirm:
        cfg=read(pick(K/'release-lock.json',seal))
        assert cfg['state']=='frozen' and not cfg['held_authorized'] and cfg['protocol_version']=='1.0.0'
        assert cfg['pinned']['work/w64/posix/pin.json']==sha(P/'pin.json')
        item=cfg['products'][0];assert item['role']=='primary'
        z=F/item['zip'];s=item['zip_sha256']
        assert item['name'].startswith('TECH-') is False
    else:
        assert seal=='' and init['sample']==SH
        z=DEMO;s=SH
    files,spec=assembled(z,s,confirm)
    if not confirm:assert h(raw(spec))==init['first']
    args=parameters(lab,base)
    assert args==init['arguments']
    dest.mkdir()
    save(dest/'manifest.json',spec)
    files['manifest.json']=(dest/'manifest.json').read_bytes()
    archive(dest,files,lab,base)
    scratch=F/'scratch'
    env={k:str(scratch/d) for k,d in [('HOME','local'),('USERPROFILE','local'),('LOCALAPPDATA','local'),('APPDATA','app'),
         ('TEMP','tmp'),('TMP','tmp'),('TMPDIR','tmp'),('XDG_CACHE_HOME','cache')]}
    assert all(Path(v).is_dir() and Path(v).drive=='F:' for v in env.values())
    env.update(SystemRoot=os.environ['SystemRoot'],PATH=str(lab.V.parent)+';'+str(Path(os.environ['SystemRoot'])/'System32'))
    save(dest/'start.json',dict(utc=now(),args=args,qemu=sha(lab.V),registration=sha(P/'pin.json'),guest=sha(dest/'session.cpio'),
           manifest=sha(dest/'manifest.json'),archive=s,seconds=3600,release=seal))
    t=time.monotonic()
    log=dest/'console.txt'
    with log.open('xb') as stream:
        p=subprocess.run([str(lab.V),*args],cwd=dest,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,
                           timeout=3600,creationflags=subprocess.CREATE_NO_WINDOW)
    data=log.read_bytes()
    record=dict(utc=now(),seconds=time.monotonic()-t,exit=p.returncode,log=sha(log),start=sha(dest/'start.json'),
          zero=b'LAB_DONE 0' in data,success=b'LAB_OK' in data)
    save(dest/'exit.json',record)
    assert p.returncode==0 and record['zero'] and record['success']
    result=examine(data,spec,sha(dest/'manifest.json'))
    save(dest/'complete.json',dict(protocol_version='1.0.0',utc=now(),exit=sha(dest/'exit.json'),summary=result))
    print('POSIX',result.get('successes'),result.get('tests'),result['complete'],result['passed'],now())
    assert result['complete'] and result['passed']
if __name__=='__main__':
    if sys.argv[1:]==['prepare']:start()
    elif sys.argv[1:]==['technical']:main(False,'')
    elif len(sys.argv)==3 and sys.argv[1]=='confirm':main(True,sys.argv[2])
    else:raise ValueError('one mode required')
