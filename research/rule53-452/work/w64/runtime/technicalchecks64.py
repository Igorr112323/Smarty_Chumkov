"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'technical-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-03'
PROBE=HOME/'technicalprobe64.py'
LIMIT=30_000_000
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def record(name,value):
    write(RECORD/(name+'.json'),receipt(value))
def launch(name,args,expected=0,raw=False):
    start=time.perf_counter_ns()
    p=subprocess.run(args,cwd=APP,env=local_env(),capture_output=True,timeout=150)
    duration=time.perf_counter_ns()-start
    result=dict(program=Path(args[0]).name,utc=now(),wall_ns=duration,code=p.returncode,
                stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr))
    if p.stderr:result['stderr']=p.stderr.decode('utf8','replace')[-2000:]
    try:
        assert p.returncode==expected,(name,p.returncode,result.get('stderr'))
        output=p.stdout.decode('utf8').strip()
        value=output if raw else json.loads(output)
        result['report']=value
        return value
    finally:record(name,result)

def test_cli(py,tag,expected,inputs):
    bootstrap="import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_module('spanver',run_name='__main__')"
    cmd=[py,'-I','-S','-B','-X','utf8','-c',bootstrap]
    a,d=inputs
    version=launch(tag+'-version',cmd+['--version'],raw=True)
    assert version=='spanver 0.4.1',version
    answer=launch(tag+'-cli',cmd+['verify','--answer-text',a,'--document-text',d,'--json'])
    answer['meta'].pop('elapsed_ms')
    assert answer==expected
    bad=launch(tag+'-cli-reject',cmd+['verify','--answer-text','  ','--document-text',d,'--json'],expected=2)
    assert bad['error']
    optional=launch(tag+'-missing-model',cmd+['verify','--backend','model','--answer-text',a,'--document-text',d,'--json'],expected=2)
    assert optional['error']
    return {'verify_matches':True,'rejected':2,'version':version}


from pack64 import check_plan,link64
import statistics,dispatch64
MODES=dispatch64.MODES
SCENARIOS=('inventory','repair','citation')
def main():
    global APP
    cap=task_limits()
    check()
    check_plan()
    assert not RECORD.exists()
    prior=json.loads(read(ART/'report.json'))
    assert prior['plan']==dispatch64.PLAN==shafile(HOME/'plan-technical.md')
    expected={n:b['zip'] for n,b in prior['cases'].items()}
    for mode,dig in expected.items():
        area=ART/mode/'standard'
        assert shafile(area/PACKED)==dig
        meta=json.loads(read(area/'receipt.json'))
        assert meta['zip']==dig and meta['demo'] and meta['name']=='TECH-XA-1554'
        assert meta['bytecode']==list(CPYTHONS)
        for line in (area/'app/SHA256SUMS.txt').read_text('ascii').splitlines():
            h,n=line.split('  ',1)
            assert shafile(area/'app'/n)==h
            if not n.endswith('.pyc'):assert shafile(ART/mode/'portable/app'/n)==h
    record('registration',dict(utc=now(),zip=expected,plan=dispatch64.PLAN,programs={
        k:shafile(HOME/k) for k in ('technicalchecks64.py','technicalprobe64.py')},memory=cap()))
    errors=[]
    results={}
    packages={}
    signatures={}
    for j,(version,py) in enumerate(CPYTHONS.items()):
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        times={m:{k:[] for k in ('standard','portable')} for m in MODES}
        for i,c in enumerate(SCENARIOS):
            for k,kind in enumerate((('standard','portable') if (i+j)%2==0 else ('portable','standard'))):
                w=(i*2+k+j)%4
                for mode in MODES[w:]+MODES[:w]:
                    APP=ART/mode/kind/'app'
                    key=tag+'-'+mode+'-'+kind+'-'+c
                    try:
                        x=launch(key,args+['timer',c])
                        assert x['case']==c and x['mode']==mode and x['python']==version
                        assert len(x['samples_ns'])==5 and max(x['samples_ns'])==x['max_ns']
                        assert x['cold_pass']==(x['cold_ns']<=LIMIT) and x['warm_pass']==(x['max_ns']<=LIMIT)
                        assert signatures.setdefault((version,c),x['answer_hash'])==x['answer_hash']
                        print(version,mode,kind,c,x['cold_ns'],x['max_ns'],flush=True)
                        times[mode][kind].append(x)
                    except Exception:
                        errors.append(dict(key=key,error=traceback.format_exc()))
                        print('Failed',key,flush=True)
        results[version]=dict(times=times)
        record('timing-'+tag,results[version])
    for version,py in CPYTHONS.items():
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        compared={}
        for mode in MODES:
            APP=ART/mode/'standard/app'
            key=tag+'-'+mode+'-profile'
            try:
                p=launch(key,args+['profile'])
                assert p['profile_only']
            except Exception:errors.append(dict(key=key,error=traceback.format_exc()))
            for kind,flags in [('standard',[]),('portable',[])]+([('standard',['fallback'])] if mode in ('X2','X3') else []):
                APP=ART/mode/kind/'app'
                key=tag+'-'+mode+'-'+kind+('-fallback' if flags else '')
                try:
                    c=launch(key+'-compare',args+['compare',*flags])
                    assert c['python']==version and c['mode']==mode and c['compiled']==(kind=='standard')
                    if not flags:
                        c['cli']=test_cli(str(py),key,c.pop('cli_expected'),c.pop('cli_inputs'))
                    else:
                        c.pop('cli_expected')
                        c.pop('cli_inputs')
                    compared[key]=c
                    print('Checked',key,c['ground_signals'],c['aggregate'],flush=True)
                except Exception:
                    errors.append(dict(key=key,error=traceback.format_exc()))
                    print('Failed',key,flush=True)
        if len({r['aggregate'] for r in compared.values()})!=1:
            errors.append(dict(key=version,error='Output mismatch'))
        results[version]['checks']=compared
        record('parity-'+tag,dict(result=compared,errors=errors))
    ranking=[]
    for m in MODES:
        summary={};passes=0;medians=[]
        for v in CPYTHONS:
            summary[v]={}
            for k in ('standard','portable'):
                x=results[v]['times'][m][k]
                if len(x)!=3:continue
                cold=sum(t['cold_pass'] for t in x)
                warm=sum(t['warm_pass'] for t in x)
                median=statistics.median([t['cold_ns'] for t in x])
                summary[v][k]=dict(cold=cold,warm=warm,median_cold_ns=median,max_cold_ns=max(t['cold_ns'] for t in x),
                         max_warm_ns=max(t['max_ns'] for t in x))
                if k=='standard':
                    passes+=cold+warm
                    medians.append(median)
        size=prior['cases'][m]['zip_bytes']
        packages[m]=dict(by_version=summary,passes=passes,zip_bytes=size)
        if not errors and size<=600000 and len(medians)==2:ranking.append((-passes,max(medians),size,m))
    selected=min(ranking)[-1] if ranking else None
    status=dict(utc=now(),memory=cap(),packages=packages,technical_only=True,errors=errors,
          preferred=selected,release_confirmed=False,real_qualification=False)
    record('complete',status)
    print('Complete',cap(),selected,'errors',len(errors),flush=True)
    for problem in errors[:3]:print(problem,flush=True)
    return 3 if errors else 0
if __name__=='__main__':raise SystemExit(main())
