"""Unit-level calibration using aligned fact conflicts and language-model evidence."""
import math
import resolve63 as res
import lean63 as lean
import ground63 as base
import monotone63 as mon
import density63 as den

def features(a,b,words,events,theta):
    f,ch=lean.data(a,b,words,theta)
    bounds,delta,u,v=f
    m=res.data(events,bounds)
    z=res.modulation(v[0],bounds,u[0],m[0])[3]-delta[4]
    y=u[2]-delta[1]
    scores=(z,y,(z+y)*.5)
    both=tuple((x+y)*.5 for x,y in zip(v[0],v[2]))
    local=(v[0],v[2],both)
    matrix=[]
    n=len(ch)
    for j,(lo,hi,l,r,blocked) in enumerate(bounds):
        rows=words[lo:hi]
        lm=b['lm'][lo:hi]
        chan=ch[lo:hi]
        t=a[l:r+1]
        length=hi-lo
        xs=mon.summary(t,rows,lm,chan,lm[0][0],True)
        here=[p for p in events if p[0]<=r and p[1]>=l]
        weights={}
        for st,end,code,k in here:
            w=(min(end,r)+1-max(l,st))/(r-l+1)
            weights[k]=weights.get(k,0.)+w
            weights[code]=weights.get(code,0.)+w
        roles=tuple(weights.get(k,0.) for k in (0,1,2,3,4,'=','contradiction','number','temporal','scope','omission','entity','unsupported_addition'))
        shape=(length/n,lo/n,hi/n,len(bounds),int(not lo),int(hi==n),int(blocked),int(t.endswith(':')),int(t[0].isupper()),
               sum(x[5] for x in rows)/length,sum(x[4] for x in rows)/length,
               sum(x[4] and not y[5] for x,y in zip(rows,lm))/length,
               sum(x[5] and not y[5] for x,y in zip(rows,lm))/length,
               int('—' in t),int('«' in t),t.count(',')/length,
               sum(x[6]>0 for x in lm)/length,sum(x[7]>0 for x in lm)/length,
               max(x[2] for x in chan)-min(x[2] for x in chan))
        matrix.append(base._fixed(xs+base._averaged(chan)+roles+shape+tuple(z[j] for z in v)))
    return (bounds,m,scores,local,matrix),ch

def predict(values,model,only=None):
    bounds,m,scores,local,matrix=values
    q={}
    n=sum(r-l for l,r,*_ in bounds)
    for k in ((0,1) if only is None else [only]):
        est=[]
        for row,unit in zip(matrix,bounds):
            x,y=base.forest(model['local'][str(k)],row)
            est.append(0. if unit[4] else .6*x+.4*y)
        h=.55*sum((r-l)*p for (l,r,*_),p in zip(bounds,est))/n+.45*max(est)
        q[str(k)]=(h,est)
    return bounds,m,scores,local,q
def mix(v,z,t):return [(1.-t)*x+t*y for x,y in zip(v,z)]
def score(g,h,a):return (1.-a)*g+a*(h+.18)
def decide(entry,recipe):
    k,i,alpha,cut,low,mode,scale=recipe
    bounds,m,ratings,v,q=entry
    h,z=q[str(k)]
    spans=()
    if score(ratings[i],h,alpha)>=cut:
        spans=base.offsets(bounds,den.options(bounds,mix(v[i],z,scale),low)[mode])
    return res.harmonize(spans,m,0)

