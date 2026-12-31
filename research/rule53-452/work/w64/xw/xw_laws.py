"""Train-only finite conditional tables. No lexemes or row keys are exported."""
import math
import numpy as np
from flow64 import digest
from xw_portable import motifs64 as mf

def targets(row,coords):
    intervals=[(s['start'],s['end']) for s in row['spans']]
    left=coords[0][0];right=coords[-1][1]
    clipped=[(max(x,left),min(y,right)) for x,y in intervals if y>=left and x<=right]
    wide=any(2*(y+1-x)>=right-left+1 for x,y in clipped)
    marks=[int(any(x<=s<=y or x<=e<=y for x,y in intervals)) for s,e in coords]
    n=len(marks)
    first=[int(m and (j==0 or not marks[j-1])) for j,m in enumerate(marks)]
    last=[int(m and (j+1==n or not marks[j+1])) for j,m in enumerate(marks)]
    assert sum(first)==sum(last)
    labels={'E':[int(bool(intervals))]*n,'T':marks}
    if intervals:
        labels['W']=[int(wide)]*n
        if not wide:labels.update(L=marks,U=first,V=last)
    return labels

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

def fit_laws(g,idx,stories,weights,ids,names):
    data={s:([],[],[],[]) for s in names}
    for i in idx:
        assert len(stories[i])==1
        events,_,coords=stories[i][0]
        labels=targets(g[i],coords)
        n=len(events)
        w=weights[i]*min(1.,40./n)
        for name in names:
            if name not in labels:continue
            x,c,m,y=data[name]
            x.extend(events);c.extend([ids[i]]*n);m.extend([w]*n);y.extend(labels[name])
    tables={};proof={}
    for name in names:
        tables[name],proof[name]=law(data[name])
    assert proof['E']['groups']==len({ids[i] for i in idx}) and proof['E']['n']==proof['T']['n']
    if 'L' in names:
        assert proof['L']['n']==proof['U']['n']==proof['V']['n']
        assert proof['U']['positive']==proof['V']['positive']
    if len(idx)==551:
        assert proof['T']['positive']==7498 and proof['T']['n']==20836
    return tables,dict(tasks=proof,hash=digest(tables),rows=digest(idx))
