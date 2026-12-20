"""Decode non-overlapping intervals by expected localization utility."""
from bisect import bisect_right
import numpy as np
from .lattice38 import semantic,engineered
from .readout38 import predict

WEIGHTS={
    'hit':[1.,0.,0.,0.,0.],
    'target':[.64,.20,0.,.08,.08],
    'token':[.42,.14,.12,.32,0.],
    'strict':[.37,.14,.08,.07,.34],
    'dense':[.50,.06,.32,.12,0.],
    'extent':[.26,.30,0.,.34,.10],
}


def estimate(a,d,source,mat,channels,parameters):
    b,features,names=engineered(a,d,source)
    i=np.zeros(len(b),dtype=np.int64)
    signals=parameters['signals']
    if signals:
        if 'agree'in signals:
            for z in channels:z['agree']=np.minimum(z['semantic'],z['guard'])
        other,keys=semantic(mat,b,i,channels,signals)
        features=np.column_stack([features,other]);names+=keys
    positions={k:j for j,k in enumerate(names)}
    values=features[:,[positions[k]for k in parameters['names']]]
    return b,i,predict(parameters['model'],values)


def order(bounds,utility,policy):
    """Single or multiple non-overlapping regions. Stable coordinate tie breaks."""
    best=int(np.argmax(utility))
    score=float(utility[best])
    if policy['kind']=='one' or len(bounds)<=1:
        return [best]
    fee=max(policy['lower'],score*policy['retention'])
    ids=sorted((j for j,s in enumerate(utility)if s>fee),key=lambda k:(bounds[k][1],bounds[k][0]))
    if len(ids)<2:return [best]
    ends=[bounds[j][1]for j in ids]
    cache=[(0.,())]
    for j in ids:
        prev=bisect_right(ends,bounds[j][0]-1)
        total,selected=cache[prev]
        total+=utility[j]-fee
        cache.append((total,selected+(j,))if total>cache[-1][0]else cache[-1])
    chosen=cache[-1][1]
    if score-fee>=cache[-1][0]-1e-10:return [best]
    return sorted(sorted(chosen,key=lambda k:-utility[k])[:policy.get('limit',6)],key=lambda k:bounds[k][0])


def proposals(bounds,owner,pred,utility,policy):
    u=np.clip(pred@np.asarray(WEIGHTS[utility]),0.,1.)
    sizes=np.bincount(owner)
    starts=np.r_[0,np.cumsum(sizes)]
    boxes=[];risks=[]
    for i,(lo,hi)in enumerate(zip(starts,starts[1:])):
        winners=order(bounds[lo:hi],u[lo:hi],policy)
        boxes.append([tuple(map(int,bounds[k+lo]))for k in winners])
        risks.append(max(u[lo:hi]))
    return np.array(risks),boxes


def confidence(risk,channels,mat,name):
    if name=='self':return risk
    from .grounds38 import within
    if name=='hybrid':key='hybrid'
    elif name=='evidence':key='grounded'
    elif name=='binary':key='guard'
    else:raise ValueError(name)
    g=channels[0][key]
    t=channels[1][key]
    i=mat['I']
    peak=within(t,i)
    mean=within(t,i,'mean')
    strength=.38*g+.50*peak+.12*mean-.036*np.log2(np.bincount(i))
    return np.clip(.52*risk+.48*strength,0.,1.)
