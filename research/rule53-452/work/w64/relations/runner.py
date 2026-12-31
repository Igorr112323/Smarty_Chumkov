"""Registered synthetic-only runner. Isolated stdlib interpreters, no writes outside study."""
import sys, json, pathlib, time, zlib, hashlib, statistics, collections, traceback
from fractions import Fraction
from time import perf_counter_ns as ns
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from prepare import P,now,new,read,h,module
assert P==ROOT
VER='.'.join(map(str,sys.version_info[:3]))
assert VER in {'3.10.11','3.12.14'}
series=sys.argv[2] if len(sys.argv)==3 else '.'
assert series=='.' or (series.isidentifier() and series.isascii())
D=ROOT/series
assert D.resolve()==D and D.is_dir()
CONTROL=ROOT.parent/'semantics'/'sem64.py'
FILES=['plan.md','registration.json','examples.py','cases.json','synthetic.json','relation64.py']
def pinfiles():
    ref=read(D/'registration.json')
    assert ref['control']==h(CONTROL)=='561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b'
    assert h(D/'plan.md')==ref['plan']
    pre=read(D/'cases.json')
    assert pre['plan']==h(D/'plan.md') and pre['generator']==h(D/'examples.py') and pre['synthetic_only']
    assert pre['registration']==h(D/'registration.json') and pre['synthetic_sha']==h(D/'synthetic.json')
    info={f:h(D/f) for f in FILES}
    return dict(code=info,control=h(CONTROL),runner=h(ROOT/'runner.py'),helper=h(ROOT/'prepare.py'))
def register():
    files=pinfiles()
    raw=(D/'relation64.py').read_bytes()
    compile(raw,'relation64.py','exec')
    co=zlib.compressobj(level=9,wbits=-15)
    n=len(co.compress(raw)+co.flush())
    info=dict(files=files,utc=now(),raw_bytes=len(raw),deflate_bytes=n,series=series,version=VER)
    print('registered',new(D/'pin.json',info),info)
def verify():
    assert read(D/'pin.json')['files']==pinfiles()
    return h(D/'pin.json')
def frac(n,d):
    r=Fraction(n,d) if d else Fraction()
    return dict(n=n,d=d,exact=str(r),decimal=float(r))
def check(z,a):
    assert isinstance(z,tuple) and len(z)==3 and z[0] in ('add','clear','keep')
    assert isinstance(z[1],int) and isinstance(z[2],int)
    assert 0<=z[1]<z[2]<=len(a) if z[0]=='add' else z[1:]==(0,0)
    return list(z)
def timing(f,task):
    name,d,a=task
    def step():
        t=ns()
        z=f(d,a)
        return ns()-t,check(z,a)
    first,z=step()
    warm=[];t=[]
    for buf,n in ((warm,10),(t,100)):
        for _ in range(n):
            dt,result=step()
            assert result==z
            buf.append(dt)
    p=sorted(t)
    chars=len(d)+len(a)
    return dict(name=name,chars=chars,doc=len(d),answer=len(a),result=z,first_ns=first,warmups_ns=warm,
                raw_ns=t,median_ns=frac(p[49]+p[50],2),p95_ns=p[94],max_ns=p[-1],
                us_per_kchar=frac(p[49]+p[50],2*chars))
def calc(ref,pred):
    assert len(ref)==len(pred)
    t=collections.Counter()
    errors=[]
    for q,z in zip(ref,pred):
        e=q['expect']
        expected=e[0]=='add'
        actual=z[0]=='add'
        key='TP' if actual and expected else 'FN' if expected else 'FP' if actual else 'TN'
        t[key]+=1
        t['N']+=1
        t['n_'+e[0]]+=1
        if e==z:t['exact_'+z[0]]+=1
        else:errors.append(q['idx'])
        t['false_clear']+=int(z[0]=='clear' and e[0]!='clear')
        if expected and actual:
            intersection=max(0,min(z[2],e[2])-max(z[1],e[1]))
            union=(e[2]-e[1])+(z[2]-z[1])-intersection
            t['coverage_half']+=int(2*intersection>=e[2]-e[1])
            t['iou_half']+=int(2*intersection>=union)
    tp,fp,fn,tn=(t[k] for k in ('TP','FP','FN','TN'))
    out={k:t[k] for k in ('N','TP','FP','FN','TN','n_add','n_keep','n_clear','false_clear','exact_add','exact_keep','exact_clear',
                               'coverage_half','iou_half')}
    out.update(precision=frac(tp,tp+fp),recall=frac(tp,tp+fn),F1=frac(2*tp,2*tp+fp+fn),FPR=frac(fp,fp+tn),
               exact_add_recall=frac(t['exact_add'],t['n_add']),clear_recall=frac(t['exact_clear'],t['n_clear']),
               clear_precision=frac(t['exact_clear'],t['exact_clear']+t['false_clear']),
               exact_all=frac(len(pred)-len(errors),len(pred)),errors=errors)
    for col in ('exact_add','coverage_half','iou_half'):
        hit=t[col]
        miss=t['n_add']-hit
        extra=tp+fp-hit
        out[col+'_spans']=dict(TP=hit,FP=extra,FN=miss,TN=None,F1=frac(2*hit,2*hit+miss+extra))
    return out
