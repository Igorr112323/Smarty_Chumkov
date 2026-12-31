"""Offline compatibility checks, with the existing test suite and unchanged input guards."""
from pathlib import Path,PurePosixPath
from collections import Counter
import datetime,sys,os,hashlib,re,json,stat,zipfile,time,subprocess,ast
HERE=Path(__file__).resolve().parent
U=HERE.parent
F=U.parents[1]
W=F/'work/w64'
R=W/'regression'
P=W/'posix'
ROOT=F/'work/repo'
Q=U/'qualification'
M=R/'manifest3.json'
SIGN='2e98383060a4c8387115bff4534492ca5eccd1b4f25ab2cd1bd6fd32ac2aeb1f'
CP314='fc50e7da042c5afdf66de615ddeb8aeea12bbfe098edd81b82340dbd9d8d0da6'
assert HERE==Path('F:/Smarty_Chumkov_work/work/w65/regression')
assert sys.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and __debug__
assert Path(os.environ['TEMP']).drive==Path(os.environ['TMP']).drive=='F:'
def h(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    with p.open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_bytes())
def raw(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
def safe(p):
    assert p.resolve()==p and F in p.parents and not p.is_symlink()
    return p
def checked(p,d):
    assert safe(p).is_file() and sha(p)==d,p.name
    return p
def put(p,b):
    assert HERE in safe(p).parents
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb')as stream:
        stream.write(b);stream.flush();os.fsync(stream.fileno())
    assert sha(p)==h(b)
    return h(b)
def save(p,x):return put(p,raw(x))
def origin(entry):
    reg=read(checked(HERE/'registration.json',SIGN))
    assert sha(HERE/'plan.md')==reg['plan'] and sha(U/'plan.md')==reg['base']
    for n,d in reg['inputs'].items():checked(F/n,d)
    log=read(checked(HERE/'controller.json',entry))
    assert log['reg']==SIGN and sha(Path(__file__))==log['source']
    old=read(M)
    for key in ['vendor','inputs','nodes','python','pytest']:
        assert old[key]==read(W/'regression48/manifest8.json')[key]
    assert old['pytest']=='9.2.0' and old['real_inputs']==0
    assert len(old['vendor'])==470 and len(old['nodes'])==len(set(old['nodes']))==70
    assert len(old['inputs'])==19 and all(x.startswith('tests/test_cli.py::')for x in old['nodes'][:4])
    for n,d in old['inputs'].items():
        checked(ROOT/n,d);checked(R/'pinned'/n,d)
    assert old['controls']['worker2.py']==sha(R/'worker2.py')
    assert old['controls']['page_assertions.py']==sha(R/'page_assertions.py')
    return old
def unzip(mode,token):
    assert re.fullmatch('[a-f0-9]{64}',token)
    if mode=='technical':
        assert token=='ac0527e52b10b9ca088a89a317042fffc708951a4c3f18a76f96a67fdc497cab'
        target=U/'package/integrated/i8a';pack=token
    else:
        assert mode=='frozen'
        a=read(checked(Q/'release.json',token))
        assert a['schema']=='release65-v1' and a['method']=='rule53-vessel-2' and not a['held'] and not a['ci']
        assert a['decision']==sha(U/'vessel/a1/choice.json') and a['closed']==sha(U/'vessel/a1/complete.json')
        target=(U/a['folder']).parent
        assert target.parent==U/'package/integrated' and re.fullmatch('i[a-z0-9]+',target.name)
        pack=a['artifact']
    rec=read(checked(target/'complete.json',pack))
    assert rec['start']==sha(target/'start.json')
    r=rec['receipt'];name='spanver-0.2.3+rule53.zip'
    if mode=='technical':assert r['zip']=='7e0bbb6e8e549953fb823106b35961bd0458a3ff547efd9c45bdf9b34e194a2e' and r['recipe']['method']=='rule53-shift-720'
    else:
        assert a['zip_sha256']==r['zip'] and a['manifest']==r['manifest'] and a['recipe']==r['recipe']
        assert a['receipt_sha256']==sha(target/'copy-1/receipt.json')
    for serial in ('copy-2','copy-1'):
        box=target/serial
        assert read(box/'receipt.json')==r
        checked(box/'approval.json',r['approved'])
        expected=read(checked(box/'members.json',r['members']))
        z=checked(box/name,r['zip'])
        assert z.stat().st_size==r['bytes']
        for n,d in expected.items():checked(box/'expanded'/n,d)
    assert r['recipe']['fold']=='full' and sha(target/'copy-2/receipt.json')==sha(box/'receipt.json')
    files={}
    with zipfile.ZipFile(z) as s:
        assert len(s.namelist())==len(expected)==r['files'] and set(s.namelist())==set(expected)
        assert len({n.lower()for n in s.namelist()})==len(expected)
        for item in s.infolist():
            n=item.filename;p=PurePosixPath(n)
            assert not item.is_dir() and not stat.S_ISLNK(item.external_attr>>16)
            assert not p.is_absolute() and '..' not in p.parts and p.as_posix()==n
            assert n in ('README.txt','SHA256SUMS.txt') or re.fullmatch(r'spanver/[A-Za-z0-9_/.-]+\.(?:py|zlib|json)',n)
            assert not any(k in n.lower() for k in ('dataset/','artifacts/','fixtures/','semantic_acceptance','held','splits.json','/train.','/val.','.pyc'))
            files[n]=s.read(n)
            assert h(files[n])==expected[n]
        assert s.testzip() is None
    listed=files['SHA256SUMS.txt'].decode('ascii').splitlines()
    assert h(files['SHA256SUMS.txt'])==r['manifest'] and len(listed)==len(files)-1
    assert {k:d for d,k in (line.split('  ',1)for line in listed)}=={n:d for n,d in expected.items()if n!='SHA256SUMS.txt'}
    identity=dict(mode=mode,token=token,zip=r['zip'],receipt=sha(box/'receipt.json'),program=sha(Path(__file__)),
          registration=SIGN,member_sha=r['members'],members=expected,method=r['recipe']['method'],archive_path=str(z))
    return files,identity
def worker():
    old=(R/'worker2.py').read_bytes()
    src=b'F:/Smarty_Chumkov_work/work/w64/regression'
    assert old.count(src)==1
    converted=old.replace(src,HERE.as_posix().encode())
    compile(converted,'worker.py','exec')
    return converted
def windows_lib(manifest):
    assert sys.version.split()[0]=='3.12.14' and sha(Path(sys.executable))==manifest['python']
    vendor=HERE/'vendor'
    if not vendor.exists():
        vendor.mkdir()
        for n,d in manifest['vendor'].items():
            assert n.endswith('.py')
            assert put(vendor/n,checked(R/'vendor'/n,d).read_bytes())==d
    assert {p.relative_to(vendor).as_posix():sha(safe(p))for p in vendor.rglob('*')if p.is_file()}==manifest['vendor']
def child_env(area):
    temp=area/'tmp'
    temp.mkdir()
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','SYSTEMDRIVE') if k in os.environ}
    env.update(PATH=os.pathsep.join([str(Path(sys.executable).parent),os.path.join(os.environ['SYSTEMROOT'],'System32')]),
               USERNAME='synthetic',PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
               PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONPATH=os.pathsep.join(map(str,(area/'tree/tests/isolation',area/'tree',HERE/'vendor'))))
    for key in ('TMP','TEMP','TMPDIR','TMPDIR_LOCAL','HOME','APPDATA','LOCALAPPDATA','USERPROFILE','XDG_CACHE_HOME','PIP_CACHE_DIR'):
        env[key]=str(temp)
    return env

def static(web):
    sys.path.insert(0,str(R))
    import page_assertions
    assert Path(page_assertions.__file__)==R/'page_assertions.py'
    tree=ast.parse(web)
    page,=[ast.literal_eval(k.value)for k in tree.body if isinstance(k,ast.Assign) and any(getattr(t,'id',None)=='PAGE'for t in k.targets)]
    assert isinstance(page,str)
    return page_assertions.check(R/'pinned/tests/test_api.py',page)
def verdict(rec):
    if all(rec.get(k,{}).get('outcome')=='passed'for k in ('setup','call','teardown')):return 'passed'
    if any(x['outcome']=='skipped'for x in rec.values()):return 'skipped'
    if any('unit_data_guard.py'in x.get('message','')for x in rec.values()):return 'guard_error'
    return 'failed' if rec.get('call',{}).get('outcome')=='failed' else 'error'
def local_suite(area,meta,files,identity,marks,entry):
    root=area/'tree'
    for n,d in meta['inputs'].items():
        if n!='tests/test_api.py':
            assert put(root/n,(R/'pinned'/n).read_bytes())==d
    nodepin=save(area/'nodes.json',meta['nodes'])
    wp=put(area/'worker.py',worker())
    env=child_env(area)
    args=[sys.executable,'-s','-B','-X','utf8',str(area/'worker.py')]
    start=save(area/'start.json',dict(utc=now(),entry=entry,identity=marks,worker=wp,python=meta['python'],nodes=nodepin,
              args=args,env=env,guard=meta['inputs']['tests/isolation/unit_data_guard.py']))
    extra=static(files['spanver/web.py'])
    page=save(area/'page.json',extra)
    proc=subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=360,creationflags=subprocess.CREATE_NO_WINDOW)
    logs={k:put(area/(k+'.txt'),s)for k,s in [('stdout',proc.stdout),('stderr',proc.stderr)]}
    ret=save(area/'exit.json',dict(utc=now(),rc=proc.returncode,logs=logs))
    report=read(area/'pytest.json')
    assert report['collected']==meta['nodes'] and set(report['reports'])==set(meta['nodes'])
    assert report['guard_active'] and Path(report['guard'])==root/'tests/isolation/unit_data_guard.py'
    assert not report['collection_errors'] and not report['additional_audit_signals']
    assert report['exitcode']==proc.returncode
    assert report['pytest']==meta['pytest'] and report['pythonpath']==env['PYTHONPATH']
    assert 'spanver.product'in report['origins'] and 'spanver.evaluate'in report['origins']
    assert all(i['sha256']==identity['members'][i['path']] for i in report['origins'].values())
    state={n:verdict(c)for n,c in report['reports'].items()}
    counts=dict(Counter(state.values()))
    assert sum(counts.values())==70
    for n,d in meta['inputs'].items():
        if n!='tests/test_api.py':checked(root/n,d)
    return dict(start=start,exit=ret,events=sha(area/'pytest.json'),results=state,counts=counts,tests=70,
            guard_active=True,allowed_python_children=report['allowed_python_children'],pytest=report['pytest'],
            passed=proc.returncode==0 and counts=={'passed':70},successes=counts.get('passed',0),page=page,
            static_passed=extra['passed'],static_total=len(extra['checks']),rc=proc.returncode)
