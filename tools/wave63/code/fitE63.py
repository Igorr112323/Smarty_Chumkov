"""Compact bag-of-context models fitted on A; dictionary and weights are per fit."""
from common63 import *
import ground63 as base,monotone63 as mon,style63 as rt
import fitA63 as initial,fitC63 as step_c
from collections import Counter
from scipy.sparse import csr_matrix,hstack
from scipy.optimize import minimize
from scipy.special import expit

PLAN='06d00a152128499a6e8d7bb0f3e4f3c9d74695b739a1ee6c325b16c33f2c1de8'
KEYS='WSX'
REG=(.25,1.)
SHARES=(0.,1/3,2/3)
def grid(share):
    return (tuple(n/1000+.30*share for n in range(150,551,25)),
            tuple(n/100+.20*share for n in range(10,56,5)))
MENU=[(k,r,s,a,m,b,l) for k in KEYS for r in REG for s in SHARES for a in grid(s)[0] for m in range(2)
      for b in grid(s)[1] for l in range(4)]
DIAG=[MENU.index((k,1.,1/3,.30+.30*(1/3),0,.25+.20*(1/3),0)) for k in 'WS']
assert len(MENU)==24480

def matrix(coordinates,des,weights,y):
    df=Counter(i for row in coordinates for i in row)
    keys=sorted([k for k,v in df.items() if v>=3],key=lambda k:(-df[k],k))[:4096]
    ids={k:i for i,k in enumerate(keys)}
    n=len(coordinates)
    idf=[1.+math.log((1.+n)/(1.+df[k])) for k in keys]
    vals=[];cols=[];ptr=[0]
    for row in coordinates:
        selected=[ids[i] for i in row if i in ids]
        u=[idf[k] for k in selected]
        d=math.sqrt(sum(v*v for v in u))
        vals.extend(x/d for x in u)
        cols.extend(selected)
        ptr.append(len(cols))
    x=csr_matrix((vals,cols,ptr),shape=(n,len(keys)))
    a=np.array(des,float)
    mean=a.mean(0)
    std=a.std(0)
    inv=1./np.where(std<=1.e-12,1.,std)
    z=np.clip((a-mean)*inv,-4.,4.)/math.sqrt(a.shape[1])
    wt=np.asarray(weights,float)
    wt=wt/wt.mean()
    target=np.asarray(y,float)
    design=hstack((csr_matrix(z),x,np.ones((n,1))),format='csr')
    sig=hashlib.sha256(design.data.tobytes()+design.indices.tobytes()+design.indptr.tobytes()+
                       wt.tobytes()+target.tobytes()).hexdigest()
    return design,wt,target,keys,idf,mean,inv,sig
def fit_levels(phrases,features,weights,y):
    x,w,t,keys,idf,mean,inv,sig=matrix(phrases,features,weights,y)
    result={};info={}
    for penalty in REG:
        def fg(coef):
            z=x@coef
            loss=w@(np.logaddexp(0.,z)-z*t)+.5*penalty*(coef[:-1]@coef[:-1])
            grad=x.T@(w*(expit(z)-t))
            grad[:-1]+=penalty*coef[:-1]
            return loss,grad
        opt=minimize(fg,np.zeros(x.shape[1]),method='L-BFGS-B',jac=True,options=dict(maxiter=300,ftol=1.e-10))
        assert opt.success and np.isfinite(opt.x).all(),opt.message
        f=len(mean)
        terms={k:(idf[j],float(opt.x[f+j])) for j,k in enumerate(keys)}
        tables=(mean.tolist(),inv.tolist(),opt.x[:f].tolist(),float(opt.x[-1]),terms)
        pred=expit(x@opt.x)
        exact=np.array([rt.linear(c,z,tables) for c,z in zip(phrases,features,strict=True)])
        err=float(np.max(np.abs(pred-exact)))
        assert err<1.e-10,err
        result[penalty]=tables
        info[str(penalty)]=dict(num=len(keys),shape=x.shape,iterations=opt.nit,loss=opt.fun,export_error=err,
                                 design=sig,vocabulary=digest(keys),parameters=digest(tables))
    return result,info

