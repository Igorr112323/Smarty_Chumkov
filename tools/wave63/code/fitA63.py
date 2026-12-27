"""Fit the two-stage architecture separately on each open A partition."""
from common63 import *
import ground63 as runtime
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.ensemble import ExtraTreesRegressor
from time import perf_counter
PLAN='73b5df05e8fa2c3c17ec0c3483cb2ff789f1e70761c0fc4d055ccb16a8fd818a'
GATES=tuple(n/1000 for n in range(200,501,25))
CUTS=tuple(n/100 for n in range(15,51,5))
MENU=list(itertools.product('ERX',range(3),range(3),GATES,CUTS,range(4)))
DIAG=[MENU.index((name,0,0,.35,.30,0)) for name in 'ERX']
assert len(MENU)==11232

def labels(b,r):
    toks=b['coords']
    y=[int(any(a<=l<=d or a<=h<=d for a,d in
         ((z['start'],z['end']) for z in r['spans']))) for l,h in toks]
    return ((int(any(y)),sum(y)/len(y)),
            [[sum(y[l:h])/(h-l)] for l,h,a,d,c in b['bounds']],
            [math.sqrt(h-l) for l,h,a,d,c in b['bounds']])

def problem(lm):
    counts=np.asarray(lm,dtype=np.float64)
    n=counts[:,:5].copy()
    active=(n>0)
    value=counts[:,5:10]/np.maximum(n,1)
    inv=1./(1.+n)
    def fn(x):
        w=np.exp(x[:5]+inv*x[5:])*active
        hits=w*value
        norm=w.sum(1)+1.
        mass=hits.sum(1)+1./65536
        grad=w/norm[:,None]-hits/mass[:,None]
        loss=np.sum(np.log(norm)-np.log(mass))+.5*(x@x)
        return loss,np.r_[grad.sum(0),(grad*inv).sum(0)]+x
    return fn

def language(lm):
    fn=problem(lm)
    x=np.zeros(10)
    start,grad=fn(x)
    res=minimize(fn,x,jac=True,method='L-BFGS-B',options=dict(maxiter=120,ftol=1e-12,gtol=1e-6))
    assert res.success and res.fun<=start and np.all(np.isfinite(res.x)),res.message
    return res.x.tolist(),dict(tokens=len(lm),initial=start,final=res.fun,iters=res.nit,gradient=max(abs(res.jac)))

def dataset(blocks,index,rows,theta):
    x=[];y=[];local=[];labels_s=[];w=[]
    for i in index:
        for b in blocks[i]:
            g,l,tok=runtime.matrix(b,theta)
            z,s,weight=labels(b,rows[i])
            x.append(g);y.append(z)
            local.extend(l);labels_s.extend(s);w.extend(weight)
    return ((x,y,[1.]*len(y)),(local,labels_s,w))

def regression(x,y,wt,penalty=32.):
    mean=np.mean(x,axis=0)
    dev=np.std(x,axis=0)
    inv=1./np.where(dev>1e-12,dev,1.)
    xx=np.clip((x-mean)*inv,-4.,4.)
    a=np.c_[xx,np.ones(len(xx))]
    coefs=[]
    for col in y.T:
        def fn(w):
            z=a@w
            loss=wt@(np.logaddexp(0,z)-col*z)+.5*penalty*(w[:-1]@w[:-1])
            grad=a.T@(wt*(expit(z)-col))
            grad[:-1]+=penalty*w[:-1]
            return loss,grad
        fit=minimize(fn,np.zeros(a.shape[1]),jac=True,method='L-BFGS-B',options=dict(maxiter=250,ftol=1e-11))
        assert fit.success and np.all(np.isfinite(fit.x)),fit.message
        coefs.append(fit.x.tolist())
    model=(mean.tolist(),inv.tolist(),coefs)
    test=np.array([runtime.linear(model,u.tolist()) for u in x])
    assert np.max(abs(test-expit(a@np.asarray(coefs).T)))<1e-10
    return model

def export_forest(forest):
    trees=[]
    for tree in forest.estimators_:
        t=tree.tree_
        nodes=[]
        for j,feature in enumerate(t.feature):
            if feature==-2:
                a,b=(list(t.value[j].ravel())+[0.,0.])[:2]
                nodes.append((-1,round(float(a)*1000000),round(float(b)*1000000)))
            else:
                assert t.children_left[j]==j+1
                nodes.append((int(feature),math.floor(float(t.threshold[j])),int(t.children_right[j])))
        trees.append(tuple(nodes))
    return tuple(trees)
