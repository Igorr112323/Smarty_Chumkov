"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'universal-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-04-packages'
PROBE=HOME/'universalprobe64.py'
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
        if '-cli' not in name:result['report']=value
        return value
    finally:record(name,result)


import assets4a as a
import universal64 as u
import universalexe64 as exe
MODES=u.MODES
def digest(value):
    return sha(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8'))

def test_cli(py,tag,expected):
    bootstrap="import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_module('spanver',run_name='__main__')"
    cmd=[py,'-I','-S','-B','-X','utf8','-c',bootstrap]
    a,d='На складе 🚚 отгрузили 153 рулона.','На складе 🚚 отгрузили 135 рулонов.'
    answer=launch(tag+'-cli',cmd+['verify','--answer-text',a,'--document-text',d,'--json'])
    answer['meta'].pop('elapsed_ms')
    assert digest(answer)==expected
    report={'verify_matches':True}
    if 'XB-R-U1-' in tag:
        version=launch(tag+'-cli-version',cmd+['--version'],raw=True)
        assert version=='spanver 0.4.1'
        bad=launch(tag+'-cli-reject',cmd+['verify','--answer-text','  ','--document-text',d,'--json'],expected=2)
        assert bad['error']
        opt=launch(tag+'-cli-optional',cmd+['verify','--backend','model','--answer-text',a,'--document-text',d,'--json'],expected=2)
        assert opt['error']
        report.update(optional_unavailable=True,version=version,rejected=True)
    return report

def main():
    global APP
    cap=task_limits()
    a.require()
    u.check_plan()
    assert not RECORD.exists()
    prior=json.loads(read(ART/'report.json'))
    assert prior['plan']==a.PLAN
    families=list(a.inputs())
    assert set(prior['cases'])==set(families)
    hashes={}
    for family in families:
        hashes[family]={}
        for mode in MODES:
            area=ART/family/mode/'standard'
            expected=prior['cases'][family][mode]
            meta=exe.validate(area,expected['zip'])
            assert meta['demo'] and meta['name']=='TECH-'+family and meta['link']['mode']==mode
            assert meta['identical_rebuild'] and meta['entry63']==u.wrapper.E2_SOURCE
            assert meta['link']['short_entry63_import']==(family=='XS')
            hashes[family][mode]=meta['zip']
            for line in read(area/'app/SHA256SUMS.txt').decode('ascii').splitlines():
                h,n=line.split('  ',1)
                assert shafile(area/'app'/n)==h
                if mode=='U2' and not n.endswith('.pyc'):assert shafile(ART/family/mode/'portable/app'/n)==h
    record('registration',dict(utc=now(),zip=hashes,plan=a.PLAN,xc_plan=a.XC_PLAN,exe_preflight=True,exe_built=False,
        programs={k:shafile(HOME/k) for k in ('universalchecks64.py','universalprobe64.py','universalexe64.py')},
        memory=cap()))
    errors=[]
    times={}
    checks={}
    signatures={}
    def failure(key):
        message=traceback.format_exc()
        errors.append(dict(key=key,error=message))
        print('Failed',key,message[-350:],flush=True)
    for j,(version,py) in enumerate(CPYTHONS.items()):
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        times[version]={}
        for i,family in enumerate(families):
            w=(i+j)%3
            block={}
            for mode in MODES[w:]+MODES[:w]:
                APP=ART/family/mode/'standard/app'
                key=tag+'-'+family+'-'+mode
                try:
                    x=launch(key+'-timer',args+['timer'])
                    assert x['case']=='repair' and x['mode']==mode and x['python']==version
                    assert len(x['samples_ns'])==5 and max(x['samples_ns'])==x['max_ns']
                    assert x['cold_pass']==(x['cold_ns']<=LIMIT) and x['warm_pass']==(x['max_ns']<=LIMIT)
                    assert x['method']=='TECH-'+family and x['entry63_loaded']==(family=='XS')
                    assert signatures.setdefault((version,family),x['answer_hash'])==x['answer_hash']
                    print(version,family,mode,x['cold_ns'],x['max_ns'],flush=True)
                    block[mode]=x
                except Exception:failure(key)
            times[version][family]=block
        record('timing-'+tag,times[version])
    for version,py in CPYTHONS.items():
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        compared={}
        for family in families:
            if family in ('XB-REG','XC','XS'):
                APP=ART/family/'U1/standard/app'
                key=tag+'-'+family+'-U1-profile'
                try:assert launch(key,args+['profile'])['profile_only']
                except Exception:failure(key)
            signatures=set()
            for mode in MODES:
                for kind in (['standard','portable'] if mode=='U2' else ['standard']):
                    APP=ART/family/mode/kind/'app'
                    key=tag+'-'+family+'-'+mode+'-'+kind
                    try:
                        c=launch(key+'-compare',args+['compare'])
                        pyc=prior['cases'][family][mode]['bytecode']
                        assert c['python']==version and c['mode']==mode and c['family']==family
                        assert c['compiled']==(kind=='standard' and bool(pyc))
                        assert c['short_e2']==(family=='XS')
                        signatures.add(c['aggregate'])
                        c['cli']=test_cli(str(py),key,c['cli_hash'])
                        compared[key]=c
                        print('Checked',key,c['ground_signals'],c['aggregate'][:12],flush=True)
                    except Exception:failure(key)
            if len(signatures)!=1:
                errors.append(dict(key=version+'-'+family,error='Output signatures diverge or missing'))
        checks[version]=compared
        record('parity-'+tag,dict(result=compared,errors=errors))
    status=dict(utc=now(),memory=cap(),technical_only=True,errors=errors,
        qualification=False,zip_preflight=True,exe_built=False,
        checked={v:len(c) for v,c in checks.items()},
        timings={v:{family:{m:{k:t[k] for k in ('cold_ns','max_ns','median_ns','cold_pass','warm_pass')}
                     for m,t in block.items()} for family,block in groups.items()} for v,groups in times.items()})
    record('complete',status)
    print('Complete',cap(),status['checked'],'errors',len(errors),flush=True)
    for problem in errors[:2]:print(problem,flush=True)
    return 3 if errors else 0
if __name__=='__main__':raise SystemExit(main())
