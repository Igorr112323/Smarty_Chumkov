"""XV. Conditional cues from high frequency words in training documents."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp'
sys.path[:0]=[str(D),str(W),str(P)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import expit
assert sha(D/'plan.md')=='8363ced2e23cfc2bd2b6cc8a4c8b38ca56722371ab7632e607af422bebc70dab'
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
import fitxp as fp
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xv64.py',(D/'xv64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xvcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xvcore']=pkg
spec.loader.exec_module(pkg)
from xvcore import xv64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xv64.py'
MENU=list(itertools.product(range(2),rt.GATES,range(len(rt.MODES)),rt.CUTS,range(10)))
assert len(MENU)==9180
CONTROL={MENU.index((0,12,0,.70,1)):('xm',3127),MENU.index((0,12,0,.70,2)):('xp',2982),
         MENU.index((0,15,0,.69,0)):('xm',3860)}
STRENGTHS=(4.,8.)
def _frequency(rows):
    df=collections.defaultdict(set)
    for r in rows:
        for tok in r['features'][0][1]:df[tok].add(r['group'])
    known=sorted([k for k,v in df.items() if len(v)>=6],key=lambda k:(-len(df[k]),k))[:320]
    assert len({rt._key(t) for t in df})==len(df)
    return {rt._key(t):(i,(14./(len(df[t])+8))**.25) for i,t in enumerate(known)}
def fit_lex(rows):
    vocab=_frequency(rows)
    weights=np.asarray([t['weight'] for t in rows],float)
    n=np.asarray([t['n'] for t in rows],float)
    b=np.asarray([rt._base(t['r']) for t in rows],float)
    y=np.asarray([float(bool(t['gold'])) for t in rows])
    frac=np.asarray([t['frac'] for t in rows],float)
    width=np.asarray([float(t['wide']) for t in rows])
    assert len(vocab) and np.all(np.isfinite(b)) and 0<y.sum()<len(y) and 0<width.sum()<y.sum()
    assert all(0<=t<=1 for t in frac)
    out=[];info=[]
    for form in (0,1):
        d=len(vocab)*(1 if not form else 4)
        x=np.zeros((len(rows),2*d),float)
        for i,r in enumerate(rows):
            for pos,ix,t in rt._encode(r['features'][0],vocab,form):
                for j,v in enumerate(t,ix):
                    x[i,j]=v
                    x[i,j+d]=round(v*rt._interaction(r['r']))
        assert np.isfinite(x).all() and np.count_nonzero(x)>0
        x/=4096.
        log=[];net=[];targets=[]
        for j in range(3):
            if j==0:
                A,wt,z,ref=x,weights,b,y
            if j==1:
                A,wt,z,ref=x,weights*np.clip(np.sqrt(n/40.),.6,1.75),b,frac
            if j==2:
                sel=y>0
                A,wt,z,ref=x[sel,:d],weights[sel],np.full(int(sel.sum()),math.log(2.)),width[sel]
            ridge=np.array([STRENGTHS[0]]*d+[STRENGTHS[1]]*(A.shape[1]-d))
            def objective(u):
                v=z+A@u
                err=np.logaddexp(0.,v)-ref*v
                return np.dot(err,wt)+.5*np.dot(ridge,u*u),A.T@(wt*(expit(v)-ref))+ridge*u
            init=np.zeros(A.shape[1])
            example=.012*np.sin(np.arange(len(init))+.11)
            directions=[np.cos(i*(np.arange(len(init))+.37)) for i in (.48,1.34,2.24,3.14)]
            grad=objective(example)[1]
            df=max(abs((objective(example+1e-6*t)[0]-objective(example-1e-6*t)[0])/(2.e-6)-np.dot(grad,t)) for t in directions)
            assert df<1.e-5
            fit=minimize(objective,init,jac=True,method='L-BFGS-B',options=dict(maxiter=500,maxls=60,ftol=1e-14,gtol=1e-8))
            norm=float(np.linalg.norm(fit.jac))
            assert fit.success and fit.fun<=objective(init)[0]+1.e-9 and np.isfinite(fit.x).all() and norm<1.e-3,(fit.message,norm)
            rounded=np.rint(1024.*fit.x).astype(np.int64)
            quantized=rounded/1024.
            full=x[:,:len(quantized)]
            targets.append(full@quantized)
            delta=float(np.abs(full@(quantized-fit.x)).max())
            log.append(dict(size=len(fit.x),gradient_error=float(df),stationarity=norm,limit=1e-3,n=int(len(ref)),max_quant_error=delta,
                            initial=float(objective(init)[0]),best=float(fit.fun),stored=float(objective(quantized)[0]),
                            iterations=int(fit.nit),raw=digest(fit.x.tolist())))
            net.append(rounded.tolist())
        head=vocab,net,d
        values=np.asarray([rt._evaluate(r['features'][0],head,r['r'],form)[:3] for r in rows],float)
        assert np.array_equal(values,np.column_stack(targets))
        info.append(dict(settings=form,stats=log,n_frequency=len(vocab),head=digest(head),predictions=digest(values.tolist())))
        out.append(head)
    return out,dict(n=len(rows),docmass=float(weights.sum()),vocabulary=digest(vocab),reports=info)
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
            rows.append(dict(r,features=features,group=ids[i]))
        innerlogs.append(dict(tr=digest(train_set),excluded=digest(excluded),inner=proof,overlap=0))
    assert digest(raw)==log['training_data'] and len(rows)==len(tr)
    heads,analysis=fit_lex(rows)
    return dict(prior,lex=heads),dict(xp=log,analysis=analysis,deep=innerlogs,rows=digest(rows))
def repeat(tag,*args):
    m,r=train(tag,*args)
    again=train(tag,*args)
    assert jbytes([m,r])==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    print('XV',tag,len(args[0]),'two fits agree',h[:16],now(),flush=True)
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxv.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XV',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XV finished',sha(D/'complete.json'),now(),flush=True)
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
    rows=[dict(features=r[3],gold=() if i==1 else [(0,2)],wide=i!=1 and i%2,r=r[4],weight=1.,frac=(i%5)/5.,group=i,n=6+i%7) for i,r in enumerate(samples*7)]
    dset,_=fit_lex(rows)
    model=dict(m,lex=dset)
    for a,d,storage,_,_ in samples:
        profiles,op=rt.generate64(a,storage,model)
        for j in list(range(0,len(MENU),143))+list(CONTROL):
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(model,recipe=MENU[j]))
    print('XV synthetic checks only',len(samples),now(),flush=True)
def main():
    if sys.argv[1:]==['test']:
        synthetic()
        return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train();check(g,splits)
        return
    assert sys.argv[1:]==['fit']
    paths=[D/p for p in ['xv64.py','checkxv.py','fitxv.py']]+sorted((D/'core/spanver').glob('*.py'))
    paths += [P/p for p in ['fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json']]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in parent['inputs']]
    meta=dict(controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,previous='XP independently refit, frequent lexical dependencies and evidence contrast',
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
    diag.update({'lex'+str(a):ix(lambda i,n,q:i==a and (n!=0 or q>=3)) for a in [0,1]})
    diag.update(gate_only=ix(lambda i,n,q:n!=0 and q<3),width_only=ix(lambda i,n,q:n==0 and q in (3,4)),
                plain=ix(lambda i,n,q:n==0 and q in (5,6)),trace=ix(lambda i,n,q:n==0 and q in (7,8,9)))
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    def predict(s,part,i,k,j):
        profiles,op=predictions[s+str(k)][i]
        return rt.decide64(profiles,op,MENU[j])
    result=metrics(D,MENU,g,splits,arrays,predict)
    fc=write_counts(D/'counts.csv',vector_report('XV',result['metrics']))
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
        name='XV-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(model,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=summary,results=sha(D/'results.json'),counts=fc,
         controls=control,vocabulary_size=len(model["lex"][0][0])))
    print('XV full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
