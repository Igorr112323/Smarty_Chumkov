"""X. Conditional error shape and phrase-level overlap, trained on separate subproblems."""
import math
import residual63 as rs
import ground63 as base
import reach63 as q
import resolve63 as res
import student63 as student

def local(a,b,rows,events,bounds,v):
    raw=[]
    for i,(l,r,start,stop,veto) in enumerate(bounds):
        agree=conflict=0
        for s,t,tag,level in events:
            length=max(0,min(t,stop)+1-max(s,start))
            if tag=='=':agree+=length
            elif tag:conflict+=length
        miss=set();numbers=bigrams=common=names=total=real=0
        for j in range(l,r):
            w=rows[j];h=b['lm'][j]
            if w[3]:
                total+=1
                if not h[5]:
                    miss.add(w[1])
                    numbers+=w[4]
                    names+=w[5] and j>l
                else:real+=1
            if j>l:bigrams+=not h[6]
            common+=bool(h[5])
        size=r-l
        k=stop+1-start
        raw.append((agree/k,conflict/k,len(miss),numbers,names,bigrams,common/size,real/max(1,total),
            len(miss)/size,bigrams/size,math.log1p(size),size/len(rows),i/max(1,len(bounds)-1),v[i],veto))
    global_=[]
    for values in zip(*raw):
        mean=sum(values)/len(raw)
        global_.extend((min(values),max(values),mean,max(values)-min(values),values[0]-mean,values[-1]-mean))
    aux=[]
    sums=tuple(map(sum,zip(*raw)))
    for i,(l,r,start,stop,veto) in enumerate(bounds):
        prefix=a[max(0,start-4):start]
        s=raw[i]
        dev=[x-(z-x)/max(len(raw)-1,1) for x,z in zip(s,sums)]
        before=raw[max(i-1,0)];after=raw[min(i+1,len(raw)-1)]
        aux.append(base._fixed([*s,*dev,*before,*after,*[x-y for x,y in zip(s,before)],
            *[x-y for x,y in zip(s,after)],'\n' in prefix,':' in prefix]))
    return base._fixed(global_),aux

def sample(a,b,words,e,theta):
    (bounds,m,z,where,x,xs),ch=student.student_input(a,b,words,e,theta)
    start=bounds[0][2]
    stop=bounds[-1][3]
    explanation,listing=rs.style(a[start:stop+1])[:2]
    g=(z[0],z[2])
    v=(where[0],where[2])
    y=any(w[4] and not t[5] for w,t in zip(words,b['lm']))
    t=listing and not explanation
    adj=(0.,.1*t,.1*t+.06*y-.08*m[0])
    h,hh=local(a,b,words,e,bounds,v[0])
    features=x+h
    units=[u+f for u,f in zip(xs,hh)]
    return (bounds,m,g,v,adj,features,units),ch

def apply(sample,model):
    bounds,m,g,v,adj,x,xs=sample
    pair,shape,where=model['trees']
    t=student.blend(pair,x)
    p=student.blend(shape,x)
    u=[student.blend(where,row) for row in xs]
    return bounds,m,g,v,adj,t,p,u

def options(b,v,u):
    ways=[]
    for f in (1.,.7,.5,.7):
        scores=[f*first+(1.-f)*second for first,second in zip(u,v)]
        candidates=[i for i in range(len(b)) if not b[i][-1]]
        best=max(candidates,key=lambda i:(scores[i],b[i][1]-b[i][0],-i)) if candidates else None
        one=((best,best),) if best is not None else ()
        if len(ways)==3:one=base.regions(b,scores,.4)[0] or one
        ways.append(one)
    return ways

def decide(signals,r):
    j,k,w,c,threshold,cut,mode=r
    b,m,g,v,adj,t,p,u=signals
    out=()
    if (1-w)*(g[j]+adj[k])+w*(.2+t)>=c:
        groups=(options(b,v[j],u)[mode] if len(b)>1 and p>=threshold else q.options(b,v[j],cut,m)[0])
        out=base.offsets(b,groups)
    return res.harmonize(out,m,0)
