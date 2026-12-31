"""Validated extension of series65.py for pre-registered post-processing of the same select outputs."""
from series65 import *
import ridgeload65 as cx
GP_SIG="8e8f327b065fba8ecf9185d53077c51299e883854f2172f6763510d04bbfdf0d"
GP_TAG="a1"
from importlib import import_module
from functools import lru_cache
import series65 as first
THIS=Path(__file__).resolve()
def read_item(name):
    assert re.fullmatch('[a-z0-9]+',name)
    p=U/name/'entry.json';spec=read(p)
    assert spec['id']==name and spec['source']==PROOF and spec['replay']==REPLAY and spec['plan']==PLAN
    assert spec['script']==sha(THIS)
    assert sha(first.PROGRAM)=='8622d830ef685229a1dff93e091e395bc6735aadf58b0f8b50664249ac10ce56'
    for n,h in spec['signed'].items():
        assert (U/n).resolve()==U/n and U in (U/n).parents and sha(U/n)==h,n
    for family in ['fix','support']:
        n,h,r,th=ART[family]
        assert sha(U/n)==h and sha(U/family/'registration.json')==r and sha(U/('test'+family+'65.py'))==th
    assert sha(U/name/'registration.json')==spec['registered']
    reg=read(U/name/'registration.json')
    assert reg['plan']==sha(U/name/'plan.md') and reg['base']==PLAN and reg['registration']==rp.REG and reg['replay']==REPLAY
    assert re.fullmatch('[a-z0-9_]+',spec['module']) and name+'/'+spec['module']+'.py' in spec['signed']
    assert spec['signed']['gfit/'+GP_TAG+'/complete.json']==GP_SIG
    assert spec['signed']['credit/a1/complete.json']==cx.CRE and spec['signed']['credload65.py']==sha(Path(cx.parent.__file__))
    assert spec['signed']['ridge/a1/complete.json']==cx.RANK and spec['signed']['ridgeload65.py']==sha(Path(cx.__file__))
    cx.context_init(GP_SIG,GP_TAG)
    module=import_module(name+'.'+spec['module'])
    options=module.menu()
    assert options[0]==module.BASE and len(options)==spec['count'] and all(0<=z<len(options) for z in spec['diagnostics'])
    assert sha(rp.LANE/'complete.json')==PROOF
    proof=read(rp.LANE/'complete.json')
    rp.verify_start(REPLAY)
    assert proof['begin']==REPLAY and proof['call_count']==4408 and proof['checks']==8816
    for k,h in proof['fits'].items():assert sha(rp.RUN/'first'/k/'complete.json')==h
    for k,h in proof['reports'].items():
        path=rp.LANE/k/'complete.json'
        assert h==sha(path)
        r=read(path)
        assert r['comparison']['different']==0 and len(set(r['cache'].values()))==1
    return spec,sha(p),module,options,proof
def start_run(name,tag):
    spec,entry,mod,menu,proof=read_item(name)
    assert re.fullmatch('[a-z0-9]+',tag)
    out=U/name/tag
    out.mkdir()
    m=once(out/'menu.json',dict(parameters=menu))
    a=dict(utc=now(),stage=name,tag=tag,plan=sha(out.parent/'plan.md'),registration=spec['registered'],entry=entry,
      baseline=PROOF,menu=m,options=len(menu),processor=spec['signed'],script=sha(THIS),schemes=SCHEMES,
      protocol_version='1.0.0',use_train_only=True)
    begin=once(out/'start.json',a)
    print('Registered',name,len(menu),begin,now(),flush=True)
    return spec,out,mod,menu,begin,proof
def validated_fast(s,folds):
    f={}
    for k in range(5):
        key=s+str(k)
        numbers=role(folds[s],k)
        x,info,h=rp.fitting(key,numbers)
        assert h==read(rp.LANE/'complete.json')['fits'][key] and sum(map(len,numbers))==551
        assert info['part']['fast']==read(U/'duo/registration.json')['fast'][key]
        f[k]=tuple(tuple(row) for row in x['base']['fast'])
        assert digest(f[k])==info['part']['fast']
        f[k]=(f[k],cx.load(key,info,GP_SIG,GP_TAG))
    return f
