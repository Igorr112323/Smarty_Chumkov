"""T. A regularized, within-sample and between-sample contrast model."""
import math
import ground63 as base
import student63 as student
import reach63 as reach
import resolve63 as res

def failure(rows,lm,start):
    n=len(rows)
    al=[]
    big=set()
    words=set()
    proper=0
    for j,(x,v) in enumerate(zip(rows,lm)):
        novel=int(not v[5])
        al.append(novel)
        if novel and x[3]:words.add(x[1])
        if j and not v[6]:big.add((rows[j-1][1],x[1]))
        if x[5] and (j or start):proper+=novel
    mean=sum(al)/n
    b=len(big)/n
    w=len(words)/n
    h=proper/n
    p=math.log(1.+n)
    return (math.log1p(len(big)),math.log1p(len(words)),math.log1p(proper),b,w,h,
         mean*(1.-mean),b*(1.-b),b*p,w*p,h*p,b*w,math.sqrt(w),math.sqrt(h),math.sqrt(b),min(1.,n/120),
         sum(al[:4])/min(4,n),sum(al[-4:])/min(4,n))

def sample(a,b,words,e,theta):
    (bounds,m,z,local,features,units),ch=student.student_input(a,b,words,e,theta)
    n=len(words)
    d=b['lm'][0][0]
    w=.6*z[0]+.4*z[1]
    values=tuple(.6*x+.4*y for x,y in zip(*local[:2]))
    r=max(-2.,min(2.,math.log2(n/40.)))
    s=max(-2.,min(2.,math.log2(max(1,d)/200.)))
    vl=max(values)-min(values)
    h,w0,z1=z
    global_features=failure(words,b['lm'],False)+(r,s,r*s,r*r,s*s,max(0.,r),max(0.,s),
        h*r,h*s,w0*r,w0*s,h*w0,(h-w0)**2,vl,vl*r,vl*s,(h-w0)*r,(h-w0)*s,
        w,abs(w-.5),w*m[0],w*w,max(0.,w-.65))
    x=features+base._fixed(global_features)
    parts=[]
    for i,(l,stop,start,end,veto) in enumerate(bounds):
        y=values[i]
        pos=(l+stop)*.5/n
        peak=y-max([values[j] for j in (i-1,i+1) if 0<=j<len(values)] or [y])
        f=failure(words[l:stop],b['lm'][l:stop],l>0)
        u=(veto,pos,pos**2,y*pos,y*(stop-l)/n,y-w,peak,y*r,y*s,y*m[0],y*y,y*vl)
        parts.append(units[i]+base._fixed(f+u))
    return (n,d,bounds,m,w,values,r,x,parts),ch

def predict(x,head):
    center,coef=head
    return max(-.25,min(.25,sum(b*max(-3.,min(3.,(a-v)*u))
                     for a,(v,u),b in zip(x,center,coef,strict=True))))
def apply(packet,model,only=None):
    n,d,bounds,m,w,v,r,g,units=packet
    corr={}
    local={}
    for j in ([only[1]] if only else range(3)):
        for target in ([only[0]] if only else range(3)):
            key=str(3*target+j)
            corr[key]=predict(g,model['global'][key])
        local[str(j)]=tuple(predict(x,model['local'][str(j)]) for x in units)
    return bounds,m,w,v,r,corr,local
def decide(x,recipe):
    task,pen,a,sign,c,b,form=recipe
    bounds,m,w,v,r,corr,h=x
    raw=()
    if w+a*corr[str(3*task+pen)]+sign*.04*r>=c:
        u=tuple(y+a*z for y,z in zip(v,h[str(pen)],strict=True))
        raw=base.offsets(bounds,reach.options(bounds,u,b,m)[form])
    return res.harmonize(raw,m,0)
