"""Re-export S only. The quotation shortcut must use the same attention pass as the stream."""
from deep63 import *
from bundle63 import subset
EXTRA=RUN/'ship-deep'
CROSS=RUN/'cross-deep'
def layered(stamp):
    raw=slim_product(stamp).decode()
    source=subset('memory63.py',('levels','channels'))
    assert raw.count('signals=channels(')==1 and source.count('return base.channels(')==1
    source=source.replace('def channels(','def _layered_channels(').replace('return base.channels(','return channels(')
    raw=raw.replace('signals=channels(','signals=_layered_channels(').replace('conditional-copy-lm-v1','layered-copy-lm-v1')
    out=(raw+'\n'+source+'\n').encode()
    compile(out,'spanver/product.py','exec')
    return out
def release(item,key,loader=load_code,modeler=model_for):
    cfg,data=modeler(item,key)
    files=dict(baseline_files())
    stage=item['stage']
    files['spanver/compact63.dat']=data
    files['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode()
    stamp=preamble(item,data,files['spanver/share_calibration.json'])
    prod=layered(stamp)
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
        shared_inference=rawhash(code['spanver/entry63.py']),wrapper=rawhash(layered(b'')),
        compact_schema=FROZEN,model_bytes=len(data),model_sha256=rawhash(data),raw_weights=digest(cfg['weights']),
        theta=digest(cfg['weights']['theta']),config=digest({k:v for k,v in cfg.items() if k!='weights'}),
        numerical_config=digest(cfg),web=rawhash(code['spanver/web.py']),baseline=BASE,selection=sha(RUN/stage/'lock.json'),
        share_calibration=rawhash(code['spanver/share_calibration.json']),manifest=rawhash(code['SHA256SUMS.txt']))
    return zipdata,info
def make(item,key):
    return release(item,key,kernel,resource)
def main(stage):
    assert stage=='S'
    p=addon(stage)
    start=read(RUN/stage/'start.json')
    assert start['plan']==plan(stage)
    assert all(sha(CODE/n)==v for n,v in start['files'].items())
    assert read(RUN/stage/'full.json')['repeat']
    files={n:sha(CODE/n) for n in SOURCES+('projector63.py','cross63.py','deep63.py','relink63.py','memory63.py','export'+stage+'63.py')}
    lock(EXTRA/stage/'start.json',dict(utc=now(),kernel=files,plan=plan('package'),frozen=sha(RUN/stage/'lock.json'),
                                      full=sha(RUN/stage/'full.json')))
    if not (EXTRA/stage/'index.json').is_file():one_stage(stage,EXTRA,make,kernel.cache_clear)
    old=read(RUN/'ship-final/S/index.json')['items']
    for a,b in zip(old,read(EXTRA/stage/'index.json')['items'],strict=True):
        for attr in ('model_sha256','raw_weights','theta','config','numerical_config','shared_inference','web','share_calibration'):
            assert a[attr]==b[attr]
    g,_,_,splits,_,_=source()
    stage_job(stage,g,splits,EXTRA,CROSS,resource)
if __name__=='__main__':main(sys.argv[1])
