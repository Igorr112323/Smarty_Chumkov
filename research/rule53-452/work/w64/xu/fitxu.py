"""XU. Joint statement and global likelihood on train only."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp'
sys.path[:0]=[str(D),str(W),str(P)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import expit
assert sha(D/'plan.md')=='8bbd029cd63cb58b44d6461fd7d97bd51f169d91eb57557fbd8dc9e54fdc18d7'
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
import fitxp as fp
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xu64.py',(D/'xu64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xucore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xucore']=pkg
spec.loader.exec_module(pkg)
from xucore import xu64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xu64.py'
MENU=list(itertools.product(range(2),rt.GATES,range(len(rt.MODES)),rt.CUTS,range(10)))
assert len(MENU)==7140
CONTROL={MENU.index((0,12,0,.70,1)):('xm',3127),MENU.index((0,12,0,.70,2)):('xp',2982),
         MENU.index((0,15,0,.69,0)):('xm',3860)}
STRENGTHS=((90.,72.,38.),(36.,36.,14.))
def _norm(features,weights):
    mu=np.average(features,axis=0,weights=weights)
    inv=1/np.maximum(82.,np.sqrt(np.average((features-mu)**2,axis=0,weights=weights)))
    return mu.tolist(),inv.tolist(),np.clip((features-mu)*inv,-3.,3.)
def _position_mass(r):
    spans=r['features'][2]
    out=np.zeros(len(spans))
    if not r['gold'] or r['wide']:return out
    for a,c in r['gold']:
        target=np.array([(max(0,min(y,c)-max(a,x)+1)/(max(y,c)-min(a,x)+1))**3 for x,y in spans])
        out+=target/target.sum() if target.sum() else np.ones(len(spans))/len(spans)
    return out/len(r['gold'])
def fit_joint(rows):
    n=len(rows)
    weights=np.array([r['weight'] for r in rows])
    count=np.array([len(r['features'][2]) for r in rows])
    owner=np.repeat(np.arange(n),count)
    starts=np.cumsum(count)-count
    assert np.min(count)>0 and np.max(count)<=24
    gm,gs,G=_norm(np.array([r['features'][0] for r in rows],float),weights)
    lm,ls,L=_norm(np.array([a for r in rows for a in r['features'][1]],float),np.repeat(weights/count,count))
    p=G.shape[1]+1;q=L.shape[1]
    G=np.column_stack([G,np.ones(n)])
    inc=np.array([rt._z(r['r']) for r in rows])
    ys=np.array([float(bool(r['gold'])) for r in rows]);yw=np.array([float(r['wide']) for r in rows])
    yl=np.concatenate([_position_mass(r) for r in rows])
    assert np.abs(np.add.reduceat(yl,starts)+yw-ys).max()<1e-12
    assert np.isfinite(G).all() and np.isfinite(L).all()
    def logits(u):
        both=inc+G@u[:p]
        broad=both+G@u[p:2*p]+math.log(2./3.)
        small=both[owner]+L@u[2*p:]-np.log(3.*count[owner])
        return broad,small
    heads=[];verification=[]
    for a,b,c in STRENGTHS:
        ridge=np.array([a]*(p-1)+[0.]+[b]*(p-1)+[0.]+[c]*q)
        def f(u):
            w,l=logits(u)
            shift=np.maximum(0.,np.maximum(w,np.maximum.reduceat(l,starts)))
            ow=np.exp(w-shift);ol=np.exp(l-shift[owner])
            z=ow+np.exp(-shift)+np.add.reduceat(ol,starts)
            value=np.dot(weights,np.log(z)+shift-yw*w-np.add.reduceat(yl*l,starts))+.5*np.dot(ridge,u*u)
            v=weights*(ow/z-yw)
            t=weights[owner]*(ol/z[owner]-yl)
            grad=np.concatenate((G.T@(v+np.add.reduceat(t,starts)),G.T@v,L.T@t))+ridge*u
            return value,grad
        init=np.zeros(len(ridge))
        example=np.sin(np.arange(len(ridge))+.13)*.026
        directions=[np.cos(i*(np.arange(len(ridge))+.23)) for i in (.37,1.47,2.75)]
        directions+= [np.eye(1,len(ridge),k).ravel() for k in [0,p-1,2*p-1,2*p,len(ridge)-1]]
        dv=f(example)[1]
        df=max(abs((f(example+1e-6*e)[0]-f(example-1e-6*e)[0])/(2e-6)-np.dot(dv,e)) for e in directions)
        assert df<1e-5,df
        fit=minimize(f,init,jac=True,method='L-BFGS-B',options=dict(maxiter=500,maxls=50,ftol=1e-14,gtol=1e-8))
        assert fit.success and np.isfinite(fit.x).all() and fit.fun<=f(init)[0]+1.e-9,fit.message
        u=fit.x
        w,l=logits(u)
        h=(gm,gs,u[:p].tolist(),u[p:2*p].tolist(),lm,ls,u[2*p:].tolist()+[0.])
        direct=[rt._joint(r['features'],r['r'],h) for r in rows]
        m=np.maximum.reduceat(l,starts)
        denom=m+np.log(np.add.reduceat(np.exp(l-m[owner]),starts))
        targets=np.column_stack((np.logaddexp(w,denom)-inc,w-denom))
        err=float(max(np.abs(targets-np.asarray([r[:2] for r in direct])).max(),
                      np.abs(np.exp(l-denom[owner])-np.concatenate([r[2] for r in direct])).max()))
        assert err<1.e-10 and np.isfinite(err)
        heads.append(h)
        verification.append(dict(strength=[a,b,c],gradient_check=float(df),max_error=err,iterations=int(fit.nit),
                 gradient=float(np.linalg.norm(fit.jac)),initial=float(f(init)[0]),final=float(fit.fun),
                 direct=digest(direct),sha256=digest(h)))
    return heads,dict(n=n,mass=float(weights.sum()),elements=len(L),width=[p-1,q],broad=float(yw.sum()),local=float(yl.sum()),checks=verification)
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
            blocks,op,seen=extended[i]
            assert len(blocks)==1 and op==prep[i][1]
            pair,ev=blocks[0]
            sample,features=rt._features(g[i]['model_output'],pair,ev,m,seen[0])
            assert sample[1:]==(r['r'],r['x'])
            rows.append(dict(r,features=features))
        innerlogs.append(dict(tr=digest(train_set),excluded=digest(excluded),inner=proof,overlap=0))
    assert digest(raw)==log['training_data'] and len(rows)==len(tr)
    heads,analysis=fit_joint(rows)
    return dict(prior,joint=heads),dict(xp=log,analysis=analysis,deep=innerlogs,rows=digest(rows))
def repeat(tag,*args):
    m,r=train(tag,*args)
    again=train(tag,*args)
    assert jbytes([m,r])==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    print('XU',tag,len(args[0]),'two fits agree',h[:16],now(),flush=True)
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxu.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XU',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XU finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    m=read(P/'models/v70.json')
    samples=[]
    for a,d in [('В теплице 29 ваз. Грунт сменили.','В теплице 18 ваз. Вчера заменили грунт.'),
                ('Условия изменились. Теперь завтра. Доплату не взимают.','Новые условия вступают в силу в течение дня.'),
                ('Объект был полностью готов к открытию.','Объект был готов к открытию.'),
                ('Коля позвонил Маше утром.','Маша позвонила Коле утром.'),
                ('Для сравнения приводятся рекомендации банка. Кроме того, есть возможность перевести вклад.','Сроки выплат продлены.')]:
        storage=rt.prep64(d,a)
        blocks,op,seen=storage
        for (pair,ev),line in zip(blocks,seen,strict=True):
            sample,u=rt._features(a,pair,ev,m,line)
            assert sample==rt.xm.sample64(a,pair,ev,m)
            samples.append((a,d,storage,u,sample[1]))
    rows=[dict(features=r[3],gold=() if i==1 else [(0,2)],wide=i!=1 and i%2,r=r[4],weight=1.) for i,r in enumerate(samples)]
    dset,_=fit_joint(rows)
    model=dict(m,joint=dset)
    for a,d,storage,_,_ in samples:
        profiles,op=rt.generate64(a,storage,model)
        for j in list(range(0,len(MENU),143))+list(CONTROL):
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(model,recipe=MENU[j]))
    print('XU synthetic checks only',len(samples),now(),flush=True)
def main():
    if sys.argv[1:]==['test']:
        synthetic()
        return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train();check(g,splits)
        return
    assert sys.argv[1:]==['fit']
    paths=[D/p for p in ['xu64.py','checkxu.py','fitxu.py']]+sorted((D/'core/spanver').glob('*.py'))
    paths += [P/p for p in ['fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json']]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in parent['inputs']]
    meta=dict(controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,previous='XP independently refit, joint conditional likelihood with directional alignments',
                version=sha(fm.V/'fitA63.py'),parameters=STRENGTHS)
    begin(D,MENU,paths,meta)
    g,_,_,splits,groups,r=source_train()
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    extended=[rt.prep64(t['document_text'],t['model_output']) for t in g]
    prep=[(a,b) for a,b,c in extended]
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
    diag.update({'joint'+str(a):ix(lambda i,n,q:i==a and (n!=0 or q>=3)) for a in [0,1]})
    diag.update(gate_only=ix(lambda i,n,q:n!=0 and q<3),location_only=ix(lambda i,n,q:n==0 and q>=3),double_only=ix(lambda i,n,q:n==0 and q==9))
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    def predict(s,part,i,k,j):
        profiles,op=predictions[s+str(k)][i]
        return rt.decide64(profiles,op,MENU[j])
    result=metrics(D,MENU,g,splits,arrays,predict)
    fc=write_counts(D/'counts.csv',vector_report('XU',result['metrics']))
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
    model,summary=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,extended)
    out={}
    for j in frozen['frozen']:
        name='XU-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,
         controls=control,sites=sum(len(z[2][0]) for z in extended)))
    print('XU full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