def evaluate_c(mod,menu,g,folds,s,known):
    weight=validated_fast(s,folds)
    raw=raw_inputs(g,folds,s,'C')
    indices=[(x-1)%5 for x in folds[s]]
    totals=np.zeros((5,len(menu),25),np.int64)
    rows=measurements=0
    for i,(pair,ob,k) in enumerate(zip(g,raw,indices,strict=True)):
        a=pair['model_output'];d=pair['document_text'];spans=ob['spans']
        audit=independent.evidence(pair)
        memo={}
        def measure(vals):
            key=independent.tos(vals)
            if key not in memo:
                stat=tuple(contribution(pair,key))
                assert stat==audit(key) and len(stat)==25
                memo[key]=stat
            return memo[key]
        with lexical_session():
            expected=rule53.transform(spans,a,d)
            st=mod.Evidence(spans,a,d,weight[k])
            values=mod.grid(spans,a,d,measure,fast=weight[k],prepared=st)
            ids={0,1,len(menu)-1,(113*i+97)%len(menu),(229*i+1009)%len(menu)}
            for idx in ids:
                pred=stable(st.use(menu[idx]),a)
                if idx==0:assert pred==expected
                assert tuple(values[idx])==measure(pred),(s,idx)
            if i%31==0:
                probe=(29*i+395)%len(menu)
                assert st.use(menu[probe])==mod.restore(spans,a,d,menu[probe],fast=weight[k])
        assert tuple(values[0])==measure(expected)
        assert values.shape==(len(menu),25) and values.dtype in (np.int64,np.int32)
        totals[k]+=values
        measurements+=len(memo)
        rows+=1
        if rows%250==0:print(s,'C',rows,'exact counter evaluations',measurements,now(),flush=True)
    assert rows==551 and totals[:,0,:].tolist()==known['folds']
    return totals,dict(rows=rows,unique_evaluations=measurements,logical_calls=rows*len(menu))
@lru_cache(maxsize=120000)
def exact(args):
    return priority(args,0)[:2]
def bound(rows,i):
    key=tuple(tuple(int(x) for x in r) for r in rows)
    return (*exact(key),-int(i))
def choose(name,out,menu,begin,grids,spec):
    paths={}
    for s,arr in grids.items():paths[s]=save_bytes(out/('C-'+s+'.i4'),arr.astype('<i4').tobytes('C'))
    sums=[grids[s].sum(axis=0,dtype=np.int64) for s in SCHEMES]
    indices=range(len(menu))
    keys=[bound([m[i] for m in sums],i) for i in indices]
    order=sorted(indices,key=lambda x:keys[x],reverse=True)
    overall=order[0]
    nested={}
    for s,arr in grids.items():
        nested[s]=[max(indices,key=lambda i:bound([arr[k,i]],i)) for k in range(5)]
        for k,i in enumerate(nested[s]):
            assert bound([arr[k,i]],i)==priority([arr[k,i]],i)
    assert keys[overall]==priority([m[overall] for m in sums],overall)
    ranks=[dict(place=j+1,index=i,M=serialrank(keys[i])[0],S=serialrank(keys[i])[1]) for j,i in enumerate(order)]
    manifest=once(out/'ranking.json',dict(begin=begin,ordered=ranks))
    content=dict(utc=now(),name=name,script=sha(THIS),begin=begin,source=PROOF,order=manifest,files=paths,
        fixed=overall,params=menu[overall],rank=serialrank(keys[overall]),nested=nested,
        inspected=sorted({0,overall,*spec['diagnostics']}),no_T_used=True)
    seal=once(out/'choice.json',content)
    print('C selected',name,overall,menu[overall],nested,seal,now(),flush=True)
    return content,seal
