"""V. Stability-weighted decision on the same contiguous units as Q."""
import reach63 as q
import ground63 as base
import resolve63 as res

def raw(item,recipe):
    c,j,d,h,l,w=recipe
    b,delta,z,v,m=item
    if z[c][j]-delta[d]<h:return ()
    return q.options(b,v[c],l,m)[w]

def aggregate(item,bank):
    b,_,_,_,m=item
    values=[0]*len(b)
    weight=have=0
    for n,recipe in bank:
        weight+=n
        intervals=raw(item,recipe)
        if intervals:
            have+=n
            for a,t in intervals:
                for j in range(a,t+1):values[j]+=n
    return b,have/weight,(tuple(x/weight for x in values),tuple(x/max(1,have) for x in values)),m

def decide(signal,r):
    _,cut,idx,local,mode=r
    b,yes,v,m=signal
    candidate=()
    if yes and yes>=cut:
        candidate=base.offsets(b,q.options(b,v[idx],local,m)[mode])
    return res.harmonize(candidate,m,0)
