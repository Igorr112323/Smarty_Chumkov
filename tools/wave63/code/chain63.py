"""Two-state linear-chain CRF. Used in inference without NumPy or a tokenizer package."""
import math
import ground63 as base
import lean63 as lean
import resolve63 as res

def ladd(a,b):
    return max(a,b)+math.log1p(math.exp(-abs(a-b)))
def pm(z):
    return 1./(1.+math.exp(max(-700.,min(700.,-z))))
def forward(u,t):
    q=u[0]
    lz=0.
    states=[q]
    for v,w in zip(u[1:],t[1:]):
        h=ladd(0.,q+w)
        lz+=h
        q=v+ladd(w,q)-h
        states.append(q)
    lz+=ladd(0.,q)
    probs=[0.]*len(u)
    probs[-1]=pm(q)
    post=0.
    for j in range(len(u)-1,0,-1):
        z=u[j]+post
        post=ladd(t[j],z)-ladd(0.,t[j]+z)
        probs[j-1]=pm(states[j-1]+post)
    return probs,lz
def potentials(x,d,prior,model):
    w,v=model
    u=[sum(q*r for q,r in zip(w,y)) for y in x]
    edge=[p+sum(q*r for q,r in zip(v,y)) for y,p in zip(d,prior)]
    return u,edge
def predict(sample,model):
    x,d,t=sample[:3]
    return forward(*potentials(x,d,t,model))[0]
def structure(a,b,words,events,theta):
    f,ch=lean.data(a,b,words,theta)
    bounds,delta,u,v=f
    m=res.data(events,bounds)
    z=res.modulation(v[0],bounds,u[0],m[0])[3]-delta[4]
    y=u[2]-delta[1]
    p=(z+y)*.5
    n=len(words)
    lm=b['lm']
    coords=b['coords']
    seen=[0.]
    novel=[0.]
    for w,t in zip(words,lm):
        seen.append(seen[-1]+bool(t[6]))
        novel.append(novel[-1]+(w[3] and not t[5]))
    X=[]
    edge=[]
    prior=[]
    clause=[]
    sent=[]
    active=[]
    ev=0
    before=None
    for j,((lo,hi,start,end,blocked),risk) in enumerate(zip(bounds,v[0])):
        changes=[lo]
        for t in range(lo+1,hi):
            if a[coords[t-1][1]] in ',;:':changes.append(t)
        changes.append(hi)
        for left,right in zip(changes,changes[1:]):
            for i in range(left,right):
                l,r=coords[i]
                while ev<len(events) and events[ev][1]<l:ev+=1
                code=events[ev][2] if ev<len(events) and events[ev][0]<=r else ''
                certain=events[ev][3] if code else 0
                w,root,_,keep,digit,capital=words[i]
                t=lm[i]
                entropy,mass,cos,surprise,source=ch[i]
                found=int(t[5]>0)
                bi=int(t[6]>0)
                tri=int(t[7]>0)
                values=[1.,float(found),float(bi),float(tri),float(keep),float(digit),float(capital),
                        keep*(1-found),digit*(1-found),capital*(1-found),min(len(w),12)/12,
                        entropy,mass,cos,surprise/12,source]
                for width in (2,5):
                    low=max(0,i-width)
                    up=min(n,i+width+1)
                    values.extend(((seen[up]-seen[low])/(up-low),(novel[up]-novel[low])/(up-low)))
                values.extend((i/n,j/len(bounds),(hi-lo)/n,risk,risk-u[0],u[0],p,m[0],int(blocked),
                         int(code=='='),int(code not in ('','=')),int(certain in (2,3)),
                         int(i==left),int(i+1==right),int(i==lo),int(i+1==hi),float(i==0),float(i==n-1)))
                X.append(values)
                is_sentence=int(i==lo)
                is_clause=int(i==left and not is_sentence)
                if before is not None:
                    x=(1.,is_sentence,is_clause,abs(before[0]-risk),abs(before[1]-cos),abs(before[2]-source),
                       abs(before[3]-found),int(before[4]!=code),int(before[5]!=blocked),float(w in ('но','а','однако','также')),
                       float(capital),float(digit),float(a[coords[i-1][1]] in ':;'))
                else:x=(0.,)*13
                edge.append(x)
                prior.append(-1.8 if is_sentence else -3. if is_clause else -5.)
                before=(risk,cos,source,found,code,blocked)
                clause.append((left,right))
                sent.append((lo,hi))
                active.append(not blocked)
    assert len(X)==n
    return X,edge,prior,(z,y,p),coords,clause,sent,active,m,bounds

def data(sample,model):
    first,second=[predict(sample,co) for co in model['chain']]
    _,_,_,(z,y,p),coords,clause,sent,active,m,bounds=sample
    k=sum(second)/len(second)
    rates=(z,y,p,.8*z+.2*k,.8*p+.2*k)
    probs=(first,second,[(x+y)*.5 for x,y in zip(first,second)])
    return rates,coords,clause,sent,active,m,bounds,probs
def best_segment(seq):
    best=None
    pick=None
    start=None
    current=0.
    for l,r,x,allow in seq:
        if not allow:
            start=None
            current=0.
            continue
        if start is None or current<0.:
            start=l
            current=x
        else:current+=x
        key=(current,r-start,-start)
        if best is None or key>best:
            best=key
            pick=(start,r)
    return best,pick

def choices(raw,k,c):
    rates,coords,clause,sent,active,m,bounds,probs=raw
    p=probs[k]
    q=[z-c for z in p]
    key,pair=best_segment((i,i+1,y,t) for i,(y,t) in enumerate(zip(q,active)))
    if pair is None:return ((),)*4
    alt,whole=best_segment((l,r,sum(q[l:r]),not blocked) for l,r,_,_,blocked in bounds)
    selected=max(((sum(p[l:r])/(r-l),r-l,-l,l,r) for l,r,_,_,skip in bounds if not skip),default=None)
    def offsets(x):
        return ((coords[x[0]][0],coords[x[1]-1][1]),)
    if key[0]<0.:return (offsets(selected[-2:]),)*4
    l,r=pair
    segments=(pair,(clause[l][0],clause[r-1][1]),(sent[l][0],sent[r-1][1]),whole if alt[0]>=0. else selected[-2:])
    return tuple(offsets(seg) for seg in segments)
def decide(raw,recipe):
    i,a,k,c,form=recipe
    spans=choices(raw,k,c)[form] if raw[0][i]>=a else ()
    return res.harmonize(spans,raw[5],0)

