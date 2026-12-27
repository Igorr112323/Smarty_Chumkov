"""Change the optimizer memory only. The failed original is retained."""
from fitI63 import *
PLAN='ae8c8d53e50f7598c463905ea170640283311b5df63bd2d3047d94f5928f3e37'
def fit(data,labels,ix,theta):
    trained=[]
    proof=[]
    for mode,pen in enumerate((3.,6.)):
        rows=[]
        for i in ix:
            for q,y in zip(data[i],labels[i]):
                area=sum(y)/len(y)
                if mode==0 and not area:continue
                wt=1. if not mode or area>=.9 else 2. if area else .25
                rows.append((q,y,wt*math.sqrt(40./len(y))))
        objective,split,dim,agree,h=matrix(rows)
        def reg(b):
            v,d=objective(b)
            return v+.5*pen*(b@b),d+pen*b
        result=minimize(reg,np.zeros(dim),method='L-BFGS-B',jac=True,
            options={'maxiter':1250,'maxcor':64,'ftol':1.e-14,'gtol':1.e-7,'maxls':50})
        norm=float(max(abs(result.jac)))
        assert result.success and norm<=.005,(result.message,norm,result.nit)
        err=agree(result.x)
        param=split(result.x)
        trained.append(param)
        proof.append(dict(n=len(rows),tokens=sum(len(y) for q,y,w in rows),penalty=pen,iters=result.nit,loss=float(result.fun),
                          gradient=norm,matrix=h,model=digest(param),export_error=err))
    model=dict(chain=trained,theta=theta)
    return model,dict(models=proof,n=len(ix),A=digest(ix),theta=digest(theta),sha=digest(model))
def full(g,old):
    samples=previous.prepare(g)
    labels=truth(g,samples)
    theta=old['theta']
    return fit(design(samples,theta),labels,list(range(len(g))),theta)

def run():
    assert plan('J')==PLAN
    stage_start('J',['fitJ63.py','fitI63.py','chain63.py','fitH63.py','resolve63.py','lean63.py','facts63.py','ground63.py',
        'monotone63.py','density63.py','continuity63.py'],MENU,DIAG)
    small=sanity()
    print('tiny exact enumeration',small,flush=True)
    g,v,t,splits,groups,rec=source()
    samples=previous.prepare(g)
    parent=read(RUN/'A/training.json')
    assert parent['schemes']==rec['schemes'] and read(RUN/'A/lock.json')['training']==sha(RUN/'A/training.json')
    labels=truth(g,samples)
    assert sum(sum(y) for row in labels for y in row)==7498
    training={}
    signals={s:{side:[None]*len(g) for side in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            old=parent['training'][s+str(k)]
            assert old['fit_rows']==digest(a)
            theta=old['theta']
            values=design(samples,theta)
            model,receipt=fit(values,labels,a,theta)
            receipt.update(parent=old['sha'])
            for side,rows in [('C',c),('T',t)]:
                for i in rows:signals[s][side][i]=[rt.data(sample,model) for sample in values[i]]
                receipt[side]=digest([signals[s][side][i] for i in rows])
            training[s+str(k)]=receipt
            print('J',s,k,'fits',[(r['iters'],r['gradient']) for r in receipt['models']],now(),flush=True)
    pack(RUN/'J/signals.z',signals)
    lock(RUN/'J/training.json',dict(utc=now(),schemes=rec['schemes'],training=training,signals=digest(signals),
          predecessor=sha(RUN/'A/training.json'),events=sha(RUN/'G/events.z'),sanity=small))
    arrays={}
    for s,f in splits.items():
        counts=np.zeros((5,len(MENU),25),np.int32)
        for i,r in enumerate(g):counts[(f[i]-1)%5]+=row_grid(table(r),signals[s]['C'][i])
        arrays[s]=counts
    frozen=freeze_grid('J',arrays,MENU,DIAG,True)
    evaluate_fold('J',g,splits,MENU,arrays,lambda s,side,n,x:coords(signals[s][side][n],x),frozen)
    print('J complete',now(),flush=True)
if __name__=='__main__':run()
