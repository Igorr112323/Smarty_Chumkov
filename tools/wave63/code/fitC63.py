"""Fit monotone risk functions using only the designated A rows."""
from common63 import *
import ground63 as base,monotone63 as runtime,fitA63 as earlier
from scipy.optimize import minimize
from scipy.special import expit
PLAN='d0b5822d8c9a37235ea2ab721203333d9eb4876549a9d8476b61ddcc4703d0a7'
KEYS='KVDGR'
def cuts(key):
    g,b=((range(350,851,25),range(250,851,50)) if key in 'KVD' else
         (range(150,551,25),range(100,551,50)))
    return tuple(z/1000 for z in g),tuple(z/1000 for z in b)
MENU=[(k,a,m,b,l) for k in KEYS for a in cuts(k)[0] for m in range(3) for b in cuts(k)[1] for l in range(4)]
DIAG=[MENU.index((k,x,0,x,0)) for k in KEYS for x in [.60 if k in 'KVD' else .3]]
assert len(MENU)==13908

def targets(g,blocks):
    out=[]
    for r,data in zip(g,blocks,strict=True):
        spans=[(s['start'],s['end']) for s in r['spans']]
        items=[]
        for b in data:
            (p,d),unit,weights=earlier.labels(b,r)
            loc=[]
            for (_,_,start,end,direct),q in zip(b['bounds'],unit,strict=True):
                h=int(any(2*(min(end,a1)-max(start,a0)+1)>=a1-a0+1 for a0,a1 in spans))
                loc.append(.8*q[0]+.2*h)
            items.append((.6*p+.4*d,loc,weights))
        out.append(items)
    return out
def constrained(x,y,wt):
    x=np.c_[np.array(x,dtype=float),np.ones(len(x))]
    y=np.array(y,dtype=float)
    wt=np.array(wt,dtype=float)
    wt/=wt.mean()
    def fn(w):
        z=x@w
        loss=wt@(np.logaddexp(0,z)-y*z)+.5*(w[:-1]@w[:-1])
        grad=x.T@(wt*(expit(z)-y))
        grad[:-1]+=w[:-1]
        return loss,grad
    n=x.shape[1]
    opt=minimize(fn,np.zeros(n),jac=True,method='L-BFGS-B',bounds=[(0,None)]*(n-1)+[(None,None)],
                 options=dict(maxiter=300,ftol=1.e-11))
    assert opt.success and min(opt.x[:-1])>=0,opt.message
    return opt.x.tolist(),dict(shape=x.shape,loss=opt.fun,iterations=opt.nit,
          design=hashlib.sha256(x.tobytes()+y.tobytes()+wt.tobytes()).hexdigest())
def fit(index,examples,yy,theta):
    model=dict(theta=theta)
    receipt={}
    for key in 'GR':
        x=[];y=[];u=[];t=[];w=[]
        for i in index:
            for (bounds,block,units),(b,loc,weights) in zip(examples[i],yy[i],strict=True):
                broad=runtime.project(block,key)
                x.append(broad);y.append(b)
                for unit in units:u.append(runtime.project(unit,key)+broad)
                t.extend(loc)
                w.extend(weights)
        z,info1=constrained(x,y,[1.]*len(y))
        q,info2=constrained(u,t,w)
        model[key]=(z,q)
        receipt[key]=[info1,info2]
    return model,dict(rows=digest(index),n_pairs=len(index),estimates=receipt,weights=digest(model))
def inputs(g,blocks,theta):
    return [[runtime.design(r['model_output'],b,base.channels(b['lm'],theta)) for b in data]
                for r,data in zip(g,blocks,strict=True)]
def full(g,old):
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    y=targets(g,blocks)
    examples=inputs(g,blocks,old['theta'])
    return fit(list(range(len(g))),examples,y,old['theta'])
def infer(g,blocks,splits,old):
    yy=targets(g,blocks)
    tables={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    training={}
    for s,part in splits.items():
        for k in range(5):
            a,c,t=role(part,k)
            before=old['training'][s+str(k)]
            assert digest(a)==before['fit_rows']
            theta=before['theta']
            examples=inputs(g,blocks,theta)
            model,rec=fit(a,examples,yy,theta)
            rec['stage_a']=before['sha']
            for side,rows in [('C',c),('T',t)]:
                for i in rows:
                    tables[s][side][i]=[(x[0],{j:runtime.predict(x,model,j) for j in KEYS}) for x in examples[i]]
                rec[side]=digest([tables[s][side][i] for i in rows])
            print('C fit',s,k,rec['weights'][:16],now(),flush=True)
            training[s+str(k)]=rec
    return training,tables
def coords(pred,x):
    return sum((runtime.decide(bounds,p,x) for bounds,p in pred),())
def row_grid(memo,pred):
    encode,materialize=memo
    empty=encode(())
    xs=[]
    if len(pred)==1:
        bounds,f=pred[0]
        for j in KEYS:
            a,b=cuts(j)
            u,v=f[j]
            out=np.full((len(a),3,len(b),4),empty,dtype=np.int32)
            if u>=a[0]:
                lookup={}
                for m in range(3):
                    for i,cut in enumerate(a):
                        if u<cut:break
                        key=(m if m!=2 or u>=cut+.075 else 0)
                        if key not in lookup:
                            values=runtime.local(u,v,cut,m)
                            lookup[key]=np.array([[encode(base.offsets(bounds,g)) for g in base.regions(bounds,values,t)]
                                               for t in b])
                        out[i,m]=lookup[key]
            xs.append(out.ravel())
        indices=np.concatenate(xs)
    else:
        indices=np.array([encode(coords(pred,x)) for x in MENU],dtype=np.int32)
    return materialize()[indices]
def run(keep=False):
    assert PLAN==plan('C')
    stage_start('C',['fitC63.py','fitA63.py','ground63.py','monotone63.py'],MENU,DIAG)
    g,v,t,splits,groups,receipt=source()
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    old=read(RUN/'A/training.json')
    assert old['schemes']==receipt['schemes']
    print('C features',len(blocks),now(),flush=True)
    training,tables=infer(g,blocks,splits,old)
    lock(RUN/'C/training.json',dict(utc=now(),schemes=receipt['schemes'],training=training,
                                   predecessor=sha(RUN/'A/training.json'),signals=digest(tables)))
    if '--signals' in sys.argv:pack(RUN/'C/signals.z',tables)
    arrays={}
    for s,f in splits.items():
        matrix=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):
            matrix[(f[i]-1)%5]+=row_grid(table(r),tables[s]['C'][i])
        arrays[s]=matrix
    chosen=freeze_grid('C',arrays,MENU,DIAG,keep)
    def predict(s,side,n,x):return coords(tables[s][side][n],x)
    evaluate_fold('C',g,splits,MENU,arrays,predict,chosen)
    print('C complete',now(),flush=True)
if __name__=='__main__':run('--store' in sys.argv)

