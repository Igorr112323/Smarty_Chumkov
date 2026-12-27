"""Length costs for answer existence and local span decisions."""
import math
import monotone63 as mon
import ground63 as base

KEYS='KDABEF'
def measures(x,ch):
    B,T,M,U,N,X,Y,L,P,Q=x[:10]
    k=mon.score(x,'K')
    d=mon.score(x,'D')
    v=mon.score(x,'V')
    n=len(ch)
    h=sum(t[0] for t in ch)/n
    g=1.-sum(t[1] for t in ch)/n
    z=min(1.,sum(t[3] for t in ch)/(14*n))
    e=min(1.,.52*B+.12*T+.08*U+.08*M+.08*X+.04*Y+.04*z+.02*h+.02*g+.15*P+.06*Q)
    f=min(1.,.45*B+.13*T+.09*M+.09*U+.08*X+.06*N+.04*z+.03*h+.03*g+.10*P+.06*Q)
    return (k,d,(k+d)/2,(d+v)/2,e,f)
def adjustments(n,ndoc):
    r=max(-2.,min(2.,math.log2(n/40)))
    s=max(-2.,min(2.,math.log2(max(1,ndoc)/200)))
    return (0.,.04*r,.08*r,.04*s,.04*(r+s),.04*(r-s))
def data(a,b,theta):
    ch=base.channels(b['lm'],theta)
    bounds,broad,units=mon.design(a,b,ch,False)
    u=measures(broad,ch)
    local=[measures(x,ch[l:r]) for x,(l,r,*_) in zip(units,bounds)]
    values=tuple(tuple(row[j] for row in local) for j in range(6))
    terms=adjustments(len(ch),b['lm'][0][0])
    return (bounds,terms,u,values),ch
def wide(bounds,v):
    items=base.regions(bounds,v,0.)[0]
    if not items:return ()
    def score(x):
        l,r=x
        return sum((bounds[i][1]-bounds[i][0])*v[i] for i in range(l,r+1)),bounds[r][1]-bounds[l][0],-l
    return (max(items,key=score),)
def options(bounds,v,b):
    all_groups,best,_,opt=base.regions(bounds,v,b)
    if not best:
        rows=[i for i,x in enumerate(bounds) if not x[-1]]
        if rows:
            x=max(rows,key=lambda i:(v[i],bounds[i][1]-bounds[i][0],-i))
            all_groups=best=opt=((x,x),)
    return best,opt,all_groups,best
def decide(data,recipe):
    key,adjust,gate,b,mode=recipe
    bounds,terms,u,locals_=data
    i=KEYS.index(key)
    cut=gate+terms[adjust]
    if u[i]<cut:return ()
    v=locals_[i]
    if mode==3 and u[i]>=cut+.1:
        groups=wide(bounds,v)
    else:groups=options(bounds,v,b)[mode]
    return base.offsets(bounds,groups)
