"""XR. Shrinkage discriminant, trained with document-excluded predictors."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp';R=W/'relations/r3/relation64.py'
sys.path[:0]=[str(D),str(W),str(P)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import expit
assert sha(D/'plan.md')=='c2ca9dff05ed44a4ca11a6cc7a30587974027376a69e1dbfa917dc9014de4fb4'
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
import fitxp as fp
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
assert sha(R)=='2b579e1fae0c4f062459cb1eea4507b3b53ae7ce3fa8e8727c13a8ec83d160e8'
save_bytes(D/'core/spanver/relation64.py',R.read_bytes())
save_bytes(D/'core/spanver/xr64.py',(D/'xr64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xrcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xrcore']=pkg
spec.loader.exec_module(pkg)
from xrcore import xr64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xr64.py'
MENU=list(itertools.product(range(2),rt.GATES,range(len(rt.MODES)),rt.CUTS,range(7)))
assert len(MENU)==4998
CONTROL={MENU.index((0,12,0,.70,1)):('xm',3127),MENU.index((0,12,0,.70,2)):('xp',2982),
         MENU.index((0,15,0,.69,0)):('xm',3860)}
def fit_disc(rows):
    groups=tuple(map(len,rows[0]['features']))
    assert len(groups)==3
    A=np.array([sum(r['features'],()) for r in rows],float)
    y=np.array([0 if not r['gold'] else 1 if r['wide'] else 2 for r in rows],int)
    u=np.array([r['frac'] for r in rows],float)
    wt=np.array([r['weight'] for r in rows],float)
    mass=wt.sum()
    mu=np.average(A,axis=0,weights=wt)
    scale=1./np.maximum(82.,np.sqrt(np.average((A-mu)**2,axis=0,weights=wt)))
    X=np.clip((A-mu)*scale,-3.,3.)
    by=np.column_stack([wt*(y==j) for j in (0,1,2)]);den=by.sum(0)
    assert np.min(den)>0. and len(groups)==3
    prior=(den+1.)/(mass+3.)
    centers=(by.T@X)/(den[:,None]+12.)
    fractions=((by.T@u)/den)[1:].tolist()
    assert all(0<=p<=1 for p in fractions)
    diff=X-centers[y]
    first=np.zeros_like(centers)
    ix=0
    for size in groups:
        j=ix+size
        latent=diff[:,ix:j]
        covariance=(latent.T@(latent*wt[:,None]))/mass
        cov=covariance*.65+np.eye(size)*.35
        first[:,ix:j]=np.linalg.solve(cov,centers[:,ix:j].T).T
        ix=j
    assert ix==X.shape[1]
    const=-.5*(first*centers).sum(1)
    variation=.7+.3*(by.T@(diff**2))/den[:,None]
    inv=1./variation
    second=inv*centers
    penalty=-.5*(np.log(variation)+centers**2*inv).sum(1)
    out=[];checks=[]
    for a,b,d,t in [(first,const,None,.5),(second,penalty,-.5*inv,.15)]:
        logits=t*(X@a.T+b)+np.log(prior)
        if d is not None:logits+=t*(X*X)@d.T
        relative=logits[:,1:]-logits[:,:1]
        relative=np.clip(relative,-12.,12.)
        m=np.exp(relative)
        e=m.sum(1)/(1.+m.sum(1))
        tr=(m@np.array(fractions))/(1.+m.sum(1))
        w=relative[:,0]-relative[:,1]
        active=[]
        for j in (1,2):
            q=math.log(float(prior[j]/prior[0]))+t*float(b[j]-b[0])
            active.append((q,((a[j]-a[0])*t).tolist(),[] if d is None else ((d[j]-d[0])*t).tolist()))
        head=mu.tolist(),scale.tolist(),active,fractions
        target=np.column_stack([e,tr,w])
        direct=np.asarray([rt._discr(records,head) for records in A])
        err=float(np.abs(target-direct).max())
        assert err<1.e-10 and np.all(np.isfinite(direct))
        out.append(head);checks.append(dict(scale=t,error=err,signature=digest(direct.tolist()),head=digest(head)))
    return out,dict(count=len(A),mass=mass,groups=groups,prior=prior.tolist(),class_mass=den.tolist(),conditional_token=fractions,verification=checks)
def train(tag,tr,g,part,wt,prep,ids,keys,extended):
    prior,log=fp.train_xp(tag,tr,g,part,wt,prep,ids,keys)
    assert jbytes(prior)==jbytes(read(P/'models'/(tag+'.json')))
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
            blocks,op,seen,previous,scope=extended[i]
            assert len(blocks)==1 and previous==prep[i][1]
            pair,ev=blocks[0]
            sample,features=rt._features(g[i]['model_output'],pair,ev,m,seen)
            assert sample[1:]==(r['r'],r['x'])
            rows.append(dict(r,features=features))
        innerlogs.append(dict(tr=digest(train_set),excluded=digest(excluded),inner=proof,overlap=0))
    assert digest(raw)==log['training_data'] and len(rows)==len(tr)
    heads,disc=fit_disc(rows)
    return dict(prior,disc=heads),dict(xp=log,analysis=disc,deep=innerlogs,rows=digest(rows))
def repeat(tag,*args):
    m,r=train(tag,*args)
    again=train(tag,*args)
    assert jbytes([m,r])==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    print('XR',tag,len(args[0]),'two fits agree',h[:16],now(),flush=True)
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxr.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XR',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XR finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    m=read(P/'models/v70.json')
    samples=[]
    for a,d in [('В теплице 29 ваз. Грунт сменили.','В теплице 18 ваз. Вчера заменили грунт.'),
                ('Условия изменились. Теперь завтра. Доплату не взимают.','Новые условия вступают в силу в течение дня.'),
                ('Объект был полностью готов к открытию.','Объект был готов к открытию.'),
                ('Коля позвонил Маше утром.','Маша позвонила Коле утром.'),
                ('Для сравнения приводятся рекомендации банка. Кроме того, есть возможность перевести вклад.','Сроки выплат продлены.')]:
        storage=rt.prep64(d,a)
        blocks,op,seen,legacy,scope=storage
        for pair,ev in blocks:
            sample,u=rt._features(a,pair,ev,m,seen)
            assert sample==rt.xm.sample64(a,pair,ev,m)
            samples.append((a,d,storage,u))
    rows=[dict(features=r[3],gold=() if i==1 else [(0,2)],wide=i%2,frac=i/6,weight=1.) for i,r in enumerate(samples)]
    dset,_=fit_disc(rows)
    model=dict(m,disc=dset)
    for a,d,storage,_ in samples:
        profiles,op=rt.generate64(a,storage,model)
        for j in list(range(0,len(MENU),143))+list(CONTROL):
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(model,recipe=MENU[j]))
    print('XR synthetic checks only',len(samples),now(),flush=True)
def main():
    if sys.argv[1:]==['test']:
        synthetic()
        return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train();check(g,splits)
        return
    assert sys.argv[1:]==['fit']
    paths=[D/p for p in ['xr64.py','checkxr.py','fitxr.py']]+sorted((D/'core/spanver').glob('*.py'))+[R]
    paths += [P/p for p in ['fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json']]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in parent['inputs']]
    meta=dict(controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,previous='XP independently refit, R3 direction and three states',
                version=sha(fm.V/'fitA63.py'),parameters=[12,.35,.7,.5,.15])
    begin(D,MENU,paths,meta)
    g,_,_,splits,groups,r=source_train()
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    extended=[rt.prep64(t['document_text'],t['model_output']) for t in g]
    prep=[(a,d) for a,b,c,d,scope in extended]
    assert all(len(b)==1 for b,op in prep)
    log={};predictions={};arrays={}
    for s,fold in splits.items():
        arr=[]
        for k in range(5):
            tr,cal,test=role(fold,k);tag=s+str(k)
            m,log[tag]=repeat(tag,tr,g,fold,weights,prep,ids,keys,extended)
            view={i:rt.generate64(g[i]['model_output'],extended[i],m) for i in cal+test}
            predictions[tag]=view
            arr.append(calc_grid(view,g,cal,MENU))
        arrays[s]=np.asarray(arr)
    lock(D/'training.json',dict(utc=now(),splits=r['schemes'],folds=log,control=CONTROL))
    def ix(pred):return [j for j,(h,gx,mx,c,d) in enumerate(MENU) if pred(h,mx,d)]
    diag={p+str(t):[j] for j,(p,t) in CONTROL.items()}
    diag.update({'discriminant'+str(a):ix(lambda i,n,q:i==a and (n!=0 or q>=3)) for a in [0,1]})
    diag.update(gate_only=ix(lambda i,n,q:n!=0 and q<3),width_only=ix(lambda i,n,q:n==0 and q>=3))
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    def predict(s,part,i,k,j):
        profiles,op=predictions[s+str(k)][i]
        return rt.decide64(profiles,op,MENU[j])
    result=metrics(D,MENU,g,splits,arrays,predict)
    fc=write_counts(D/'counts.csv',vector_report('XR',result['metrics']))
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
                    coords.append(rt.decide64(profiles,extended[i][3],MENU[cidx]))
                assert digest(coords)==known[label][str(num)]['coords']
                controls[label]=dict(prior=digest(coords),r3=result['metrics'][label][str(cidx)]['coords'])
        control[str(cidx)]=controls
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,extended)
    out={}
    for j in frozen['frozen']:
        name='XR-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,
         controls=control,route_changed=sum(r[1]!=r[3] for r in extended),in_scope=sum(r[4] for r in extended)))
    print('XR full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
