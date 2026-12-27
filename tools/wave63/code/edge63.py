"""A change in support inside an answer versus a global grounding deficit."""
import reach63 as q
import ground63 as base
import resolve63 as res
import residual63 as rs
import math
def combine(x,y):return (x,(3*x+y)/4,(x+y)/2,y)
def clip(d):return max(-2.,min(2.,math.log2(max(d,1.e-8))))
def inputs(a,b,rows,events,theta):
    (bounds,delta,z,v,m),ch=q.inputs(a,b,rows,events,theta)
    n=len(rows)
    c=clip(n/40)
    s=clip(max(1,b['lm'][0][0])/200)
    g=combine(z[1][3]-delta[3],z[0][0]-delta[0])
    e,l,h=rs.style(a[bounds[0][2]:bounds[-1][3]+1])[:3]
    p=m[0]
    x=l and not e
    newcomers=[row[4] and not t[5] for row,t in zip(rows,b['lm'])]
    y=any(newcomers)
    u=any(row[4] for row in rows)
    d=sum(bool(t[6]) for t in b['lm'][1:])/max(1,n-1)
    adjustment=(0.,.10*x,.16*x,.10*x+.06*u,.12*x+.06*y-.08*p,.06*l+.04*h+.06*u-.04*e,
        .10*x+.025*(c+s)-.045*p,.08*l+.04*u+.12*(.5-d),.06*l-.06*(h and not e and not l)-.05*p,
        .16*x+.10*y+.03*(s-c))
    local=tuple(zip(*(combine(j,i) for i,j in zip(*v))))
    factors=[]
    for l,r,start,end,veto in bounds:
        cover=sum(max(0,min(end,h)+1-max(start,a)) for a,h,tag,k in events if tag=='=')/(end-start+1)
        factors.append((cover,any(newcomers[l:r])))
    priorities=[]
    for values in local:
        scores=[0. if block[-1] else v-.2*p+.08*y for block,v,(p,y) in zip(bounds,values,factors)]
        total=sum((r-l)*x for (l,r,*_),x in zip(bounds,scores))
        candidates=[]
        for i,((l,r,_,_,skip),x,raw) in enumerate(zip(bounds,scores,values)):
            if skip:continue
            width=r-l
            other=((total-width*x)/(n-width)) if width<n else x
            candidates.append((x-other,raw,width,-i,other))
        priorities.append(tuple(sorted(candidates,reverse=True)))
    return (bounds,g,adjustment,local,priorities,m),ch

def options(b,values,ranks,cut,m):
    x=q.options(b,values,cut,m)
    ways=[x[0],x[3]]
    if not ranks:return ways+[x[0]]*5
    r,score,width,pos,avg=ranks[0]
    one=((-pos,-pos),)
    for alpha,beta in ((.12,.65),(.20,.60),(.30,.55)):
        ways.append(one if r>=alpha and avg<=beta else x[0])
    selected=[]
    for delta,value,_,t,bg in ranks:
        if delta>=.16 and bg<=.65 and value>=cut and (not selected or abs(-t-selected[0][0])>1):
            selected.append((-t,-t))
            if len(selected)>=2:break
    ways.append(tuple(sorted(selected)) or x[0])
    ways.append(one)
    return ways
def decide(sig,recipe):
    k,j,gate,cut,mode=recipe
    b,g,a,v,p,m=sig
    out=()
    if g[k]+a[j]>=gate:
        out=base.offsets(b,options(b,v[k],p[k],cut,m)[mode])
    return res.harmonize(out,m,0)
