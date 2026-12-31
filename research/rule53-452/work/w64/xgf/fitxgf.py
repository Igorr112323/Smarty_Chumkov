"""XGF study. Only the authenticated train registry helper is used."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util,time
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp';X=W/'xx';A=W/'xga'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgf') and D==Path.cwd() and __debug__
assert Path(os.environ['WORK64'])==W and sys.version_info[:3]==(3,12,14) and sys.dont_write_bytecode
assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'))
assert all(Path(os.environ[k]).resolve().is_relative_to(D) for k in ('TMP','TEMP','TMPDIR'))
def boundary(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system'):raise PermissionError('XGF offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGF scope')
sys.addaudithook(boundary)
sys.path[:0]=[str(D),str(W),str(P),str(X),str(A)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='d493cb26b607b9c0698b0ced38a98cdbb6faa04441669a9ba7612e4d5800d988'
assert sha(D/'registration.json')=='2ceaf03c98b3740327ae38d7e33795fa690c203abefa3f5b3e64089ea430a0bf'
reg=read(D/'registration.json')
assert reg['review']==sha(W/'review/plan.md') and reg['flow']==sha(W/'flow64.py')
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for n,h in parent['inputs'].items():assert sha(W/n)==h
for f in sorted((M/'xmportable').glob('*.py')):
    for folder in (M/'transport/spanver',P/'transport/spanver'):
        assert sha(folder/f.name)==sha(f)
assert sha(P/'transport/spanver/xp64.py')==sha(P/'xp64.py')
work=W/'review/working-0290252.json'
assert sha(work)=='341c0c5071ca59a908192f4eae49b708a7f42ac2fc3ba18479cd3d2f49d36e87'
known=read(work)
assert known['registration']==sha(W/'registration.json')==reg['registration']
assert known['plan']==sha(W/'plan.md') and known['head']==read(W/'registration.json')['base']
for rel,h in known['evaluation'].items():assert sha(ROOT/rel)==h
assert reg['qualification']==sha(W/'qualification/plan.md')
assert sha(X/'complete.json')==reg['xx']=='a5927fc10fce7e14d0893827a642f49eb317eb918876e261e0574a58e8cde3d2'
assert sha(X/'lossxx.py')=='14351531d88a9dfde70724ffe759701d498d4941058ce69464fe18823225e446'
assert sha(X/'xx64.py')=='dfe0071c8d33ba317acaa3131f626a0bbff817c605bf35a16e1d1f1965c28b90'
assert sha(X/'results.json')==read(X/'complete.json')['results']
for p,h in read(X/'start.json')['inputs'].items():assert sha(W/p)==h
assert sha(A/'complete.json')==reg['xga']=='5cc27c59c410c8a3114ad41daa32a56dc92f80003dbd3a1c0f50e3e3bae07a78'
assert sha(A/'fitxga.py')=='8a356c1f514b5f01b4595a783a851fef23045eb32bc6572021a668f268e6f7fe'
assert sha(A/'xga64.py')=='06c2746f52aeaf9f76f4377edef66f44bbb1e154d2f85917f50ca70db1d435b6'
assert sha(A/'results.json')==read(A/'complete.json')['results']
assert reg['context']==sha(D/'context.ps1')
for p,h in read(A/'start.json')['inputs'].items():assert sha(W/p)==h
import fitxp as fp
import lossxgf as head
import lossxx as loss
import fitxga as ga
fm=fp.fm
assert ga.fm is fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xx64.py',(X/'xx64.py').read_bytes())
save_bytes(D/'core/spanver/xgf64.py',(D/'xgf64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xgfcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgfcore']=pkg
spec.loader.exec_module(pkg)
from xgfcore import xgf64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgf64.py'
CONTROL={0:('xx',1208),1:('xga',159)}
MENU=[(i,-1,0,0,0) for i in CONTROL]+list(itertools.product(range(2),range(25),range(4),range(5),range(3)))
assert len(MENU)==len(set(MENU))==reg['count']==3002
def init():
    paths=[D/p for p in ('plan.md','registration.json','xgf64.py','checkxgf.py','lossxgf.py','fitxgf.py','proofxgf.py','context.ps1','synthetic.json')]
    paths+=sorted((D/'core/spanver').glob('*.py'))
    for base in (X,A):
        paths+=[W/p for p in read(base/'start.json')['inputs']]
        paths+=[base/p for p in ('complete.json','full.json','isolation.json','results.json','lock.json','menu.json','plan.md','start.json','registration.json','training.json')]
        paths+=[base/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[work,W/'qualification/plan.md',W/'registration.json',W/'plan.md']
    proof=read(D/'synthetic.json')
    for name,h in proof['files'].items():assert sha(D/name)==h
    source=[read(W/fam/'lock.json')['definitions'][str(i)] for fam,i in CONTROL.values()]
    assert source==[[2,1,1,0,1,1,2],[0,12,0,.70,2,3]]
    meta=dict(controls=CONTROL,control_recipes=source,laws=rt.LAWS,beta=rt.BETAS,costs=rt.COSTS,
           bonus=rt.BONUS,ridge=rt.RIDGE,scale=.08,features=42,max_atoms=10,
           versions=[sha(Path(p)) for p in (os.environ['PY10'],sys.executable)],language=sha(fm.V/'fitA63.py'),
           train_sources='XX core + v26 ranking only, all set labels in core',
           previous='exact independent retraining of XM, XP, XX, XGA')
    return begin(D,MENU,paths,meta)
def one_fit(tag,tr,g,fold,weights,prep,ids,keys,aux,extras):
    trained,details=ga.train(tag,tr,g,fold,weights,prep,ids,keys,extras,aux)
    old=read(A/'training.json')['folds'][tag] if tag!='full' else read(A/'full.json')['complete_train']
    assert sha(A/'models'/(tag+'.json'))==old['sha256']
    assert jbytes(trained)==jbytes(read(A/'models'/(tag+'.json')))
    assert jbytes(details)==jbytes(old['details'])
    assert old['fit_rows']==digest(tr)
    check={k:v for k,v in trained.items() if k!='qda'}
    notes=details['locations']
    base={k:v for k,v in check.items() if k!='locator'}
    xm={k:v for k,v in base.items() if k!='forest'}
    coord=[]
    for state,family in [(base,P),(xm,M),(check,X),(trained,A)]:
        h=sha(family/'models'/(tag+'.json'))
        known=read(family/'training.json')['folds'][tag] if tag!='full' else read(family/'full.json')['complete_train']
        assert h==known['sha256']
        assert hashlib.sha256(jbytes(state)+b'\n').hexdigest()==h
        coord.append(h)
    cond,proof=head.train(rt,aux,tr,fold,notes)
    return dict(check,setpost=cond),dict(original_hashes=coord,fit=notes,xga=digest(details),sets=proof)
def repeat(tag,tr,*args):
    stamp=D/'progress'/(tag+'.json')
    path=D/'models'/(tag+'.json')
    if stamp.exists():
        report=read(stamp)
        assert report['start']==sha(D/'start.json') and report['twice'] and report['fit_rows']==digest(tr)
        assert report['sha256']==sha(path)
        return read(path),report
    model,proof=one_fit(tag,tr,*args)
    other=one_fit(tag,tr,*args)
    assert jbytes([model,proof])==jbytes(other)
    h=write_json(path,model)
    report=dict(sha256=h,start=sha(D/'start.json'),n=len(tr),fit_rows=digest(tr),twice=True,details=proof)
    write_json(stamp,report)
    print('XGF',tag,'two identical fits','core',len(tr),'v26 admitted',proof['fit']['ranks']['allowed'],
          'mixed',proof['fit']['ranks']['aux'],h[:16],now(),flush=True)
    return model,report
def check_eligibility(aux,splits):
    expected={'v7':[141,136,135,148,145],'gkf':[143,159,152,142,135]}
    saved={}
    for s,f in splits.items():
        saved[s]=[]
        for k in range(5):
            tr,cal,test=role(f,k)
            allowed=aux.compatible(tr)
            assert len(allowed)==expected[s][k]
            by=[]
            for j in sorted(set(f[i] for i in tr)):
                inner=[i for i in tr if f[i]!=j]
                rows=aux.compatible(inner)
                assert set(rows)<=set(allowed)
                by.append(dict(excluded=j,n=len(inner),n_aux=len(rows),ids=digest(rows)))
            saved[s].append(dict(A=len(tr),C=len(cal),T=len(test),aux=len(allowed),ids=digest(allowed),inner=by))
    allrows=aux.compatible(list(range(551)))
    assert allrows==list(range(395))
    full=[len(aux.compatible([i for i in range(551) if splits['v7'][i]!=k])) for k in range(5)]
    proof=aux.summary(saved);proof.update(fit_full_aux=395,fit_full_exclusions=full,start=sha(D/'start.json'))
    old=read(X/'isolation.json')
    assert {k:v for k,v in proof.items() if k!='start'}=={k:v for k,v in old.items() if k!='start'}
    write_json(D/'isolation.json',proof)
    print('XGF isolation',expected,'full',full,now(),flush=True)
def calc_grid(views,g,cal):
    a=np.zeros((len(MENU),25),np.int32)
    for i in cal:
        code,mat=table(g[i])
        profiles,op=views[i]
        assert len(profiles)==1
        base=[rt.decide64(profiles,op,MENU[j]) for j in CONTROL]
        index={}
        values=[]
        for recipe in MENU:
            z=rt.decide64(profiles,op,recipe)
            assert bool(z)==bool(base[recipe[0]])
            if z not in index:index[z]=code(z)
            values.append(index[z])
        a+=mat()[values]
        profiles[0][2].clear()
    for j,recipe in enumerate(MENU):assert np.array_equal(a[j,16:20],a[recipe[0],16:20])
    return a
def diagnostics(arrays):
    totals=[a.sum(0,dtype=np.int64) for a in arrays.values()]
    diag={p+str(t):[j] for j,(p,t) in CONTROL.items()}
    ids=list(range(len(CONTROL),len(MENU)))
    diag['new_M']=ids
    diag['one_M']=[i for i in ids if MENU[i][3]==0]
    diag['many_M']=[i for i in ids if MENU[i][3]!=0]
    for t in range(5):diag['kind'+str(t)]=[i for i in ids if rt.LAWS[MENU[i][1]][0]==t]
    for c in range(2):diag['gate'+str(c)]=[i for i in ids if MENU[i][0]==c]
    best=choose(totals,ids,'M')
    c,l,b,k,d=MENU[best]
    for t in range(5):diag['cost'+str(t)]=[MENU.index((c,l,b,t,d))]
    diag['other_gate']=[MENU.index((1-c,l,b,k,d))]
    diag['previous_law']=[MENU.index((c,0,b,k,d))]
    multi=choose(totals,diag['many_M'],'M')
    c,l,b,k,d=MENU[multi]
    diag['many_paired_one']=[MENU.index((c,l,b,0,d))]
    return diag
def anchor(result):
    known={}
    for c,(fam,num) in CONTROL.items():
        prior=read(W/fam/'results.json')
        assert prior['lock']==sha(W/fam/'lock.json')
        for label,series in result['metrics'].items():
            old=prior['metrics'][label][str(num)]
            current=series[str(c)]
            for key in ('folds','total','coords'):assert current[key]==old[key],(fam,num,label,key)
            known[fam+str(num)+':'+label]=old['coords']
    return known
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxgf.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XGF',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False,isolation=sha(D/'isolation.json')))
    print('XGF finished',sha(D/'complete.json'),now(),flush=True)
def projected(model,recipe):
    out={k:model[k] for k in ('theta','conditional','heads','hist','whole')}
    rank,heads=model['locator'][1]
    out.update(recipe=recipe,forest={'W':model['forest']['W']},locator=[None,[rank,[None,heads[1]]]])
    if recipe[1]>0:
        kind=1+(recipe[1]-1)//6
        use=(kind-1)%2
        active=[None,None]
        active[use]=model['setpost'][use]
        out['setpost']=active
    return out
def synthetic():
    proofs={}
    for exe in (os.environ['PY10'],sys.executable):
        run=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'proofxgf.py')],cwd=D,
                stdout=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        entry=json.loads(run.stdout)
        proofs[entry['python']]=entry
    assert set(proofs)=={'3.10.11','3.12.14'}
    for field in ('support','posteriors','schedules','matching_examples'):
        assert len({t[field] for t in proofs.values()})==1
    print('XGF complete synthetic enumeration',proofs,now(),flush=True)
    original=read(X/'models/v70.json')
    xga=read(A/'models/v70.json')
    items=[
      ('На крыше установили насосы, подключили шланги и открыли кран. Работы планируют завершить к среде.','Договор заключили в конце месяца.'),
      ('Сотрудники библиотеки рассортировали записи. Были выданы читательские билеты.','У входа в библиотеку стояла высокая ёлка.'),
      ('Задание сдали утром.','Задание сдали утром.'),
      ('В коробке 12 бананов.','В коробке 13 бананов.'),
      ('Начало. Конец.','Искали.'),
      ('Приводится результат: лётчик выполнил разворот, выпустил шасси и сел. На улице было тепло. Запуск состоится завтра в 7 часов.','За два дня на станции побывал механик.'),
      ('Боль покупателя сосредоточена в ожидаемой стоимости. Кроме того, потери возместят позднее.','Условия по соглашению могут меняться.'),
      ('Как показал эксперимент, опыты с нагреванием вещества и изменением давления в колбе должны проводиться только в лаборатории. Также необходимо подготовить раствор, несколько колб и термометр.','Результаты исследования были опубликованы в марте.'),
      ('Конец','Начало'),
    ]
    training=[];inputs=[];st=collections.Counter()
    for j,(a,d) in enumerate(items):
        storage=rt.prep64(d,a)
        rec=storage[2][0];coords=rec[0];pair,events=storage[0][0]
        layout=rt._layout(a,pair,rec)
        assert all(h[0]>g[1]+1 for g,h in zip(coords,coords[1:]))
        extent=coords[-1][1]+1-coords[0][0]
        boundaries=[(coords[0][0],coords[-1][1])] if j%3==0 or len(coords)<=2 else [coords[-1]]
        if j%3==1 and len(coords)>2:boundaries.insert(0,coords[0])
        q=dict(pair_id='synthetic-'+str(j),model_output=a,document_text=d,clean=False,
               spans=[dict(start=x,end=y,type='unsupported_addition') for x,y in boundaries])
        target=head.projection(q,rec,layout,st)
        assert target is not None and abs(float(target.sum())-len(boundaries))<1.e-8
        values=rt.features(rec,layout,original['locator'][1][0],pair,events)
        training.append((layout[0],values,1.,target));inputs.append((a,d,q,storage))
    parameters,report=head.fit(rt,training)
    again=head.fit(rt,training)
    assert jbytes([parameters,report])==jbytes(again)
    model=dict(original,setpost=parameters)
    tests=controls=direct=0;active=0
    for a,d,q,storage in inputs:
        profiles,op=rt.generate64(a,storage,model)
        active+=int(profiles[0][1] is not None)
        prior=rt.xx.infer64(d,a,dict(original,recipe=(2,1,1,0,1,1,2)))
        old=ga.rt.infer64(d,a,dict(xga,recipe=(0,12,0,.70,2,3)))
        assert rt.decide64(profiles,op,MENU[0])==prior
        assert rt.decide64(profiles,op,MENU[1])==old
        controls+=2
        rows=calc_grid({0:(profiles,op)},[q],[0])
        ids={0,1,2,3001}|{2+((j*121+17)%3000) for j in range(40)}
        for index in sorted(ids):
            recipe=MENU[index]
            out=rt.decide64(profiles,op,recipe)
            assert tuple(rows[index])==tuple(contribution(q,out))
            assert out==rt.infer64(d,a,dict(model,recipe=recipe))
            assert out==rt.infer64(d,a,projected(model,recipe))
            direct+=1
        tests+=len(MENU)
    assert active and controls==2*len(items)
    keys=['fitxgf.py','checkxgf.py','proofxgf.py','xgf64.py','lossxgf.py','plan.md','registration.json']
    proof=dict(files={p:sha(D/p) for p in keys},examples=len(items),active=active,cases=tests,controls=controls,
               direct=direct,projections=dict(st),estimates=report,finite=proofs)
    h=write_json(D/'synthetic.json',proof)
    print('XGF synthetic examples',len(items),'active',active,'decisions',tests,'controls',controls,'direct',direct,'digest',h,now(),flush=True)
def main():
    command=sys.argv[1:]
    if command==['test']:synthetic();return
    if command==['check']:
        assert (D/'full.json').is_file()
        g,_,_,splits,_,_=source_train()
        check(g,splits);return
    assert command in (['fit'],['finish'])
    if command==['fit']:init()
    else:
        for p,h in read(D/'start.json')['inputs'].items():assert sha(W/p)==h
        assert sha(D/'registration.json')==read(D/'start.json')['registration']
    g,_,allrows,splits,groups,receipt=source_train()
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    extras=[ga.rt.prep64(row['document_text'],row['model_output']) for row in g]
    extended=[q[:3] for q in extras]
    prep=[(b,o) for b,o,_ in extended]
    assert all(len(b)==1 for b,_ in prep)
    aux=loss.Admission(rt.xx,g,allrows,groups,keys,extended,weights)
    check_eligibility(aux,splits)
    predictions={};arrays={};log={}
    if command==['fit']:
        for s,fold in splits.items():
            arr=[]
            for k in range(5):
                tr,cal,test=role(fold,k);tag=s+str(k)
                m,log[tag]=repeat(tag,tr,g,fold,weights,prep,ids,keys,aux,extras)
                view={i:rt.generate64(g[i]['model_output'],extended[i],m) for i in cal}
                predictions[tag]=view
                arr.append(calc_grid(view,g,cal))
                print('XGF C',tag,'grid signed',digest(arr[-1].tolist())[:12],now(),flush=True)
            arrays[s]=np.asarray(arr)
        lock(D/'training.json',dict(utc=now(),splits=receipt['schemes'],folds=log,control=CONTROL,isolation=sha(D/'isolation.json')))
        frozen=freeze(D,MENU,arrays,diagnostics=diagnostics(arrays))
        for s,fold in splits.items():
            for k in range(5):
                tag=s+str(k);m=read(D/'models'/(tag+'.json'))
                assert log[tag]['sha256']==sha(D/'models'/(tag+'.json'))
                for i in role(fold,k)[2]:
                    predictions[tag][i]=rt.generate64(g[i]['model_output'],extended[i],m)
        def predict(s,part,i,k,j):
            profiles,op=predictions[s+str(k)][i]
            out=rt.decide64(profiles,op,MENU[j])
            assert bool(out)==bool(rt.decide64(profiles,op,MENU[MENU[j][0]]))
            return out
        result=metrics(D,MENU,g,splits,arrays,predict)
    else:
        result=read(D/'results.json');frozen=read(D/'lock.json')
        assert result['lock']==sha(D/'lock.json') and frozen['start']==sha(D/'start.json')
    control=anchor(result)
    fc=write_counts(D/'counts.csv',vector_report('XGF',result['metrics']))
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,aux,extras)
    out={}
    for j in frozen['frozen']:
        name='XGF-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,controls=control))
    print('XGF full',len(out),sha(D/'full.json'),now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
