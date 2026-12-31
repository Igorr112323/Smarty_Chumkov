"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'m6-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-26-m6'
PROBE=HOME/'m6probe64.py'
LIMIT=30_000_000
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def record(name,value):
    write(RECORD/(name+'.json'),receipt(value))
def launch(name,args,expected=0,raw=False):
    start=time.perf_counter_ns()
    p=subprocess.run(args,cwd=APP,env=local_env(),capture_output=True,timeout=300)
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


import m6pack64 as u
from budget128 import task_limits
import compactexe64 as exe
MODES=('M6',)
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
    if 'M6-standard' in tag:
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
    return ART/'XM-3127'/mode/kind/'app'
def main():
    global APP
    cap=task_limits()
    u.xm.require()
    u.merged64.require()
    u.check_plan()
    assert not RECORD.exists()
    prior=json.loads(read(ART/'report.json'))
    assert prior['plan']==u.PLAN
    manifest={}
    for mode in MODES:
        area=status_for(mode).parent
        expected=prior['cases'][mode]
        meta=json.loads(read(area/'receipt.json'))
        assert shafile(area/PACKED)==meta['zip']==expected['zip']
        assert meta['name']=='TECH-XM-3127' and meta['demo'] and meta['identical_rebuild']
        assert meta['bytecode']==u.VERSIONS and meta['model_json']==expected['model_json']
        assert meta['reduction']['full']==u.xm.WEIGHTS
        assert meta['link']['short_entry63_import']
        manifest[mode]=meta['zip']
        for line in read(area/'app/SHA256SUMS.txt').decode('ascii').splitlines():
            h,n=line.split('  ',1)
            assert shafile(area/'app'/n)==h
            if mode=='M6' and not n.endswith('.pyc'):assert shafile(status_for(mode,'portable')/n)==h
    record('registration',dict(utc=now(),zip=manifest,plan=u.PLAN,programs={n:shafile(HOME/n) for n in (
          'm6checks64.py','m6probe64.py','xnprobeaux64.py','stressprobe64.py','fastverify64.py','xmprobeaux64.py','cutverify64.py','m6verify64.py','m6proof64.py','web6check64.cjs')},job=cap()))
    import ast
    APP=status_for('M6')
    old=HOME/'xm-artifacts/XM-3127/U0/standard'
    assert shafile(old/PACKED)==u.ORIGINAL
    assert shafile(APP/u.WEB)==u.web.RESULT
    assert read(APP/'spanver/model64.json.z')==read(old/'app/spanver/model64.json.z')
    data=read(APP/u.WEB)
    updated,info=u.transform_page(read(old/'app'/u.WEB))
    assert updated==data and info==meta['browser']
    page,=[n for n in ast.parse(data).body if isinstance(n,ast.Assign) and n.targets[0].id=='PAGE']
    raw=ast.literal_eval(page.value).encode('utf8')
    assert sha(raw)==info['page']
    html=RECORD/'reviewed-page.html'
    write(html,raw)
    assert shafile(NODE)=='b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484'
    js=launch('page-reader',[str(NODE),'--max-old-space-size=512',str(HOME/'web6check64.cjs'),str(html)])
    assert js['cases']==13 and js['short']==8 and js['long']==5 and js['large']==3 and js['rejections']==116
    assert js['view']==39 and js['shown']==200 and js['retained']==768
    record('page-audit',dict(node=shafile(NODE),js=js,web_replaced=True,html=info))
    damage=RECORD/'damage/spanver'
    standard=status_for('M6')/'spanver'
    for n in ('__init__.py','product.py','runtime64.z'):
        b=read(standard/n)
        if n=='runtime64.z':
            assert sha(b)==meta['asset']['payload']
            b=b[:-1]+bytes([b[-1]^1])
            assert sha(b)!=meta['asset']['payload']
        write(damage/n,b)
    errors=[]
    times={}
    checks={}
    signatures={}
    def failure(key):
        message=traceback.format_exc()
        errors.append(dict(key=key,error=message))
        print('Failed',key,message[-500:],flush=True)
    for version,py in CPYTHONS.items():
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        compared={}
        APP=damage.parent
        changed=launch(tag+'-corrupt',[str(py),'-I','-B','-S','-X','utf8',str(HOME/'m6verify64.py')])
        assert changed==dict(exception='ValueError',rejected_before_inflate=True)
        expected=json.loads(read(HOME/'technical-15-xm'/(tag+'-U0-standard-compare.json')))['report']['aggregate']
        APP=HOME/'xm-artifacts/XM-3127/U0/standard/app'
        proofcmd=[str(py),'-I','-B','-S','-X','utf8',str(HOME/'m6proof64.py')]
        assert shafile(APP.parent/PACKED)=='5b314f3086d17e121a0dde2dfbb24ea4ecd00e9ba843bb2181e80d8d0e431086'
        example=launch(tag+'-U0-added',proofcmd)
        assert example['mode']=='U0' and example['calls']==108
        for mode in MODES:
            variants=[('standard',[])]+([('portable',[])] if mode=='M6' else [])
            for kind,flags in variants:
                APP=status_for(mode,kind)
                key=tag+'-'+mode+'-'+kind+('-fallback' if flags else '')
                try:
                    c=launch(key+'-compare',args+['compare',*flags])
                    assert c['python']==version and c['mode']==mode and c['family']=='XM-3127'
                    assert c['compiled']==(kind=='standard')
                    assert c['aggregate']==expected
                    assert c['headers']==12 and c['xm']['blocks']>=52 and c['ground_signals']>22670
                    assert c['xm']['active'] and c['xm']['off']
                    if mode!='U0':
                        assert c['logic']['cases']>=100 and c['xm']['forced']>0
                        assert c['semantic']['cases']==117 and c['stems']>=500
                        assert c['histogram']['decisions']==18 and c['xm']['compared_x']==103*c['xm']['blocks']
                        assert c['xm']['clipped']==0
                        if mode=='M6':
                            assert c['logic']['guard']['unknown'] and c['logic']['projection']['mixed_details']
                            assert c['logic']['sre']['runtime']==35 and c['logic']['sre']['e2']==43
                            assert c['logic']['sre']['checked_hash']==(kind=='standard')
                            assert ('e2' in c['logic']['sre'])==(mode=='M6')
                        if mode=='M6':
                            assert c['logic']['dictionary']['units']==436 and c['logic']['dictionary']['months']==108
                            assert c['logic']['additional']['cases']==188
                    if not flags:c['cli']=test_cli(str(py),key,c['cli_hash'])
                    additional=launch(key+'-added',proofcmd)
                    assert additional['mode']=='M6'
                    assert all(additional[n]==example[n] for n in ('tokens','signals','cases','sizes','calls','examples','answer_and_tokens'))
                    c['staged']=additional
                    compared[key]=c
                    print('Checked',key,c['ground_signals'],c['aggregate'][:12],additional['calls'],additional['signals'],c['xm']['compared_x'],flush=True)
                except Exception:failure(key)
        checks[version]=compared
        record('parity-'+tag,dict(result=compared,errors=errors))
    case=prior['cases']['M6']
    ok=not errors and case['zip_pass'] and prior['invalid_models_rejected']==4 and sum(map(len,checks.values()))==4
    status=dict(utc=now(),memory=cap(),technical_only=True,errors=errors,timing=False,
       real_qualification=False,exe_built=False,archive=case,checked={v:len(c) for v,c in checks.items()},
       verified=ok,browser_reader=js,invalid_models=prior['invalid_models_rejected'])
    record('complete',status)
    print('Complete',cap(),status['checked'],'errors',len(errors),ok,flush=True)
    for problem in errors[:2]:print(problem,flush=True)
    return 0 if ok else 3
if __name__=='__main__':raise SystemExit(main())
