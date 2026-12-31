"""All base, conditional, inner holdout and localization fits isolated by document."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm'
sys.path[:0]=[str(D),str(W),str(M)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import logsumexp,softmax
assert sha(D/'plan.md')=='88905d6a15ac8750adc619490f4f2c47013f08455c56f2a9f09f0c72daf635b0'
assert sha(M/'complete.json')=='c36faeaa89a15c5beef9303c18aca1c1c5c75fb2dd306fb30b318fa7b0f9dbe9'
parent=read(M/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
import fit_xm as fm
for f in sorted((M/'xmportable').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'transport/spanver'/f.name,f.read_bytes())
import importlib.util
from scipy.special import expit
save_bytes(D/'transport/spanver/xp64.py',(D/'xp64.py').read_bytes())
spec=importlib.util.spec_from_file_location('localxp',D/'transport/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['localxp']=pkg
spec.loader.exec_module(pkg)
from localxp import xp64 as rt
assert Path(rt.__file__).resolve()==D/'transport/spanver/xp64.py'
MENU=list(itertools.product(rt.GATES,range(len(rt.MODES)),rt.CUTS,range(9)))
assert len(MENU)==8721
CONTROL={MENU.index((12,0,.70,1)):3127,MENU.index((15,0,.69,0)):3860}
PENALTY=3.;SEEDS=[64171,64173]
def features(a):
    data=np.sort(a,axis=0)
    # Interior empirical quantiles rounded to the lower support point.
    cuts=data[[(len(a)-1)*i//8 for i in range(1,8)]]
    tests=[(j,int(v)) for j,col in enumerate(cuts.T) for v in np.unique(col) if v<data[-1,j]]
    table=np.array([a[:,j]<=cut for j,cut in tests],float)
    assert tests==sorted(tests)
    return tests,table
def build(a,ids,base,wt,y,tests,mask,seed):
    rng=np.random.default_rng(seed)
    groups=np.unique(ids)
    assert len(groups)>15
    column=np.array([test[0] for test in tests])
    z=base.copy();n=len(z);forest=[];quality=[]
    for it in range(36):
        p=expit(z)
        use=np.isin(ids,rng.choice(groups,max(1,len(groups)*85//100),replace=False))
        g=wt*(y-p)*use
        h=wt*p*(1.-p)*use
        def quality_one(s,q):return s*s/(q+PENALTY)
        path=np.zeros(n,int);nodes=[]
        for level in (0,1):
            active=rng.choice(a.shape[1],max(1,a.shape[1]//3),replace=False)
            pool=np.flatnonzero(np.isin(column,active))
            if not len(pool):break
            candidates=mask[pool]
            allowed=np.ones(len(pool),bool)
            gain=np.zeros(len(pool))
            for leaf in range(1<<level):
                members=(path==leaf)&use
                matrix=np.column_stack((members,g*members,h*members))
                count,tot,den=matrix.sum(0)
                left,sums,curves=(candidates@matrix).T
                allowed&=(left>=6)&(count-left>=6)
                gain+=quality_one(sums,curves)+quality_one(tot-sums,den-curves)-quality_one(tot,den)
            gain[~allowed]=-np.inf
            best=np.argmax(gain)
            if gain[best]<=0.:break
            q=int(pool[best]);nodes.append(tests[q])
            path=path*2+(mask[q]==0)
        score=[]
        for i in range(1<<len(nodes)):
            m=path==i
            assert sum(m&use)>=6
            score.append(.18*max(-2.,min(2.,float(np.sum(g[m])/(np.sum(h[m])+PENALTY)))))
        forest.append((nodes,score))
        z+=np.array(score)[path]
        quality.append(float(wt@(np.logaddexp(0.,z)-y*z)))
    return forest,z,quality
def gradient(records,ids,name):
    kept=[i for i,t in enumerate(records) if name!='W' or t['gold']]
    rows=[records[i] for i in kept]
    components=np.asarray([ids[i] for i in kept])
    arr=np.asarray([t['x'] for t in rows],dtype=np.int64)
    y=np.asarray([(bool(r['gold']) if name=='E' else r['frac'] if name=='T' else r['wide']) for r in rows],float)
    base=np.clip(9.*(np.asarray([r['r'] for r in rows])-.70)-.55,-3.,3.)
    wt=np.array([r['weight'] for r in rows],float)
    constant=0.
    if name=='T':
        total=wt.sum()
        wt*=np.clip(np.sqrt(np.array([r['n'] for r in rows])/40.),.5,2.)
        wt*=total/wt.sum()
    if name=='W':
        freq=collections.Counter(components)
        wt=np.array([1./freq[i] for i in components],float)
        constant=math.log((1.+wt@y)/(1.+wt@(1.-y)))
        base[:]=constant
    tests,mask=features(arr)
    trees=[];preds=[];loss=[]
    for seed in SEEDS:
        branch,z,term=build(arr,components,base,wt,y,tests,mask,seed)
        trees.extend([(nodes,[x*.5 for x in score]) for nodes,score in branch])
        loss.append(term)
        preds.append(z-base+constant)
    model=constant,trees
    check=np.array([rt._eval(row['x'],model) for row in rows])
    assert np.max(np.abs(check-np.mean(preds,axis=0)))<1e-11
    assert np.isfinite(check).all()
    return model,dict(samples=len(rows),groups=len(set(components.tolist())),positive=float(wt@y),mass=float(wt.sum()),
       splits=len(tests),trees=len(trees),depths=dict(collections.Counter(len(t[0]) for t in trees)),
       initial=float(wt@(np.logaddexp(0.,base)-y*base)),loss=loss,predictions=digest(check.tolist()))
def train_xp(tag,tr,g,part,weights,prep,ids,keys):
    rows=[];groups=[];info=[]
    for k in sorted({part[i] for i in tr}):
        inner=[i for i in tr if part[i]!=k];heldout=[i for i in tr if part[i]==k]
        assert not set(ids[i] for i in inner)&set(ids[i] for i in heldout)
        assert not set().union(*(keys[i] for i in inner))&set().union(*(keys[i] for i in heldout))
        m,stats=fm.baseline(inner,g,prep)
        nextrows=fm.row_targets(g,heldout,weights,part,prep,m)
        assert len(nextrows)==len(heldout)
        rows.extend(nextrows);groups.extend(ids[i] for i in heldout)
        info.append(dict(train=digest(inner),excluded=digest(heldout),features=digest(nextrows),base=stats,overlap=0))
    prior=read(M/'training.json')['folds'][tag] if tag!='full' else read(M/'full.json')['complete_train']
    assert digest(rows)==prior['details']['independent_features']
    assert digest(tr)==prior['fit_rows'] and len(rows)==len(tr)
    extra,heads=fm.corrections(rows,fm.rt._logit)
    main,log=fm.baseline(tr,g,prep)
    model=dict(main,**extra)
    assert jbytes(model)==jbytes(read(M/'models'/(tag+'.json')))
    forest={};reports={}
    for key in ['E','T','W']:forest[key],reports[key]=gradient(rows,groups,key)
    return dict(model,forest=forest),dict(inner=info,heads=heads,base=log,prior=digest(model),summary=reports,training_data=digest(rows))
def repeat(tag,tr,g,part,w,prep,ids,keys):
    m,r=train_xp(tag,tr,g,part,w,prep,ids,keys)
    again,rep=train_xp(tag,tr,g,part,w,prep,ids,keys)
    assert jbytes([m,r])==jbytes([again,rep])
    sha256=write_json(D/'models'/(tag+'.json'),m)
    print('XP',tag,len(tr),'two fits agree',sha256[:16],now(),flush=True)
    return m,dict(sha256=sha256,fit_rows=digest(tr),n=len(tr),twice=True,details=r)
def calc_grid(views,g,cal):
    a=np.zeros((len(MENU),25),np.int32)
    for i in cal:
        code,mat=table(g[i]);signals,op=views[i]
        assert len(signals)==1
        gates,off,on=signals[0]
        no=code(rt.xm.sem_apply(off,op))
        active=np.asarray(gates)[:,:,None]>=np.array(rt.CUTS)
        yes=np.array([code(rt.xm.sem_apply(z,op)) for z in on])
        idx=np.where(active[:,:,:,None],yes,no).ravel()
        assert len(idx)==len(MENU)
        for j in range(0,len(MENU),137):assert idx[j]==code(rt.decide64(signals,op,MENU[j]))
        a+=mat()[idx]
    return a
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxp.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XP',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,xm_exact=4408,splits=['train'],held_access=False,val_access=False))
    print('XP finished',sha(D/'complete.json'),now(),flush=True)
def synthetic():
    x=np.arange(128*24).reshape(128,24)%53
    cases=[dict(x=a.tolist(),weight=1.,gold=[(0,1)] if i%3 else [],wide=i%5<2,n=3+i,frac=(i%8)/8.,r=.2+(i%12)/15.) for i,a in enumerate(x)]
    idx=list(range(128))
    for key in ('E','T','W'):
        a=gradient(cases,idx,key);b=gradient(cases,idx,key)
        assert jbytes(a)==jbytes(b)
        print('synthetic',key,a[1]['trees'],a[1]['depths'])
    p=read(M/'models/v70.json')
    forest={k:(.05,[([[0,70]],[.015,.08])]) for k in ('E','T','W')}
    model=dict(p,forest=forest)
    for a,d in [('В теплице 29 ваз. Грунт сменили.','В теплице 18 ваз. Вчера заменили грунт.'),
        ('Обновлённые условия позволяют изменять сроки. Кроме того, возможны скидки при заказе.','Скидок нет. Новое положение вступит в силу.')]:
        profiles,op=rt.generate64(a,rt.prep64(d,a),model)
        for j in list(range(0,len(MENU),157))+list(CONTROL):
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(model,recipe=MENU[j]))
    print('synthetic validated',now(),flush=True)
def main():
    if sys.argv[1:]==['test']:
        synthetic();return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train()
        check(g,splits);return
    paths=[D/p for p in ['xp64.py','checkxp.py','fitxp.py']]+sorted((D/'transport/spanver').glob('*.py'))
    paths += [M/p for p in ['fit_xm.py','xm_loss.py','xm64.py','complete.json','training.json','start.json','full.json']]
    paths+=sorted((M/'xmportable').glob('*.py'))+[M/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    begin(D,MENU,paths,dict(controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,
         previous='XM with three new symmetric boosting tasks',version=sha(fm.V/'fitA63.py'),seeds=SEEDS,penalty=PENALTY))
    g,_,_,splits,groups,r=source_train()
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    prep=[rt.prep64(t['document_text'],t['model_output']) for t in g]
    assert all(len(b)==1 for b,op in prep)
    log={};predictions={};arrays={}
    for s,fold in splits.items():
        arr=[]
        for k in range(5):
            tr,cal,test=role(fold,k);tag=s+str(k)
            m,log[tag]=repeat(tag,tr,g,fold,weights,prep,ids,keys)
            view={i:rt.generate64(g[i]['model_output'],prep[i],m) for i in cal+test}
            predictions[tag]=view
            arr.append(calc_grid(view,g,cal))
        arrays[s]=np.asarray(arr)
    lock(D/'training.json',dict(utc=now(),splits=r['schemes'],folds=log,control=CONTROL))
    def ix(f):return [j for j,(a,b,c,d) in enumerate(MENU) if f(rt.MODES[b][0],d)]
    diag={'xm'+str(t):[j] for j,t in CONTROL.items()}
    diag.update(nonzero=ix(lambda n,i:n>0),E=ix(lambda n,i:n==1),T=ix(lambda n,i:n==2),
             width=ix(lambda n,i:i>=3),old=ix(lambda n,i:i<=2))
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    def predict(s,part,i,k,j):
        signals,op=predictions[s+str(k)][i]
        return rt.decide64(signals,op,MENU[j])
    report=metrics(D,MENU,g,splits,arrays,predict)
    prior=read(M/'results.json')
    assert prior['local_coords']==sha(M/'local/coords.json')
    for panel,a in report['metrics'].items():
        for j,v in CONTROL.items():assert a[str(j)]==prior['metrics'][panel][str(v)]
    h=write_counts(D/'counts.csv',vector_report('XP',report['metrics']))
    m,detail=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys)
    out={}
    for j in frozen['frozen']:
        name='XP-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(m,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=detail,results=sha(D/'results.json'),counts=h,controls=CONTROL))
    print('XP full',out,now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
