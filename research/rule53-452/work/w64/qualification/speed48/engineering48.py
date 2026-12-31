"""Prior registration, accounting and one-shot measurements only for a previously bound TECH ZIP."""
from pathlib import Path
import ast,sys,os,json,subprocess,datetime,hashlib,statistics,zipfile,time
D=Path(__file__).resolve().parent
W=D.parent.parent; R=W/'runtime'
assert D==Path(os.environ['WORK64'])/'qualification/speed48' and D.drive=='F:'
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
sys.path[:0]=[str(D),str(R)]
from budget128 import task_limits,local_env
PREV=W/'qualification/speed47'
sys.path.insert(0,str(PREV))
import probe47 as w
APP=R/'light48/second/L48/full/XGP-196/L48/standard/app'
ZIP=APP.parent/'spanver-0.4.1.zip'
WORKER=PREV/'probe47.py';RUN=D/'records';BIND=D/'input.json'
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
    assert h(ZIP)=='4dd06789826589154026d7dd7d7dcbd44923a54f3eb9f094e2917a8319d165c5'
    assert h(APP.parent/'receipt.json')=='467e18cee5c9009f27b53ece0d44288a6b810ddc8f4adef13202772a2a1a299d'
    assert h(D/'plan.md')==read(D/'registration.json')['plan']=='2ff3b19b91926c75f863512d91e98891e7056bf7fdc206723d34c6b468dd1236'
    assert h(R/'budget128.py')=='8b0c1d4206edc21b89931bf7188f882e8060b1e40248a59336d61920ec51514c'
    assert h(WORKER)=='76ccc92da5db16db419824da4dda60a2ae24dd5493a0b3f9caff7121114e4f0a'
    assert h(PREV/'records/complete.json')=='d418010b61eccd4742e212beb3ad7a0e017b5f0e4e5c770a7d411afe99668528'
    assert h(PREV/'input.json')=='cbd4b4bf3b2577d08cedd356e39e0b59eb2dade2b9aeaa3515c96f2150793a77'
    assert h(PREV/'engineering47.py')=='f823c0852793c33c389ed03d1ec022a489228ad86c80f931452473a8e5e05dbc'
    assert Path(w.__file__).resolve()==WORKER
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
    assert len(cases)==26 and cases==read(PREV/'input.json')['setup']['cases']
    reference=read(PREV/'records/complete.json')
    for path in (PREV/'records/complete.json',PREV/'input.json',PREV/'engineering47.py'):
        pinned[path.relative_to(W).as_posix()]=h(path)
    for i,sign in enumerate(reference['records']):
        path=PREV/'records'/('%02d.json'%i)
        assert h(path)==sign and read(path)['entry']==cases[i]
        assert read(path)['ok'] is True
        pinned[path.relative_to(W).as_posix()]=sign
    release=R/'light48/second/L48'
    for f,sign in {
      'selected.json':'4e3e5bc403f63202692b3f8d10f4db94de7c380d5283f00b9dd7377f25a27bb1',
      'full/L48-streams.json':'88759f074a9265649ec2e098d67d7a8ace1a0f494045af7016e71b0b8d72ff2d',
      'rebuild-1.json':'b68ccb600a565df78a37ab06237c4dc9c7092668f4fdeb6a61fb89735262c0a5',
      'rebuild-2.json':'b68ccb600a565df78a37ab06237c4dc9c7092668f4fdeb6a61fb89735262c0a5'
    }.items():
        path=release/f
        assert h(path)==sign
        pinned[path.relative_to(W).as_posix()]=sign
    for f in ('rebuild-1.json','rebuild-2.json'):
        assert read(release/f)['sha256']==h(ZIP)
    s=read(release/'full/L48-streams.json')
    assert s['success'] and not s['failures'] and s['files_ok']==s['total']==86
    assert h(D/'registration.json')=='871f81b43dfbf5f02b58d7e9b69d7d9f6a96f6c31ff60739258366899f552b53'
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
        env=local_env(R/'scratch/speed48')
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
            old=read(PREV/'records'/('%02d.json'%i))['value']
            assert v['plugin'] is False
            assert all(v[k]==old[k] for k in ('answer','method','spans','path','tokens','input'))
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
        if a['ok']:
            v=a['value'];old=read(PREV/'records'/('%02d.json'%n))['value']
            assert v['plugin'] is False and all(v[k]==old[k] for k in ('answer','method','spans','path','tokens','input'))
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
