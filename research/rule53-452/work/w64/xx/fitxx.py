"""XX study. Only the authenticated train registry helper is used."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util,time
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xx') and D==Path.cwd() and __debug__
assert Path(os.environ['WORK64'])==W and sys.version_info[:3]==(3,12,14) and sys.dont_write_bytecode
assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'))
assert all(Path(os.environ[k]).resolve().is_relative_to(D) for k in ('TMP','TEMP','TMPDIR'))
def boundary(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system'):raise PermissionError('XX offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XX scope')
sys.addaudithook(boundary)
sys.path[:0]=[str(D),str(W),str(P)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='76989b83f828e13298e3b7ddda256ab86644fe7dcb386f291e88e7a5413a50ce'
assert sha(D/'registration.json')=='6031880180745fa9c6883de804fe56074852b5416bf2372efdf5e6c888e96fe5'
reg=read(D/'registration.json')
assert reg['review']==sha(W/'review/plan.md') and reg['flow']==sha(W/'flow64.py')
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for n,h in parent['inputs'].items():assert sha(W/n)==h
for f in sorted((M/'xmportable').glob('*.py')):
    for folder in (M/'transport/spanver',P/'transport/spanver'):
        assert sha(folder/f.name)==sha(f)
assert sha(P/'transport/spanver/xp64.py')==sha(P/'xp64.py')
import fitxp as fp
import lossxx as loss
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xx64.py',(D/'xx64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xxcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xxcore']=pkg
spec.loader.exec_module(pkg)
from xxcore import xx64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xx64.py'
CONTROL={0:('xm',3127),1:('xm',3860),2:('xp',2982)}
MENU=[(k,-1,0,0,0,0,0) for k in CONTROL]+list(itertools.product(range(3),range(2),range(2),range(3),range(3),range(4),range(3)))
assert len(MENU)==len(set(MENU))==reg['count']==1299
FIXED=[MENU.index((2,a,1,1,1,1,1)) for a in (0,1)]
def partner(j):
    c,a,l,b,u,p,d=MENU[j]
    assert a in (0,1)
    return MENU.index((c,1-a,l,b,u,p,d))
def init():
    paths=[D/p for p in ['xx64.py','checkxx.py','lossxx.py','fitxx.py']]+sorted((D/'core/spanver').glob('*.py'))
    paths+=[P/p for p in ('fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json','lock.json')]
    paths+=[M/p for p in ('complete.json','training.json','start.json','full.json','results.json','lock.json')]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/f for f in parent['inputs']]
    paths += [W/'review/plan.md']
    meta=dict(controls=CONTROL,original=rt.CONTROLS,control_recipes=[
        read(W/fam/'lock.json')['definitions'][str(i)] for fam,i in CONTROL.values()],
        fixed=FIXED,interval_ridge=rt.RIDGE,bias=rt.BROAD,utility=rt.UTILITY,penalty=rt.PENALTY,bonus=rt.BONUS,
        auxiliary_mass=.75,pair_ridge=2.,minimum_scale=[.10,.08],language=sha(fm.V/'fitA63.py'),
        versions=[sha(Path(p)) for p in (os.environ['PY10'],sys.executable)],train_sources='core + v26 contrasts only',
        previous='joint exact retraining of XP and XM, no gate changes')
    assert meta['control_recipes']==[[12,.70,7],[15,.69,0],[12,0,.70,3]]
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
    return dict(base,locator=locator),dict(original_hashes=coord,xp=prior,fit=notes)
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
    print('XX',tag,'two identical fits','core',len(tr),'v26 admitted',proof['fit']['ranks']['allowed'],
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
    write_json(D/'isolation.json',proof)
    print('XX isolation',expected,'full',full,now(),flush=True)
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
    diag.update({'fixed'+str(a):[j] for a,j in enumerate(FIXED)})
    for c in (None,0,1,2):
        for a in (0,1):
            idx=[j for j,t in enumerate(MENU) if t[1]==a and (c is None or t[0]==c)]
            name=('overall' if c is None else 'gate'+str(c))+'_aux'+str(a)
            best=choose(totals,idx,'M')
            diag[name]=idx
            diag[name+'_matched']=[partner(best)]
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxx.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XX',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False,isolation=sha(D/'isolation.json')))
    print('XX finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    model=read(P/'models/v70.json')
    items=[('Сад открылся летом. В оранжерее впервые выращивают лимоны.','Сад открылся ранним летом.'),
           ('Туристы увидели озеро и перешли мост.','Группа подошла к озеру.'),
           ('Поезд ушёл в 16 часов.','Время отправления поезда 17 часов.'),
           ('Утром зажгли фонари, затем включили музыку.','Вечером на улице зажгли фонари.'),
           ('Ветер переменился.','Ветер переменился.')]
    stores=[];diff=[];cases=[]
    for a,d in items:
        storage=rt.prep64(d,a)
        rec=storage[2][0];coords=rec[0]
        r=dict(spans=[dict(start=coords[len(coords)//2][0],end=coords[-1][1])])
        diff.append((loss._difference(r,coords,rec[1]),1.))
        cases.append((r,rec));stores.append(storage)
    ranks,_=loss.pairwise(diff[:3],diff[3:])
    locator=[]
    for rank in ranks:
        rows=[(rt.design(rec,rank),1.,loss._targets(r,rec[2])) for r,rec in cases]
        heads,_=loss.fit_interval(rt,rows)
        locator.append((rank,heads))
    m=dict(model,locator=locator)
    for (a,d),storage in zip(items,stores,strict=True):
        p,op=rt.generate64(a,storage,m)
        old,baseop=rt.xp.generate64(a,storage[:2],m)
        for j,x in enumerate([(12,0,.70,1),(15,0,.69,0),(12,0,.70,3)]):
            assert rt.decide64(p,op,MENU[j])==rt.xp.decide64(old,baseop,x)
        for idx in [0,1,2,3,123,644,840,1000,1298]:
            y=rt.decide64(p,op,MENU[idx])
            assert y==rt.infer64(d,a,dict(m,recipe=MENU[idx]))
    print('XX synthetic fit and controls passed',len(items),now(),flush=True)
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
    aux=loss.Admission(rt,g,allrows,groups,keys,extended,weights)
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
                print('XX C',tag,'grid signed',digest(arr[-1].tolist())[:12],now(),flush=True)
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
    fc=write_counts(D/'counts.csv',vector_report('XX',result['metrics']))
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,aux)
    out={}
    for j in frozen['frozen']:
        name='XX-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,controls=control))
    print('XX full',len(out),sha(D/'full.json'),now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
