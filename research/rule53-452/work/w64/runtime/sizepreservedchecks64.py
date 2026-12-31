"""Recorded, single-shot, offline technical test of the demonstration package."""
from pathlib import Path
import sys,os,subprocess,hashlib,json,time,datetime,traceback
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import CPYTHONS,check,local_env,write,read,shafile,sha,receipt,PACKED,task_limits
NODE=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
ART=HOME/'size-artifacts'
APP=ART/'app'
RECORD=HOME/'technical-05-packages'
PROBE=HOME/'sizeprobe64.py'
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
from budget128 import task_limits
import sizepreserved64 as u
import sizeexepreserved64 as exe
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


PRIOR=HOME/'universal-artifacts'
LABEL='XB-REG'
def coverage():
    old=json.loads(read(PRIOR/'report.json'))
    init=u.initial(u.SOURCE)
    original={k:init[k] for k in u.TRIM}
    legacy=init['spanver/ranker_weights_v26.zlib']
    summary=u.trim_legacy(init)
    numbers={}
    import io,zipfile
    for label,cases in old['cases'].items():
        numbers[label]={}
        for mode,r in cases.items():
            folder=PRIOR/label/mode/'standard'
            rec=json.loads(read(folder/'receipt.json'))
            payload=read(folder/PACKED)
            assert sha(payload)==rec['zip']==r['zip']
            with zipfile.ZipFile(io.BytesIO(payload)) as z:
                assert z.testzip() is None
                files={n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.txt'}
            assert all(files[k]==original[k] for k in u.TRIM)
            files['spanver/ranker_weights_v26.zlib']=legacy
            files['README.txt']=u.text_guide(rec['name'],['splits.json'],rec['bytecode'],True)
            if rec['link']['short_entry63_import']:
                files['README.txt']+='В короткой ветви этот модуль явно использует внутренние функции E2.\n'.encode('utf8')
            files['README.txt']+=('Формат числовых данных '+rec['container']+'.\n').encode('utf8')
            before,_=u.archive(files)
            assert len(before)==rec['attempts'][0]['bytes']
            for k in u.TRIM:files[k]=init[k]
            files['README.txt']+=u.NOTICE
            compact,_=u.archive(files)
            numbers[label][mode]=dict(actual=len(payload),restored=len(before),compacted=len(compact),
                delta=len(compact)-len(before),passes=len(compact)<=u.CAP,restored_sha=sha(before),compacted_sha=sha(compact))
    return {'resources':summary,'estimates':numbers,'reference':shafile(PRIOR/'report.json')}

def main():
    global APP
    cap=task_limits()
    a.require()
    u.check_plan()
    assert not ART.exists() and not RECORD.exists()
    record('registration',dict(utc=now(),plan=u.codec64.SIZE_PLAN,base=a.PLAN,
      programs={n:shafile(HOME/n) for n in ['sizepreserved64.py','sizeexepreserved64.py','decimals64.py','sizeprobe64.py','sizepreservedchecks64.py','correction-legacy.md','budget128.py']},
      cpu=cap()))
    spans=coverage()
    record('capacity',spans)
    print('Restored',spans['estimates'][LABEL],flush=True)
    sample=a.xb()[LABEL]
    bundles={}
    configs={}
    for mode in MODES:
        dest=ART/LABEL/mode/'standard'
        payload,info=u.make_zip(a.plugin(LABEL),sample,sample['theta'],'TECH-'+LABEL,demo=True,mode=mode)
        assert info['legacy_json']==spans['resources'] and info['attempts'][0]['omitted']==['splits.json']
        assert info['bytecode']==list(CPYTHONS) and info['identical_rebuild']
        loc=u.emit(dest,payload,info)
        exe.validate(dest,info['zip'])
        configs[mode]=loc
        bundles[mode]={k:info[k] for k in ('zip','zip_bytes','zip_pass','model_json','theta','model_bytes','model_packed','content_sha','container')}
        print(mode,info['zip_bytes'],info['zip_pass'],flush=True)
    assert bundles['S1']['zip']==spans['estimates'][LABEL]['U1']['compacted_sha']
    assert bundles['S1']['model_json']==bundles['S2']['model_json']
    write(ART/'report.json',receipt(bundles))
    configs['U0']=PRIOR/LABEL/'U0/standard/app'
    errors=[]
    checked={}
    for version,py in CPYTHONS.items():
        tag='cp'+version.replace('.','')
        args=[str(py),'-I','-B','-S','-X','utf8',str(PROBE)]
        signatures=set()
        for mode in ('U0','S1','S2'):
            APP=configs[mode]
            key=tag+'-'+LABEL+'-'+mode
            try:
                v=launch(key+'-compare',args+['compare'])
                assert v['python']==version and v['family']==LABEL and v['mode']==mode
                signatures.add((v['aggregate'],v['question_hash']))
                v['cli']=test_cli(str(py),key,v['cli_hash'])
                checked[key]=v
                print('Checked',key,v['aggregate'][:10],v['question_hash'][:10],flush=True)
            except Exception:
                errors.append(dict(key=key,problem=traceback.format_exc()))
                print('Problem',key,errors[-1]['problem'][-450:],flush=True)
        if len(signatures)!=1:errors.append(dict(key=tag,problem='Different outputs or missing status'))
    comparison=json.loads(read(HOME/'technical-05-codecs/complete.json'))
    preferred='S2' if comparison['formats'][LABEL]=='C' else 'S1'
    choice=preferred if not errors and bundles[preferred]['zip_pass'] else None
    record('complete',dict(utc=now(),results=checked,errors=errors,zip_preflight=True,exe_built=False,verified_cpu=cap(),
          bundles=bundles,format_preference=preferred,size_and_parity_choice=choice,quality_assessed=False))
    print('Finished',cap(),'errors',len(errors),'preferred',preferred,'technical',choice)
    return 3 if errors else 0
if __name__=='__main__':raise SystemExit(main())
