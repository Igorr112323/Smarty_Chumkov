"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'w4-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-18-w4'
PROBE=HOME/'w4probe64.py'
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


import w4pack64 as u
from budget128 import task_limits
import compactexe64 as exe
MODES=('W4',)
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
    if 'W4-standard' in tag:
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
SCENARIOS=('inventory','repair','citation','number','negative','person','unit')
def status_for(mode,kind='standard'):
    return ART/'XN-6229'/mode/kind/'app'
def main():
    global APP
    cap=task_limits()
    u.xm.require()
    u.merged64.require()
    u.check_plan()
    assert not RECORD.exists()
    prior=json.loads(read(ART/'report.json'))
    assert prior['plan']==u.cut64.PLAN
    manifest={}
    for mode in MODES:
        area=status_for(mode).parent
        expected=prior['cases'][mode]
        meta=json.loads(read(area/'receipt.json'))
        assert shafile(area/PACKED)==meta['zip']==expected['zip']
        assert meta['name']=='TECH-XN-6229' and meta['demo'] and meta['identical_rebuild']
        assert meta['bytecode']==['3.10.11'] and meta['model_json']==expected['model_json']
        assert meta['reduction']['full']==u.xm.WEIGHTS
        assert meta['link']['short_entry63_import']
        manifest[mode]=meta['zip']
        for line in read(area/'app/SHA256SUMS.txt').decode('ascii').splitlines():
            h,n=line.split('  ',1)
            assert shafile(area/'app'/n)==h
            if mode=='W4' and not n.endswith('.pyc'):assert shafile(status_for(mode,'portable')/n)==h
    record('registration',dict(utc=now(),zip=manifest,plan=u.cut64.PLAN,xn_plan=u.xm.PLAN,programs={n:shafile(HOME/n) for n in (
          'w4checks64.py','w4probe64.py','xnprobeaux64.py','stressprobe64.py','fastverify64.py','cutverify64.py')},job=cap()))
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
            w=0
            block={}
            for mode in MODES[w:]+MODES[:w]:
                APP=status_for(mode)
                key=tag+'-'+mode+'-'+case
                try:
                    x=launch(key,args+['timer',case])
                    x['wall_ns']=json.loads(read(RECORD/(key+'.json')))['wall_ns']
                    assert len(x['cpu_samples_ns'])==5
                    assert x['case']==case and x['mode']==mode and x['python']==version
                    assert len(x['samples_ns'])==5 and max(x['samples_ns'])==x['max_ns']
                    assert x['cold_pass']==(x['cold_ns']<=LIMIT) and x['warm_pass']==(x['max_ns']<=LIMIT)
                    baseline=json.loads(read(HOME/'technical-17-xn'/(tag+'-W0-'+case+'.json')))['report']
                    assert (x['answer_hash'],x['input_sha256'])==(baseline['answer_hash'],baseline['input_sha256'])
                    print(version,case,mode,x['cold_ns'],x['max_ns'],x.get('cpu_cold_ns'),x['entry63_loaded'],flush=True)
                    block[mode]=x
                except Exception:failure(key)
            times[version][case]=block
        record('timing-'+tag,times[version])
    for version,py in CPYTHONS.items():
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        compared={}
        ref=HOME/'technical-17-xn'
        expected=json.loads(read(ref/(tag+'-W0-standard-compare.json')))['report']['aggregate']
        assert expected==json.loads(read(ref/(tag+'-W2-standard-compare.json')))['report']['aggregate']
        for mode in ('W4',):
            APP=status_for(mode)
            key=tag+'-'+mode+'-profile'
            try:assert launch(key,args+['profile'])['profile_only']
            except Exception:failure(key)
        for mode in MODES:
            variants=[('standard',[])]+([('portable',[])] if mode=='W4' and version=='3.10.11' else [])
            for kind,flags in variants:
                APP=status_for(mode,kind)
                key=tag+'-'+mode+'-'+kind+('-fallback' if flags else '')
                try:
                    c=launch(key+'-compare',args+['compare',*flags])
                    assert c['python']==version and c['mode']==mode and c['family']=='XN-6229'
                    assert c['compiled']==(kind=='standard')
                    assert c['aggregate']==expected
                    assert c['headers']==12 and c['xn']['blocks']>=52 and c['ground_signals']>22670
                    assert c['xn']['active'] and c['xn']['off']
                    if mode!='W0':
                        assert c['logic']['cases']>=100 and c['xn']['forced']>0
                        assert c['semantic']['cases']==117 and c['stems']>=500
                        assert c['histogram']['decisions']==184 and c['xn']['compared_x']==103*c['xn']['blocks']
                        assert c['xn']['clipped']==0
                        if mode=='W4':
                            assert c['logic']['guard']['unknown'] and c['logic']['projection']['mixed_details']
                            assert c['logic']['sre']['runtime']==35
                            assert ('e2' in c['logic']['sre'])==(mode=='W4')
                            assert c['logic']['dictionary']['units']==436 and c['logic']['dictionary']['months']==108
                            assert c['logic']['additional']['cases']>150
                    if not flags:c['cli']=test_cli(str(py),key,c['cli_hash'])
                    compared[key]=c
                    print('Checked',key,c['ground_signals'],c['aggregate'][:12],c['xn'],c['histogram'],flush=True)
                except Exception:failure(key)
        checks[version]=compared
        record('parity-'+tag,dict(result=compared,errors=errors))
    summary={}
    choices=[]
    for mode in MODES:
        archive=prior['cases'][mode]
        summary[mode]={'zip_bytes':archive['zip_bytes'],'zip_pass':archive['zip_pass']}
        for version in CPYTHONS:
            primary=[]
            short=[]
            for i,case in enumerate(SCENARIOS):
                sample=times[version][case].get(mode)
                if sample:(primary if i<3 else short).extend((sample['cold_ns'],sample['max_ns']))
            passed=sum(x<=LIMIT for x in primary)
            reduced=sum(x<=LIMIT for x in short)
            maximum=max(primary,default=None)
            summary[mode][version]=dict(main_count=len(primary),main_pass=passed,main_max_ns=maximum,
                 extra_count=len(short),extra_pass=reduced,extra_max_ns=max(short,default=None),
                 main_eligible=not errors and passed==6 and archive['zip_pass'],
                 all_eligible=not errors and passed==6 and reduced==8 and archive['zip_pass'])
            if version=='3.10.11' and archive['zip_pass'] and not errors and len(primary)==6:
                choices.append((-passed,maximum,archive['zip_bytes'],mode))
    old=json.loads(read(HOME/'technical-17-xn/complete.json'))
    assert not old['errors']
    earlier=old['summary']['W2']
    if earlier['zip_pass']:
        z=earlier['3.10.11']
        choices.append((-z['main_pass'],z['main_max_ns'],earlier['zip_bytes'],'W2'))
    status=dict(utc=now(),memory=cap(),technical_only=True,errors=errors,
        real_qualification=False,exe_built=False,summary=summary,preferred=min(choices)[-1] if choices else None,
        checked={v:len(c) for v,c in checks.items()},
        timings={v:{case:{m:{k:t.get(k) for k in ('cold_ns','max_ns','median_ns','cold_pass','warm_pass','cpu_cold_ns','wall_ns','entry63_loaded','embedded_e2_loaded')}
                   for m,t in block.items()} for case,block in groups.items()} for v,groups in times.items()})
    record('complete',status)
    print('Complete',cap(),status['checked'],'errors',len(errors),'preferred',status['preferred'],flush=True)
    for problem in errors[:2]:print(problem,flush=True)
    return 3 if errors else 0
if __name__=='__main__':raise SystemExit(main())
