"""Double refit all learned parameters for each training subset, then compare student and teacher."""
from pathlib import Path
import os,sys,math,itertools,subprocess
D=Path(__file__).resolve().parent
W=D.parent
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from fitA63 import language
from scipy.optimize import minimize
from scipy.special import expit
from extract64 import build, F as FOLDERX
assert sha(D/'plan.md')=='92af6a64660ece5180c7646ba36333b53aee70194ac100197d47bfd9a68087f8'
front=build()
save_bytes(FOLDERX/'xl64.py',(D/'xl64.py').read_bytes())
from localxl import xl64 as rt
T=D/'teacher';SRC=Path(os.environ['WORK63'])/'code'
def cart(n):return list(itertools.product(range(n),range(3),range(3),front._L,front._THRESH,range(7)))
MENU,ALT=cart(3),cart(2)
assert len(MENU)==11340 and len(ALT)==7560 and ALT==MENU[:len(ALT)]
def fit_lr(rows,y,wt,l2,ranking=False,comparisons=None):
    a=np.asarray(rows,float)
    n=a.shape[1]
    w=np.asarray(wt,float)
    mu=np.average(a,axis=0,weights=w)
    inv=1./np.maximum(48.,np.sqrt(np.average((a-mu)**2,axis=0,weights=w)))
    x=np.clip((a-mu)*inv,-3.,3.)
    if ranking:
        left,right,scale=zip(*comparisons)
        x=x[list(left)]-x[list(right)]
        w=np.array(scale,float)
        y=np.ones(len(w))
    else:
        x=np.column_stack((x,np.ones(len(w))))
        y=np.array(y,float)
    w=np.asarray(w,dtype=float)
    def loss(b):
        pred=x@b
        f=np.dot(w,np.logaddexp(0.,pred)-y*pred)+l2*(b[:n]@b[:n])*.5
        grad=(w*(expit(pred)-y))@x
        grad[:n]+=l2*b[:n]
        return f,grad
    start=np.zeros(x.shape[1])
    res=minimize(loss,start,jac=True,method='L-BFGS-B',options={'maxiter':300,'ftol':1.e-12,'gtol':1.e-7,'maxls':40})
    assert res.success and res.fun<=loss(start)[0] and np.isfinite(res.x).all(),str(res.message)
    weights=res.x.tolist()+([0.] if ranking else [])
    export=(mu.tolist(),inv.tolist(),weights)
    return export,dict(n=len(x),width=x.shape[1],max_grad=float(abs(res.jac).max()),loss=float(res.fun),initial=float(loss(start)[0]),
                       iterations=int(res.nit),sha=digest(export))
def attention(tr,g,prep):
    seq=[];conditional=[[],[]]
    for i in tr:
        gold=[(x['start'],x['end']) for x in g[i]['spans']]
        for b,w,events,parts in prep[i][0]:
            for u,(l,h) in zip(b['lm'],b['coords'],strict=True):
                seq.append(u)
                flag=int(any(a<=l<=y or a<=h<=y for a,y in gold))
                conditional[flag].append(u)
    theta,main=language(seq);c1,neg=language(conditional[0]);c2,pos=language(conditional[1])
    return dict(theta=theta,conditional=[c1,c2]),[main,neg,pos]
