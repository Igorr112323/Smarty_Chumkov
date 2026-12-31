"""Double cross-fitting of fixed NLI targets. Teacher never used on student inference."""
from pathlib import Path
import sys,os,collections,itertools,subprocess,math,importlib.util
D=Path(__file__).resolve().parent;W=D.parent;M=W/'xm';P=W/'xp';T=D/'teacher'
sys.path[:0]=[str(D),str(W),str(P)]
from flow64 import *
from common62 import data_keys
from scipy.optimize import minimize
from scipy.special import expit
assert sha(D/'plan.md')=='f06980dd1dd59df713ac212c727558e5d6f128916c36f54e137b29964474f61c'
assert sha(P/'complete.json')=='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4'
parent=read(P/'start.json')
for f,h in parent['inputs'].items():assert sha(W/f)==h
import fitxp as fp
fm=fp.fm
for f in sorted((P/'transport/spanver').glob('*.py')):
    assert sha(f)==parent['inputs'][f.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/f.name,f.read_bytes())
save_bytes(D/'core/spanver/xq64.py',(D/'xq64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xqcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xqcore']=pkg
spec.loader.exec_module(pkg)
from xqcore import xq64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xq64.py'
MENU=list(itertools.product(range(2),rt.GATES,range(len(rt.MODES)),rt.CUTS,range(6)))
ALT=MENU[:len(MENU)//2]
assert len(MENU)==5508 and len(ALT)==2754
CONTROL={MENU.index((0,12,0,.70,1)):('xm',3127),MENU.index((0,12,0,.70,2)):('xp',2982),
         MENU.index((0,15,0,.69,0)):('xm',3860)}
KEYS=('E','T','W')
def params(rows,key):
    n=len(rows)
    target=np.array([bool(r['gold']) if key=='E' else r['frac'] if key=='T' else r['wide'] for r in rows],float)
    base=np.clip(9.*(np.array([r['r'] for r in rows])-.7)-.55,-3.,3.) if key!='W' else np.zeros(n)
    freq=collections.Counter(r['component'] for r in rows)
    wt=np.array([1./freq[r['component']] for r in rows])
    if key=='T':
        mass=wt.sum()
        wt*=np.clip(np.sqrt(np.array([r['n'] for r in rows])/40.),.5,2.)
        wt*=mass/wt.sum()
    return target,wt,base
def logreg(rows,key,source):
    pop=[r for r in rows if key!='W' or r['gold']]
    y,wt,base=params(pop,key)
    teacher=source<0
    ridge=24. if teacher else 48.
    a=np.array([r['nli' if teacher else 'x'] for r in pop],dtype=float)
    if not teacher:
        prior=np.array([r['oof'][key] for r in pop],float)
        if source==0:y=(y+prior)*.5
        else:
            mass=wt.sum()
            wt*=.5+np.abs(y-prior)
            wt*=mass/wt.sum()
    mu=np.average(a,axis=0,weights=wt)
    sd=np.sqrt(np.average((a-mu)**2,axis=0,weights=wt))
    inv=np.where(sd>1.e-10,1./np.maximum(sd,1.e-10),0.)
    X=np.column_stack((np.clip((a-mu)*inv,-3.,3.),np.ones(len(a))))
    def loss(u):
        z=X@u+base
        value=wt@(np.logaddexp(0.,z)-y*z)+.5*ridge*(u[:-1]@u[:-1])
        grad=X.T@(wt*(expit(z)-y))
        grad[:-1]+=ridge*u[:-1]
        return value,grad
    start=np.zeros(X.shape[1])
    sol=minimize(loss,start,jac=True,method='L-BFGS-B',options={'maxiter':500,'maxls':70,'gtol':1e-8,'ftol':1e-14})
    norm=float(np.max(np.abs(sol.jac)))
    assert sol.success and norm<.001,(sol.message,norm)
    head=(mu.tolist(),inv.tolist(),sol.x.tolist())
    z=np.array([rt.xm._logit(x,head) for x in a])
    assert np.max(np.abs(z-X@sol.x))<1e-10
    return head,dict(n=len(a),dim=a.shape[1],ridge=ridge,target=float(y@wt),mass=float(wt.sum()),initial=float(loss(start)[0]),
                  final=float(sol.fun),gradient=norm,iterations=int(sol.nit),model=digest(head),output=digest(z.tolist()))
def regress(rows,source):
    models={};logs={}
    for k in KEYS:models[k],logs[k]=logreg(rows,k,source)
    return models,logs
def annotate(rows,teacher):
    for k in KEYS:
        base=np.clip(9.*(np.array([r['r'] for r in rows])-.7)-.55,-3.,3.) if k!='W' else np.zeros(len(rows))
        values=[rt.xm._logit(r['nli'],teacher[k]) for r in rows]
        prob=expit(base+np.array(values))
        for x,r in zip(prob,rows,strict=True):r.setdefault('oof',{})[k]=float(x)
def train(tag,tr,g,part,wt,prep,ids,keys,signals):
    prior,log=fp.train_xp(tag,tr,g,part,wt,prep,ids,keys)
    assert jbytes(prior)==jbytes(read(P/'models'/(tag+'.json')))
    blocks={};base={}
    def fit(rows):
        items=tuple(rows)
        if items not in base:base[items]=fm.baseline(rows,g,prep)[0]
        return base[items]
    def observations(training,excluded):
        assert not set(ids[i] for i in training)&set(ids[i] for i in excluded)
        assert not set().union(*(keys[i] for i in training))&set().union(*(keys[i] for i in excluded))
        data=fm.row_targets(g,excluded,wt,part,prep,fit(training))
        assert len(data)==len(excluded)
        for r,i in zip(data,excluded,strict=True):
            r.update(nli=signals[i],component=ids[i])
        return data
    rows=[];reps=[];raw=[]
    for k in sorted({part[i] for i in tr}):
        inner=[i for i in tr if part[i]!=k];excluded=[i for i in tr if part[i]==k]
        holdout=observations(inner,excluded)
        raw.extend([{q:y for q,y in r.items() if q not in ('nli','component')} for r in holdout])
        for_train=[];innerlog=[]
        for j in sorted({part[i] for i in inner}):
            inside=[i for i in inner if part[i]!=j];val=[i for i in inner if part[i]==j]
            assert not set(ids[i] for i in inside)&set(ids[i] for i in excluded)
            obs=observations(inside,val)
            for_train.extend(obs)
            innerlog.append(dict(inside=digest(inside),block=digest(val),observations=digest(obs),train=len(inside),
                            n=len(val),overlap=0))
        assert {r['component'] for r in for_train}=={ids[i] for i in inner}
        assert not {r['component'] for r in for_train}&{r['component'] for r in holdout}
        heads,record=regress(for_train,-1)
        annotate(holdout,heads)
        rows.extend(holdout)
        reps.append(dict(train=digest(inner),out=digest(excluded),weights=record,deep=innerlog,
                 out_predictions=digest(holdout),overlap=0))
    assert digest(raw)==log['training_data'] and len(rows)==len(tr)
    teacher,trep=regress(rows,-1)
    student=[];fitlog=[]
    for mode in (0,1):
        h,r=regress(rows,mode)
        student.append(h);fitlog.append(r)
    return dict(prior,student=student),teacher,dict(xp=log,teacher=trep,students=fitlog,deeper=reps,unique_fits=len(base),features=digest(rows))
def repeat(tag,*args):
    m,t,r=train(tag,*args)
    again=train(tag,*args)
    assert jbytes([m,t,r])==jbytes(again)
    h=write_json(D/'models'/(tag+'.json'),m)
    j=write_json(T/'models'/(tag+'.json'),t)
    print('XQ',tag,len(args[0]),'two fits agree',h[:16],j[:16],now(),flush=True)
    return m,t,dict(sha256=h,teacher=j,n=len(args[0]),fit_rows=digest(args[0]),twice=True,details=r)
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
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxq.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XQ',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XQ finished',sha(D/'complete.json'),now(),flush=True)
def check_material():
    assert read(D/'extract-start.json')['config']['plan']==sha(D/'plan.md')
    for n,h in read(D/'extract-start.json')['config']['scripts'].items():assert sha(D/n)==h,n
    proof=read(D/'replay.json')['result']
    assert proof==read(D/'prepare.json')['result']
    assert proof['config']==sha(D/'extract-start.json') and proof['scores']==sha(D/'local/nli.json')
    return read(D/'local/nli.json')
def synthetic():
    samples=[]
    for i in range(85):
        r=dict(gold=((4,9),) if i%3 else (),frac=(i%9)/8.,n=i+8,wide=i%4>1,
             component=i//2,r=.2+i/100.,x=[i,i%4,i%3],nli=rt.support([[i*790,60000,50000,i*600],[i*8400,0,0,106]]))
        samples.append(r)
    teacher,r=regress(samples,-1)
    annotate(samples,teacher)
    for j in (0,1):
        m,l=regress(samples,j)
        assert digest([m,l])==digest(regress(samples,j))
    m=read(P/'models/v70.json')
    m.update(student=[m['heads']|{'T':m['heads']['R'],'W':m['whole']}]*2)
    for a,d in [('В теплице 29 ваз. Грунт сменили.','В теплице 18 ваз. Вчера заменили грунт.'),
        ('Условия изменились. Теперь завтра. Доплату не взимают.','Новые условия вступают в силу в течение дня.'),
        ('Для сравнения приводятся рекомендации банка. Кроме того, есть возможность перевести вклад.','Сроки выплат продлены.')]:
        profiles,op=rt.generate64(a,rt.prep64(d,a),m)
        for j in list(range(0,len(MENU),111))+list(CONTROL):
            assert rt.decide64(profiles,op,MENU[j])==rt.infer64(d,a,dict(m,recipe=MENU[j]))
    print('XQ synthetic validated',now(),flush=True)
def compare(g,h):
    entries=[]
    for i,x in enumerate(h):
        r=g[i]
        assert len(x)==1 and len(x[0])==55
        entries.append(x[0])
    a=np.array(entries)
    z=np.array([bool(r['spans']) for r in g])
    assert z.sum()==195
    def auc(scores,y):
        x=scores[y,None]-scores[~y][None,:]
        return str(F(int(2*(x>0).sum()+(x==0).sum()),2*x.size))
    result={}
    for i,label in enumerate(('E1','C1','E4','C4','E','C','minC','maxC','dE','dC','u')):
        weight=-1 if label.startswith('E') else 1
        result[label]={n:auc(a[:,5*i+j]*weight,z) for j,n in enumerate(('block','min','max','mean','spread'))}
    return result
def main():
    if sys.argv[1:]==['test']:
        synthetic()
        return
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train()
        check(g,splits)
        return
    raw=check_material()
    paths=[D/p for p in ['xq64.py','checkxq.py','fitxq.py','extract-start.json','extract64.py','prepare.json','replay.json',
               'local/nli.json','premise64.py','get_open.py']]+sorted((D/'core/spanver').glob('*.py'))
    paths += [P/p for p in ['fitxp.py','xp64.py','complete.json','training.json','start.json','full.json','results.json']]
    paths+=sorted((P/'transport/spanver').glob('*.py'))+[P/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    paths+=[W/v for v in parent['inputs']]
    meta=dict(controls=CONTROL,gates=rt.GATES,cuts=rt.CUTS,options=rt.MODES,previous='XP independently refit, double crossfit of NLI',
                version=sha(fm.V/'fitA63.py'),l2=[24,48])
    for name in ['plan.md','registration.json']:save_bytes(T/name,(D/name).read_bytes())
    for f,menu,teacher in ((D,MENU,False),(T,ALT,True)):
        begin(f,menu,paths,dict(**meta,teacher=teacher,diagnostic_only=teacher))
    g,_,_,splits,groups,r=source_train()
    assert len(raw)==len(g)
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    prep=[rt.prep64(t['document_text'],t['model_output']) for t in g]
    assert all(len(b)==1 for b,op in prep)
    signals=[rt.support(a[0]) for a in raw]
    log={};predictions={};arrays={};teacher_arrays={}
    for s,fold in splits.items():
        arr=[];alt=[]
        for k in range(5):
            tr,cal,test=role(fold,k);tag=s+str(k)
            m,t,log[tag]=repeat(tag,tr,g,fold,weights,prep,ids,keys,signals)
            view={i:rt.generate64(g[i]['model_output'],prep[i],m) for i in cal+test}
            diag={i:rt.generate64(g[i]['model_output'],prep[i],dict(m,teacher=t),raw[i]) for i in cal+test}
            predictions[tag]=view,diag
            arr.append(calc_grid(view,g,cal,MENU));alt.append(calc_grid(diag,g,cal,ALT))
        arrays[s]=np.asarray(arr);teacher_arrays[s]=np.asarray(alt)
    record=dict(utc=now(),splits=r['schemes'],folds=log,control=CONTROL)
    for f in (D,T):lock(f/'training.json',record)
    def freeze_one(folder,menu,arr,states):
        def ix(pred):return [j for j,(h,g,m,c,d) in enumerate(menu) if pred(h,m,d)]
        diag={p+str(t):[j] for j,(p,t) in CONTROL.items()}
        diag.update({'source'+str(a):ix(lambda i,n,q:i==a and (n!=0 or q>=3)) for a in states})
        diag.update(gate=ix(lambda i,n,q:n!=0),width_only=ix(lambda i,n,q:n==0 and q>=3))
        return freeze(folder,menu,arr,diagnostics=diag)
    frozen=freeze_one(D,MENU,arrays,(0,1))
    freeze_one(T,ALT,teacher_arrays,(0,))
    hk=[];fc=[]
    priors={key:read(W/key/'results.json')['metrics'] for key in ['xm','xp']}
    for side,(f,menu,blocks) in enumerate([(D,MENU,arrays),(T,ALT,teacher_arrays)]):
        def predict(s,part,i,k,j):
            profiles,op=predictions[s+str(k)][side][i]
            return rt.decide64(profiles,op,menu[j])
        result=metrics(f,menu,g,splits,blocks,predict)
        for panel,a in result['metrics'].items():
            for j,(q,v) in CONTROL.items():assert a[str(j)]==priors[q][panel][str(v)]
        hk.append(sha(f/'results.json'))
        fc.append(write_counts(f/'counts.csv',vector_report('XQ-teacher' if side else 'XQ',result['metrics'])))
    m,t,log=repeat('full',list(range(len(g))),g,splits['v7'],weights,prep,ids,keys,signals)
    out={}
    for j in frozen['frozen']:
        name='XQ-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(m,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=log,results=hk[0],counts=fc[0],teacher_results=hk[1],
         teacher_counts=fc[1],auc=compare(g,[[s] for s in signals])))
    print('XQ full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
