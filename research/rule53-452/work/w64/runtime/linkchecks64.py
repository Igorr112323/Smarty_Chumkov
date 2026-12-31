"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'link-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-02'
PROBE=HOME/'linkprobe64.py'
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
def main():
    global APP
    cap=task_limits()
    check()
    check_plan()
    assert not RECORD.exists()
    expected={'P0':'5818b86fd7de0fa4a0868a9ab481b34db413ff0b1a61080b205216cc43ae714c',
              'P1':'9cda58547adf7326a7b37379f81a0f3168fb244400ec5e5e41497b607ccffe28'}
    for mode,dig in expected.items():
        area=ART/mode/'standard'
        assert shafile(area/PACKED)==dig
        meta=json.loads(read(area/'receipt.json'))
        assert meta['zip']==dig and meta['demo'] and meta['name']=='MOCK-64'
        for line in (area/'app/SHA256SUMS.txt').read_text('ascii').splitlines():
            h,n=line.split('  ',1)
            assert shafile(area/'app'/n)==h
            if not n.endswith('.pyc'):assert shafile(ART/mode/'portable/app'/n)==h
    record('registration',dict(utc=now(),zip=expected,plan=link64.PLAN,programs={
        k:shafile(HOME/k) for k in ('linkchecks64.py','linkprobe64.py')},memory=cap()))
    results={}
    try:
        for j,(version,py) in enumerate(CPYTHONS.items()):
            tag='cp'+version.replace('.','')
            args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
            times={'P0':[],'P1':[]}
            for i,c in enumerate(('inventory','repair','citation')):
                for mode in (('P0','P1') if (i+j)%2==0 else ('P1','P0')):
                    APP=ART/mode/'standard/app'
                    x=launch(tag+'-'+mode+'-'+c,args+['timer',c])
                    assert x['case']==c and x['python']==version
                    assert len(x['samples_ns'])==5 and max(x['samples_ns'])==x['max_ns']
                    assert x['cold_pass']==(x['cold_ns']<=LIMIT) and x['warm_pass']==(x['max_ns']<=LIMIT)
                    print(version,mode,c,'cold',x['cold_ns'],'warm max',x['max_ns'],'ns',flush=True)
                    times[mode].append(x)
            import statistics
            med={m:statistics.median(x['cold_ns'] for x in times[m]) for m in times}
            results[version]=dict(times=times,first_median_ns=med,p1_faster=med['P1']<med['P0'])
        for version,py in CPYTHONS.items():
            tag='cp'+version.replace('.','')
            args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
            compared={}
            for mode in ('P0','P1'):
                for kind in ('standard','portable'):
                    APP=ART/mode/kind/'app'
                    key=tag+'-'+mode+'-'+kind
                    c=launch(key+'-compare',args+['compare'])
                    assert c['python']==version and c['linked']==(mode=='P1') and c['compiled']==(kind=='standard')
                    c['cli']=test_cli(str(py),key,c.pop('cli_expected'),c.pop('cli_inputs'))
                    compared[key]=c
                    print(version,mode,kind,c['ground_signals'],c['aggregate'],flush=True)
            assert len({r['aggregate'] for r in compared.values()})==1
            results[version]['checks']=compared
    except BaseException:
        record('error',dict(utc=now(),error=traceback.format_exc(),memory=cap()))
        raise
    status=dict(utc=now(),memory=cap(),results=results,technical_only=True,
          p1_preferred=all(r['p1_faster'] for r in results.values()),release_confirmed=False,measured_real_algorithm=False)
    record('complete',status)
    print('Complete',cap(),status['p1_preferred'],flush=True)
if __name__=='__main__':main()
