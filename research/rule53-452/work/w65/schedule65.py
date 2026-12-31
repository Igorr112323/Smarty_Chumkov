"""Scheduled comparison only. Freeze both stages before applying them to C, then T."""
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
def check_lock(name,mod,menu,spec):
    assert name=='vessel' and spec['diagnostics']==[1]
    d=U/name
    lock=read(d/'lock.json')
    assert lock['no_T_used'] and lock['no_reranking'] and lock['train_only']
    family=lock['family'];assert re.fullmatch('[a-z0-9]+',family)
    series=U/family
    assert Path(mod.parent.__file__).resolve()==series/(lock['core_module']+'.py')
    assert sha(series/'portable.json')==lock['portable']
    assert re.fullmatch('checkpoint[0-9]+',lock['cohort'])
    board=O/lock['cohort']
    assert sha(board/'proof.json')==lock['proof'] and sha(board/'selection.json')==lock['cohort_selection']
    proof=read(board/'proof.json');order=read(board/'selection.json')
    assert proof['selection']==lock['cohort_selection'] and proof['rank_verified']==order['variants']==lock['variants']
    assert proof['best']==order['best']==lock['method'] and order['ordered'][0]==family and order['decision']=='C_only'
    selected=order['registered_in_order'][family]
    base=series/'a1'
    assert selected['run']=='a1'
    assert selected['choice']==lock['core_choice']==sha(base/'choice.json')==read(base/'complete.json')['selection']
    assert selected['closed']==lock['core_closed']==sha(base/'complete.json')
    assert lock['core_menu']==sha(base/'menu.json')==read(base/'start.json')['menu']
    assert lock['core_module']==read(series/'entry.json')['module']
    choice=read(base/'choice.json')
    assert choice['no_T_used'] and choice['order']==sha(base/'ranking.json')
    number=choice['fixed']
    assert number==lock['core_fixed']==selected['fixed']==read(base/'ranking.json')['ordered'][0]['index']
    assert choice['nested']==lock['core_nested']==selected['nested_ids']
    available=read(base/'menu.json')['parameters']
    seq=list(dict.fromkeys([number,*(idx for s in SCHEMES for idx in choice['nested'][s])]))
    assert seq==lock['indices'] and choice['params']==available[number]
    assert jbytes(lock['inputs'])==jbytes({str(i):available[i]for i in [0,*seq]})
    opts=[[-1,0,*available[0]],[0,number,*available[number]],[1,number,*available[number]]]
    opts.extend([flag,j,*available[j]]for flag in [1,0]for j in seq[1:])
    assert jbytes(opts)==jbytes(menu)
    assert len(menu)==len(set(menu))
    assert len(menu)==1+2*len(seq)
    for n,h in read(d/'registration.json')['inputs'].items():assert sha(U/n)==h
    assert read(d/'portable.json')['modules']==read(series/'portable.json')['modules']+['clauses/facts65.py','clauses/resolve65b.py','vessel/integrate65.py']
    return lock,base
def closed(name,out,menu,begin,lock):
    link=sha(out.parent/'lock.json')
    table={tuple(row[:2]):i for i,row in enumerate(menu)}
    paths=lambda f:{s:[table[(f,j)]for j in lock['core_nested'][s]]for s in SCHEMES}
    start=read(out/'start.json')
    assert start['menu']==sha(out/'menu.json') and sha(out/'start.json')==begin
    plan=dict(utc=now(),fixed=2,nested=paths(1),before=paths(0),lock=link,menu=start['menu'],begin=begin)
    order=once(out/'schedule.json',plan)
    content=dict(utc=now(),name=name,script=sha(THIS),begin=begin,source=PROOF,order=order,
        fixed=2,params=menu[2],nested=plan['nested'],before=plan['before'],lock=link,
        inspected=[0,1,2],no_T_used=True)
    seal=once(out/'choice.json',content)
    print('Closed before C',name,lock['method'],link,order,seal,now(),flush=True)
    return content,seal
