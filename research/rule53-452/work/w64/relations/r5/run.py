"""Frozen multi-series comparison for relation64 R5. Full raw decisions included."""
import sys, pathlib, zlib, traceback, collections, hashlib
from time import perf_counter_ns as ns
D=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from prepare import P,h,read,new,now,module
from runner import frac,VER,CONTROL,check,timing,scores,short
assert D==P/'r5' and len(sys.argv)==2
DIRS={'main':P,'challenge':P/'challenge','fresh':P/'r2','novel':P/'r3','hard':P/'r4','fast':D}
VERS=('3.10.11','3.12.14')
def inputs():
    assert h(P/'r4'/'summary.json')=='95e74eb7f22de5d1b53e5ecc00b2918e488b1b59bb738c487ccf8792d22e6efe'
    assert h(P/'r4'/'relation64.py')=='19cac4bc6eef8a4afcb067de763c73a8d9e57680c580bb97cce24366361a95c1'
    assert h(P/'r3'/'summary.json')=='8d21e1721b14bfe9d484e4f6abfe2f165df28b0a1a674c399d6ce0da1d338648'
    assert h(P/'r3'/'relation64.py')=='2b579e1fae0c4f062459cb1eea4507b3b53ae7ce3fa8e8727c13a8ec83d160e8'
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
        if name!='fast':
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
    if name!='fast':
        prev=read(p/('measurement-'+VER+'.json'))
        if name in ('fresh','novel','hard'):prev=prev['series'][name]
        assert pred['sem']==prev['predictions']['sem']
    pairs=list(zip(pred['relation'],pred['sem']))
    pred['priority']=[x if x[0]!='keep' else y for x,y in pairs]
    pred['fallback']=[y if y[0]!='keep' else x for x,y in pairs]
    pred['route']=[x if flag else y for flag,(x,y) in zip(scopes,pairs)]
    log['scores']={key:scores(cases,seq) for key,seq in pred.items()}
    for k,u in log['scores'].items():
        print(k,end=' ');short(u['overall'])
    log['order_independent']=True
    log['same_control_as_prior']=name!='fast'
def regression(name,old,log):
    cases=read(DIRS[name]/'synthetic.json')['cases']
    for i,q in enumerate(cases):q['idx']=i
    if name!='fast':
        prev=read(P/'r4'/('measurement-'+VER+'.json'))['series'][name]
        assert prev['predictions']['sem']==log['predictions']['sem']
        prior={k:prev['predictions'][k] for k in ('relation','route')}
    else:
        prior={'relation':[],'route':[]}
        for i,q in enumerate(cases):
            d,a=q['doc'],q['answer']
            op,flag=old.probe64(d,a)
            assert op==old.inspect64(d,a)
            z=check(op,a)
            prior['relation'].append(z)
            prior['route'].append(z if flag else log['predictions']['sem'][i])
    log['reference']=prior
    log['reference_scores']={k:scores(cases,pred) for k,pred in prior.items()}
    diffs=log['differences']={}
    for k,before in prior.items():
        after=log['predictions'][k]
        rows=[(i,q['expect'],x,y) for i,(q,x,y) in enumerate(zip(cases,before,after)) if x!=y]
        diffs[k]=dict(changed=[i for i,e,x,y in rows],lost=[i for i,e,x,y in rows if e==x and e!=y],
                      recovered_add=[i for i,e,x,y in rows if e==y and e[0]=='add'],
                      recovered_other=[i for i,e,x,y in rows if e==y and e[0]!='add'])
        print('delta',k,{f:len(v) for f,v in diffs[k].items()})
def paired(task,old,mod):
    name,d,a=task
    fns=[old.inspect64,mod.inspect64]
    seq=[[],[]]
    ops=[None,None]
    for i in range(111):
        for j in ((0,1) if i%2==0 else (1,0)):
            f=fns[j]
            t=ns()
            z=f(d,a)
            seq[j].append(ns()-t)
            z=check(z,a)
            if i==0:ops[j]=z
            else:assert z==ops[j]
    assert ops[0]==ops[1]
    out=dict(name=name,result=ops[0],chars=len(d)+len(a))
    for key,t in zip(('r4','r5'),seq):
        v=sorted(t[11:])
        out[key]=dict(first_ns=t[0],warmups_ns=t[1:11],raw_ns=t[11:],median_ns=frac(v[49]+v[50],2),
                      p95_ns=v[94],max_ns=v[-1],us_per_kchar=frac(v[49]+v[50],2*out['chars']))
    print('timing',name,out['r4']['median_ns']['exact'],out['r5']['median_ns']['exact'])
    return out
