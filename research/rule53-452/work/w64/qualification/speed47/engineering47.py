"""Prior registration, accounting and one-shot measurements only for a previously bound TECH ZIP."""
from pathlib import Path
import ast,sys,os,json,subprocess,datetime,hashlib,statistics,zipfile,time
D=Path(__file__).resolve().parent
W=D.parent.parent; R=W/'runtime'
assert D==Path(os.environ['WORK64'])/'qualification/speed47' and D.drive=='F:'
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
sys.path[:0]=[str(D),str(R)]
from budget128 import task_limits,local_env
import probe47 as w
APP=R/'light47/retry/L47/plugin/XGP-196/L47/standard/app'
ZIP=APP.parent/'spanver-0.4.1.zip'
WORKER=D/'probe47.py';RUN=D/'records';BIND=D/'input.json'
EXE={'3.10.11':Path(os.environ['PY10']),'3.12.14':Path(sys.executable)}
APPROVED=['3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d']
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def save(path,row):
    assert path.resolve()==path and D in path.parents
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write((json.dumps(row,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
    return h(path)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def checks():
    assert h(ZIP)=='da6ca4edafdcfb65a63e3aa4e7e582a2000851978a3dd2565b2eb0bceff8fd1e'
    assert h(APP.parent/'receipt.json')=='30909309d3675746b25f067ce65a4d36d590de9677602270c83bb545b3e5db61'
    assert h(D/'plan.md')==read(D/'registration.json')['plan']=='3aaf10688247606b2282444da968f2a4d362664b5ca99c75f9b65c1d9bb399c4'
    assert h(R/'budget128.py')=='8b0c1d4206edc21b89931bf7188f882e8060b1e40248a59336d61920ec51514c'
    before=R/'release32/speed_worker32.py'
    assert h(before)=='b11394c9e30a4a4b61ab17d809f1521edfb2e79b5dea0e4b7a0e6fe161baf3e5'
    assert [h(exe) for exe in EXE.values()]==APPROVED
    assert len(EXE)==2 and len(w.LABELS)==8 and len(w.PROFILE)==5
    # Compare the exact old five pairs under a separate global table.
    import importlib.util
    spec=importlib.util.spec_from_file_location('early32',before)
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    for t in old.LABELS:assert old.fixture(t)==w.fixture(t) and w.identity(t)==old.identity(t)
    with zipfile.ZipFile(ZIP) as z:
        files={x:z.read(x) for x in z.namelist()}
        assert z.testzip() is None and len(files)==len(z.namelist())==86
        assert {f.relative_to(APP).as_posix() for f in APP.rglob('*') if f.is_file()}==set(files)
        for key,b in files.items():
            p=APP/key;assert APP in p.parents and p.resolve()==p and p.read_bytes()==b
        lines=files['SHA256SUMS.txt'].decode().splitlines()
        assert len(lines)==85
        entries={l.split('  ',1)[1]:l.split('  ',1)[0] for l in lines}
        assert entries=={x:hashlib.sha256(y).hexdigest() for x,y in files.items() if x!='SHA256SUMS.txt'}
    pinned={p.relative_to(W).as_posix():h(p) for p in [ZIP,APP.parent/'receipt.json',D/'plan.md',D/'registration.json',before,R/'budget128.py',Path(__file__),WORKER]}
    assert not any(n.startswith('spanver') for n in sys.modules)
    cases=[]
    for mode,labels in [('measure',w.LABELS),('profile',w.PROFILE)]:
        for version,exe in EXE.items():
            for label in labels:
                limit=None if mode=='profile' else (10**9 if label in ('detail','circle') else 30000000)
                ident=w.identity(label)
                if label in w.LABELS[-3:]:
                    assert (ident['answer'],ident['document'])=={'workshop':(1000,1000),'detail':(1000,50000),'circle':(50000,50000)}[label]
                cases.append(dict(mode=mode,label=label,input=ident,python=version,exe=h(exe),limit=limit))
    assert len(cases)==26
    return dict(cases=cases,files=pinned,script=h(Path(__file__)),official=False,tech=True,training=False,
                data_access=False,zip=h(ZIP),archive_bytes=ZIP.stat().st_size,entries=len(files))
def measure(expected,cap):
    assert not RUN.exists() and h(BIND)==expected and read(BIND)['setup']==checks()
    opt=read(BIND)['setup']
    begin=save(RUN/'start.json',dict(utc=now(),input=expected,job=cap(),all=26))
    out=[];seen={};cross={}
    for i,entry in enumerate(opt['cases']):
        pid=entry['python'];case=entry['label'];mode=entry['mode'];limit=entry['limit']
        cmd=[str(EXE[pid]),'-I','-B','-S','-X','utf8',str(WORKER),case,mode]
        env=local_env(R/'scratch/speed47')
        row=dict(index=i,entry=entry,start=begin,utc=now(),ok=False)
        try:
            t=time.perf_counter_ns()
            p=subprocess.run(cmd,cwd=APP,env=env,capture_output=True,timeout=240)
            row.update(process_ns=time.perf_counter_ns()-t,code=p.returncode,stderr=p.stderr.decode('utf8','replace')[:1500])
            assert not p.returncode
            v=json.loads(p.stdout)
            row['value']=v
            assert v['mode']==mode and v['case']==case and v['method']=='TECH-XGP-196' and v['python']==pid
            assert v['stable'] and v['input']==entry['input'] and v['cold']>0
            assert v['cache']==h(APP/'spanver/__pycache__'/('product.cpython-'+('310' if pid=='3.10.11' else '312')+'.pyc'))
            if mode=='measure':
                assert len(v['warm'])==5 and all(x>0 for x in v['warm'])
                row.update(first_over=v['cold']>limit,warm_over=sum(x>limit for x in v['warm']))
                seen[pid,case]=v['answer']
                row['same_platform_result']=cross.setdefault(case,v['answer'])==v['answer']
            else:
                assert not v['warm'] and v['profile'] and seen[pid,case]==v['answer']
            row['ok']=True
        except Exception as e:
            row['error']=type(e).__name__
        out.append(save(RUN/('%02d.json'%i),row))
        print(i,pid,case,mode,row['ok'],row.get('first_over'),row.get('warm_over'),flush=True)
    assert h(BIND)==expected and read(BIND)['setup']==checks()
    done=save(RUN/'complete.json',dict(utc=now(),job=cap(),start=begin,records=out))
    print('Recorded',done)
    report(expected)
def report(expected):
    cfg=read(BIND)['setup'];assert h(BIND)==expected and cfg==checks()
    res=read(RUN/'complete.json')
    assert res['start']==h(RUN/'start.json') and read(RUN/'start.json')['input']==expected
    rows=[]
    for n,(e,sha) in enumerate(zip(cfg['cases'],res['records'],strict=True)):
        f=RUN/('%02d.json'%n);assert h(f)==sha
        a=read(f);rows.append(a)
        assert a['entry']==e and a['index']==n
        if e['mode']=='measure' and a['ok']:
            v=a['value'];assert len(v['warm'])==5
            assert a['first_over']==(v['cold']>e['limit']) and a['warm_over']==sum(t>e['limit'] for t in v['warm'])
            print(v['python'],e['label'],v['cold'],v['max_warm'],a['warm_over'],v['plugin'])
    print('Checks',sum(x['ok'] for x in rows),'of',len(rows))
    assert all(z['ok'] for z in rows)
    assert all(z.get('same_platform_result',True) for z in rows)
if __name__=='__main__':
    cap=task_limits()
    if sys.argv[1:]==['register']:
        print('Registered, no product call',save(BIND,dict(utc=now(),setup=checks())))
    elif sys.argv[1]=='measure':measure(sys.argv[2],cap)
    elif sys.argv[1]=='report':report(sys.argv[2])
    else:raise ValueError('register, measure, report')
