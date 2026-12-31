"""XE fitting in the approved A folds only, CPython 3.12.14."""
from pathlib import Path
import sys,itertools,os,math,subprocess
D=Path(__file__).resolve().parent
W=D.parent
sys.path[:0]=[str(W),str(D)]
from flow64 import *
from fitA63 import language
import ground63,lean63
from scipy.optimize import minimize
from scipy.special import logsumexp
BASE=W/'runtime/link-artifacts/P0/standard/app/spanver'
PACK=D/'xeportable'
assert sha(W/'semantics/sem64.py')=='561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b'
assert sha(D/'plan.md')=='269eca5174205a65dfcfe3bfa2cff12e323633d1a61545f77b84615c926c10fb'
for f in ['module.py','product.py','types.py','__init__.py','locate.py','sem64.py','xe64.py']:
    src=(W/'semantics' if f=='sem64.py' else D if f=='xe64.py' else BASE)/f
    assert src.resolve()==src and save_bytes(PACK/f,src.read_bytes())==sha(src)
import xeportable.xe64 as rt
assert Path(rt.__file__).resolve()==PACK/'xe64.py'
MENU=list(itertools.product(range(4),range(3),range(2),rt.GATES,range(9)))
assert len(MENU)==5184
REG=(65.,100.,60.)
LOC=12.
def normal(x,w):
    mu=np.average(x,axis=0,weights=w)
    sd=np.sqrt(np.average((x-mu)**2,axis=0,weights=w))
    return [mu.tolist(),(1./np.maximum(sd,32.)).tolist()]
def centers(x):
    a=np.asarray(x,float)
    def dist(c):return ((a[:,None,:]-c[None,:,:])**2).sum(2)
    p=[np.argmin(((a-a.mean(0))**2).sum(1))]
    left=dist(a[p])[:,0]
    for _ in range(47):
        j=np.argmax(left);p.append(int(j))
        left=np.minimum(left,dist(a[[j]])[:,0])
    c=a[p].copy()
    for it in range(10):
        code=np.argmin(dist(c),axis=1)
        for j in range(48):
            mask=code==j
            if np.any(mask):c[j]=a[mask].mean(0)
    return np.rint(c*64).astype(int).tolist()
def solve(init,func):
    baseline=func(init)[0]
    res=minimize(func,init,method='L-BFGS-B',jac=True,options={'maxiter':300,'ftol':1.e-11,'gtol':1.e-6,'maxls':40})
    assert res.success and res.fun<=baseline and np.isfinite(res.x).all(),(str(res.message),res.nit,res.fun)
    return res.x,dict(n=int(len(init)),initial=float(baseline),loss=float(res.fun),iters=int(res.nit),grad=float(abs(res.jac).max()))
def gate(rows,y,w,l2):
    x=np.column_stack((rows,np.ones(len(w))))
    target=np.eye(3)[y]
    def fn(t):
        b=t.reshape((3,-1))
        z=x@b.T
        logp=z-logsumexp(z,axis=1,keepdims=True)
        loss=-(w[:,None]*target*logp).sum()+.5*l2*(b[:,:-1]**2).sum()
        grad=((np.exp(logp)-target)*w[:,None]).T@x
        grad[:,:-1]+=l2*b[:,:-1]
        return loss,grad.ravel()
    t,proof=solve(np.zeros(3*x.shape[1]),fn)
    return t.reshape((3,-1)).tolist(),proof
def iou(a,b):
    (l,h),(x,y)=a,b
    return max(0,min(h,y)-max(l,x)+1)/(max(h,y)-min(l,x)+1)
def fit_model(theta,features,index,g,weight):
    gold={i:[(s['start'],s['end']) for s in g[i]['spans']] for i in index}
    raw=[features[i][4] for i in index]
    w=np.asarray([weight[i] for i in index],float)
    y=[0 if not gold[i] else 1 if max(iou(features[i][3],s) for s in gold[i])>=.5 else 2 for i in index]
    norms=normal(np.array(raw),w)
    scaled=[rt._scale(x,norms) for x in raw]
    c=centers(scaled)
    heads={};steps={}
    for key,l in enumerate(REG):
        x=[rt.basis64(row,key,c) for row in scaled]
        heads[str(key)],steps[str(key)]=gate(x,y,w,l)
    loc=[];target=[];sw=[];bounds=[];weights=[]
    for i,label in zip(index,y):
        if label!=2:continue
        areas=features[i][5]
        if not areas:continue
        z=np.array([9.*max(iou(region,s) for s in gold[i]) for region,_ in areas])
        n=len(loc)
        loc.extend(list(x) for _,x in areas)
        target.extend(np.exp(z-logsumexp(z)).tolist())
        sw.extend([weight[i]/len(z)]*len(z))
        bounds.append(n);weights.extend([weight[i]]*len(z))
    scale=normal(np.array(loc),sw)
    x=np.asarray([rt._scale(t,scale) for t in loc],float)
    target=np.asarray(target);weights=np.asarray(weights)
    lens=np.diff(np.array([*bounds,len(loc)]))
    assert sum(lens)==len(loc) and np.allclose(np.add.reduceat(target,bounds),1)
    def fn(b):
        z=x@b
        z-=np.repeat(np.maximum.reduceat(z,bounds),lens)
        p=np.exp(z)
        logp=z-np.log(np.repeat(np.add.reduceat(p,bounds),lens))
        return .5*LOC*(b@b)-np.dot(target*weights,logp),LOC*b+x.T@(weights*(np.exp(logp)-target))
    coeff,diagnosis=solve(np.zeros(x.shape[1]),fn)
    model=dict(schema='XE.1',theta=theta,heads=heads,centers=c,beta=coeff.tolist(),scale=norms,regscale=scale)
    proof=dict(gates=steps,scale=digest(norms),sizes=np.bincount(y,minlength=3).tolist(),
         match=diagnosis,label=digest(y),region_n=int(len(loc)),local_records=len(bounds),widths=[len(norms[0]),len(scale[0])],fit=digest(index))
    return model,proof
