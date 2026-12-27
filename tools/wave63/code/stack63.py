"""S. Decision study for three conditional copy layers."""
import memory63 as mem
import reach63 as reach
import math
import scope63 as sc
import ground63 as base
import lean63 as lean
import density63 as den
import resolve63 as res
import residual63 as rs

def blend(f,ch):
    p=sc.penalty(ch)
    return .8*f[0]+.12*f[2]+.08*p,.7*f[0]+.3*p,.45*f[0]+.55*p
def rates(B,v,b,effect,m):
    j,a,e,l,h=effect
    z0=res.modulation(v,b,B,m[0])[3]
    z1=B-.12*m[0]
    z2=(z0+z1)/2+.06*a-.06*j
    z3=z0+.04*l+.035*e-.035*(h and not e)
    return z0,z1,z2,z3
def inputs(a,b,rows,events,theta):
    ch=mem.channels(b['lm'],theta)
    return features(a,b,rows,events,ch),ch
def features(a,b,rows,events,ch):
    bounds,broad,units=lean.design(a,b,ch,rows)
    u=den.measures(broad,ch)
    local=[den.measures(x,ch[l:r]) for x,(l,r,*_) in zip(units,bounds)]
    v=tuple(zip(*local))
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
    gates=tuple((z[0]-adjustments[0],z[2]-adjustments[3],z[3]-adjustments[3],z[3]-adjustments[5]) for z in features)
    return (bounds,gates,local,m)

def decide(pred,r):
    layer,branch,mode,cut,level,form=r
    bounds,gates,values,m=pred
    raw=()
    if gates[branch][mode]>=cut:
        raw=base.offsets(bounds,reach.options(bounds,values[branch],level,m)[form])
    return res.harmonize(raw,m,0)
