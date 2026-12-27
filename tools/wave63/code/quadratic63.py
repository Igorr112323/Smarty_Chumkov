"""AG. Polynomial residual without stored support vectors."""
import math
import cost63 as direct
import ground63 as base
import residual63 as rs
CHANNELS=(0,2,0)
def collect(a,b,rows,e,model):
    state,ch=direct.inputs(a,b,rows,e,model)
    bounds,m,u,v,loc,events,costs,extra=state
    prior=(u[0]-.015*costs[5],u[2],(u[0]+u[2])/2.-.03*costs[5])
    n=len(rows)
    cues=rs.style(a[bounds[0][2]:bounds[-1][3]+1])
    new=important=digits=missing=names=unique=0
    for word,line in zip(rows,b['lm']):
        if word[3]:
            new+=not line[5]
            important+=1
            unique+=line[5]==1
        if word[4]:digits+=1;missing+=not line[5]
        if word[5]:names+=not line[5]
    x=[costs[0],costs[1],math.log1p(b['lm'][0][0]),len(bounds),m[0],bool(m[3]),bool(m[5]),
       math.log1p(new),new/max(1,important),unique/max(1,important),bool(digits),bool(missing),bool(names),*cues[:7],
       min(v),max(v),max(v)-min(v),v[0]-v[-1],extra[2]]
    for col in zip(*ch):
        mean=math.fsum(col)/n
        x.extend((mean,math.sqrt(math.fsum((z-mean)**2 for z in col)/n)))
    return (state,prior,base._fixed(x)),ch
def features(x,spec):
    mu,inv=spec
    return [max(-2.5,min(2.5,(a/4096.-b)*c))/math.sqrt(len(x)) for a,b,c in zip(x,mu,inv,strict=True)]
def expand(x):
    return [1.,*x]+[z*w*(1. if i==j else 1.4142135623730951) for i,z in enumerate(x) for j,w in enumerate(x) if i<=j]
def code(j,obj,power):return str(j)+'-'+str(obj)+'-'+str(power)
def corrections(inp,bundle):
    state,rates,x=inp
    row=expand(features(x,bundle['norm']))
    return {k:max(-.30,min(.30,math.fsum(b*z for b,z in zip(row,vals,strict=True)))) for k,vals in bundle['coef'].items()}
def apply(inp,bundle):
    return inp[0],inp[1],corrections(inp,bundle)
def decide(obs,recipe):
    state,prior,residual=obs
    j,t,p,w,c,form=recipe
    return direct.action(state,CHANNELS[j],form,prior[j]+w*residual[code(j,t,p)]>=c)
