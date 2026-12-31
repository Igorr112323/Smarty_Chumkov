"""Supervised open-only product process. No posthoc switches between programs."""
from control66 import *
import subprocess
pin(R/'make66.py','ae2f7ff978e4cc026ec0caefde6dd6d3af5c51cc47cabe54bbcd5d850a837dd8')
import make66 as make
study=make.study
m=study.m
pin(R/'relation/relation66b.py','8b4727f1a46f564051452d3cb86dc49bac6a27a479cd65fb9a3c0109c2daf116')
from relation import relation66b as relation
X=R/'execution'
S=R/'shipment'
BINARY='071613e22423b6f76b7dac5a82aeeed27cc0e85bed59a918860e7277a3b094f2'
XP='7926445970ce0f2af73bcae4fbef2f2960d83b5f350e10bd40441e63a271ec94'
EXE={'3.10.11':(Path(os.environ['PY10']),'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'),
     '3.12.14':(Path(sys.executable),'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d')}
def environment(folder):
    folder.mkdir(parents=True)
    env={k:v for k,v in os.environ.items()if k.upper()in ('WINDIR','SYSTEMROOT','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS','SYSTEMDRIVE')}
    win=Path(os.environ['SystemRoot'])
    env.update(PATH=os.pathsep.join([str(win/'System32'),str(win)]),PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONNOUSERSITE='1',
        PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',USE_TF='0',
        USE_FLAX='0',TOKENIZERS_PARALLELISM='false',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    for k in 'TEMP TMP TMPDIR HOME USERPROFILE APPDATA LOCALAPPDATA XDG_CACHE_HOME MPLCONFIGDIR HF_HOME TORCH_HOME TORCHINDUCTOR_CACHE_DIR NUMBA_CACHE_DIR'.split():env[k]=str(folder)
    return env
def call(path,sig,v,inputs,mode,run):
    pin(X/'plan.md',XP)
    py=pin(*EXE[v]);worker=pin(X/'processor66.py',BINARY)
    assert __debug__ and run.resolve()==run and X in run.parents and not run.exists()
    cmd=[str(py),'-I','-S','-B','-X','utf8','-u',str(worker),str(path),sig,mode]
    env=environment(run)
    proc=subprocess.run(cmd,input=encode(inputs),capture_output=True,timeout=2400,cwd=run,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
    save(run/'stderr.log',proc.stderr)
    meta=dict(utc=now(),worker=BINARY,release=sig,version=v,exit=proc.returncode,code=sha(Path(__file__)),mode=mode,calls=len(inputs),
        answers=H(proc.stdout),stderr=H(proc.stderr))
    seal(run/'exit.json',meta)
    if proc.returncode!=0:raise RuntimeError('failure in isolated '+run.name)
    result=json.loads(proc.stdout)
    rows=result.pop('items')
    assert result['program']==BINARY and result['receipt']==sig and result['runtime']==v
    assert len(rows)==result['count']==len(inputs)and result['files']==(136 if mode=='old'else 126)
    return rows,dict(meta=meta,details=result,receipt=sha(run/'exit.json'))
def parse(s):
    out='';pos=0;labels=[]
    for m1 in re.finditer(r'\[([a-z_]+)\|([^\[\]]+)\]',s):
        out+=s[pos:m1.start()]
        l=len(out);out+=m1[2];pos=m1.end()
        labels.append(dict(start=l,end=len(out)-1,type=m1[1]))
    out+=s[pos:]
    assert '['not in out and ']'not in out
    return out,labels
def synthetic():
    pin(R/'relation/examples66.py','e0492e4c2de35475a0ad588c3217d89393e9ddf30b87b5dc357a323e05121b47')
    pin(R/'relation/transfer/novel66.py','75bcdc726bd23a48965b8fed034d33f8cd4ad8eefececabc9a90a5cef842e217')
    from relation.examples66 import CASES,DEFER
    from relation.transfer.novel66 import battery
    transfer,nocall=battery()
    author=[];second=[]
    for pairs,arr in ((CASES,author),(transfer,second)):
        for i,(d,t,*_)in enumerate(pairs):
            a,g=parse(t)
            arr.append(dict(pair_id='synthetic-'+str(i),model_output=a,document_text=d,spans=g))
    extra=[[a,d]for d,a in DEFER+nocall]+[['Место в галерее. '*i,'Утро во дворе. '*i]for i in (1,16,48,122,167,238)]
    extra+=[['Коллекция расширилась. '*2,'Окно закрыто. '*1900],['Страница открыта.','Страница открыта.'],
           ['1900 кг','2020 кг'],['Без пробелов. '*30,'Без пробелов. '*30],['Здесь нет таблиц.','Альфа. Таблица от 15 ноября.'],
           ['Рыбный порт. Вводный инструктаж.','Вводный инструктаж. Рыбный порт.'],['📎 Новая вкладка открыта!','📎 Новая вкладка закрыта!']]
    assert len(author)==66 and len(second)==125
    return author,second,extra
def checks(outputs,inputs,payload,prior=None):
    params=payload['choice'];channel,lam,src,b,t,h,mode=params
    counts=collections.Counter()
    for original,(a,d),i in zip(outputs,inputs,range(len(inputs)),strict=True):
        control=original[src]
        left=study.loc.portable(a,d,control,study.is_literal(dict(model_output=a,document_text=d)),payload['heads'],b,t,h,mode)if channel!='base'else control
        changed=relation.resolve(a,d)
        final=left if changed is None else changed
        for name,value in [('head',left),('relation',changed),('output',final)]:
            counts[name]+=int(value==original[name])
        if prior:
            for name in ('raw','O','V','means','path','count','share'):
                counts['origin.'+name]+=int(original[name]==prior[i][name])
    return dict(counts)
def summarize(rows,g,key):
    values=[y[key]for y in rows]
    measured=m.score(g,values)
    passed=empty=okerr=0
    exact=typed=0
    for r,ans in zip(g,values,strict=True):
        n=len(r['spans'])
        yes=m.independent.evidence(r)(ans)[8]==n==len(ans)
        passed+=yes;empty+=not n;okerr+=yes and n>0
        exact+=m.independent.tos(ans)==m.independent.tos(r['spans'])
        typed+=[(x['start'],x['end'],x['type'])for x in ans]==[(x['start'],x['end'],x['type'])for x in r['spans']]
    return dict(metrics=measured,n=len(g),strict=passed,exact=exact,exact_with_type=typed,clean=empty,clean_ok=passed-okerr,error_ok=okerr)
def technical(tag,series):
    assert re.fullmatch('s[0-9]+',series)and re.fullmatch('try[0-9]+',tag)
    folder=X/tag
    assert not folder.exists()
    authors,other,extra=synthetic()
    inputs=[[p['model_output'],p['document_text']]for p in authors+other]+extra
    start=seal(folder/'start.json',dict(utc=now(),plan=XP,program=sha(Path(__file__)),tester=BINARY,series=series,
              recipe=sha(Path(make.__file__)),examples=H(encode(inputs)),n=len(inputs)))
    checks_all={}
    for ver in EXE:
        prior,info=call(BASE,BASESHA,ver,inputs,'old',folder/ver/'origin')
        checks_all[ver]={}
        print('Proof',ver,'previous',len(prior),now(),flush=True)
        for label in ('fullO','fullV','v70V','gkf2O'):
            path=S/'synthetic'/series/label/'1'
            amount=len(inputs)if label.startswith('full')else 8
            base=prior if label.startswith('full')else None
            r=read(path/'receipt.json')
            assert r['recipe']['test']is True and r['recipe']['mode']=='synthetic'and not r['recipe']['full']
            sig=sha(path/'receipt.json')
            assert sha(path.parent/'2/receipt.json')==sig
            payload=read(path/'expanded/spanver/learn66.json',r['model'])
            assert H(encode(payload))==r['recipe']['signed']
            reduced=inputs if base else inputs[-8:]
            outputs,e=call(path,sig,ver,reduced,'technical',folder/ver/label)
            z=checks(outputs,reduced,payload,base)
            record=dict(calls=amount,source=e,equal=z,old=info,results=H(encode(outputs)))
            seal(folder/ver/(label+'.json'),record)
            print('Test',ver,label,amount,z,now(),flush=True)
            assert all(x==amount for x in z.values()),z
            checks_all[ver][label]=record
    for label,d in checks_all['3.10.11'].items():assert d['results']==checks_all['3.12.14'][label]['results']
    print('Technical execution',seal(folder/'complete.json',dict(utc=now(),start=start,records=checks_all,parity=True)))
if __name__=='__main__':technical(*sys.argv[1:])
