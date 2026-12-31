"""Frozen multi-series comparison for relation64 R3. Full raw decisions included."""
import sys, pathlib, zlib, traceback, collections, hashlib
from time import perf_counter_ns as ns
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from prepare import P,h,read,new,now,module
from runner import VER,CONTROL,check,timing,scores,short
assert D==P/'r3' and len(sys.argv)==2
DIRS={'main':P,'challenge':P/'challenge','fresh':P/'r2','novel':D}
VERS=('3.10.11','3.12.14')
def inputs():
    assert h(P/'r2'/'summary.json')=='364f5bea1374c00daa6abe019ed3278e6626417416f2cf3eb04463245fee72f1'
    assert h(P/'summary.json')=='595d7b96e60381cf91ed8cbda7ad0cc74ac48daa167fb4e4f8604e1bbd7aecb2'
    assert h(P/'challenge'/'summary.json')=='6f483f359f66b2f8776d5012505befe9f1c6596971252221fd8a83f6540a931b'
    assert h(CONTROL)=='561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b'
    assert h(P/'runner.py')=='3e299aa361a60389b436aa114dcb6eb1512587bba43ec7faf144d84f71a6bbc7'
    files=[CONTROL,P/'prepare.py',P/'runner.py',D/'seal.py',D/'run.py']
    for name,p in DIRS.items():
        reg=read(p/'registration.json')
        meta=read(p/'cases.json')
        assert reg['plan']==meta['plan']==h(p/'plan.md') and reg['control']==h(CONTROL)
        assert reg['overall']==h(P.parent/'plan.md') and reg['review']==h(P.parent/'review'/'plan.md')
        assert h(p/'registration.json')==meta['registration'] and meta['synthetic_only']
        assert meta['generator']==h(p/'examples.py') and meta['synthetic_sha']==h(p/'synthetic.json')
        files += [p/q for q in ('plan.md','registration.json','examples.py','synthetic.json','cases.json','relation64.py')]
        if name!='novel':
            files.append(p/'summary.json')
            for f,s in read(p/'summary.json')['source'].items():
                assert h(p/f)==s
                files.append(p/f)
    return {f.relative_to(P.parent).as_posix():h(f) for f in files}
def register():
    raw=(D/'relation64.py').read_bytes()
    compile(raw,'relation64.py','exec')
    co=zlib.compressobj(level=9,wbits=-15)
    sz=len(co.compress(raw)+co.flush())
    info=dict(files=inputs(),utc=now(),code=h(D/'relation64.py'),raw_bytes=len(raw),deflate_bytes=sz,version=VER)
    print('pin',new(D/'pin.json',info),'sha',info['code'],'bytes',len(raw),sz)
def verify():
    assert read(D/'pin.json')['files']==inputs()
    return h(D/'pin.json')
def evaluate(name,p,mod,base,log):
    table=read(p/'synthetic.json')
    cases=table['cases']
    for i,q in enumerate(cases):q['idx']=i
    fn=mod.inspect64
    log['timing']=[timing(fn,item) for item in table['timing']]
    for z in log['timing']:print('  ',z['name'],z['result'],z['median_ns']['exact'],z['p95_ns'])
    log['invalid']=[check(fn(d,a),a) for d,a in table['invalid']]
    log['invalid_scope']=[mod.probe64(d,a)[1] for d,a in table['invalid']]
    def probe(q):
        d,a=q['doc'],q['answer']
        op,scope=mod.probe64(d,a)
        assert isinstance(scope,bool) and (op[0]=='keep' or scope)
        return check(op,a),scope
    def run(f,q):
        return check(f(q['doc'],q['answer']),q['answer'])
    pred={};log['predictions']=pred
    for k,f in (('relation',fn),('sem',base)):
        seq=[run(f,q) for q in cases]
        pred[k]=seq
        assert seq==[run(f,q) for q in reversed(cases)][::-1]
    probes=[probe(q) for q in cases]
    seq=[q[0] for q in probes]
    assert pred['relation']==seq
    scopes=log['scope']=[q[1] for q in probes]
    assert probes==[probe(q) for q in reversed(cases)][::-1]
    if name!='novel':
        prev=read(p/('measurement-'+VER+'.json'))
        if name=='fresh':prev=prev['series']['fresh']
        assert pred['sem']==prev['predictions']['sem']
    pairs=list(zip(pred['relation'],pred['sem']))
    pred['priority']=[x if x[0]!='keep' else y for x,y in pairs]
    pred['fallback']=[y if y[0]!='keep' else x for x,y in pairs]
    pred['route']=[x if flag else y for flag,(x,y) in zip(scopes,pairs)]
    log['scores']={key:scores(cases,seq) for key,seq in pred.items()}
    for k,u in log['scores'].items():
        print(k,end=' ');short(u['overall'])
    log['order_independent']=True
    log['same_control_as_prior']=name!='novel'
