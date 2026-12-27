"""Independent exact ranking for all C matrices, including ties and nested selection."""
from fractions import Fraction as F
HALF=F(1,2)
QMAX=F(2,5)
MINS=F(11,20),F(29,50),F(13,20),F(7,20),F(3,10),F(1,5)
def ratio(x,y):return F(int(x),int(y)) if y else F(0)
def entries(r):
    a=tuple(map(int,r))
    def score(j):
        i=4*j
        return ratio(2*a[i],2*a[i]+a[i+1]+a[i+2])
    def rate(j):
        i=4*j
        return ratio(a[i+1],a[i+1]+a[i+3])
    f,g,h=score(0),score(3),score(4)
    q,r,s=rate(3),rate(4),rate(5)
    j,b=score(2),score(1)
    d=(f-HALF,g-HALF,h-HALF,QMAX-q,QMAX-r,QMAX-s)
    m=(j-MINS[0],g-MINS[1],h-MINS[2],MINS[3]-q,MINS[4]-r,MINS[5]-s)
    w=3*f+4*g+h+2*j+b-q-r
    return (sum((x for x in d if x<0),F(0)),min(d),w,j,b,h,-q,-r,
            sum((x for x in m if x<0),F(0)),min(m))
def order(rows):
    common=tuple(map(min,zip(*map(entries,rows))))
    return {'S':common[:8],'W':tuple(common[i] for i in (0,2,1,3,6,7)),
            'M':tuple(common[i] for i in (0,8,9,2,1))}
def test(arrays,decision):
    import numpy as np
    g=[np.asarray(arrays[s],dtype=np.int64) for s in ('v7','gkf')]
    assert all(z.shape==(5,decision['size'],25) and (z>=0).all() for z in g)
    def unique(a):
        flat=np.hstack([z[:,:24] for z in a])
        _,indices=np.unique(flat,axis=0,return_index=True)
        return sorted(map(int,indices))
    best={k:None for k in ('S','W','M','filtered')}
    sums=[a.sum(0) for a in g]
    distinct=unique(sums)
    for i in distinct:
        z=order([a[i] for a in sums])
        if z['S'][6]>=-MINS[3] and z['S'][7]>=-MINS[4]:z['filtered']=z['S']
        for k,v in z.items():
            if best[k] is None or v>best[k][0]:best[k]=(v,i)
    selected={k:v[1] if v else None for k,v in best.items()}
    assert selected==decision['chosen'],(selected,decision['chosen'])
    nested={};sizes={}
    for s,a in zip(('v7','gkf'),g,strict=True):
        nested[s]=[];sizes[s]=[]
        for fold in a:
            reps=unique((fold,))
            sizes[s].append(len(reps))
            nested[s].append(max(reps,key=lambda i:entries(fold[i])[:8]))
        assert nested[s]==decision['nested'][s],(s,nested[s],decision['nested'][s])
    return dict(selected=selected,nested=nested,summed_distinct=len(distinct),folds_distinct=sizes,
                rows=10*len(sums[0]),checked=len(distinct)+sum(map(sum,sizes.values())))
