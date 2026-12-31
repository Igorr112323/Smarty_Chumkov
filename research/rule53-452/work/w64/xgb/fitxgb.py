"""XGB study. Only the authenticated train registry helper is used."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util,time
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp';X=W/'xx'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgb') and D==Path.cwd() and __debug__
assert Path(os.environ['WORK64'])==W and sys.version_info[:3]==(3,12,14) and sys.dont_write_bytecode
assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'))
assert all(Path(os.environ[k]).resolve().is_relative_to(D) for k in ('TMP','TEMP','TMPDIR'))
def boundary(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system'):raise PermissionError('XGB offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGB scope')
sys.addaudithook(boundary)
sys.path[:0]=[str(D),str(W),str(P),str(X)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='b2ae4792a3af3639fadf20239cafb79004782c0ea98c2e2b10d84c5582d6db5b'
assert sha(D/'registration.json')=='2ae203d92555f8b0be035af9aa759cd5f0047c26fa922ec8908b29d98620ef16'
reg=read(D/'registration.json')
assert reg['review']==sha(W/'review/plan.md') and reg['flow']==sha(W/'flow64.py')
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for n,h in parent['inputs'].items():assert sha(W/n)==h
for f in sorted((M/'xmportable').glob('*.py')):
    for folder in (M/'transport/spanver',P/'transport/spanver'):
        assert sha(folder/f.name)==sha(f)
assert sha(P/'transport/spanver/xp64.py')==sha(P/'xp64.py')
work=W/'review/working-0123.json'
assert sha(work)=='8db656c5f750d50808e70bcbef218d2c4c225d46a213adf7baa827c48a726edd'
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
import fitxp as fp
import lossxgb as head
import lossxx as loss
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xx64.py',(X/'xx64.py').read_bytes())
save_bytes(D/'core/spanver/xgb64.py',(D/'xgb64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xgbcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgbcore']=pkg
spec.loader.exec_module(pkg)
from xgbcore import xgb64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgb64.py'
CONTROL={0:('xp',2982),1:('xm',3860),2:('xx',1208),3:('xx',1223),4:('xm',3127)}
MENU=[(i,-1,0,0,0,0,0) for i in CONTROL]+list(itertools.product(range(2),range(3),range(3),range(3),range(5),range(2),range(3)))
assert len(MENU)==len(set(MENU))==reg['count']==1625
def init():
    paths=[D/p for p in ('plan.md','registration.json','xgb64.py','checkxgb.py','lossxgb.py','fitxgb.py')]+sorted((D/'core/spanver').glob('*.py'))
    paths+=[W/p for p in read(X/'start.json')['inputs']]
    paths+=[X/p for p in ('complete.json','full.json','isolation.json','results.json','lock.json','menu.json','plan.md','start.json','registration.json','lossxx.py','xx64.py','fitxx.py','training.json')]
    paths+=[X/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[work,W/'qualification/plan.md',W/'registration.json',W/'plan.md']
    source=[read(W/fam/'lock.json')['definitions'][str(i)] for fam,i in CONTROL.values()]
    assert source==[[12,0,.70,3],[15,.69,0],[2,1,1,0,1,1,2],[2,1,1,0,2,2,2],[12,.70,7]]
    meta=dict(controls=CONTROL,control_recipes=source,projected_controls=rt.CONTROL,
           probability=rt.ALPHA,bias=rt.BIAS,utility=rt.UTILITY,bonus=rt.BONUS,
           ridge=6.,scale=.08,features=28,columns=rt.COLUMNS,versions=[sha(Path(p)) for p in (os.environ['PY10'],sys.executable)],
           language=sha(fm.V/'fitA63.py'),train_sources='XX core + v26 rank only; conditional locations in core only',
           previous='exact independent retraining of XM, XP and XX')
    return begin(D,MENU,paths,meta)
def one_fit(tag,tr,g,fold,weights,prep,ids,keys,aux):
    base,prior=fp.train_xp(tag,tr,g,fold,weights,prep,ids,keys)
    assert jbytes(base)==jbytes(read(P/'models'/(tag+'.json')))
    xm={k:v for k,v in base.items() if k!='forest'}
    assert jbytes(xm)==jbytes(read(M/'models'/(tag+'.json')))
    coord=[]
    for state,family in [(base,P),(xm,M)]:
        h=sha(family/'models'/(tag+'.json'))
        known=read(family/'training.json')['folds'][tag] if tag!='full' else read(family/'full.json')['complete_train']
        assert h==known['sha256']
        assert hashlib.sha256(jbytes(state)+b'\n').hexdigest()==h
        coord.append(h)
    locator,notes=aux.train(tr,fold)
    check=dict(base,locator=locator)
    measured=read(X/'training.json')['folds'][tag] if tag!='full' else read(X/'full.json')['complete_train']
    assert sha(X/'models'/(tag+'.json'))==measured['sha256']
    assert measured['fit_rows']==digest(tr)
    assert jbytes(check)==jbytes(read(X/'models'/(tag+'.json')))
    assert jbytes(measured['details']['fit'])==jbytes(notes)
    cond,proof=head.train(rt,aux,tr,fold,notes)
    return dict(check,narrow=cond),dict(original_hashes=coord,xp=prior,fit=notes,xx=measured['sha256'],conditional=proof)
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
    print('XGB',tag,'two identical fits','core',len(tr),'v26 admitted',proof['fit']['ranks']['allowed'],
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
    print('XGB isolation',expected,'full',full,now(),flush=True)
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
    for j,recipe in enumerate(MENU):assert np.array_equal(a[j,16:20],a[recipe[0],16:20])
    return a
def diagnostics(arrays):
    totals=[a.sum(0,dtype=np.int64) for a in arrays.values()]
    diag={p+str(t):[j] for j,(p,t) in CONTROL.items()}
    ids=list(range(len(CONTROL),len(MENU)))
    best=choose(totals,ids,'M')
    diag['new_M']=ids
    for label,col in [('place',1),('shape',6)]:
        for k in range(3):
            diag[label+'_M'+str(k)]=[j for j in ids if MENU[j][col]==k]
            matched=list(MENU[best]);matched[col]=k
            diag[label+'_same'+str(k)]=[MENU.index(tuple(matched))]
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxgb.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XGB',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False,isolation=sha(D/'isolation.json')))
    print('XGB finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    original=read(X/'models/v70.json')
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
    training=[];inputs=[]
    for a,d in items:
        storage=rt.prep64(d,a)
        rec=storage[2][0];coords=rec[0]
        length=rt._width(rec)
        for u,v in rt._front(rec):
            assert 2*(v-u+1)>=length
            assert any(t[0]==u for t in coords) and any(t[1]==v for t in coords)
            assert not any(2*(v-x+1)>=length for x,_ in coords if x>u) or not any(2*(y-u+1)>=length for _,y in coords if y<v)
        ids=rt._narrow(rec)
        q=dict(pair_id='synthetic-'+str(len(inputs)),model_output=a,document_text=d,spans=[],clean=True)
        if ids:
            l,h=rec[2][ids[-1]][2:]
            q.update(spans=[dict(start=l,end=h,type='unsupported_addition')],clean=False)
            i,y=head.target(rt,q,rec,collections.Counter())
            assert i==ids and max(y)>0 and abs(sum(y)-1.)<1.e-8
            design=rt.xx.design(rec,original['locator'][1][0])
            training.append((rt.local_rows(rec,i,design),1.,y))
        inputs.append((a,d,q,storage))
    new,proof=head.fit(rt,training)
    model=dict(original,narrow=new)
    def projected(model,recipe):
        out={k:model[k] for k in ('theta','conditional','heads','hist','whole')}
        out.update(recipe=recipe,forest={'W':model['forest']['W']})
        if recipe[1]>=0 or recipe[0] in (2,3):
            rank,heads=model['locator'][1]
            out.update(locator=[None,[rank,[None,heads[1]]]])
        if recipe[1] in (1,2):out['narrow']=model['narrow']
        return out
    exercised=0;tests=0;controls=0;actual=0;active=set()
    for a,d,q,storage in inputs:
        profile,op=rt.generate64(a,storage,model)
        old,oldop=rt.xx.generate64(a,storage,original)
        for i,v in enumerate(rt.CONTROL):
            assert rt.decide64(profile,op,MENU[i])==rt.xx.decide64(old,oldop,v)
            controls+=1
        runs=calc_grid({0:(profile,op)},[q],[0])
        sampled=sorted(set(range(0,len(MENU),121))|set(CONTROL)|{len(MENU)-1})
        for j in sampled:
            t=MENU[j]
            out=rt.decide64(profile,op,t)
            assert tuple(runs[j])==tuple(contribution(q,out))
            reduced=projected(model,t)
            assert rt.infer64(d,a,reduced)==out
            assert rt.infer64(d,a,dict(model,recipe=t))==out
            actual+=1
        for record in profile:
            _,paths=record
            active.update(paths)
            for c,path in paths.items():
                ex,n0,exists,has_short,(z,v),p,t=path
                assert n0>1
                for part,wide,frac,broad,other in ex:
                    assert len(part)==1 and 0.<=frac<=1.
                    for v in [broad]+list(other.values()):
                        assert -1.e-10<=v[0]<=1.2+1.e-10 and -1.e-10<=v[1]<=1.+1.e-10
                        assert -1.e-10<=v[2]<=frac+1.e-10
                    exercised+=1
        tests+=len(MENU)
    assert exercised and active=={0,1}
    print('XGB synthetic checks only',len(items),tests,controls,actual,exercised,proof['gradient_test'],now(),flush=True)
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
    extended=[rt.prep64(row['document_text'],row['model_output']) for row in g]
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
                m,log[tag]=repeat(tag,tr,g,fold,weights,prep,ids,keys,aux)
                view={i:rt.generate64(g[i]['model_output'],extended[i],m) for i in cal}
                predictions[tag]=view
                arr.append(calc_grid(view,g,cal))
                print('XGB C',tag,'grid signed',digest(arr[-1].tolist())[:12],now(),flush=True)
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
    fc=write_counts(D/'counts.csv',vector_report('XGB',result['metrics']))
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,aux)
    out={}
    for j in frozen['frozen']:
        name='XGB-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,controls=control))
    print('XGB full',len(out),sha(D/'full.json'),now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