def standard_cli(area,meta,marks,entry):
    root=area/'tree'
    for n,d in meta['inputs'].items():
        if n.startswith('tests/isolation/'):
            assert put(root/n,(R/'pinned'/n).read_bytes())==d
    env=child_env(area)
    a='В 1990 году завод выпустил 1200 деталей.';d='Завод выпускает детали.'
    work=area/'tmp'
    put(work/'answer.txt',a.encode())
    put(work/'document.txt',d.encode())
    put(work/'weights/config.json',b'{}')
    put(work/'weights/model.safetensors',b'stub')
    cases=[['--answer',a,'--document',d],['--answer',str(work/'answer.txt'),'--document',str(work/'document.txt')],
           ['--backend','model','--weights','models/none','--answer','а','--document','б'],
           ['--backend','model','--weights',str(work/'weights'),'--head',str(work/'none.json'),'--answer','а','--document','б']]
    args=[sys.executable,'-s','-B','-X','utf8','-m','spanver','verify']
    start=save(area/'start.json',dict(utc=now(),entry=entry,identity=marks,python=meta['python'],env=env,
            args=args,cases=cases,expected=[0,0,2,2],original_test=meta['inputs']['tests/test_cli.py']))
    test=[]
    for i,opts in enumerate(cases):
        p=subprocess.run([*args,*opts],env=env,cwd=root,timeout=150,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        text=p.stdout.decode('utf8','replace')
        checks={'exit':p.returncode==(0 if i<2 else 2),'traceback':b'Traceback'not in p.stdout+p.stderr}
        if i<2:
            try:
                obj=json.loads(text)
                checks['keys']=set(obj)=={'spans','ai_share','meta','answer_risk'}
                checks['length']=obj['meta']['answer_len']==len(a)==40
            except Exception:checks['parsed']=False
        else:checks['message']=('веса не найдены' if i==2 else 'веса головки не найдены') in text
        test.append(dict(index=i,pass_all=all(checks.values()),criteria=checks,rc=p.returncode,stdout=h(p.stdout),stderr=h(p.stderr)))
    return dict(start=start,results=test,tests=4,passed=all(t['pass_all']for t in test),successes=sum(t['pass_all']for t in test))
def windows(mode,token,entry,kind,tag):
    meta=origin(entry);files,identity=unzip(mode,token)
    windows_lib(meta)
    area=HERE/(kind+'-'+tag)
    safe(area).mkdir()
    for name,b in files.items():put(area/'tree'/name,b)
    marks=save(area/'identity.json',identity)
    if kind=='windows':report=local_suite(area,meta,files,identity,marks,entry)
    else:report=standard_cli(area,meta,marks,entry)
    assert marks==sha(area/'identity.json')
    for n,d in identity['members'].items():checked(area/'tree'/n,d)
    assert not list((area/'tree/spanver').rglob('*.pyc'))
    assert meta==origin(entry) and identity==unzip(mode,token)[1]
    result=dict(utc=now(),checks=report,entry=entry,identity=marks,mode=mode,kind=kind,synthetic_only=True)
    print('Written',area.name,save(area/'complete.json',result),report['successes'],report['tests'],report.get('counts'),report.get('static_passed'),now())
    return report['passed'] and report.get('static_passed',10)==10

def posix(mode,token,entry,tag):
    assert sys.version.split()[0]=='3.14.11' and sha(Path(sys.executable))==CP314
    orig=origin(entry);bundle,identity=unzip(mode,token)
    sys.path.insert(0,str(P))
    import posix64 as base
    assert Path(base.__file__)==P/'posix64.py'
    conf=read(P/'pin.json')
    lab,root=base.checked_sources(conf)
    args=base.parameters(lab,root)
    assert args==conf['arguments'] and args[args.index('-nic')+1]=='none'
    files,manifest=base.reference()
    assert manifest==orig
    for n,data in bundle.items():
        assert 'repo/'+n not in files
        files['repo/'+n]=data
    verify={k:h(b) for k,b in files.items()}
    assert not any(any(k in n.lower()for k in ('/dataset/','/artifacts/','/fixtures/','held','.jsonl','.parquet','/train.','/val.'))for n in verify)
    nodes=manifest['nodes'] if mode=='frozen' else manifest['nodes'][:4]
    spec=dict(archive=identity['zip'],entries=verify,pytest=manifest['pytest'],nodes=nodes,confirmation=mode=='frozen')
    dest=HERE/('posix-'+tag);safe(dest).mkdir()
    marks=save(dest/'identity.json',identity)
    manifest_hash=save(dest/'manifest.json',spec)
    files['manifest.json']=(dest/'manifest.json').read_bytes()
    base.archive(dest,files,lab,root)
    scratch=F/'scratch'
    env={k:str(scratch/d) for k,d in [('HOME','local'),('USERPROFILE','local'),('LOCALAPPDATA','local'),('APPDATA','app'),
         ('TEMP','tmp'),('TMP','tmp'),('TMPDIR','tmp'),('XDG_CACHE_HOME','cache')]}
    assert all(Path(v).is_dir() and Path(v).drive=='F:' for v in env.values())
    env.update(SystemRoot=os.environ['SystemRoot'],PATH=str(lab.V.parent)+';'+str(Path(os.environ['SystemRoot'])/'System32'))
    start=save(dest/'start.json',dict(utc=now(),entry=entry,identity=marks,python=CP314,args=args,qemu=sha(lab.V),
        registration=sha(P/'pin.json'),guest=sha(dest/'session.cpio'),manifest=manifest_hash,archive=identity['zip'],seconds=3600))
    print('Started local POSIX',len(nodes),start,now(),flush=True)
    log=dest/'console.txt';t=time.monotonic()
    with log.open('xb')as stream:
        p=subprocess.run([str(lab.V),*args],cwd=dest,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,
                 timeout=3600,creationflags=subprocess.CREATE_NO_WINDOW)
    data=log.read_bytes()
    record=dict(utc=now(),seconds=time.monotonic()-t,exit=p.returncode,log=sha(log),start=start,
             zero=b'LAB_DONE 0'in data,success=b'LAB_OK'in data)
    final=save(dest/'exit.json',record)
    assert p.returncode==0 and record['zero'] and record['success']
    assert sha(dest/'manifest.json')==manifest_hash and sha(dest/'identity.json')==marks
    report=base.examine(data,spec,manifest_hash)
    assert orig==origin(entry) and identity==unzip(mode,token)[1]
    result=dict(utc=now(),exit=final,checks=report,entry=entry,identity=marks,mode=mode,kind='posix',synthetic_only=True)
    print('Written',dest.name,save(dest/'complete.json',result),report.get('successes'),report.get('tests'),now(),flush=True)
    return report['complete'] and report['passed']
def go(kind,mode,token,entry,tag):
    assert re.fullmatch('[a-z0-9]+',tag) and kind in ('windows','cli','posix')
    assert mode in ('technical','frozen') and (mode=='technical' or tag=='release01')
    if kind=='posix':return posix(mode,token,entry,tag)
    return windows(mode,token,entry,kind,tag)
if __name__=='__main__':
    if not go(*sys.argv[1:]):raise SystemExit(2)
