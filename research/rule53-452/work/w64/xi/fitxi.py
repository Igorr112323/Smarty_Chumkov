"""XI. All new fits and all historical algorithm replications use the same A."""
from pathlib import Path
import os,sys,itertools,math,subprocess
D=Path(__file__).resolve().parent
W=D.parent
sys.path[:0]=[str(D),str(W)]
from link_xi import assemble,PORT,SRC
from flow64 import *
from common63 import unpack
from fitA63 import language
from scipy.optimize import minimize
from scipy.special import expit
REF=Path(os.environ['WORK63'])
assert sha(D/'plan.md')=='825433d332912ec9f3ca9f6893c18c83a1160ec4a6583db4e7f961e5f0175b83'
link=assemble()
for file,h in link['scripts'].items():assert save_bytes(D/'transport/spanver'/file,(PORT/file).read_bytes())==h
from xiportable import xi64 as rt
MENU=list(itertools.product(range(6),range(3),rt.GATES,range(13)))+[(-1,0,.0,0)]
assert len(MENU)==4915
L2=(65.,28.,8.)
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
        for (b,w),events in prep[i][0]:
            for u,(l,h) in zip(b['lm'],b['coords'],strict=True):
                seq.append(u)
                flag=int(any(a<=l<=y or a<=h<=y for a,y in gold))
                conditional[flag].append(u)
    theta,main=language(seq);c1,neg=language(conditional[0]);c2,pos=language(conditional[1])
    return dict(theta=theta,conditional=[c1,c2]),[main,neg,pos]
def training(g,tr,prep,weights):
    model,law=attention(tr,g,prep)
    ex=[];et=[];ew=[];wh=[];wy=[];ww=[];lr=[];lw=[];comp=[]
    for i in tr:
        blocks,op=prep[i];a=g[i]['model_output']
        wt=weights[i]/len(blocks)
        for pair,events in blocks:
            state,gates,glob,units=rt.suggest64(a,pair,events,model)
            left,right=units[0][0][0],units[-1][0][1]
            gold=[(max(t['start'],left),min(t['end'],right)) for t in g[i]['spans'] if t['start']<=right and t['end']>=left]
            ex.append(glob);et.append(int(bool(gold)));ew.append(wt)
            if not gold:continue
            full=int(any(rt.overlap((left,right),x)>=.5 for x in gold))
            wh.append(glob);wy.append(full);ww.append(wt)
            if full or len(units)<2:continue
            scores=[max(rt.overlap(z,x) for x in gold) for z,d in units]
            pairs=[(k,j,p-q) for k,p in enumerate(scores) for j,q in enumerate(scores) if p>q]
            if not pairs:continue
            off=len(lr)
            total=sum(p[2] for p in pairs)
            for z,d in units:lr.append(d);lw.append(wt/len(units))
            comp.extend((k+off,j+off,wt*d/total) for k,j,d in pairs)
    model['exist'],xp=fit_lr(ex,et,ew,L2[0])
    model['whole'],wp=fit_lr(wh,wy,ww,L2[1])
    model['can_rank']=bool(comp)
    if comp:model['order'],rp=fit_lr(lr,None,lw,L2[2],True,comp)
    else:model['order']=[];rp=None
    return model,dict(attention=law,exist=xp,whole=wp,ranking=rp,labels=[len(ex),len(wh),sum(wy),len(lr),len(comp)])
def fit_pair(g,tr,cal,test,prep,weights,tag):
    base=read(REF/'Y/models'/(tag+'.json'))
    m,r=training(g,tr,prep,weights)
    m2,r2=training(g,tr,prep,weights)
    assert jbytes([m,r])==jbytes([m2,r2])
    parent={k:m[k] for k in ('theta','conditional')}
    assert digest(parent)==base['model'] and digest(tr)==base['A']
    assert digest(m['theta'])==digest(read(W/'xs/models'/(tag+'.json'))['theta'])
    h=write_json(D/'models'/(tag+'.json'),m)
    views={i:rt.generate64(g[i]['model_output'],prep[i],m) for i in cal+test}
    proof=dict(sha256=h,n=len(tr),fit_rows=digest(tr),refit=True,parent=base['model'],response=digest(views),training=r)
    print('XI',tag,'repeat exact',r['labels'],h[:12],now(),flush=True)
    return m,proof,views