def measure():
    target=D/('measurement-'+VER+'.json')
    assert not target.exists()
    pin=verify()
    log=dict(pin=pin,utc_start=now(),version=sys.version,series={})
    try:
        t=ns()
        mod=module(D/'relation64.py')
        log['load_ns']=ns()-t
        t=ns()
        base=module(CONTROL).inspect64
        log['control_load_ns']=ns()-t
        for name,p in DIRS.items():
            print(VER,name)
            info=log['series'][name]={}
            evaluate(name,p,mod,base,info)
        assert pin==verify()
        log['utc_end']=now()
        print('saved',target.name,new(target,log))
    except BaseException:
        log.update(error=traceback.format_exc(),utc_end=now())
        print('failed',new(D/('error-'+VER+'.json'),log))
        raise
def independent(cases,pred,summary):
    area=collections.Counter()
    for ref,got in zip(cases,pred):
        target=ref['expect']
        area['N']+=1
        area['n_'+target[0]]+=1
        if target==got:area['exact_'+got[0]]+=1
        area['false_clear']+=int(got[0]=='clear' and not target==got)
        area[['TN','FP','FN','TP'][2*int(target[0]=='add')+int(got[0]=='add')]]+=1
        if got[0]==target[0]=='add':
            x=set(range(*target[1:]))
            y=set(range(*got[1:]))
            area['coverage_half']+=int(len(x&y)*2>=len(x))
            area['iou_half']+=int(len(x&y)*2>=len(x|y))
    for k,v in summary.items():
        if type(v) is int:assert area[k]==v,(k,area[k],v)
    tp,fp,fn,tn=(area[k] for k in ('TP','FP','FN','TN'))
    assert summary['F1']['n']==2*tp and summary['F1']['d']==2*tp+fp+fn
    assert summary['FPR']['n']==fp and summary['FPR']['d']==fp+tn
def compare():
    files={v:D/('measurement-'+v+'.json') for v in VERS}
    a,b=map(read,files.values())
    pin=verify()
    assert a['pin']==pin==b['pin']
    out=dict(utc=now(),pin=pin,source={p.name:h(p) for p in files.values()},series={},independent_counter_check=True)
    gate={}
    for name,p in DIRS.items():
        u,v=a['series'][name],b['series'][name]
        same={k:u[k]==v[k] for k in ('scope','invalid','invalid_scope','predictions','scores','order_independent')}
        same['timing_decisions']=[x['result'] for x in u['timing']]==[x['result'] for x in v['timing']]
        result=out['series'][name]=dict(equality=same,metrics={},speed_target=[],gate={})
        result['speed_target']=[x['timing'][0]['us_per_kchar']['decimal']<=200 for x in (u,v)]
        cases=read(p/'synthetic.json')['cases']
        for k in u['predictions']:
            r=result['metrics'][k]=u['scores'][k]['overall']
            for log in (u,v):
                independent(cases,log['predictions'][k],log['scores'][k]['overall'])
            result['gate'][k]=dict(versions=all(same.values()),order=u['order_independent'],
                inputs=all(y==['keep',0,0] for y in u['invalid']),no_false_clear=r['false_clear']==0,
                precise=(r['TP']==r['exact_add'] and r['FP']==0),
                recall=5*r['exact_add']>=4*r['n_add'])
            gate[k]=gate.get(k,True) and all(result['gate'][k].values())
        print(name,'equal',all(same.values()),'speed',result['speed_target'])
    out['passed']=gate
    print('summary',new(D/'summary.json',out),gate)
if __name__=='__main__':{'measure':measure,'compare':compare,'register':register}[sys.argv[1]]()
