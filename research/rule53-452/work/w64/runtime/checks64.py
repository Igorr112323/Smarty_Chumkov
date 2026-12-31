"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'demo-artifact'
APP=ART/'app'
RECORD=HOME/'technical-01'
PROBE=HOME/'probe64.py'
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

def main():
    memory=task_limits()
    check()
    assert not RECORD.exists()
    meta=json.loads(read(ART/'receipt.json'))
    assert meta['demo'] and meta['name']=='MOCK-64' and meta['identical_rebuild']
    assert meta['zip']=='0674821861a767727dfa2998503b4eb75a896837158b4498b8addae8f16ed894'==shafile(ART/PACKED)
    assert shafile(APP/'SHA256SUMS.txt')==meta['manifest']
    for line in (APP/'SHA256SUMS.txt').read_text('ascii').splitlines():
        checksum,path=line.split('  ')
        assert shafile(APP/path)==checksum,path
    record('registration',dict(utc=now(),demo=True,zip=meta['zip'],plans=meta['plans'],programs={
        k:shafile(HOME/k) for k in ('checks64.py','probe64.py','webcheck64.cjs')},memory=memory()))
    results={}
    try:
        for version,py in CPYTHONS.items():
            tag='cp'+version.replace('.','')
            args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
            times=[]
            for c in ('inventory','repair','citation'):
                x=launch(tag+'-'+c,args+['timer',c])
                assert x['case']==c and x['python']==version
                assert len(x['samples_ns'])==5 and max(x['samples_ns'])==x['max_ns']
                assert x['cold_pass']==(x['cold_ns']<=LIMIT) and x['warm_pass']==(x['max_ns']<=LIMIT)
                print(version,c,'cold',x['cold_ns'],'warm max',x['max_ns'],'ns',flush=True)
                times.append(x)
            p=launch(tag+'-profile',args+['profile'])
            assert p['profile_only'] and p['python']==version
            results[version]=dict(technical_times=times,cold=sum(r['cold_pass'] for r in times),warm=sum(r['warm_pass'] for r in times))
        for version,py in CPYTHONS.items():
            tag='cp'+version.replace('.','')
            args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
            c=launch(tag+'-compare',args+['compare'])
            assert c['python']==version
            c['cli']=test_cli(str(py),tag,c.pop('cli_expected'),c.pop('cli_inputs'))
            results[version].update(c)
            print(version,'checks',c,flush=True)
        js=launch('unicode-node',[str(NODE),str(HOME/'webcheck64.cjs'),str(APP/'spanver/web.py')])
        results['JS']=js
        print('JS',js,flush=True)
    except BaseException:
        record('error',dict(utc=now(),error=traceback.format_exc(),memory=memory()))
        raise
    status=dict(utc=now(),memory=memory(),results=results,technical_only=True,
                release_confirmed=False,measured_real_algorithm=False)
    record('complete',status)
    print('Complete',memory(),flush=True)
if __name__=='__main__':main()