def training(g,tr,prep,weights,soft):
    model,law=attention(tr,g,prep)
    rows=[];wt=[];target=[]
    for i in tr:
        blocks,op=prep[i]
        w=weights[i]/len(blocks)
        gold=[(x['start'],x['end']) for x in g[i]['spans']]
        for block,labels in zip(blocks,soft[i],strict=True):
            b,_,_,units=block
            state,z=rt.features(g[i]['model_output'],block,model)
            y=[int(any(a<=l<=b or a<=r<=b for a,b in gold)) for l,r in b['coords']]
            weights_by_sub=[1.] if len(units)==1 else [.5]+[.5/(len(units)-1)]*(len(units)-1)
            assert abs(math.fsum(weights_by_sub)-1)<1.e-12
            for item,k,u,teacher in zip(units,weights_by_sub,z,labels,strict=True):
                l,r=item[:2]
                rows.append(u);wt.append(w*k)
                target.append([*(v/1000000. for v in teacher),sum(y[l:r])/(r-l)])
    assert len(rows)==len(target) and all(0<=j<=1 for line in target for j in line)
    assert abs(sum(wt)-sum(weights[i] for i in tr))<1.e-7
    out=[];meta=[]
    for j,t in enumerate(zip(*target)):
        (m,s,bias),report=fit_lr(rows,t,wt,12. if j<4 else 24.)
        if j==0:mu=m;inv=s
        else:assert m==mu and inv==s
        out.append(bias);meta.append(report)
    model['heads']=[mu,inv,out]
    return model,dict(optimizer=meta,weights=math.fsum(wt),columns=len(rows[0]),attention=law,samples=len(rows))
def fit_pair(g,tr,cal,test,prep,weights,tag,soft):
    m,r=training(g,tr,prep,weights,soft)
    m2,r2=training(g,tr,prep,weights,soft)
    assert jbytes([m,r])==jbytes([m2,r2])
    h=write_json(D/'models'/(tag+'.json'),m)
    views=({},{});error=[[] for _ in range(4)]
    for i in cal+test:
        blocks,op=prep[i];data=[]
        for b,te in zip(blocks,soft[i],strict=True):
            state,z=rt.features(g[i]['model_output'],b,m)
            data.append((state,z,te))
            if i in cal:
                for row,y in zip(z,te,strict=True):
                    for j,(x,t) in enumerate(zip(rt._heads(row,m['heads'])[:4],y,strict=True)):
                        error[j].append(abs(x-t/1000000.))
        for a,u in enumerate(views):
            u[i]=[rt.profile64(s,z,m['heads'],t if a else None) for s,z,t in data],op
    log=dict(sha256=h,n=len(tr),fit_rows=digest(tr),refit=True,views=digest(views),training=r,
          mae_transfer_C=[float(np.mean(q)) if q else None for q in error])
    print('XL',tag,'repeat exact',r['samples'],h[:12],log['mae_transfer_C'],now(),flush=True)
    return m,log,views
def calc_grid(views,g,cal):
    block=np.zeros((len(MENU),25),np.int32)
    alt=np.zeros((len(ALT),25),np.int32)
    for i in cal:
        code,mat=table(g[i]);indexes=[]
        for menu,rec in zip((MENU,ALT),views):
            signals,op=rec[i]
            if len(signals)==1:
                a,b,off,on=signals[0]
                no=code(rt.sem_apply(off,op))
                yes=np.asarray([[[code(rt.sem_apply(z,op)) for z in y] for y in x] for x in on])
                gate=np.asarray(a)[None,None,:,None]+(np.asarray(b)[:,:,None,None]-.5)*np.asarray(front._L)[None,None,None,:]
                active=gate[:,:,:,:,None]>=np.asarray(front._THRESH)
                idx=np.where(active[:,:,:,:,:,None],yes[:,None,:,None,None,:],no).ravel()
            else:idx=np.asarray([code(rt.decide64(signals,op,q)) for q in menu])
            assert len(idx)==len(menu)
            for j in range(0,len(menu),197):assert idx[j]==code(rt.decide64(signals,op,menu[j]))
            indexes.append(idx)
        arr=mat()
        block+=arr[indexes[0]];alt+=arr[indexes[1]]
    return block,alt
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxl.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XL',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XL finished',sha(D/'complete.json'),now(),flush=True)
def check_material():
    assert read(D/'extract-start.json')['config']['plan']==sha(D/'plan.md')
    for n,h in read(D/'extract-start.json')['config']['scripts'].items():assert sha(D/n)==h,n
    proof=read(D/'replay.json')['result']
    assert proof==read(D/'prepare.json')['result']
    assert proof['config']==sha(D/'extract-start.json') and proof['scores']==sha(D/'local/nli.json')
    return read(D/'local/nli.json')
