"""Conditional expansion of an unsupported region with a local budget."""
import math
import scope63 as sc
import ground63 as base
import lean63 as lean
import density63 as den
import resolve63 as res
import residual63 as rs

def blend(f,ch):
    p=sc.penalty(ch)
    return .9*f[0]+.1*p,.8*f[0]+.12*f[2]+.08*p
def rates(B,v,b,effect,m):
    j,a,e,l,h=effect
    z0=res.modulation(v,b,B,m[0])[3]
    z1=B-.12*m[0]
    z2=(z0+z1)/2+.06*a-.06*j
    z3=z0+.04*l+.035*e-.035*(h and not e)
    return z0,z1,z2,z3
def inputs(a,b,rows,events,theta):
    (bounds,delta,u,v),ch=lean.data(a,b,rows,theta)
    m=res.data(events,bounds)
    broad=blend(u,ch)
    local=tuple(zip(*(blend(x,ch[l:r]) for x,(l,r,*_) in zip(zip(*v),bounds))))
    n=len(rows)
    d=b['lm'][0][0]
    v=max(-3.,min(3.,math.log2(n/40.)))
    r=max(-2.,min(2.,v))
    s=max(-2.,min(2.,math.log2(max(1,d)/200)))
    x=max(v-1,0.)
    absent=set()
    total=once=0
    for q,t in zip(rows,b['lm']):
        if q[3]:
            total+=1
            if not t[5]:absent.add(q[1])
            if t[5]==1:once+=1
    j=once/max(1,total)
    y=min(1.,len(absent)/12.)
    e,l,h=rs.style(a[bounds[0][2]:bounds[-1][3]+1])[:3]
    adjustments=(.04*(r+s),.04*(r+s)-.09*x,.04*r,.035*(r-s),-.035*r,-.025*s,0.,.04*r-.06*y-.035*x)
    features=[rates(z,x,bounds,(j,y,e,l,h),m) for x,z in zip(local,broad)]
    return (bounds,adjustments,features,local,m),ch
def options(bounds,local,threshold,m):
    best,opt=den.options(bounds,local,threshold)[:2]
    if not opt:return ((),)*4
    left,right=opt[0]
    if left>0 and not bounds[left-1][-1] and local[left-1]>=threshold*.5:left-=1
    if right+1<len(local) and not bounds[right+1][-1] and local[right+1]>=threshold*.5:right+=1
    wider=opt
    if m[0]<=.25 and sum((b-a)*v for (a,b,*_),v in zip(bounds,local))/(bounds[-1][1]-bounds[0][0])>=threshold+.15:
        wider=den.wide(bounds,local)
    return opt,((left,right),),wider,best
def decide(pred,recipe):
    key,mod,term,cut,local,extent=recipe
    bounds,delta,risks,values,m=pred
    raw=()
    if risks[key][mod]-delta[term]>=cut:
        raw=base.offsets(bounds,options(bounds,values[key],local,m)[extent])
    return res.harmonize(raw,m,0)
