"""Y. Conditional laws for grounded and unsupported continuations."""
from .entry63 import _lib_ground as base
import math
from .entry63 import _lib_reach as q
from .entry63 import _lib_resolve as res
from .entry63 import _lib_residual as rs

def logprob(line,theta):
    a=1/65536
    s=1.
    for i in range(5):
        k=line[i]
        if k:
            w=math.exp(theta[i]+theta[i+5]/(1+k))
            s+=w
            a+=w*line[5+i]/k
    return math.log(a)-math.log(s)
def ratio(lm,pair):
    u,v=pair
    return [logprob(t,v)-logprob(t,u) for t in lm]
def statistic(score,lm,rows):
    n=len(rows)
    total=math.fsum(score)
    v=total/n
    important=[s for s,w in zip(score,rows) if w[3]]
    bonuses=[s for i,(s,t,w) in enumerate(zip(score,lm,rows)) if w[4] or (i and w[5] and not t[5])]
    tail=score[n//3:]
    raw=v,math.fsum(important)/len(important) if important else v,(total+math.fsum(bonuses))/(n+len(bonuses)),math.fsum(tail)/len(tail)
    return tuple(.60+.32*math.tanh(4.*h) for h in raw)
def inputs(a,b,rows,events,model):
    (bounds,delta,z,v,m),ch=q.inputs(a,b,rows,events,model['theta'])
    g=z[1][3]-delta[3]
    score=ratio(b['lm'],model['conditional'])
    mean=statistic(score,b['lm'],rows)
    local=tuple(zip(*(statistic(score[l:r],b['lm'][l:r],rows[l:r]) for l,r,*_ in bounds)))
    explanation,listing=rs.style(a[bounds[0][2]:bounds[-1][3]+1])[:2]
    x=listing and not explanation
    u=any(w[4] for w in rows)
    y=any(w[4] and not t[5] for w,t in zip(rows,b['lm']))
    c=max(-2.,min(2.,math.log2(len(rows)/40.)))
    s=max(-2.,min(2.,math.log2(max(1,b['lm'][0][0])/200.)))
    rates=(g,g+(.10*x+.06*u),g+(.16*x+.10*y+.03*(s-c)))
    return (bounds,m,rates,v[1],mean,local),ch
def blend(a,b,w):
    return tuple((1.-w)*x+w*y for x,y in zip(a,b))
def decide(item,r):
    j,a,w,c,u,cut,form=r
    b,m,z,v,mean,local=item
    raw=()
    if (1-w)*z[(0,3,9).index(a)]+w*mean[j]>=c:
        marks=blend(v,local[j],u)
        raw=base.offsets(b,q.options(b,marks,cut,m)[form])
    return res.harmonize(raw,m,0)
