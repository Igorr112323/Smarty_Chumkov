"""AE. Compare expected costs across lengths while keeping the same gate inputs."""
import math
from . import proof64 as pr
from .entry63 import _lib_reach as q
from .entry63 import _lib_residual as rs
from . import dual64 as du
from .entry63 import _lib_ground as base
def scal(n):return max(-2.,min(2.,math.log2(n)))
def inputs(a,b,w,e,model):
    (bounds,m,g,v,loc,_,events),ch=pr.inputs(a,b,w,e,model)
    n=len(w)
    l=scal(n/40.);t=scal(max(1,sum(not unit[4] for unit in bounds))/3.)
    s=scal(max(1,b['lm'][0][0])/200.)
    p=m[0]
    z=s-l
    costs=(l,t,(l+t)/2.,(l+t-s)/2.,min(l,0.),min(t,0.),l-s/2.,(l+t-s)/2.+max(l,0.)*p)
    total=missing=rare=upper=new=bigram=digits=y=0
    seen=set()
    starts={x[0] for x in bounds}
    for i,(word,line) in enumerate(zip(w,b['lm'])):
        if i and not line[6]:bigram+=1
        if word[4] or (word[5] and i not in starts):
            upper+=1
            if not line[5]:new+=1
        if word[4]:
            digits+=1
            if not line[5]:y=1
        if word[3] or word[4] or word[5]:
            total+=1
            missing+=not line[5]
            if line[5]<=1 and word[1] not in seen:rare+=1
            seen.add(word[1])
    M=missing/max(1,total);V=new/max(1,upper);U=rare/max(1,total)
    k=bool(digits) and not y
    B=bigram/max(1,n-1)
    L=rs.style(a[bounds[0][2]:bounds[-1][3]+1])[1]
    extra=(0.,.08*(M-.5)+.06*(V-.25),.10*(M-.5)+.05*(B-.5)+.03*(U-.5),
          .08*y-.05*k+.04*L-.05*p,.08*(V-.25)+.04*L-.06*p,.05*z+.03*L)
    return (bounds,m,g,v,loc,events,costs,extra),ch
def action(state,j,form,on):
    b,m,g,v,loc,e,_,_=state
    raw=()
    policy=0 if form==0 else 2
    if on:
        x=du.blend(v,loc[pr.VARIANTS[j][0]],.25) if form==1 else v
        raw=base.offsets(b,q.options(b,x,(.2,.3,.5)[form],m)[3])
    return pr.agree(raw,m,e,policy)
def decide(state,r):
    j,i,gamma,k,c,form=r
    return action(state,j,form,state[2][j]-gamma*state[6][i]+state[7][k]>=c)