def calc_grid(views,g,cal):
    block=np.zeros((len(MENU),25),np.int32)
    for i in cal:
        code,mat=table(g[i]);signals,op=views[i]
        if len(signals)==1:
            raw,off,on,hist=signals[0]
            no=code(rt.sem_apply(off,op))
            on=np.array([[code(rt.sem_apply(z,op)) for z in on[j]] for j,_,_,_ in rt.BASES])
            heard=np.array(raw)[:,:,None]>=np.array(rt.GATES)
            ix=np.where(heard[:,:,:,None],on[:,None,None,:],no)
            idx=np.concatenate((ix.ravel(),np.array([code(hist)])))
        else:idx=np.asarray([code(rt.decide64(signals,op,q)) for q in MENU])
        arr=mat()
        assert len(idx)==len(MENU)
        block+=arr[idx]
        for j in range(0,len(MENU),71):assert idx[j]==code(rt.decide64(signals,op,MENU[j]))
    return block
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxi.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XI',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,legacy_exact=2204,splits=['train'],held_access=False,val_access=False))
    print('XI finished',sha(D/'complete.json'),now(),flush=True)
def main():
    if sys.argv[1:]==['check']:
        g,_,_,splits,_,_=source_train()
        check(g,splits)
        return
    paths=[D/n for n in ['link.json','link_xi.py','fitxi.py','checkxi.py','xi64.py']]+sorted((D/'transport/spanver').glob('*.py'))
    proof=read(REF/'Y/lock.json')
    assert proof['training']==sha(REF/'Y/training.json')
    begin(D,MENU,paths,dict(prior='AE-10036',check=sha(REF/'Y/training.json'),teacher='fresh training on A',l2=L2,
        source={n:sha(SRC/n) for n in ['fitA63.py','common63.py','ground63.py','lean63.py','cost63.py','proof63.py','dual63.py']}))
    g,_,_,splits,groups,r=source_train()
    assert all(len(row['model_output'])<=4096 and len(row['document_text'])<=65536 for row in g)
    weights={i:1./len(cl) for cl in groups for i in cl}
    prep=[rt.prep64(row['document_text'],row['model_output']) for row in g]
    assert sum(len(pair[0]['lm']) for blocks,_ in prep for pair,events in blocks)==20836
    log={};predictions={};arrays={}
    for s,f in splits.items():
        arr=[]
        for k in range(5):
            tr,cal,test=role(f,k);tag=s+str(k)
            _,log[tag],predictions[tag]=fit_pair(g,tr,cal,test,prep,weights,tag)
            arr.append(calc_grid(predictions[tag],g,cal))
        arrays[s]=np.asarray(arr)
    lock(D/'training.json',dict(utc=now(),splits=r['schemes'],folds=log,segments=sum(len(t[0]) for t in prep)))
    ids=range(len(MENU)-1)
    best=choose([a.sum(0,dtype=np.int64) for a in arrays.values()],ids)
    diag={'prior':[len(MENU)-1],'base':[j for j in ids if MENU[j][-1]==0],'utility1':[j for j in ids if 3<=MENU[j][-1]<8],
          'utility2':[j for j in ids if MENU[j][-1]>=8],'no_fit_gate':[j for j in ids if MENU[j][1]==0],'paired':[best-best%13]}
    frozen=freeze(D,MENU,arrays,candidates=ids,diagnostics=diag)
    assert best==frozen['chosen']['M']
    def predict(s,side,i,k,j):
        signals,op=predictions[s+str(k)][i]
        return rt.decide64(signals,op,MENU[j])
    result=metrics(D,MENU,g,splits,arrays,predict)
    prior=read(W/'controls/control.json')['controls']['AE-10036']
    for which,row in result['metrics'].items():
        assert row[str(len(MENU)-1)]==prior[which],which
    counts=write_counts(D/'counts.csv',vector_report('XI',result['metrics']))
    m,log,_=fit_pair(g,list(range(len(g))),[],[],prep,weights,'full')
    out={}
    for j in frozen['frozen']:
        name='XI-'+str(j)
        out[name]=write_json(D/'models'/(name+'.json'),dict(m,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=out,complete_train=log,results=sha(D/'results.json'),counts=counts,prior_match=2204))
    print('XI full',out,flush=True)
    check(g,splits)
if __name__=='__main__':main()