def scores_for(name,mod,choice,g,folds,s,part,menu,core,old,lock,groups):
    weight=validated_fast(s,folds)
    raw=raw_inputs(g,folds,s,part)
    ks=[(x-1)%5 if part=='C' else x for x in folds[s]]
    prefix='rule53-'+name+'-'
    cases={'rule53':[0]*5,prefix+'1':[1]*5,prefix+'2':[2]*5,prefix+'before':choice['before'][s],prefix+'nested':choice['nested'][s]}
    preds={key:[] for key in cases}
    count=0
    for i,(pair,item,k) in enumerate(zip(g,raw,ks,strict=True)):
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
                    count+=1
                preds[b].append(previous[idx])
        for idx,vals in previous.items():
            with lexical_session():
                control=mod.restore(spans,a,d,menu[idx],fast=weight[k])
                assert jbytes(stable(control,a))==jbytes(vals),(s,part,k,idx)
        if (i+1)%200==0:print('Validated',s,part,i+1,count,now(),flush=True)
    assert len(g)==len(raw)==len(ks)==551 and 1653<=count<=2755
    reports={code:block(g,p,folds,s,part)for code,p in preds.items()}
    key=s+'.'+part
    assert reports['rule53']==old[key]
    assert reports[prefix+'1']==core[lock['method']][key]
    assert reports[prefix+'before']==core['rule53-'+lock['family']+'-nested'][key]
    for f,tag,use in [(1,'nested',2),(0,'before',1)]:
        for k,idx in enumerate(cases[prefix+tag]):
            assert menu[idx][0]==f and menu[idx][1]==lock['core_nested'][s][k]
            if idx==use:assert reports[prefix+tag]['details'][k]==reports[prefix+str(use)]['details'][k]
    print('Verified',s,part,count,now(),flush=True)
    intervals=None
    if part=='T':
        from uncertainty import interval65
        assert Path(interval65.__file__).resolve()==U/'uncertainty/interval65.py'
        observed={name:independent.matrix(g,p)for name,p in preds.items()}
        observed['ref61-raw']=independent.matrix(g,[r['spans']for r in raw])
        for tag,m in observed.items():
            previous=reports[tag] if tag in reports else read(rp.LANE/'complete.json')['methods']['ref61-raw'][key]
            assert digest(m)==previous['observations'] and list(independent.total(m))==previous['total']
        intervals=interval65.compute({k:[list(map(int,x)) for x in mat] for k,mat in observed.items()},[list(map(int,v))for v in groups],base='rule53')
        assert intervals['group_count']==533 and all(intervals['checks'].values())
        assert intervals['totals']=={name:list(independent.total(m)) for name,m in observed.items()}
    return reports,dict(rows=551,logical_calls=551*len(cases),unique_evaluations=count),intervals
def run(name,tag):
    spec,out,mod,menu,begin,ref=start_run(name,tag)
    lock,core=check_lock(name,mod,menu,spec)
    content,seal=closed(name,out,menu,begin,lock)
    g,t,f,groups,meta=train_only()
    current=ref['methods']['ref61-rule53']
    old=read(core/'complete.json')['methods']
    methods={};checks={};record={};signed={};risk={}
    for part in ('C','T'):
        if part=='T':
            assert sha(out/'C-done.json')==signed['C']
        for s in SCHEMES:
            assert sha(out/'choice.json')==seal and sha(THIS)==content['script']
            assert sha(out/'schedule.json')==content['order'] and sha(out.parent/'lock.json')==content['lock']
            key=s+'.'+part
            results,account,intervals=scores_for(name,mod,content,g,f,s,part,menu,old,current,lock,groups)
            if part=='T':
                assert isinstance(intervals,dict)
                risk[s]=once(out/('intervals-'+s+'.json'),dict(methods=intervals,scheme=s,part='T',start=begin,issued=seal))
            else:assert intervals is None
            if part=='C':checks[s]=account
            record[key]=account
            for code,r in results.items():methods.setdefault(code,{})[key]=r
        signed[part]=once(out/(part+'-done.json'),dict(utc=now(),locked=seal,checks=record,hash=digest(methods)))
    assert all(len(r)==4 for r in methods.values()) and len(methods)==5
    assert sha(rp.LANE/'complete.json')==PROOF
    assert spec==read_item(name)[0] and (lock,core)==check_lock(name,mod,menu,spec)
    table=tables(methods,O/name/tag)
    evidence=dict(utc=now(),method=name,label=tag,start=begin,selection=seal,registered=spec['registered'],checks=checks,
        script=sha(THIS),files=table,source=PROOF,methods=methods,train_only=True,signed=signed,control=record,bootstrap=risk)
    print('Completed rule53',name,once(out/'complete.json',evidence),now(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