def scores_for(name,mod,content,g,folds,s,part,menu,grids,old):
    weight=validated_fast(s,folds)
    raw=raw_inputs(g,folds,s,part)
    assignment=[(x-1)%5 if part=='C' else x for x in folds[s]]
    def sublabel(x):return 'rule53' if x==0 else 'rule53-'+name+'-'+str(x)
    cases={sublabel(idx):[idx]*5 for idx in content['inspected']}
    cases['rule53-'+name+'-nested']=content['nested'][s]
    preds={key:[] for key in cases}
    for pair,item,k in zip(g,raw,assignment,strict=True):
        a=pair['model_output'];d=pair['document_text'];spans=item['spans']
        with lexical_session():
            previous={}
            st=mod.Evidence(spans,a,d,weight[k])
            for b,arr in cases.items():
                idx=arr[k]
                if idx not in previous:
                    output=st.use(menu[idx])
                    stable(output,a)
                    if idx==0:assert output==rule53.transform(spans,a,d)
                    previous[idx]=output
                preds[b].append(previous[idx])
    reports={}
    for tag,p in preds.items():
        result=block(g,p,folds,s,part)
        if part=='C':assert all(result['folds'][k]==grids[s][k,idx].tolist() for k,idx in enumerate(cases[tag]))
        if tag=='rule53':assert result==old
        if tag==sublabel(1):assert result==read(U/'width/a1/complete.json')['methods']['rule53-width-347'][s+'.'+part]
        if tag==sublabel(2):assert result==read(U/'pair/a1/complete.json')['methods']['rule53-pair-13763'][s+'.'+part]
        if tag==sublabel(3):assert result==read(U/'balance/a1/complete.json')['methods']['rule53-balance-9827'][s+'.'+part]
        if tag==sublabel(4):assert result==read(U/'review/a1/complete.json')['methods']['rule53-review-580'][s+'.'+part]
        if tag==sublabel(5):assert result==read(U/'shift/a1/complete.json')['methods']['rule53-shift-720'][s+'.'+part]
        if tag==sublabel(6):assert result==read(U/'shield/a1/complete.json')['methods']['rule53-shield-8386'][s+'.'+part]
        reports[tag]=result
    for tag,numbers in cases.items():
        for k,j in enumerate(numbers):
            if j>=7:assert reports[sublabel(6)]['folds'][k][16:20]==reports[tag]['folds'][k][16:20]
    best=sublabel(content['fixed'])
    report=reports[best]
    print(s,part,best,report['total'],report['accept'],now(),flush=True)
    return reports
def run(name,tag):
    spec,out,mod,menu,begin,ref=start_run(name,tag)
    g,t,f,groups,meta=train_only()
    current=ref['methods']['ref61-rule53']
    grids={};checks={}
    for s in SCHEMES:
        grids[s],checks[s]=evaluate_c(mod,menu,g,f,s,current[s+'.C'])
    content,seal=choose(name,out,menu,begin,grids,spec)
    methods={}
    for part in ('C','T'):
        for s in SCHEMES:
            assert sha(out/'choice.json')==seal and sha(THIS)==content['script']
            key=s+'.'+part
            reports=scores_for(name,mod,content,g,f,s,part,menu,grids,current[key])
            for code,r in reports.items():methods.setdefault(code,{})[key]=r
    assert all(len(r)==4 for r in methods.values())
    assert 1 in spec['diagnostics']
    assert sha(rp.LANE/'complete.json')==PROOF
    assert spec==read_item(name)[0]
    table=tables(methods,O/name/tag)
    evidence=dict(utc=now(),method=name,label=tag,start=begin,selection=seal,registered=spec['registered'],checks=checks,
        script=sha(THIS),files=table,source=PROOF,methods=methods,train_only=True)
    print('Completed rule53',name,once(out/'complete.json',evidence),now(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
