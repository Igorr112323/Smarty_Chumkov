"""Register or (only in a separately approved quiet window) run the R32 artificial workload."""
import ast,datetime,json,sys,subprocess,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
sys.path[:0]=[str(ROOT),str(HOME)]
from bundle64 import read,write,sha,shafile,receipt,CPYTHONS,PACKED,check
from budget128 import task_limits,local_env
from release_archive64 import files_from
import speed_worker32 as w
PLAN='05b6f24933a1fe0c476ec49fcd2eb8ab9d7e7e3b796a683f94d33946c42aced9'
REFERENCE='9249260204ee8fb80aeffa7bc9e8534e6178597f6759e867e077555d625afff5'
SOURCES={'XX-1208':('light31/one/L31','28da1730840455abb1db960bc90e21d22f2d9ae684c63cb0c6ed7499959f218d'),
    'XM-3127':('light29/one/L30','4fdfe68efcb8f610741c3190f811f1d5da27c921fa4cf6f7f760fbf7d0fbd521'),
    'XU-4843':('light29/two/L29','06a8ec78563e0a4712952da20d84d48a1b25870ce524b2ea51197bbb8faf8fe4')}
WORKER=ROOT/'speed_worker32.py'
T=30000000
REG=ROOT/'speed-input.json'
OUT=ROOT/'engineering-speed'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def prepare():
    assert shafile(ROOT/'plan-speed.md')==PLAN
    assert shafile(HOME/'p6probe64.py')==REFERENCE
    def synthetic(path):
        func,=[v for v in ast.parse(read(path)).body if getattr(v,'name','')=='synthetic']
        return ast.dump(func)
    assert synthetic(WORKER)==synthetic(HOME/'p6probe64.py')
    assert len(w.LABELS)==5
    records=[]
    for method,(prefix,digest) in SOURCES.items():
        data=json.loads(read(HOME/prefix/'selected.json'))
        folder=HOME/prefix.split('/')[0]/data['path']
        raw=read(folder/PACKED)
        assert sha(raw)==digest==data['sha256'] and data['shell']['files_ok']==86
        files,index=files_from(raw)
        app=folder/'app'
        assert {p.relative_to(app).as_posix() for p in app.rglob('*') if p.is_file()}==set(files)
        assert all(read(app/k)==v for k,v in files.items())
        for version,py in CPYTHONS.items():
            for label in w.LABELS:
                records.append(dict(method=method,archive=digest,app=str(app),python=version,py=shafile(py),
                     case=label,input=w.identity(label),checked_cache=True))
    assert len(records)==30
    return dict(plan=PLAN,worker=shafile(WORKER),program=shafile(Path(__file__)),records=records,
             limit_ns=T,warm=5,synthetic=True,official=False,release=False)
def measure(expected,cap):
    assert not OUT.exists() and shafile(REG)==expected and read(REG)==receipt(prepare())
    doc=json.loads(read(REG))
    write(OUT/'start.json',receipt(dict(registration=expected,started=now(),job=cap())))
    rows=[]
    for i,x in enumerate(doc['records']):
        app=Path(x['app'])
        cmd=[str(CPYTHONS[x['python']]),'-I','-B','-S','-X','utf8',str(WORKER),x['case'],x['method']]
        env=local_env(ROOT/'scratch')
        start=time.perf_counter_ns()
        p=subprocess.run(cmd,cwd=app,env=env,capture_output=True,timeout=240)
        duration=time.perf_counter_ns()-start
        row=dict(i=i,entry=x,process_ns=duration,returncode=p.returncode,stderr=p.stderr.decode('utf8','replace')[:1200])
        rows.append(row)
        try:
            assert p.returncode==0
            d=json.loads(p.stdout)
            row['result']=d
            assert d['name']=='TECH-'+x['method'] and d['python']==x['python'] and d['case']==x['case']
            assert d['input']==x['input'] and d['stable'] and len(d['warm_ns'])==5
            row['first_over']=int(d['first_ns']>T)
            row['warm_over']=sum(k>T for k in d['warm_ns'])
            row['ok']=True
        except Exception as err:
            row['ok']=False
            row['error']=type(err).__name__
        write(OUT/('%02d.json'%i),receipt(row))
    assert read(REG)==receipt(prepare())
    summaries=[]
    for method in SOURCES:
        for version in CPYTHONS:
            part=[q for q in rows if q['entry']['method']==method and q['entry']['python']==version]
            good=[q['result'] for q in part if q['ok']]
            first=[q['first_ns'] for q in good]
            warm=sum([q['warm_ns'] for q in good],[])
            summaries.append(dict(method=method,python=version,count=len(good),errors=len(part)-len(good),
                first_max=max(first,default=None),first_over=sum(k>T for k in first),warm_over=sum(k>T for k in warm),
                warm_max=max(warm,default=None),warm_median=statistics.median(warm) if warm else None))
    write(OUT/'summary.json',receipt(dict(registration=expected,rows=rows,summary=summaries,job=cap(),
                limit_ns=T,finished=now(),synthetic=True,official=False,release=False)))
    print(shafile(OUT/'summary.json'),summaries)
def main():
    assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
    cap=task_limits()
    check()
    if sys.argv[1:]==['register']:
        write(REG,receipt(prepare()))
        print('Registered only',shafile(REG),[(x,w.identity(x)['answer'],w.identity(x)['document']) for x in w.LABELS])
    elif len(sys.argv)==3 and sys.argv[1]=='measure':measure(sys.argv[2],cap)
    else:raise ValueError('register or measure <approved digest>')
if __name__=='__main__':main()
