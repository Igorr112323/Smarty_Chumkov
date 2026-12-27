"""Multi-layer causal pointer language model. Standard library deployment."""
import math
import ground63 as base

def levels(t,theta):
    # The background query (group 5) remains unmasked with logit zero.
    z=[theta[i]+theta[i+5]/(1+t[i]) for i in range(5)]
    val=[math.exp(z[i]) if t[i] else 0. for i in range(5)]
    for w in theta[10:]:
        a,b,c,d,e=val
        inv=1./(1.+a+b+c+d+e)
        for i,(u,v,x,y,j,k) in enumerate(w):
            if t[i]:
                z[i]+=(u*a+v*b+x*c+y*d+j*e+k)*inv
                val[i]=math.exp(z[i])
    return z,val
def channels(lm,theta):
    if len(theta)==10:return base.channels(lm,theta)
    out=[]
    log=math.log
    for row in lm:
        z,w=levels(row,theta)
        norm=1.;mass=pd=h=0.;pa=1./65536
        count=1
        for i in range(5):
            n=row[i]
            if n:
                weight=w[i]
                norm+=weight
                count+=n
                h+=weight*(log(n)-z[i])
                prob=weight*row[i+5]/n
                if i<3:
                    mass+=weight
                    pd+=prob
                else:pa+=prob
        out.append(((log(norm)+h/norm)/log(count) if count>1 else 0.,mass/norm,row[10],
                    -log((pd+pa)/norm),pd/(pd+pa)))
    return out