def main():
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train()
        check(g,splits)
        return
    signals=check_material()
    g,_,_,splits,groups,r=source_train()
    assert len(g)==len(signals)
    weights={i:1./len(cl) for cl in groups for i in cl}
    prep=[rt.prep64(row['document_text'],row['model_output']) for row in g]
    assert sum(len(b['lm']) for blocks,op in prep for b,w,events,units in blocks)==20836
    assert sum(len(us) for blocks,op in prep for b,w,e,us in blocks)==read(D/'replay.json')['result']['counters']['statements']
    if sys.argv[1:]==['preflight']:
        # No fitting, detection or quality measurement. Verify tensor dimensions only.
        idx=sorted(set(len(block[3]) for bs,op in prep for block in bs))
        assert all(len(blocks)==len(s) for s,(blocks,op) in zip(signals,prep,strict=True))
        print('XL units verified',idx,flush=True)
        return
    files=[D/n for n in ['extract-start.json','extract64.py','prepare.json','replay.json','local/nli.json','premise64.py','xl64.py','checkxl.py','fitxl.py']]
    files+=sorted(FOLDERX.glob('*.py'))
    cfg=dict(reference='AE ingredients with both non-content header forms excluded',
       l2=[12,12,12,12,24],source={n:sha(SRC/n) for n in ['fitA63.py','common63.py','ground63.py','lean63.py','cost63.py','proof63.py','dual63.py']})
    for name in ['plan.md','registration.json']:save_bytes(T/name,(D/name).read_bytes())
    for f,menu,teacher in ((D,MENU,False),(T,ALT,True)):
        begin(f,menu,files,dict(**cfg,teacher=teacher,diagnostic_only=teacher))
    log={};predictions={};arrays={};teacher_arrays={}
    for s,f in splits.items():
        arr=[];alt=[]
        for k in range(5):
            tr,cal,test=role(f,k);tag=s+str(k)
            _,log[tag],predictions[tag]=fit_pair(g,tr,cal,test,prep,weights,tag,signals)
            a,b=calc_grid(predictions[tag],g,cal)
            arr.append(a);alt.append(b)
        arrays[s]=np.asarray(arr);teacher_arrays[s]=np.asarray(alt)
    record=dict(utc=now(),splits=r['schemes'],folds=log,segments=sum(len(t[0]) for t in prep))
    for f in (D,T):lock(f/'training.json',record)
    def ix(pred):return [j for j,z in enumerate(MENU) if pred(*z)]
    diag={**{'signal'+str(s):ix(lambda q,*_:q==s) for s in range(3)},
       'base':ix(lambda s,b,j,a,g,t:a==0 and t==0),
       'local':ix(lambda s,b,j,a,g,t:t>0),
       'soft_only':ix(lambda s,b,j,a,g,t:s==0 and a>0)}
    frozen=freeze(D,MENU,arrays,diagnostics=diag)
    freeze(T,ALT,teacher_arrays,diagnostics={'teacher_alone':range(len(ALT)//2)})
    hk=[];fc=[]
    for side,(f,menu,blocks) in enumerate([(D,MENU,arrays),(T,ALT,teacher_arrays)]):
        def predict(s,part,i,k,j):
            views,op=predictions[s+str(k)][side][i]
            return rt.decide64(views,op,menu[j])
        result=metrics(f,menu,g,splits,blocks,predict)
        hk.append(sha(f/'results.json'))
        fc.append(write_counts(f/'counts.csv',vector_report('XL-teacher' if side else 'XL',result['metrics'])))
    m,log,_=fit_pair(g,list(range(len(g))),[],[],prep,weights,'full',signals)
    out={}
    for j in frozen['frozen']:
        name='XL-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(m,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=log,results=hk[0],counts=fc[0],teacher_results=hk[1],teacher_counts=fc[1]))
    print('XL full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
