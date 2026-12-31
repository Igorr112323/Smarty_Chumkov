"""Train-only finite conditional tables. No lexemes or row keys are exported."""
import math
import numpy as np
from flow64 import digest
from xz_portable import motifs64 as mf

def law(data):
    events,groups,weights,labels=map(np.asarray,data)
    n=len(labels)
    assert events.shape==(n,len(mf.LAYOUT)) and set(labels.tolist())=={0,1}
    assert groups.shape==weights.shape==labels.shape and np.all(weights>0)
    values=[];priors=[];meta=[]
    for j,(ncond,nvalue,back) in enumerate(mf.LAYOUT):
        size=ncond*nvalue
        code=events[:,j]
        assert np.all((code>=0)&(code<size))
        counts=np.bincount(labels*size+code,weights,minlength=2*size).reshape(2,ncond,nvalue)
        support=np.bincount(np.unique(groups*size+code)%size,minlength=size).reshape(ncond,nvalue)
        assert abs(counts.sum()-weights.sum())<1.e-7
        total=counts.sum(0)
        den=counts.sum(2,keepdims=True)
        if back is None:
            pool=(total+1.)/(total.sum()+nvalue)
            prob=(counts+96.*pool)/(den+96.)
            fallback=np.zeros((1,nvalue),np.int64)
        else:
            common,conditional=priors[back]
            pool=(total+24.*common)/(total.sum(1,keepdims=True)+24.)
            prob=(counts+24.*pool+24.*conditional)/(den+48.)
            fallback=np.asarray(values[back],dtype=np.int64)[None,:]
        assert prob.shape==(2,ncond,nvalue) and pool.shape==(ncond,nvalue)
        assert np.all(np.isfinite(prob)) and np.all(prob>0)
        assert float(np.max(np.abs(prob.sum(2)-1.)))<1.e-10
        assert float(np.max(np.abs(pool.sum(1)-1.)))<1.e-10
        odds=np.log(prob[1])-np.log(prob[0])
        dense=np.rint(np.clip(odds,-2.,2.)*2048.).astype(np.int64)
        used=np.where(support<4,fallback,dense)
        assert np.all(np.abs(used)<=4096)
        assert np.all(used[support<4]==np.broadcast_to(fallback,used.shape)[support<4])
        values.append(used.ravel().tolist())
        priors.append((pool,prob))
        meta.append(dict(cells=size,retained=int((support>=4).sum()),nonzero=int(np.count_nonzero(used)),
                         fallback=int((support<4).sum()),min_groups=4))
    info=dict(n=n,groups=len(set(groups.tolist())),positive=int(labels.sum()),
              mass=float(weights.sum()),positive_mass=float(weights@labels),blocks=meta,hash=digest(values))
    return values,info

def fit_E(g,idx,stories,weights,ids):
    data=([],[],[],[])
    x,c,m,y=data
    for i in idx:
        assert len(stories[i])==1
        events=stories[i][0][0]
        n=len(events)
        w=weights[i]*min(1.,40./n)
        x.extend(events);c.extend([ids[i]]*n);m.extend([w]*n);y.extend([int(bool(g[i]['spans']))]*n)
    values,proof=law(data)
    assert proof['groups']==len({ids[i] for i in idx})
    return values,proof
