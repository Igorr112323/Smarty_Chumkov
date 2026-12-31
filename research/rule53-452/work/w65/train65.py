"""Rebuild the original ref61 model in each document-isolated A. Only open training data."""
from start65 import *
import gc,time
from pathfit63 import base_functions
REG='3496afa14da348d0ef30d655e6a9efc3c4f3cc09a8092e9dd1e9426e31d0f5fc'
RUN=U/'refit'
THIS=Path(__file__).resolve()
ALL=FOLDNAMES+['full']
def current():
    assert sha(U/'registration.json')==REG and sha(U/'start65.py')=='d7868d5145e68e691758bc0fa98a57e96fb3a00b52fcd10a54916d1afc389ef1'
    a=registered()
    assert all(os.environ.get(n)=='1' for n in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'])
    return a
def prior(s,k):
    fit=read(V/'oldref'/(s+'.fits.json'))
    assert fit==read(S61/'proof.json')[s+'.fits']
    rec=fit['runs'][k]
    assert len(rec['repeats'])==2 and rec['repeats'][0]==rec['repeats'][1]
    return rec['source'],rec['repeats'][0]
def parts(label):
    assert label in ALL
    return ('full',0) if label=='full' else (label[:-1],int(label[-1]))
def register():
    reg=current()
    meta={label:prior(*parts(label))[1]['model'] for label in ALL}
    assert len(set(meta.values()))==11
    a=dict(registration=REG,plan=PLAN,script=sha(THIS),utc=now(),labels=ALL,versions=reg['versions'],
           prior=meta,full_in_folds=False,raw_only=True,modified_evaluator=False,train_only=True)
    print('Bound',once(RUN/'start.json',a),len(ALL),flush=True)
def fit(label,tag,g,t,folds,fs,cache,tools,start):
    s,k=parts(label)
    path=RUN/tag/label;path.mkdir(parents=True,exist_ok=False)
    x0=time.monotonic_ns()
    begin=once(path/'begin.json',dict(utc=now(),script=sha(THIS),label=label,start=start))
    print('Start',label,begin,now(),flush=True)
    expect,known=prior(s,k)
    a,c,test,pairs,src=selection(s,k,folds,g,t)
    assert all(src[n]==v for n,v in expect.items() if n not in ('positive','candidates','design'))
    assert src['gold']==len(a)
    print('Sources',label,len(a),len(c),len(test),len(pairs),src['crossings'],now(),flush=True)
    design=tools['design']
    x,y,weights,group=design(pairs,cache)
    assert x.shape==(expect['candidates'],57) and int(y.sum())==expect['positive']
    h=hashlib.sha256(x.tobytes()+y.tobytes()+weights.tobytes()).hexdigest()
    assert h==expect['design']
    matrix=once(path/'design.json',dict(begin=begin,utc=now(),source=src,design=h,n=len(x),positive=int(y.sum())))
    print('Matrix',label,x.shape,h[:18],now(),flush=True)
    model,old=tools['train'](g,fs,a)
    assert digest(model)==known['ref60']
    clf=tools['d1']['fit'](x,y,weights,tools['D1'])
    model['D1']=tools['d1']['export'](clf)
    model['gate']=tools['d1']['fit_pair'](clf,x,group)[0]
    by_part={name:digest(data) for name,data in model.items()}
    assert by_part==known['by_part'] and len(by_part)==7
    assert digest(model)==known['model']
    if s=='full':
        p=V/'oldref/model.json.z'
        assert sha(p)==read(V/'oldref/full.fits.json')['sha'] and digest(unpack(p))==digest(model)
    selected={k:model[k] for k in ('D1','gate','fast','style')}
    payload=zlib.compress(jbytes(dict(base=selected)),9)
    saved=save_bytes(path/'base.z',payload)
    assert digest(unpack(path/'base.z')['base'])==digest(selected)
    total=(time.monotonic_ns()-x0)/1e9
    status=dict(utc=now(),begin=begin,design=matrix,reg=REG,start=start,label=label,model=known['model'],part=by_part,
          prefit=known['ref60'],training_lengths=[len(a),len(c),len(test)],fit_rows=digest(a),cal_rows=digest(c),test_rows=digest(test),
          used=len(pairs),final_design=h,candidates=len(x),positive=int(y.sum()),exported=saved,activated=digest(selected),
          seconds=total,original_zip=SOURCE,ref61_equal=True,donor_crossings=0,rejected=src['rejected_v19'])
    print('FIT OK',label,once(path/'complete.json',status),total,now(),flush=True)
def worker(tag,key,labels):
    assert re.fullmatch('[a-z0-9]{1,12}',tag) and (RUN/'start.json').is_file() and sha(RUN/'start.json')==key
    assert labels and len(set(labels))==len(labels) and set(labels)<=set(ALL)
    current()
    assert sha(THIS)==read(RUN/'start.json')['script']
    g,t,folds,groups,meta=train_only()
    fs=unpack(V/'oldref/train.in.z')
    cache={r['pair_id']:f for r,f in zip(g,fs,strict=True)}
    assert len(cache)==551
    tools=base_functions()
    errors=[]
    for label in labels:
        try:fit(label,tag,g,t,folds,fs,cache,tools,key)
        except Exception as exc:
            import traceback
            info=[(Path(fr.filename).name,fr.name,fr.lineno) for fr in traceback.extract_tb(exc.__traceback__)]
            print('FIT STOP',label,type(exc).__name__,info[-6:],flush=True)
            problem=RUN/tag/label/'failure.json'
            if not problem.exists():once(problem,dict(start=key,label=label,utc=now(),error=type(exc).__name__,frames=info))
            raise
        gc.collect()
    current()
if __name__=='__main__':
    phase,*args=sys.argv[1:]
    if phase=='register' and not args:register()
    elif phase=='fit':worker(args[0],args[1],args[2:])
    else:raise ValueError('register or fit')
