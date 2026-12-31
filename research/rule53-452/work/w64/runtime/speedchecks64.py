"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'speed-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-06-speed'
PROBE=HOME/'speedprobe64.py'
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
import speed64 as u
import speedexe64 as exe
MODES=('V0',*u.MODES)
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


PREVIOUS=HOME/'technical-04-packages'
PRIOR=HOME/'universal-artifacts'
SCENARIOS=('inventory','repair','citation')
def status_for(mode,kind='standard'):
    if mode=='V0':
        assert kind=='standard'
        return PRIOR/'XS/U1/standard/app'
    return ART/'XS'/mode/kind/'app'
def main():
    global APP
    cap=task_limits()
    a.require()
    u.check_plan()
    assert not RECORD.exists()
    prior=json.loads(read(ART/'report.json'))
    assert prior['plan']==u.e2.PLAN
    finishes=json.loads(read(PREVIOUS/'complete.json'))
    assert not finishes['errors'] and finishes['checked']=={'3.10.11':24,'3.12.14':24}
    old=json.loads(read(PRIOR/'report.json'))['cases']['XS']['U1']
    manifest={}
    for mode in MODES:
        area=status_for(mode).parent
        expected=old if mode=='V0' else prior['cases'][mode]
        meta=json.loads(read(area/'receipt.json'))
        assert shafile(area/PACKED)==meta['zip']==expected['zip']
        assert meta['name']=='TECH-XS' and meta['demo'] and meta['identical_rebuild']
        assert meta['bytecode']==list(CPYTHONS) and meta['model_json']==old['model_json']
        assert meta['link']['short_entry63_import']
        manifest[mode]=meta['zip']
        for line in read(area/'app/SHA256SUMS.txt').decode('ascii').splitlines():
            h,n=line.split('  ',1)
            assert shafile(area/'app'/n)==h
            if mode in ('V2','V3') and not n.endswith('.pyc'):assert shafile(status_for(mode,'portable')/n)==h
    record('registration',dict(utc=now(),zip=manifest,plan=u.e2.PLAN,programs={n:shafile(HOME/n) for n in (
          'speedchecks64.py','speedprobe64.py')},previous=shafile(PREVIOUS/'complete.json'),job=cap()))
    errors=[]
    times={}
    checks={}
    signatures={}
    def failure(key):
        message=traceback.format_exc()
        errors.append(dict(key=key,error=message))
        print('Failed',key,message[-500:],flush=True)
    for j,(version,py) in enumerate(CPYTHONS.items()):
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        times[version]={}
        for i,case in enumerate(SCENARIOS):
            w=(i+j)%4
            block={}
            for mode in MODES[w:]+MODES[:w]:
                APP=status_for(mode)
                key=tag+'-'+mode+'-'+case
                try:
                    if mode=='V0' and case=='repair':
                        q=PREVIOUS/(tag+'-XS-U1-timer.json')
                        sample=json.loads(read(q))
                        x=dict(sample['report'],mode=mode,previous_mode='U1',previous=shafile(q),wall_ns=sample['wall_ns'])
                        record(key,dict(previous=shafile(q),report=x))
                    else:
                        x=launch(key,args+['timer',case])
                        x['wall_ns']=json.loads(read(RECORD/(key+'.json')))['wall_ns']
                        assert len(x['cpu_samples_ns'])==5
                    assert x['case']==case and x['mode']==mode and x['python']==version and x['entry63_loaded']
                    assert len(x['samples_ns'])==5 and max(x['samples_ns'])==x['max_ns']
                    assert x['cold_pass']==(x['cold_ns']<=LIMIT) and x['warm_pass']==(x['max_ns']<=LIMIT)
                    assert signatures.setdefault((version,case),x['answer_hash'])==x['answer_hash']
                    print(version,case,mode,x['cold_ns'],x['max_ns'],x.get('cpu_cold_ns'),flush=True)
                    block[mode]=x
                except Exception:failure(key)
            times[version][case]=block
        record('timing-'+tag,times[version])
    for version,py in CPYTHONS.items():
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        compared={}
        old_checks=json.loads(read(PREVIOUS/('parity-'+tag+'.json')))['result']
        previous=[old_checks[tag+'-XS-U0-standard']['aggregate'],old_checks[tag+'-XS-U1-standard']['aggregate']]
        assert previous[0]==previous[1]
        APP=status_for('V3')
        key=tag+'-V3-profile'
        try:assert launch(key,args+['profile'])['profile_only']
        except Exception:failure(key)
        for mode in u.MODES:
            variants=[('standard',[])]+([('portable',[]),('standard',['fallback'])] if mode!='V1' else [])
            for kind,flags in variants:
                APP=status_for(mode,kind)
                key=tag+'-'+mode+'-'+kind+('-fallback' if flags else '')
                try:
                    c=launch(key+'-compare',args+['compare',*flags])
                    assert c['python']==version and c['mode']==mode and c['family']=='XS'
                    assert c['compiled']==(kind=='standard') and c['short_e2']
                    assert c['aggregate']==previous[0] and c['extended']['expressions']==43
                    if not flags:c['cli']=test_cli(str(py),key,c['cli_hash'])
                    compared[key]=c
                    print('Checked',key,c['ground_signals'],c['aggregate'][:12],c['extended'],flush=True)
                except Exception:failure(key)
        checks[version]=compared
        record('parity-'+tag,dict(result=compared,errors=errors))
    summary={}
    for mode in MODES:
        n=0
        rows=[]
        for version in CPYTHONS:
            for case in SCENARIOS:
                if mode not in times[version][case]:continue
                sample=times[version][case][mode]
                n+=sample['cold_pass']+sample['warm_pass']
                rows.extend([sample['cold_ns'],sample['max_ns']])
        archive=old if mode=='V0' else prior['cases'][mode]
        summary[mode]={'count':len(rows),'passes':n,'max_ns':max(rows,default=None),'zip_bytes':archive['zip_bytes'],
             'eligible':not errors and len(rows)==12 and n==12 and archive['zip_pass']}
    status=dict(utc=now(),memory=cap(),technical_only=True,errors=errors,
        real_qualification=False,exe_built=False,summary=summary,
        checked={v:len(c) for v,c in checks.items()},
        timings={v:{case:{m:{k:t.get(k) for k in ('cold_ns','max_ns','median_ns','cold_pass','warm_pass','cpu_cold_ns','wall_ns')}
                   for m,t in block.items()} for case,block in groups.items()} for v,groups in times.items()})
    record('complete',status)
    print('Complete',cap(),status['checked'],'errors',len(errors),summary,flush=True)
    for problem in errors[:2]:print(problem,flush=True)
    return 3 if errors else 0
if __name__=='__main__':raise SystemExit(main())