def scores(ref,pred):
    groups=sorted({q['tag'] for q in ref})
    group={}
    for k in groups:
        idx=[i for i,q in enumerate(ref) if q['tag']==k]
        group[k]=calc([ref[i] for i in idx],[pred[i] for i in idx])
    return dict(overall=calc(ref,pred),groups=group)
def short(out):
    print(out['N'],*(f'{k}={out[k]}' for k in ('TP','FP','FN','TN','false_clear','exact_add','exact_clear')),
          'F1',out['F1']['exact'],'exact',out['exact_all']['exact'])
def measure():
    pin=verify()
    report=D/('measurement-'+VER+'.json')
    assert not report.exists()
    log=dict(pin=pin,version=sys.version,utc_start=now(),series=series)
    try:
        table=read(D/'synthetic.json')
        data=table['cases']
        for i,q in enumerate(data):q['idx']=i
        t=ns()
        event=module(D/'relation64.py').inspect64
        log['module_load_ns']=ns()-t
        log['timing']=[timing(event,k) for k in table['timing']]
        for b in log['timing']:print(b['name'],b['result'],b['median_ns']['exact'],b['p95_ns'])
        t=ns()
        base=module(CONTROL).inspect64
        log['control_load_ns']=ns()-t
        log['invalid']=[check(event(d,a),a) for d,a in table['invalid']]
        predictions={};log['predictions']=predictions
        for key,fn in (('relation',event),('sem',base)):
            def run(q):
                return check(fn(q['doc'],q['answer']),q['answer'])
            seq=[run(q) for q in data]
            predictions[key]=seq
            reverse=[run(q) for q in reversed(data)]
            assert seq==reverse[::-1]
        pairs=list(zip(predictions['relation'],predictions['sem']))
        predictions['fallback']=[y if y[0]!='keep' else x for x,y in pairs]
        predictions['priority']=[x if x[0]!='keep' else y for x,y in pairs]
        log['scores']={k:scores(data,v) for k,v in predictions.items()}
        for key,v in log['scores'].items():
            print(key,end=' ')
            short(v['overall'])
        log['order_independent']=True
        log['utc_end']=now()
        assert verify()==pin
        print('saved',report.name,new(report,log))
    except BaseException:
        log.update(error=traceback.format_exc(),utc_end=now())
        print('failed',new(D/('error-'+VER+'.json'),log))
        raise
def compare():
    pin=verify()
    paths=[D/('measurement-'+v+'.json') for v in ('3.10.11','3.12.14')]
    a,b=map(read,paths)
    assert a['pin']==pin==b['pin']
    eq={k:a[k]==b[k] for k in ('predictions','invalid','scores','order_independent')}
    eq['time_decisions']=[v['result'] for v in a['timing']]==[v['result'] for v in b['timing']]
    y=a['scores']['relation']['overall']
    gate=dict(no_failed_inputs=all(r==['keep',0,0] for x in (a,b) for r in x['invalid']),
              matches_all=all(eq.values()),order=a['order_independent'] and b['order_independent'],
              no_false_add=y['FP']==0,no_false_clear=y['false_clear']==0,
              exact_recall_4_5=(5*y['exact_add']>=4*y['n_add']))
    metric={k:v['overall'] for k,v in a['scores'].items()}
    result=dict(pin=pin,series=series,utc=now(),eq=eq,gate=gate,passed=all(gate.values()),
                source={v.name:h(v) for v in paths},metrics_310=metric,
                speed_target=[z['timing'][0]['us_per_kchar']['decimal']<=200 for z in (a,b)])
    print('saved',new(D/'summary.json',result),eq,gate,'PASS' if result['passed'] else 'FAIL')
if __name__=='__main__':{'register':register,'measure':measure,'compare':compare}[sys.argv[1]]()
