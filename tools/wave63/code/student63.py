"""R. A compact student. No teacher or labelled inputs at deployment."""
import math
import ground63 as base
import monotone63 as mon
import density63 as den
import resolve63 as res
import residual63 as rs
import reach63 as reach

def vector(text,rows,lm,ch,doc):
    n=len(rows)
    names=digits=new=nc=run=peak=lost=marked=copied=consecutive=0
    unique=set()
    unseen=set()
    for i,(word,t) in enumerate(zip(rows,lm)):
        key=word[1]
        unique.add(key)
        if word[3]:
            nc+=1
            new+=not t[5]
            names+=word[5] and i>0
            digits+=word[4]
            if not t[5]:unseen.add(key)
            else:marked+=t[5]==1
        if not t[5]:
            run+=1
            lost+=1
            peak=max(peak,run)
        else:run=0
        if i and t[6]:
            consecutive+=1
            copied=max(copied,consecutive)
        else:consecutive=0
    layout=(math.log1p(n),math.log1p(doc),math.log1p(len(text)),len(text)/n,n/(n+doc),
        len(unique)/n,len(unseen)/n,math.log1p(len(unseen)),lost/n,run/n,peak/n,copied/n,
        nc/n,marked/n,new/n,new/max(nc,1),digits/n,names/n,text.count(',')/n,text.count(':')/n,
        text.count('\n')/n,text.count('?')/n,text.count('-')/n,text.count('(')/n)
    cues=rs.style(text)
    return layout+cues+mon.summary(text,rows,lm,ch,doc,False)+base._averaged(ch)
def student_input(a,block,rows,events,theta):
    q,ch=reach.inputs(a,block,rows,events,theta)
    bounds,delta,risks,values,m=q
    first=risks[1][3]-delta[3]
    second=risks[0][0]-delta[0]
    rates=(first,second,(first+second)*.5)
    locations=values[1],values[0],tuple((x+y)*.5 for x,y in zip(*values))
    doc=block['lm'][0][0]
    n=len(rows)
    p=bounds[0][2];end=bounds[-1][3]
    info=(len(bounds),sum(x[4] for x in bounds)/len(bounds),m[0],m[1],m[2],len(m[3]),len(m[4]),len(m[5]))+rates
    extra=tuple(z for v in locations[:2] for z in (min(v),max(v),v[0],v[-1],sum(v)/len(v)))
    u=vector(a[p:end+1],rows,block['lm'],ch,doc)
    x=u+info+extra
    local=[]
    for j,(l,r,start,stop,veto) in enumerate(bounds):
        z=u if r-l==n else vector(a[start:stop+1],rows[l:r],block['lm'][l:r],ch[l:r],doc)
        row=(l/n,r/n,(r-l)/n,j==0,j==len(bounds)-1,veto,locations[0][j],locations[1][j])
        local.append(base._fixed(row+z+x))
    return (bounds,m,rates,locations,base._fixed(x),local),ch
def blend(model,x):
    a,b=base.forest(model,x)
    return .6*a+.4*b
def outputs(ds,model,only=None):
    bounds,m,z,v,x,units=ds
    trained={}
    for branch in (only,) if only is not None else ('D','Y','B'):
        first,second=model['pairs'][branch]
        t=blend(first,x)
        h=tuple(blend(second,k) for k in units)
        trained[branch]=(t,h)
    return bounds,m,z,v,trained
def combine(v,h,f):return tuple((1-f)*a+f*b for a,b in zip(v,h))
def decide(pred,r):
    branch,j,a,c,f,b,form=r
    bounds,m,z,v,y=pred
    t,h=y[branch]
    raw=()
    if (1-a)*z[j]+a*(t+.20)>=c:
        u=combine(v[j],h,f)
        raw=base.offsets(bounds,reach.options(bounds,u,b,m)[form])
    return res.harmonize(raw,m,0)