def fit(order,des,sparse,truth,theta):
    broad=[];local=[];yb=[];yl=[];wl=[];sb=[];sl=[]
    for i in order:
        for (_,b,units),(g,f),(q,h,w) in zip(des[i],sparse[i],truth[i],strict=True):
            x,z=rt.samples(b,units)
            broad.append(x);local.extend(z)
            sb.append(g);sl.extend(f)
            yb.append(q);yl.extend(h);wl.extend(w)
    models={p:{'theta':theta} for p in REG}
    rec=dict(index=digest(order),n_pairs=len(order))
    for key in 'WS':
        heads=[]
        metadata=[]
        for words,mat,wt,y in [(sb,broad,[1.]*len(sb),yb),(sl,local,wl,yl)]:
            levels,meta=fit_levels([x[key] for x in words],mat,wt,y)
            heads.append(levels)
            metadata.append(meta)
        for p in REG:models[p][key]=(heads[0][p],heads[1][p])
        rec[key]=metadata
    return models,rec
def prepare(g):
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    sparse=[[rt.phrases(r['model_output'],b) for b in row] for r,row in zip(g,blocks,strict=True)]
    return blocks,sparse,step_c.targets(g,blocks)
def full(g,old):
    blocks,sparse,truth=prepare(g)
    theta=old['theta']
    des=step_c.inputs(g,blocks,theta)
    return fit(list(range(len(g))),des,sparse,truth,theta)
def infer(g,blocks,sparse,truth,splits,old):
    tables={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    training={}
    for s,part in splits.items():
        for k in range(5):
            a,c,t=role(part,k)
            before=old['training'][s+str(k)]
            assert before['fit_rows']==digest(a)
            theta=before['theta']
            des=step_c.inputs(g,blocks,theta)
            models,rec=fit(a,des,sparse,truth,theta)
            rec['stage_a']=before['sha']
            for side,rows in [('C',c),('T',t)]:
                for i in rows:
                    tables[s][side][i]=[(x[0],[rt.predict(u,x,models[p]) for p in REG]) for x,u in zip(des[i],sparse[i],strict=True)]
                rec[side]=digest([tables[s][side][i] for i in rows])
            print('E fit',s,k,digest(rec)[:16],now(),flush=True)
            training[s+str(k)]=rec
    return training,tables

def coords(pred,x):return sum((rt.decide(b,p[REG.index(x[1])],x) for b,p in pred),())
def row_grid(memo,pred):
    encode,materialize=memo
    empty=encode(())
    if len(pred)==1:
        bounds,values=pred[0]
        ids=np.full((3,2,3,17,2,10,4),empty,np.int32)
        for j,key in enumerate(KEYS):
            for k,penalty in enumerate(REG):
                tables=values[k]
                for h,share in enumerate(SHARES):
                    u,v=rt.joint(tables[key],tables['D'],share)
                    gates,cuts=grid(share)
                    if u<gates[0]:continue
                    choices=np.asarray([[[encode(base.offsets(bounds,proposal)) for proposal in
                              base.regions(bounds,mon.local(u,v,0.,mode),b)] for b in cuts] for mode in (0,1)])
                    ids[j,k,h]=np.where((u>=np.asarray(gates))[:,None,None,None],choices,empty)
        ids=ids.reshape(-1)
    else:ids=np.array([encode(coords(pred,r)) for r in MENU],dtype=np.int32)
    return materialize()[ids]
def run(keep=False):
    assert plan('E')==PLAN
    stage_start('E',['fitE63.py','style63.py','fitA63.py','fitC63.py','ground63.py','monotone63.py'],MENU,DIAG)
    g,v,t,splits,groups,receipt=source()
    blocks,sparse,truth=prepare(g)
    old=read(RUN/'A/training.json')
    assert old['schemes']==receipt['schemes']
    print('E features',len(blocks),now(),flush=True)
    training,tables=infer(g,blocks,sparse,truth,splits,old)
    lock(RUN/'E/training.json',dict(utc=now(),schemes=receipt['schemes'],training=training,
                                   predecessor=sha(RUN/'A/training.json'),signals=digest(tables)))
    if '--signals' in sys.argv:pack(RUN/'E/signals.z',tables)
    arrays={}
    for s,f in splits.items():
        matrix=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            matrix[(f[i]-1)%5]+=row_grid(table(r),tables[s]['C'][i])
        arrays[s]=matrix
    chosen=freeze_grid('E',arrays,MENU,DIAG,keep)
    def predict(s,side,n,x):return coords(tables[s][side][n],x)
    evaluate_fold('E',g,splits,MENU,arrays,predict,chosen)
    print('E complete',now(),flush=True)
if __name__=='__main__':run('--store' in sys.argv)

