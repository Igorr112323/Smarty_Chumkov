"""Budgeted per-source false-alert calibration. Training-free runtime."""
import ground63 as base
import density63 as den
import resolve63 as res
import residual63 as rs
import lean63 as lean

ORIGIN=(0,1,2,0,0,0,1,2)
def labels(n,d):
    i=int(n>32)
    j=int(d>160)
    return 0,i,j,2*i+j
def features(a,b,words,events,theta):
    f,ch=lean.data(a,b,words,theta)
    bounds,delta,u,v=f
    m=res.data(events,bounds)
    z=res.modulation(v[0],bounds,u[0],m[0])[3]
    y=res.modulation(v[2],bounds,u[2],m[0])[3]
    first=z-delta[4]
    second=u[2]-delta[1]
    mix=(first+second)*.5
    style=rs.style(a[bounds[0][2]:bounds[-1][3]+1])
    e,l,h=style[:3]
    rates=(first,second,mix,z-delta[1],z-delta[4]*.5,z+delta[4]*.5,y-delta[4],
           mix+.05*l+.04*e-.05*(h and not e))
    if res.harmonize((),m,0):rates=(4000000,)*8
    elif m[2] or all(x[4] for x in bounds):rates=(-2000000,)*8
    else:rates=tuple(round(p*1.e6) for p in rates)
    values=v[0],v[2],tuple((x+y)*.5 for x,y in zip(v[0],v[2]))
    return (len(ch),b['lm'][0][0],bounds,m,rates,values),ch

def pos(i,g,a,mode):
    return str(((i*4+g)*11+a)*3+mode)
def decide(block,limits,recipe,n):
    i,g,a,mode,cut,extent=recipe
    _,d,b,m,z,v=block
    t=limits[pos(i,g,a,mode)][labels(n,d)[g]]
    inside=()
    if z[i]>=t:inside=base.offsets(b,den.options(b,v[ORIGIN[i]],cut)[extent])
    return res.harmonize(inside,m,0)

