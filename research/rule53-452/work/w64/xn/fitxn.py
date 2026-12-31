"""All base, conditional, inner holdout and localization fits isolated by document."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm'
sys.path[:0]=[str(D),str(W),str(M)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import logsumexp,softmax
assert sha(D/'plan.md')=='65124ad89763680abe1ca8a66d6d5c98c444b0ab65bcaf02ed69bb1205e52455'
assert sha(M/'complete.json')=='c36faeaa89a15c5beef9303c18aca1c1c5c75fb2dd306fb30b318fa7b0f9dbe9'
parent=read(M/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
import fit_xm as fm
for f in sorted((M/'xmportable').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'transport/spanver'/f.name,f.read_bytes())
assert sha(W/'xl/premise64.py')=='b8e29ec349e9a47b7693194bac74235b9db45150f8347a3fee283f19a7c9a8e7'
for f in (D/'xn64.py',W/'xl/premise64.py'):
    save_bytes(D/'transport/spanver'/f.name,f.read_bytes())
import importlib.util
spec=importlib.util.spec_from_file_location('localxn',D/'transport/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['localxn']=pkg
spec.loader.exec_module(pkg)
from localxn import xn64 as rt
assert Path(rt.__file__).resolve()==D/'transport/spanver/xn64.py'
MENU=list(itertools.product(rt.GATES,rt.CUTS,range(len(rt.MODES))))
assert len(MENU)==9928
CONTROL=MENU.index((12,.7,1))
def labels(tr,g,storage,wt):
    for i in tr:
        a=g[i]['model_output']
        gold=[(t['start'],t['end']) for t in g[i]['spans']]
        if not gold or any(2*(h-l+1)>=len(a) for l,h in gold):continue
        assert len(storage[i][1])==1
        u,x=storage[i][1][0]
        if len(u)==1:continue
        mass=[math.fsum(max(0,min(b,d)-max(a,c)+1)/(d-c+1) for c,d in gold) for a,b in u]
        if not any(mass):continue
        yield x,rt._norm(mass),wt[i]
def local_model(obs):
    no=np.ones(3,float);yes=np.ones(3,float)
    totals=[];items=[];out=[];indicators=[];slices=[]
    for i,(x,mass,w) in enumerate(obs):
        n=len(x)
        for j,y in enumerate(mass):
            k=rt._type(j,n);no[k]+=w;yes[k]+=w*y
        z=np.array(x,float)
        dev=z-z.mean(0)
        totals.append(w*np.mean(dev*dev,axis=0))
        items.extend(dev)
        out.extend(mass);indicators.extend([i]*n)
        slices.append(w)
    wt=np.array(slices,float)
    inv=1./np.maximum(.02*4096.,np.sqrt(np.sum(totals,axis=0)/wt.sum()))
    x=np.clip(np.asarray(items)*inv,-3.,3.)
    target=np.asarray(out,float)
    ids=np.asarray(indicators)
    offsets=np.flatnonzero(np.r_[True,np.diff(ids)!=0])
    n=x.shape[1]
    assert len(offsets)==len(obs) and len(obs)>0
    assert np.max(abs(np.bincount(ids,weights=target)-1.))<1e-10
    fits=[];proofs=[]
    for penalty in (6.,45.):
        def loss(b):
            h=x@b
            mx=np.maximum.reduceat(h,offsets)
            exp=np.exp(h-mx[ids])
            total=np.add.reduceat(exp,offsets)
            val=np.dot(wt,mx+np.log(total)-np.add.reduceat(h*target,offsets))+.5*penalty*np.dot(b,b)
            der=((exp/total[ids]-target)*wt[ids])@x+penalty*b
            return val,der
        origin=np.zeros(n)
        res=minimize(loss,origin,method='L-BFGS-B',jac=True,options={'maxiter':500,'ftol':1e-12,'gtol':1e-7,'maxls':40})
        assert res.success and res.fun<=loss(origin)[0] and np.isfinite(res.x).all(),str(res.message)
        fits.append(res.x.tolist())
        proofs.append(dict(penalty=penalty,initial=loss(origin)[0],final=res.fun,grad=abs(res.jac).max(),iters=int(res.nit)))
    location=dict(freq=(yes/no).tolist(),inv=inv.tolist(),coefficients=fits)
    for j in range(2):
        scores=x@np.array(fits[j])
        for i,(rows,mass,w) in enumerate(obs):
            assert np.max(abs(softmax(scores[ids==i])-rt._rank(location,rows,j)))<1e-11
    return location,dict(proofs=proofs,observations=len(obs),units=len(out),width=n,weight=wt.sum())
def train(tag,g,tr,parts,weights,storage,prep,ids,keys):
    main,report=fm.fit(tr,g,parts,weights,prep,ids,keys)
    prior=read(M/'models'/(tag+'.json'))
    assert jbytes(prior)==jbytes(main)
    obs=list(labels(tr,g,storage,weights))
    loc,proof=local_model(obs)
    return dict(main,location=loc),dict(xm=report,location=proof,alignment=sha(M/'models'/(tag+'.json')),observations=digest(obs))
def repeat(tag,g,tr,parts,weights,storage,prep,ids,keys):
    m,report=train(tag,g,tr,parts,weights,storage,prep,ids,keys)
    m2,dup=train(tag,g,tr,parts,weights,storage,prep,ids,keys)
    assert jbytes([m,report])==jbytes([m2,dup])
    h=write_json(D/'models'/(tag+'.json'),m)
    print('XN',tag,len(tr),report['location']['observations'],'repeat verified',h[:14],now(),flush=True)
    return m,dict(sha256=h,n=len(tr),fit_rows=digest(tr),exact=True,training=report)
def calc_grid(views,g,cal):
    a=np.zeros((len(MENU),25),np.int32)
    for i in cal:
        code,mat=table(g[i]);signals,op=views[i]
        assert len(signals)==1
        gates,off,on=signals[0]
        no=code(rt.xm.sem_apply(off,op))
        active=np.array([gates[s] for s in rt.GATES])[:,None]>=np.array(rt.CUTS)
        unique=np.asarray([code(rt.xm.sem_apply(on[j],op)) for j in range(len(rt.MODES))])
        idx=np.where(active[:,:,None],unique,no).ravel()
        assert len(idx)==len(MENU)
        for j in range(0,len(MENU),239):assert idx[j]==code(rt.decide64(signals,op,MENU[j]))
        a+=mat()[idx]
    return a
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxn.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XN',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,xm_exact=2204,splits=['train'],held_access=False,val_access=False))
    print('XN finished',sha(D/'complete.json'),now(),flush=True)
def preflight():
    cases=[('Первый участник получил выплату. Он не продал дом. Автомобиль куплен ранее.',
            'Первый получил аванс. Он продал ферму. Машина на месте. По решению судьи её вернули.'),
           ('Ответ дан ранее, цена 12 рублей.','Цена 14 рублей.'), ('Отгрузка.','Ничего не сообщалось.')]
    base=read(M/'models/v70.json')
    for d,a in cases:
        storage=rt.prep64(d,a)
        for u,x in storage[1]:
            if not x:continue
            assert len(x)>=2
            model,s=local_model([(x,rt._norm([1.]+[.5]*(len(x)-1)),1.)])
            m=dict(base,location=model)
            out,op=rt.generate64(a,storage,m)
            for j in range(0,len(MENU),53):
                assert rt.decide64(out,op,MENU[j])==rt.infer64(d,a,dict(m,recipe=MENU[j]))
            print('pure synthetic XN',len(x),len(x[0]),len(out),now())
def main():
    if sys.argv[1:]==['test']:
        preflight();return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train()
        check(g,splits);return
    paths=[D/p for p in ['xn64.py','checkxn.py','fitxn.py']]+sorted((D/'transport/spanver').glob('*.py'))
    paths += [M/p for p in ['fit_xm.py','xm_loss.py','xm64.py','complete.json','training.json','start.json','full.json']]+[W/'xl/premise64.py']
    paths+=sorted((M/'xmportable').glob('*.py'))+[M/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    begin(D,MENU,paths,dict(control=CONTROL,local=[6.,45.],gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,
         previous='XM plus a conditional location model',version=sha(fm.V/'fitA63.py')))
    g,_,_,splits,groups,r=source_train()
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    storage=[rt.prep64(t['document_text'],t['model_output']) for t in g]
    prep=[v[0] for v in storage]
    assert all(len(b)==1 for b,op in prep)
    print('XN prepared',len(prep),len(MENU),now(),flush=True)
    log={};predictions={};arrays={}
    for s,fold in splits.items():
        arr=[]
        for k in range(5):
            tr,cal,test=role(fold,k);tag=s+str(k)
            m,log[tag]=repeat(tag,g,tr,fold,weights,storage,prep,ids,keys)
            view={i:rt.generate64(g[i]['model_output'],storage[i],m) for i in cal+test}
            predictions[tag]=view
            arr.append(calc_grid(view,g,cal))
        arrays[s]=np.asarray(arr)
    lock(D/'training.json',dict(utc=now(),splits=r['schemes'],folds=log,control=CONTROL))
    def ix(f):return [j for j,(_,_,u) in enumerate(MENU) if u>=2 and f(*rt.MODES[u])]
    diag=dict(previous=[CONTROL],new=ix(lambda *t:True),two=ix(lambda *t:t[-1]),single=ix(lambda *t:not t[-1]),
       distribution=ix(lambda *t:t[1]==.5),trained=ix(lambda *t:t[0]<2),L6=ix(lambda *t:t[0]==0),L45=ix(lambda *t:t[0]==1))
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    def predict(s,part,i,k,j):
        signals,op=predictions[s+str(k)][i]
        return rt.decide64(signals,op,MENU[j])
    report=metrics(D,MENU,g,splits,arrays,predict)
    prior=read(M/'results.json')
    assert prior['local_coords']==sha(M/'local/coords.json')
    for panel,a in report['metrics'].items():assert a[str(CONTROL)]==prior['metrics'][panel]['3127']
    h=write_counts(D/'counts.csv',vector_report('XN',report['metrics']))
    m,detail=repeat('full',g,list(range(len(g))),splits['v7'],weights,storage,prep,ids,keys)
    out={}
    for j in frozen['frozen']:
        name='XN-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(m,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=detail,results=sha(D/'results.json'),counts=h,control=CONTROL))
    print('XN full',out,now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
