"""Switch-value regression. Training rows contain only the approved core, XP and E."""
import math
import numpy as np
from flow64 import contribution,digest
from xz_portable import xz64 as rt

PENALTIES=(50.,100.,6.,18.)

def _benefit(on,off):
    def diff(k,n,d):
        t,p,m=(int(on[k+j])-int(off[k+j]) for j in range(3))
        return (2*d*t-n*(2*t+p+m))/d
    return (diff(16,13,20),float(int(off[17])-int(on[17])),rt.mf.clip(diff(12,29,50)/40.,2.),
            rt.mf.clip((int(off[13])-int(on[13]))/40.,2.),diff(8,11,20))

def row_for(i,g,prep,stories,coding,model,weight):
    # Exclude all localization data even from intermediate arguments.
    assert 'locator' not in model and 'xx' not in model and 'xz' not in model
    blocks,op=prep
    assert len(blocks)==len(stories)==1 and g[i]['split']=='train'
    pair,events=blocks[0]
    sample=rt.xm.sample64(g[i]['model_output'],pair,events,model)
    r,width,off,on,possible,ae=rt.observed(sample,pair[0]['coords'],op,model)
    if not possible:return dict(possible=False,weight=weight)
    de,stats=rt.e_stats(stories[0],model)
    before=contribution(g[i],rt.xm.sem_apply(off,op))
    after=contribution(g[i],rt.xm.sem_apply(on,op))
    delta=_benefit(after,before)
    label=int(bool(g[i]['spans']))
    assert abs(delta[0]-(2*label-.65))<1.e-12 and delta[1]==label-1
    assert (int(before[16]),int(before[17]))==(0,0)
    assert (int(after[16]),int(after[17]))==(label,1-label)
    assert all(abs(a+b)<1.e-12 for a,b in zip(delta,_benefit(before,after)))
    gates=(r,r+de)
    x=[rt.vector(k,coding,stats,gates[int(k==3)],width) for k in rt.KIND]
    assert [len(v) for v in x]==[22,52,66,52,14] and all(type(u)==int for row in x for u in row)
    return dict(possible=True,weight=weight,delta=delta,gates=gates,x=x)

def fit_one(rows,k):
    g=[r['gates'][int(k==3)] for r in rows]
    raw=[r['x'][k] for r in rows]
    initial=np.array([rt.prior(i) for i in g],np.float64)
    sign=np.asarray([1. if i<.70 else -1. for i in g])
    w=np.asarray([r['weight'] for r in rows],np.float64)
    y=sign[:,None]*np.asarray([r['delta'] for r in rows],np.float64)
    assert np.all(np.isfinite(y)) and set(sign.tolist())=={-1.,1.}
    u=np.asarray(raw,np.float64)
    mean=np.average(u,axis=0,weights=w)
    sd=np.sqrt(np.average((u-mean)**2,axis=0,weights=w))
    inv=1./np.maximum(.04*4096.,sd)
    x=np.column_stack((np.clip((u-mean)*inv,-3.,3.),np.ones(len(raw))))
    design=np.hstack([mul[:,None]*x for mul in (sign,sign>0,sign<0)])
    n=x.shape[1]
    shared,own,c0,c1=PENALTIES
    reg=np.array([shared]*(n-1)+[c0]+([own]*(n-1)+[c1])*2)
    assert len(reg)==design.shape[1]==3*n
    lhs=design.T@(w[:,None]*design)+np.diag(reg)
    rhs=design.T@(w[:,None]*(y-initial))
    beta=np.linalg.solve(lhs,rhs)
    b0,inc,dec=np.split(beta,3,axis=0)
    head=(mean.tolist(),inv.tolist(),(b0+inc).T.tolist(),(-b0+dec).T.tolist())
    replay=np.array([rt._offset(a,s,head) for a,s in zip(raw,sign)])
    fitted=design@beta
    residual=float(np.max(np.abs(lhs@beta-rhs)))
    parity=float(np.max(np.abs(replay-fitted)))
    assert residual<1.e-8 and parity<1.e-8 and np.all(np.isfinite(beta))
    first=np.sum(w[:,None]*(initial-y)**2,axis=0)
    last=np.sum(w[:,None]*(initial+fitted-y)**2,axis=0)+np.sum(reg[:,None]*beta**2,axis=0)
    assert np.all(last<=first+1.e-10)
    return head,dict(index=k,columns=len(raw[0]),rows=len(g),mass=float(w.sum()),inputs=digest(raw),
                     target=digest(y.tolist()),prior=digest(initial.tolist()),residual=residual,replay=parity,
                     initial=first.tolist(),final=last.tolist(),weights=digest(head),
                     on=int((sign>0).sum()),off=int((sign<0).sum()))

def train(samples):
    rows=[r for r in samples if r['possible']]
    assert rows
    heads=[];reports=[]
    for k in rt.KIND:
        head,proof=fit_one(rows,k)
        heads.append(head);reports.append(proof)
    return heads,dict(total=len(samples),switchable=len(rows),blocked=len(samples)-len(rows),
                      values=digest(samples),heads=reports,weights=digest(heads),scope='core XP and E only')