def mechanical(table,mod,base):
    outside=[]
    for d,a in table['outside']:
        op,flag=mod.probe64(d,a)
        answer=check(op,a)
        ctrl=check(base(d,a),a)
        route=answer if flag else ctrl
        outside.append([answer,flag,ctrl,route])
    probes=table['mechanics']
    def one(pair):
        d,a=pair
        z,f=mod.probe64(d,a)
        assert z==mod.inspect64(d,a) and type(f) is bool
        return [check(z,a),f]
    raw=[one(pair) for pair in probes]
    reverse=[one(pair) for pair in reversed(probes)]
    deltas=[]
    for i,((d,a),(z,flag)) in enumerate(zip(probes,raw)):
        if len(a)>4093:continue
        expected=[z[0],z[1]+3,z[2]+3] if z[0]=='add' else z
        shifted=one((d,'   '+a))
        if [expected,flag]!=shifted:deltas.append([i,shifted])
    import json
    digest=lambda x:hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode('utf8')).hexdigest()
    return dict(outside=outside,outside_counts=collections.Counter(t[2][0] for t in outside),
                outside_bad=[i for i,(z,f,c,r) in enumerate(outside) if f or z!=['keep',0,0] or c!=r],
                mechanical=raw,mechanical_counts=collections.Counter(t[0][0] for t in raw),
                inputs_sha=digest(probes),outputs_sha=digest(raw),reverse_ok=reverse[::-1]==raw,
                shifted=sum(len(a)<=4093 for d,a in probes),shift_mismatches=deltas,
                no_filter_loss=all(mod._possible(v) for v in mod._ACTION))
def splitter(old,mod,table):
    import json
    bad=[];stats=collections.Counter();digest=hashlib.sha256()
    def inspect(group,i,s):
        left=list(old._split(s));right=list(mod._split(s))
        stats[group]+=1
        if left!=right:bad.append([group,i])
        for j,k,t in right:assert s[j:k]==t and t==t.strip() and j<k
        digest.update(json.dumps(right,ensure_ascii=False,separators=(',',':')).encode('utf8'))
        digest.update(b'\n')
    for g,p in DIRS.items():
        for i,q in enumerate(read(p/'synthetic.json')['cases']):
            inspect(g,i*2,q['doc']);inspect(g,i*2+1,q['answer'])
    for g in ('mechanics','outside'):
        for i,(d,a) in enumerate(table[g]):
            inspect(g,i*2,d);inspect(g,i*2+1,a)
    for i,s in enumerate(table['delimiters']):inspect('delimiters',i,s)
    return dict(counts=stats,total=sum(stats.values()),different=bad,checksum=digest.hexdigest())
def adjunct(log,old,mod,table):
    prev=read(P/'r4'/('measurement-'+VER+'.json'))['tech']
    log['equal_R4_mechanical']=all(log[k]==prev[k] for k in ('inputs_sha','outputs_sha','outside','mechanical','shift_mismatches'))
    log['splitter']=splitter(old,mod,table)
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
        old=module(P/'r4'/'relation64.py')
        for name,p in DIRS.items():
            print(VER,name)
            info=log['series'][name]={}
            evaluate(name,p,mod,base,info)
            regression(name,old,info)
        table=read(D/'synthetic.json')
        log['timing_paired']=[paired(t,old,mod) for t in table['timing']]
        log['tech']=mechanical(table,mod,base)
        adjunct(log['tech'],old,mod,table)
        print('tech', {k:v for k,v in log['tech'].items() if k not in ('outside','mechanical')})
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
        same={k:u[k]==v[k] for k in ('scope','invalid','invalid_scope','predictions','scores','order_independent','reference','reference_scores','differences')}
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
    same_tech=a['tech']==b['tech']
    ok=all(t['tech']['reverse_ok'] and not t['tech']['outside_bad'] and not t['tech']['shift_mismatches']
           and t['tech']['no_filter_loss'] and t['tech']['equal_R4_mechanical']
           and not t['tech']['splitter']['different'] for t in (a,b))
    out['technical']=dict(matches=same_tech,tests=ok)
    faster=[]
    ordinary=[]
    for record in (a,b):
        rates=record['timing_paired']
        assert rates[2]['name']=='длинная помеха'
        assert rates[0]['name']=='обычный' and rates[3]['name']=='длинный с действием'
        for pos in (0,3):faster.append(rates[pos]['r5']['median_ns']['n']<rates[pos]['r4']['median_ns']['n'])
        ordinary.append(rates[0]['r5']['us_per_kchar']['decimal']<=200)
    out['timing']=dict(faster=faster,ordinary=ordinary)
    admissible=out['admissible']={}
    for key in ('relation','route'):
        improvements=sum(len(o['differences'][key]['recovered_add']) for o in a['series'].values())
        losses=sum(len(o['differences'][key]['lost']) for o in a['series'].values())
        for name,p in DIRS.items():
            prior=a['series'][name]['reference_scores'][key]['overall']
            independent(read(p/'synthetic.json')['cases'],a['series'][name]['reference'][key],prior)
            s=out['series'][name]
            s.setdefault('r4',{})[key]=prior
            s.setdefault('differences',{})[key]=a['series'][name]['differences'][key]
        admissible[key]=dict(all_series=gate[key],matches=same_tech,tech=ok,no_regression=losses==0,
            recovered=improvements>0,faster=all(faster),speed=all(ordinary) and all(all(v['speed_target']) for v in out['series'].values()))
        print('admission',key,admissible[key],improvements,'lost',losses)
    out['passed']=gate
    out['recommended']={k:all(t.values()) for k,t in admissible.items()}
    print('summary',new(D/'summary.json',out),gate)
if __name__=='__main__':{'measure':measure,'compare':compare,'register':register}[sys.argv[1]]()
