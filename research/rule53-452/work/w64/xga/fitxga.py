"""XGA. Three class distributions and abstention on uncorroborated overrides."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp';X=W/'xx'
sys.path[:0]=[str(D),str(W),str(P),str(X)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='9d0fd2fb5955e5f4b60c7f6c6bce3e0fe98ee8ebe7abef2023885e04696a1df5'
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
assert sha(X/'complete.json')=='a5927fc10fce7e14d0893827a642f49eb317eb918876e261e0574a58e8cde3d2'
assert sha(X/'lossxx.py')=='14351531d88a9dfde70724ffe759701d498d4941058ce69464fe18823225e446'
assert sha(X/'xx64.py')=='dfe0071c8d33ba317acaa3131f626a0bbff817c605bf35a16e1d1f1965c28b90'
for f,h in read(X/'start.json')['inputs'].items():assert sha(W/f)==h
import lossxx as loss
import fitxp as fp
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xx64.py',(X/'xx64.py').read_bytes())
save_bytes(D/'core/spanver/xga64.py',(D/'xga64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xgacore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgacore']=pkg
spec.loader.exec_module(pkg)
from xgacore import xga64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xga64.py'
MENU=list(itertools.product(range(2),rt.GATES,range(len(rt.MODES)),rt.CUTS,range(3),range(6)))
assert len(MENU)==8568
CONTROL={MENU.index((0,12,0,.70,0,0)):('xm',3127),MENU.index((0,12,0,.70,0,2)):('xp',2982),
         MENU.index((0,15,0,.69,0,1)):('xm',3860),MENU.index((0,12,0,.70,0,3)):('xx',1208)}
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

STRENGTHS=(0.,.30)
def fit_heads(rows):
    raw=np.asarray([r['features'] for r in rows],float)
    assert raw.shape==(len(rows),18)
    wr=np.asarray([r['weight'] for r in rows],float)
    label=np.asarray([0 if not r['gold'] else (2 if r['wide'] else 1) for r in rows],int)
    y=np.asarray([r['frac'] for r in rows],float)
    assert set(label)=={0,1,2}
    mu=np.average(raw,weights=wr,axis=0)
    scale=1./np.maximum(.025*4096.,np.sqrt(np.average((raw-mu)**2,axis=0,weights=wr)))
    x=np.clip((raw-mu)*scale,-3.,3.)
    common=np.average(x,axis=0,weights=wr)
    center=[];masses=[];within=[];fraction=[]
    for k in range(3):
        a=label==k
        col=wr[a];mass=col.sum()
        masses.append(mass)
        z=np.average(x[a],weights=col,axis=0)
        center.append((z*mass+6.*common)/(mass+6.))
        within.append((x[a]-z).T@(col[:,None]*(x[a]-z))/mass)
        fraction.append(float((np.dot(col,y[a])+(0.,.25,.90)[k])/(mass+1.)))
    pooled=np.average(np.stack(within),axis=0,weights=masses)
    offset=math.log((masses[2]+1.)/(masses[1]+1.))
    heads=[];reports=[]
    for alpha in STRENGTHS:
        declarations=[];direct=[]
        for k in range(3):
            sigma=.35*np.eye(raw.shape[1])+.65*((1.-alpha)*pooled+alpha*within[k])
            sigma=.5*(sigma+sigma.T)
            diag=np.linalg.cholesky(sigma)
            q=np.linalg.solve(diag,np.eye(len(diag)))
            b=math.log((masses[k]+1.)/(sum(masses)+3.))-.5*np.linalg.slogdet(sigma)[1]
            L=[row[:i+1].tolist() for i,row in enumerate(q)]
            declarations.append((center[k].tolist(),L,b))
            Z=x-center[k]
            direct.append(b-.5*np.sum((Z@np.linalg.inv(sigma))*Z,axis=1))
        head=[mu.tolist(),scale.tolist(),declarations,fraction,offset]
        observed=np.asarray([rt._densities(t,head) for t in raw])
        z=np.array(direct).T
        dev=float(np.max(abs(observed-z)))
        prob=np.exp(z-z.max(axis=1,keepdims=True))
        prob/=prob.sum(axis=1,keepdims=True)
        e=np.log((prob[:,1]+prob[:,2])/prob[:,0])
        p=np.clip(prob@fraction,.01,.99)
        t=np.log(p/(1.-p))
        w=np.clip(z[:,2]-z[:,1]-offset,-2.,2.)
        check=np.asarray([(a[1],a[2],b) for a,b in (rt._odds(v,head) for v in observed)])
        error=float(np.max(abs(check-np.stack([e,t,w],axis=1))))
        assert np.isfinite(check).all() and max(dev,error)<1.e-9
        reports.append(dict(alpha=alpha,logdensity_maxerr=dev,logodds_maxerr=error,masses=masses,
                            class_size=np.bincount(label).tolist(),fraction=fraction))
        heads.append(head)
    return heads,reports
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
            sample,features=rt._features(g[i]['model_output'],pair,ev,m,seen[0])
            assert sample[1:]==(r['r'],r['x'])
            rows.append(dict(r,features=features,group=ids[i]))
        innerlogs.append(dict(tr=digest(train_set),excluded=digest(excluded),inner=proof,overlap=0))
    assert digest(raw)==log['training_data'] and len(rows)==len(tr)
    heads,analysis=fit_heads(rows)
    return dict(check,qda=heads),dict(xx=old['sha256'],xp=log,locations=lrep,analysis=analysis,deep=innerlogs,rows=digest(rows))
def repeat(tag,*args):
    m,r=train(tag,*args)
    again=train(tag,*args)
    assert jbytes([m,r])==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    print('XGA',tag,len(args[0]),'two fits agree',h[:16],now(),flush=True)
    return m,dict(sha256=h,n=len(args[0]),fit_rows=digest(args[0]),twice=True,details=r)
def calc_grid(views,g,cal,menu):
    a=np.zeros((len(menu),25),np.int32)
    for i in cal:
        code,mat=table(g[i]);signals,op=views[i]
        assert len(signals)==1
        panels=[]
        for gates,off,on in signals[0]:
            no=np.array([code(rt.xm.sem_apply(q,op)) for q in off])[:,None]
            active=np.asarray(gates)[:,:,None]>=np.array(rt.CUTS)
            yes=np.array([code(rt.xm.sem_apply(z,op)) for z in on])
            panels.append(np.where(active[:,:,:,None,None],yes,no).ravel())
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxga.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XGA',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XGA finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    m=read(X/'models/v70.json')
    samples=[]
    for a,d in [('В теплице 29 ваз. Грунт сменили.','В теплице 18 ваз. Вчера заменили грунт.'),
                ('Условия изменились. Теперь завтра. Доплату не взимают.','Новые условия вступают в силу в течение дня.'),
                ('Объект был полностью готов к открытию.','Объект был готов к открытию.'),
                ('Коля позвонил Маше утром.','Маша позвонила Коле утром.'),
                ('Для сравнения приводятся рекомендации банка. Кроме того, есть возможность перевести вклад.','Сроки выплат продлены.')]:
        storage=rt.prep64(d,a)
        blocks,op,_,seen=storage
        for (pair,ev),line in zip(blocks,seen,strict=True):
            sample,u=rt._features(a,pair,ev,m,line)
            assert sample==rt.xm.sample64(a,pair,ev,m)
            samples.append((a,d,storage,u,sample[1]))
    rows=[dict(features=r[3],gold=() if i==1 else [(0,2)],wide=i!=1 and i%2,r=r[4],weight=1.,n=i+6,frac=i/5.,group=i) for i,r in enumerate(samples)]
    dset,_=fit_heads(rows)
    model=dict(m,qda=dset)
    for a,d,storage,_,_ in samples:
        profiles,op=rt.generate64(a,storage,model)
        for j in list(range(0,len(MENU),137))+list(CONTROL)+[MENU.index((1,15,4,.66,p,m)) for p in range(3) for m in range(6)]:
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(model,recipe=MENU[j]))
    for u in (False,True):
        for polarity in (True,False):
            sm=([None,None,None,None,None,[(0,3,'scope',int(polarity)+1)]],.5,())
            off=((0,3),)
            assert rt._negative(sm,u,off)==(off,off if u and polarity else (),())
    print('XGA synthetic checks only',len(samples),now(),flush=True)
def main():
    if sys.argv[1:]==['test']:
        synthetic()
        return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train();check(g,splits)
        return
    assert sys.argv[1:]==['fit']
    paths=[D/p for p in ['xga64.py','checkxga.py','fitxga.py']]+sorted((D/'core/spanver').glob('*.py'))
    paths += [P/p for p in ['fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json']]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in parent['inputs']]
    paths+=[X/t for t in ['complete.json','full.json','isolation.json','results.json','lock.json','menu.json','plan.md','start.json','registration.json','lossxx.py','xx64.py','fitxx.py','training.json']]
    paths+=[X/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in read(X/'start.json')['inputs']]
    meta=dict(controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,previous='XX and XP independently refit. New outcomes only on core rows, v26 in XX locator only',
                version=sha(fm.V/'fitA63.py'),parameters=STRENGTHS)
    begin(D,MENU,paths,meta)
    g,_,allrows,splits,groups,r=source_train()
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
    def ix(pred):return [j for j,d in enumerate(MENU) if pred(*d)]
    diag={p+str(t):[j] for j,(p,t) in CONTROL.items()}
    for a in (0,1):
        diag['discriminant'+str(a)]=ix(lambda h,g,u,t,p,m:a==h and u!=0 and p==0 and m==3)
    diag['wide']=ix(lambda h,g,u,t,p,m:g==12 and t==.70 and u==p==0 and m>=4)
    for b in (0,1,2):
        if b:diag['proof'+str(b)]=[MENU.index((0,12,0,.70,b,3))]
        diag['active'+str(b)]=ix(lambda h,g,u,t,p,m:u!=0 and p==b)
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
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
    fc=write_counts(D/'counts.csv',vector_report('XGA',result['metrics']))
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
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,extended,aux)
    out={}
    for j in frozen['frozen']:
        name='XGA-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,
         controls=control,isolation=sha(D/'isolation.json')))
    print('XGA full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
