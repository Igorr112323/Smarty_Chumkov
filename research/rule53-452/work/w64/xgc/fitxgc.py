"""XGC. Real responses and degree-preserving corruption within clean training rows."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp';X=W/'xx'
sys.path[:0]=[str(D),str(W),str(P),str(X)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import expit
assert sha(D/'plan.md')=='8e3a19440747673b6c817827f39927d366867b3a73ddef6371e4e2c8a89f054e'
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
assert sha(X/'complete.json')=='a5927fc10fce7e14d0893827a642f49eb317eb918876e261e0574a58e8cde3d2'
assert sha(X/'lossxx.py')=='14351531d88a9dfde70724ffe759701d498d4941058ce69464fe18823225e446'
assert sha(X/'xx64.py')=='dfe0071c8d33ba317acaa3131f626a0bbff817c605bf35a16e1d1f1965c28b90'
for f,h in read(X/'start.json')['inputs'].items():assert sha(W/f)==h
import lossxx as loss
# Legacy imports validate already-produced transports. Fail closed before any missing file could be copied.
for original in sorted((M/'xmportable').glob('*.py')):
    assert original.read_bytes()==(M/'transport/spanver'/original.name).read_bytes()==(P/'transport/spanver'/original.name).read_bytes()
for name in ('__init__.py','cost64.py','dual64.py','entry63.py','locate.py','module.py','proof64.py','sem64.py','types.py','xm64.py'):
    assert (M/'xmportable'/name).is_file()
assert (P/'transport/spanver/xp64.py').read_bytes()==(P/'xp64.py').read_bytes()
import fitxp as fp
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xx64.py',(X/'xx64.py').read_bytes())
save_bytes(D/'core/spanver/xgc64.py',(D/'xgc64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xgccore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgccore']=pkg
spec.loader.exec_module(pkg)
from xgccore import xgc64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgc64.py'
MENU=list(itertools.product(range(3),rt.GATES,range(len(rt.MODES)),rt.CUTS,range(6)))
assert len(MENU)==5508
CONTROL={MENU.index((0,12,0,.70,0)):('xm',3127),MENU.index((0,12,0,.70,2)):('xp',2982),
         MENU.index((0,15,0,.69,1)):('xm',3860),MENU.index((0,12,0,.70,3)):('xx',1208),
         MENU.index((0,12,0,.70,4)):('xx',992),MENU.index((0,12,0,.70,5)):('xx',1223)}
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
    before=read(X/'isolation.json')
    assert {k:v for k,v in proof.items() if k!='start'}=={k:v for k,v in before.items() if k!='start'}
    write_json(D/'isolation.json',proof)
    print('XX isolation',expected,'full',full,now(),flush=True)

PENALTY=100.
STRENGTHS=(0.,.25,1.)
DEFAULT=(1,12,5,.70,3)
DEFAULT0=(0,12,5,.70,3)
def shuffled(masks,k):
    result=[]
    for a,b in masks:
        keys=[i for i,v in enumerate(b) if v]
        n=len(keys)
        if n<4:
            result.append((a,b));continue
        inds=list(range(n))
        order=inds[::2]+inds[1::2]
        if k==1:order=[order.index(i) for i in inds]
        elif k==2:order=inds[n//2:]+inds[:n//2]
        assert sorted(order)==inds
        x=list(b)
        for i,j in zip(keys,order,strict=True):x[i]=b[keys[j]]
        assert sorted(b)==sorted(x) and [bool(t) for t in b]==[bool(t) for t in x]
        result.append((a,tuple(x)))
    return tuple(result)

def graph_input(r,observed,group):
    calc=lambda z:rt._features(z,r['r'],r['n'])
    features=calc(observed)
    contrast=[]
    if not r['gold']:
        for k in range(3):
            vec=calc(shuffled(observed,k))
            if vec!=features and vec not in contrast:contrast.append(vec)
    return dict(r,features=features,group=group,contrast=contrast)

def fit_heads(rows):
    A=np.asarray([r['features'] for r in rows],float)
    base=np.asarray([rt._clip(r['r']) for r in rows])
    groups=np.asarray([r['group'] for r in rows])
    wh=np.asarray([r['weight'] for r in rows],float)
    n=np.asarray([r['n'] for r in rows])
    contrast=[(i,example) for i,r in enumerate(rows) for example in r['contrast']]
    assert contrast and all(not rows[i]['gold'] and 0<len(rows[i]['contrast'])<=3 for i,_ in contrast)
    p=np.asarray([i for i,_ in contrast])
    den=np.asarray([len(rows[i]['contrast']) for i in p])
    alternatives=np.asarray([item for _,item in contrast],float)
    assert A.shape[1]==56 and np.isfinite(A).all() and A.shape[1]==alternatives.shape[1]
    cfg=[];reports=[]
    for kind,lam in enumerate(STRENGTHS):
        fitted=[];info=[]
        for name in ('E','T'):
            y=np.asarray([int(bool(r['gold'])) if name=='E' else r['frac'] for r in rows],float)
            wt=wh if name=='E' else wh*np.clip(np.sqrt(n/40.),.6,1.75)
            mu=np.average(A,axis=0,weights=wt)
            scale=1./np.maximum(164.,np.sqrt(np.average((A-mu)**2,axis=0,weights=wt)))
            transform=lambda Z:np.column_stack([np.clip((Z-mu)*scale,-3.,3.),np.ones(len(Z))])
            x=transform(A);diff=transform(alternatives)-x[p]
            assert not diff[:,-1].any()
            penalty=lam*wt[p]/den
            assert np.allclose(np.bincount(p,weights=penalty,minlength=len(rows)),lam*wt*np.array([bool(r['contrast']) for r in rows]))
            def f(v):
                z=x@v+base
                loss=np.dot(wt,np.logaddexp(0.,z)-z*y)+.5*PENALTY*np.dot(v[:-1],v[:-1])
                grad=x.T@(wt*(expit(z)-y))
                if lam:
                    extra=-diff@v
                    loss+=np.dot(penalty,np.logaddexp(0.,extra))
                    grad-=diff.T@(penalty*expit(extra))
                grad[:-1]+=PENALTY*v[:-1]
                return loss,grad
            coefficients,audit=loss.solve(f,x.shape[1])
            assert audit['gradient']<1e-3
            head=(mu.tolist(),scale.tolist(),coefficients.tolist())
            direct=[rt.xm._logit(t,head) for t in A]
            error=float(np.abs(x@coefficients-direct).max())
            assert error<1.e-10
            info.append(dict(name=name,pairs=len(p) if lam else 0,independent_groups=len(set(groups)),error=error,
                      regularizer=PENALTY,synthetic_weight=lam,total=float(penalty.sum()),
                      head=digest(head),traces=digest(direct),fit=audit))
            fitted.append(head)
        cfg.append(fitted)
        reports.append(info)
    return cfg,dict(n=len(rows),mass=float(wh.sum()),features=A.shape[1],reports=reports,
               synthetic=len(contrast),parents=len(set(p)),digest=digest(contrast),
               clean=sum(not r['gold'] for r in rows))

def train(tag,tr,g,part,wt,prep,ids,keys,extended,aux):
    prior,log=fp.train_xp(tag,tr,g,part,wt,prep,ids,keys)
    assert jbytes(prior)==jbytes(read(P/'models'/(tag+'.json')))
    loc,lrep=aux.train(tr,part)
    check=dict(prior,locator=loc)
    assert jbytes(check)==jbytes(read(X/'models'/(tag+'.json')))
    old=read(X/'training.json')['folds'][tag] if tag!='full' else read(X/'full.json')['complete_train']
    assert old['sha256']==sha(X/'models'/(tag+'.json')) and old['fit_rows']==digest(tr)
    assert jbytes(old['details']['fit'])==jbytes(lrep)
    rows=[];raw=[];innerlogs=[]
    for k in sorted({part[i] for i in tr}):
        train_set=[i for i in tr if part[i]!=k];excluded=[i for i in tr if part[i]==k]
        assert not set(ids[i] for i in train_set)&set(ids[i] for i in excluded)
        assert not set().union(*(keys[i] for i in train_set))&set().union(*(keys[i] for i in excluded))
        m,proof=fm.baseline(train_set,g,prep)
        data=fm.row_targets(g,excluded,wt,part,prep,m)
        assert len(data)==len(excluded)
        raw.extend(data)
        for r,i in zip(data,excluded,strict=True):
            blocks,op,_,seen=extended[i]
            assert len(blocks)==1 and op==prep[i][1]
            pair,ev=blocks[0]
            sample=rt.xm.sample64(g[i]['model_output'],pair,ev,m)
            assert sample[1:]==(r['r'],r['x'])
            rows.append(graph_input(r,seen[0],ids[i]))
        innerlogs.append(dict(tr=digest(train_set),excluded=digest(excluded),inner=proof,overlap=0))
    assert digest(raw)==log['training_data'] and len(rows)==len(tr)
    heads,analysis=fit_heads(rows)
    return dict(check,graph=heads),dict(xx=old['sha256'],xp=log,locations=lrep,analysis=analysis,deep=innerlogs,rows=digest(rows))
def repeat(tag,*args):
    m,r=train(tag,*args)
    again=train(tag,*args)
    assert jbytes([m,r])==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    print('XGC',tag,len(args[0]),'two fits agree',h[:16],now(),flush=True)
    return m,dict(sha256=h,n=len(args[0]),fit_rows=digest(args[0]),twice=True,details=r)
def calc_grid(views,g,cal,menu):
    a=np.zeros((len(menu),25),np.int32)
    for i in cal:
        code,mat=table(g[i]);signals,op=views[i]
        assert len(signals)==1
        panels=[]
        for gates,off,on in signals[0]:
            no=code(rt.xm.sem_apply(off,op))
            active=np.asarray(gates)[:,:,None]>=np.array(rt.CUTS)
            yes=np.array([code(rt.xm.sem_apply(z,op)) for z in on])
            panels.append(np.where(active[:,:,:,None],yes,no).ravel())
        idx=np.concatenate(panels)
        assert len(idx)==len(menu)
        for j in list(range(0,len(menu),137))+list(CONTROL):
            assert idx[j]==code(rt.decide64(signals,op,menu[j]))
        a+=mat()[idx]
    return a
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxgc.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XGC',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XGC finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    reports=[]
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'test_graph.py')],cwd=D,
                           stdout=subprocess.PIPE,check=True)
        reports.append(json.loads(job.stdout))
    assert {t['python'] for t in reports}=={'3.10.11','3.12.14'}
    assert dict(reports[0],python='3.12.14')==reports[1]
    print('XGC graph checks',reports,flush=True)
    model=read(X/'models/v70.json')
    raw=[
        ('На берегу реки дети искали ракушки и рисовали морские корабли.',
         'В выходной на берегу реки дети искали ракушки и рисовали морские корабли с парусами. Потом все ушли домой.'),
        ('Трактор наконец отремонтировали к весне. Теплицы купили зимой.',
         'Неисправный трактор решили отвезти в мастерскую в конце марта. Весной купили саженцы для теплицы.'),
        ('Утром ветер открыл ворота, снег замёл дорожку, сторож поднял шлагбаум и позвал напарника.',
         'Утром ветер внезапно открыл ворота. Снег уже замёл дорожку, сторож поднял шлагбаум и громко позвал напарника.'),
        ('Строительство больницы будет завершено в 2030 году.','В районе ожидается строительство больницы в будущем году.'),
        ('Тридцать самолётов вылетели вечером из Москвы на юг России.', 'Тридцать самолётов вылетели вечером из Москвы на юг России.'),
        ('Небо синее, погода хмурая.',''),
        ('Около горы стоят три домика.','Возле горы находятся три домика.'),
        ('В этом сезоне все билеты забронированы.','Вчера открыли продажи на новый сезон.')]
    rows=[];samples=[]
    for i,(a,d) in enumerate(raw):
        storage=rt.prep64(d,a)
        blocks,op,_,seen=storage
        assert len(blocks)==1
        pair,ev=blocks[0]
        state,r,x=rt.xm.sample64(a,pair,ev,model)
        example=dict(gold=() if i%2==0 else [(0,2)],wide=i%2,r=r,weight=1.,n=len(pair[1]),frac=i/8.)
        row=graph_input(example,seen[0],i)
        assert row==graph_input(example,seen[0],i)
        rows.append(row)
        samples.append((a,d,storage))
    params,diag=fit_heads(rows)
    assert jbytes([params,diag])==jbytes(fit_heads(rows))
    model=dict(model,graph=params)
    cnt=cho=0
    for a,d,storage in samples:
        profiles,op=rt.generate64(a,storage,model)
        for j in list(range(0,len(MENU),173))+list(CONTROL)+[MENU.index(DEFAULT),MENU.index(DEFAULT0)]:
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(model,recipe=MENU[j]))
            cnt+=1
        h=0
        for k,(gate,off,on) in enumerate(profiles[0]):
            for gi,g in enumerate(rt.GATES):
                for mode in range(len(rt.MODES)):
                    for cut in rt.CUTS:
                        for z,hit in enumerate(on):
                            assert MENU[h]==(k,g,mode,cut,z)
                            out=hit if gate[gi][mode]>=cut else off
                            assert rt.decide64(profiles,op,MENU[h])==rt.xm.sem_apply(out,op)
                            h+=1
        assert h==len(MENU)
        cho+=h
    return dict(graph_checks=reports,examples=len(rows),solver=diag,decisions=cho,direct=cnt,
                controls={str(k):v for k,v in CONTROL.items()},defaults=[MENU.index(q) for q in (DEFAULT,DEFAULT0)])

def env_check():
    original=read(W/'review/working-0123.json')
    assert D.resolve()==Path('F:/Smarty_Chumkov_work/work/w64/xgc')
    assert all(Path(os.environ[k])==D/'scratch' for k in ('TEMP','TMP','JOBLIB_TEMP_FOLDER','XDG_CACHE_HOME',
              'PYTHONPYCACHEPREFIX','MPLCONFIGDIR','PIP_CACHE_DIR'))
    assert __debug__
    assert sha(D/'registration.json')=='ff9aa316d583769585ada675379a396c408a9ca6bfb3ac53aa6dec9fdbc7b55c'
    for file,h in read(D/'registration.json')['pins'].items():assert sha(W/file)==h
    env=fm.environment()
    assert all(original[k]==t for k,t in env['git'].items())
    assert original['evaluation']==read(W/'registration.json')['evaluators']
    assert all(sha(ROOT/q)==h for q,h in original['evaluation'].items())
    return env

def main():
    environment=env_check()
    if sys.argv[1:]==['test']:
        result=synthetic()
        print('XGC synthetic checks',result['decisions'],result['direct'],result['solver']['synthetic'],flush=True)
        print('XGC nominal',result['defaults'],digest(result),flush=True)
        print('XGC environment',environment['git'],now(),flush=True)
        print('XGC receipt',write_json(D/'synthetic.json',result),flush=True)
        return
    if sys.argv[1:]==['check']:
        assert not (D/'complete.json').exists()
        for q,h in read(D/'start.json')['inputs'].items():assert sha(W/q)==h
        assert sha(D/'results.json')==read(D/'full.json')['results']
        g,_,_,splits,_,_=source_train();check(g,splits)
        return
    assert sys.argv[1:]==['fit'] and not (D/'start.json').exists()
    assert not (D/'results.json').exists() and not (D/'synthetic.json').is_symlink()
    assert jbytes(synthetic())==jbytes(read(D/'synthetic.json'))
    print('XGC confirmed before train',environment['git'],now(),flush=True)
    paths=[D/p for p in ['xgc64.py','checkxgc.py','fitxgc.py']]+sorted((D/'core/spanver').glob('*.py'))
    paths += [P/p for p in ['fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json']]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in parent['inputs']]
    paths+=[X/t for t in ['complete.json','full.json','isolation.json','results.json','lock.json','menu.json','plan.md','start.json','registration.json','lossxx.py','xx64.py','fitxx.py','training.json']]
    paths+=[X/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in read(X/'start.json')['inputs']]
    paths+=[W/f for f in read(D/'registration.json')['pins']]
    paths+=[D/f for f in ('plan.md','registration.json','test_graph.py','synthetic.json')]
    paths+=[W/'registration.json',W/'plan.md',W/'xm/results.json',W/'xm/plan.md',W/'xp/plan.md']
    meta=dict(environment=environment,controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,previous='XX and XP independently refit. New outcomes only on core rows, v26 in XX locator only',
                version=sha(fm.V/'fitA63.py'),parameters=STRENGTHS,L2=PENALTY,defaults=(DEFAULT,DEFAULT0),proof=sha(D/'synthetic.json'))
    begin(D,MENU,paths,meta)
    g,_,allrows,splits,groups,r=source_train()
    assert r['versions']==environment['trainer'] and r['schemes']==read(W/'registration.json')['schemes']
    assert (len(g),len(groups),sum(len(row['spans']) for row in g))==(551,533,213)
    assert all(len(t['model_output'])<=4096 and len(t['document_text'])<=65536 for t in g)
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    extended=[rt.prep64(t['document_text'],t['model_output']) for t in g]
    prep=[(a,b) for a,b,c,d in extended]
    aux=loss.Admission(rt.xx,g,allrows,groups,keys,[q[:3] for q in extended],weights)
    check_eligibility(aux,splits)
    assert all(len(b)==1 for b,op in prep)
    log={};predictions={};arrays={}
    for s,fold in splits.items():
        arr=[]
        for k in range(5):
            tr,cal,test=role(fold,k);tag=s+str(k)
            m,log[tag]=repeat(tag,tr,g,fold,weights,prep,ids,keys,extended,aux)
            view={i:rt.generate64(g[i]['model_output'],extended[i],m) for i in cal}
            predictions[tag]=view
            arr.append(calc_grid(view,g,cal,MENU))
        arrays[s]=np.asarray(arr)
    lock(D/'training.json',dict(utc=now(),splits=r['schemes'],folds=log,control=CONTROL,isolation=sha(D/'isolation.json')))
    totals=[a.sum(0,dtype=np.int64) for a in arrays.values()]
    def ix(pred):return [j for j,(h,gx,mx,c,d) in enumerate(MENU) if pred(h,mx,d)]
    diag={p+str(t):[j] for j,(p,t) in CONTROL.items()}
    active={'active'+str(a):ix(lambda i,n,q:i==a and n!=0) for a in range(len(STRENGTHS))}
    active['active_xx']=ix(lambda i,n,q:n!=0 and q==3)
    for name,options in active.items():
        diag[name]=options
        winner=choose(totals,options)
        assert winner is not None
        diag[name+'_ablation']=[MENU.index((0,*MENU[winner][1:]))]
    diag['no_update']=ix(lambda i,n,q:n==0)
    diag['default']=[MENU.index(DEFAULT)]
    diag['default0']=[MENU.index(DEFAULT0)]
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    assert all(int(frozen['diagnostics'][a])==choose(totals,v) for a,v in active.items())
    for s,fold in splits.items():
        for k in range(5):
            tag=s+str(k)
            assert sha(D/'models'/(tag+'.json'))==log[tag]['sha256']
            model=read(D/'models'/(tag+'.json'))
            for i in role(fold,k)[2]:
                assert i not in predictions[tag]
                predictions[tag][i]=rt.generate64(g[i]['model_output'],extended[i],model)
    def predict(s,part,i,k,j):
        profiles,op=predictions[s+str(k)][i]
        return rt.decide64(profiles,op,MENU[j])
    result=metrics(D,MENU,g,splits,arrays,predict)
    fc=write_counts(D/'counts.csv',vector_report('XGC',result['metrics']))
    control={}
    for cidx,(fam,num) in CONTROL.items():
        known=read(W/fam/'results.json')['metrics']
        controls={}
        for s,fold in splits.items():
            for part in ('C','T'):
                label=s+'.'+part
                coords=[]
                for i,k in enumerate(fold):
                    profiles,_=predictions[s+str((k-int(part=='C'))%5)][i]
                    coords.append(rt.decide64(profiles,extended[i][1],MENU[cidx]))
                assert digest(coords)==known[label][str(num)]['coords']
                assert digest(coords)==result['metrics'][label][str(cidx)]['coords']
                controls[label]=digest(coords)
        control[str(cidx)]=controls
    print('XGC control coordinates',len(control)*4,'comparisons exact',now(),flush=True)
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,extended,aux)
    out={}
    for j in frozen['frozen']:
        name='XGC-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,
         controls=control,isolation=sha(D/'isolation.json')))
    print('XGC full',out,flush=True)
    assert jbytes(environment)==jbytes(env_check())
    check(g,splits)
if __name__=='__main__':main()
