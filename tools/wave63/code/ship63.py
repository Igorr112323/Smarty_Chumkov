"""Build and hash every frozen independent release prior to a single open validation pass."""
import sys
from static63 import *
import static63 as st
import subprocess
PKG='a8934273c9a0e3516d66502967c94183fdb5640478e5d8e08dfdfdcebb61639e'
FIRSTBATCH=FIRST+('M',)
SHIP=RUN/'ship'
ORIGINAL='7cb0997194b21a87de0a471ba49eeb766a96a9c3749550a24ddb8f0840e7795c'
SOURCES=('compiler63.py','static63.py','ship63.py','patternbuild63.py','bundle63.py','citation63.py','bytecheck63.py',
         'entry63.py','product63.py','factory63.py','common63.py','continuity63.py','fitM63.py','budget63.py')
def check_base():
    assert plan('package')==PKG
    factory=read(FACTORY/'ready.json')
    assert factory['start']==sha(FACTORY/'start.json')
    for name,h in factory['training'].items():
        assert sha(FACTORY/(name+'.json'))==h and read(FACTORY/(name+'.json'))['full_repeat_exact']
    assert read(RUN/'M/full.json')['repeat']
    return dict(utc=now(),master=GLOBAL,selection=SELECTION,package=PKG,
        versions={'python':sys.version.split()[0],'target':'3.10.11','release':VERSION},
        programs={name:sha(CODE/name) for name in SOURCES},baseline=BASE,
        dependencies={n:plan(n) for n in ['export','speed','compile']},
        locked={s:sha(RUN/s/'lock.json') for s in FIRSTBATCH},production_weights=sha(FACTORY/'ready.json'))
def preamble(item,model,curve):
    return ("MODEL_SHA="+repr(rawhash(model))+"\nCALIBRATION_SHA="+repr(rawhash(curve))+
           "\nNAME="+repr(item['name'])+"\n").encode()
def readme(item,skipped,fast):
    suffix=('Для CPython 3.10.11 сборка содержит проверенные по исходникам файлы .pyc и таблицы\\n'
        'штатного компилятора выражений этого интерпретатора. В остальных версиях Python\\n'
        'действует стандартный разбор выражений re.compile. Все исходники включены.\\n' if fast else
        'В поставке только исходный вариант без дополнительной компиляции регулярных выражений.\\n')
    return documentation(item,skipped)+suffix.replace('\\n','\n').encode()
def model_for(item,key):
    cfg=select_config(item,key)
    encoded=encode(cfg)
    assert jbytes(cfg)==jbytes(decode(encoded))
    return cfg,encoded
def load_code(stage,fast):
    if fast:return compiled(stage,True)
    return assembly(stage,False),{}
def release(item,key,loader=load_code,modeler=model_for):
    cfg,data=modeler(item,key)
    files=dict(baseline_files())
    stage=item['stage']
    files['spanver/compact63.dat']=data
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode()
    stamp=preamble(item,data,files['spanver/share_calibration.json'])
    prod=slim_product(stamp)
    files['spanver/product.py']=prod
    attempts=[]
    skipped=[]
    for step in (True,False,'splits.json','ranker_weights_v26.zlib','model_head.json','ranker_weights.json'):
        fast=step is True
        if isinstance(step,str):
            skipped.append(step)
            files.pop('spanver/'+step)
        if type(step) is bool:
            src,byte=loader(stage,fast)
            if fast:byte={**byte,**genpyc({'spanver/product.py':prod})}
        code={**files,**src,**byte,'README.txt':readme(item,skipped,fast)}
        zipdata=signed(code)
        attempts.append(dict(precompiled=fast,omitted=skipped[:],amount=len(zipdata)))
        if len(zipdata)<=600000:break
    with zipfile.ZipFile(io.BytesIO(zipdata)) as z:
        assert z.testzip() is None and len(z.namelist())==len(code)
        assert all(z.read(k)==v for k,v in code.items())
        assert not any(n.endswith(('.jsonl','.csv','.tsv','.pdf')) for n in z.namelist())
    info=dict(**item,version=VERSION,sha256=rawhash(zipdata),bytes=len(zipdata),zip_ok=len(zipdata)<=600000,
        attempts=attempts,omitted=skipped,precompiled=fast,files=len(code),internal_bytes=sum(map(len,code.values())),
        executable_code=digest({k:rawhash(v) for k,v in code.items() if k.endswith(('.py','.pyc'))}),
        shared_inference=rawhash(code['spanver/entry63.py']),wrapper=rawhash(slim_product(b'')),
        compact_schema=FROZEN,model_bytes=len(data),model_sha256=rawhash(data),raw_weights=digest(cfg['weights']),
        theta=digest(cfg['weights']['theta']),config=digest({k:v for k,v in cfg.items() if k!='weights'}),
        numerical_config=digest(cfg),web=rawhash(code['spanver/web.py']),baseline=BASE,selection=sha(RUN/stage/'lock.json'),
        share_calibration=rawhash(code['spanver/share_calibration.json']),manifest=rawhash(code['SHA256SUMS.txt']))
    return zipdata,info
def getpath(st,i,root=SHIP):
    return root/st/(st+'-'+str(i)+'.zip')
def one_stage(stage,root=SHIP,make=release,clear=compiled.cache_clear):
    records=[]
    for rep,key in enumerate(('full','repeat')):
        clear()
        for n,i in enumerate(book(stage)['frozen']):
            item=spec(stage,i)
            raw,meta=make(item,key)
            path=getpath(stage,i,root)
            if rep:
                assert path.read_bytes()==raw and jbytes(records[n])==jbytes(meta)
            else:
                write_once(path,raw)
                records.append(meta)
                print(stage,i,meta['bytes'],meta['precompiled'],meta['omitted'],meta['sha256'][:12],flush=True)
    lock(root/stage/'index.json',dict(utc=now(),stage=stage,identical=True,release=VERSION,
                    source=sha(Path(__file__)),items=records))
    print('same bytewise',stage,len(records),now(),flush=True)
def main():
    lock(SHIP/'start.json',check_base())
    for stage in FIRSTBATCH:
        if (SHIP/stage/'index.json').exists():
            for x in read(SHIP/stage/'index.json')['items']:
                assert sha(getpath(stage,x['index']))==x['sha256']
        else:one_stage(stage)
    index={s:sha(SHIP/s/'index.json') for s in FIRSTBATCH}
    items=[x for s in index for x in read(SHIP/s/'index.json')['items']]
    lock(SHIP/'index.json',dict(utc=now(),stages=index,items=items,start=sha(SHIP/'start.json')))
    print('finished',len(items),'fit',sum(x['zip_ok'] for x in items),sha(SHIP/'index.json'),now(),flush=True)
if __name__=='__main__':main()