def featurize(obs,blocks,theta):
    ch=[]
    for b in blocks:ch.extend(ground63.channels(b['lm'],theta))
    return rt.features64(obs,ch)
def make(g,obs,blocks,weights,name,tr,other):
    rows=[v for i in tr for b in blocks[i] for v in b['lm']]
    def learnt():
        theta,info=language(rows)
        assert digest(theta)==digest(read(W/'xs/models'/(name+'.json'))['theta'])
        samples={i:featurize(obs[i],blocks[i],theta) for i in tr}
        model,log=fit_model(theta,samples,tr,g,weights)
        return model,dict(language=info,params=digest(theta),status=log)
    m,p=learnt();m2,p2=learnt()
    assert jbytes(m)==jbytes(m2) and p==p2
    h=write_json(D/'models'/(name+'.json'),m)
    signals={}
    for i in other:
        signal=featurize(obs[i],blocks[i],m['theta'])
        signals[i]=rt.state64(signal,m)
    proof=dict(sha256=h,count=len(tr),fit_rows=digest(tr),refit=True,responses=digest(signals),**p)
    print(name,proof['status']['sizes'],proof['status']['region_n'],h[:12],now(),flush=True)
    return m,proof,signals
def release(model,recipe):
    key=recipe[0]
    return dict(model,heads=model['heads'] if key==3 else {str(key):model['heads'][str(key)]},
       centers=model['centers'] if key>=2 else [],recipe=recipe)
def run():
    src=Path(os.environ['WORK63'])/'code'
    fixed={n:sha(src/n) for n in ['common63.py','fitA63.py','ground63.py','lean63.py']}
    begin(D,MENU,[D/'fitxe.py',D/'checkxe.py',D/'xe64.py',*sorted(PACK.glob('*.py'))],
            dict(kernel='RBF',regularization=[*REG,LOC],fixed=fixed))
    g,_,_,splits,groups,r=source_train()
    assert not any(len(q['model_output'])>4096 or len(q['document_text'])>65536 for q in g)
    weights={i:1./len(cl) for cl in groups for i in cl}
    obs=[];blocks=[]
    for row in g:
        d=row['document_text'];a=row['model_output']
        parts=[b for b,_ in lean63.prepare(a,d)]
        coords=[p for b in parts for p in b['coords']]
        ob=rt.static64(d,a,coords)
        obs.append(ob);blocks.append(parts)
    assert sum(len(t[0]) for t in obs)==20836
    info={};signals={};arrays={}
    for s,f in splits.items():
        a=np.zeros((5,len(MENU),25),np.int32)
        for k in range(5):
            tr,cal,test=role(f,k)
            label=s+str(k)
            _,info[label],signals[label]=make(g,obs,blocks,weights,label,tr,cal+test)
            for i in cal:
                code,mat=table(g[i])
                state=signals[label][i]
                views=[]
                for j in range(4):
                    risk,shapes,none=rt.risks64(state,j)
                    active=np.array(risk)[:,:,None]>=np.array(rt.GATES)
                    views.append(np.where(active[:,:,:,None],np.array([code(z) for z in shapes]),code(none)))
                ix=np.array(views).reshape(-1)
                a[k]+=mat()[ix]
                if i==cal[0]:
                    for j in range(0,len(MENU),7):assert ix[j]==code(rt.decide64(state,MENU[j]))
        arrays[s]=a
    lock(D/'training.json',dict(utc=now(),splits=r['schemes'],folds=info))
    best=choose([arr.sum(0,dtype=np.int64) for arr in arrays.values()],range(len(MENU)))
    diag={'method'+str(h):[j for j,recipe in enumerate(MENU) if recipe[0]==h] for h in range(4)}
    diag.update(full=[j for j,recipe in enumerate(MENU) if recipe[-1]==0],paired_full=[best-best%9])
    locked=freeze(D,MENU,arrays,diagnostics=diag)
    assert locked['chosen']['M']==best
    def decide(s,side,i,k,j):return rt.decide64(signals[s+str(k)][i],MENU[j])
    report=metrics(D,MENU,g,splits,arrays,decide)
    hs=write_counts(D/'counts.csv',vector_report('XE',report['metrics']))
    model,receipt,_=make(g,obs,blocks,weights,'full',list(range(len(g))),[])
    out={}
    for j in locked['frozen']:
        key='XE-'+str(j)
        out[key]=write_json(D/'models'/(key+'.json'),release(model,MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=receipt,report=sha(D/'results.json'),counts=hs))
    print('XE full',list(out),now(),flush=True)
    verify(g,splits)
def verify(g,splits):
    payload=jbytes(dict(splits=splits,data=[[x['document_text'],x['model_output']] for x in g]))
    outputs={}
    for exe in [Path(os.environ['PY10']),Path(sys.executable)]:
        child=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxe.py')],input=payload,stdout=subprocess.PIPE,cwd=D,check=True)
        log=json.loads(child.stdout)
        outputs[log['python']]=log
        write_json(D/('standalone-'+log['python']+'.json'),log)
        print('XE portable verification',log['python'],log['checks'],now(),flush=True)
    assert set(outputs)=={'3.10.11','3.12.14'} and len({r['digest'] for r in outputs.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
        cross_version=True,standard_library=outputs,splits=['train'],held_access=False,val_access=False))
    print('XE done',sha(D/'complete.json'),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['check']:
        g,_,_,splits,*_=source_train()
        verify(g,splits)
    else:run()