def fit_part(data,seed):
    x=np.array(data[0],dtype=float)
    assert np.max(np.abs(x))<2**24
    y=np.array(data[1],dtype=float)
    wt=np.array(data[2],dtype=float)
    wt/=wt.mean()
    trees=ExtraTreesRegressor(n_estimators=72,max_depth=6,min_samples_leaf=5,max_features=.45,
                              random_state=seed,n_jobs=1)
    trees.fit(x,y if y.shape[1]>1 else y[:,0],sample_weight=wt)
    exported=export_forest(trees)
    test=np.array([runtime.forest(exported,u.tolist()) for u in x])[:,:y.shape[1]]
    mismatch=float(np.max(abs(test-trees.predict(x).reshape(y.shape))))
    assert mismatch<=5.0001e-7,mismatch
    lm=regression(x,y,wt)
    return exported,lm,dict(matrix=hashlib.sha256(x.tobytes()+y.tobytes()+wt.tobytes()).hexdigest(),
                           shape=x.shape,tree_error=mismatch)
def fit(blocks,index,rows):
    lm=[t for i in index for b in blocks[i] for t in b['lm']]
    theta,receipt=language(lm)
    d=dataset(blocks,index,rows,theta)
    eg,rg,info_g=fit_part(d[0],6301)
    el,rl,info_l=fit_part(d[1],6302)
    model=dict(theta=theta,E=(eg,el),R=(rg,rl))
    return model,dict(theta=theta,objective=receipt,block=info_g,unit=info_l,
                       fit_rows=digest(index),n_pairs=len(index),sha=digest(model))

def full(g):
    blocks=[list(runtime.prepare(r['model_output'],r['document_text'])) for r in g]
    model,receipt=fit(blocks,list(range(len(g))),g)
    return model,receipt

def score_signals(blocks,g,splits):
    training={}
    values={s:{k:[None]*len(g) for k in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            model,rec=fit(blocks,a,g)
            for side,j in [('C',c),('T',t)]:
                for i in j:
                    assert values[s][side][i] is None
                    values[s][side][i]=[runtime.predict(b,model)[0] for b in blocks[i]]
                rec[side]=digest([values[s][side][i] for i in j])
            training[s+str(k)]=rec
            print('fit',s,k,rec['n_pairs'],rec['sha'][:15],now(),flush=True)
    return training,values

def row_grid(table_context,blocks,pred):
    encode,materialize=table_context
    empty=encode(())
    shape=(3,3,3,len(GATES),len(CUTS),4)
    indices=np.full(shape,empty,dtype=np.int32)
    if len(blocks)==1:
        b=blocks[0]
        for j,key in enumerate('ERX'):
            gates,local=runtime.risks(pred[0][key])
            matrix=np.asarray([[[encode(runtime.offsets(b['bounds'],proposal))
                        for proposal in runtime.regions(b['bounds'],p,cut)] for cut in CUTS] for p in local])
            valid=np.asarray(gates)[:,None]>=np.asarray(GATES)
            indices[j]=np.where(valid[:,None,:,None,None],matrix[None,:,None,:,:],empty)
    else:
        indices=np.array([encode(coords(blocks,pred,x)) for x in MENU],dtype=np.int32)
    contributions=materialize()
    return contributions[indices.reshape(-1)]
def coords(blocks,values,x):
    return sum((runtime.decide(b['bounds'],p,x) for b,p in zip(blocks,values,strict=True)),())
def calculate(g,blocks,splits,values):
    arrays={}
    for s,f in splits.items():
        grid=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            grid[(f[i]-1)%5]+=row_grid(table(r),blocks[i],values[s]['C'][i])
        arrays[s]=grid
    return arrays
def run(keep=False):
    assert plan('A')==PLAN
    stage_start('A',['ground63.py','fitA63.py'],MENU,DIAG)
    print('start',now(),flush=True)
    g,v,t,splits,groups,receipt=source()
    blocks=[list(runtime.prepare(r['model_output'],r['document_text'])) for r in g]
    assert sum(len(b['lm']) for row in blocks for b in row)==20836
    print('features',sum(map(len,blocks)),now(),flush=True)
    training,values=score_signals(blocks,g,splits)
    lock(RUN/'A/training.json',dict(utc=now(),schemes=receipt['schemes'],training=training,signals=digest(values)))
    pack(RUN/'A/signals.z',values)
    arrays=calculate(g,blocks,splits,values)
    chosen=freeze_grid('A',arrays,MENU,DIAG,keep)
    def predict(s,side,n,x):
        return coords(blocks[n],values[s][side][n],x)
    evaluate_fold('A',g,splits,MENU,arrays,predict,chosen)
    print('A complete',now(),flush=True)
if __name__=='__main__':run('--store' in sys.argv)

