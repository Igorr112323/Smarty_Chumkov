"""Check the robustness of local support when the strongest source is removed."""
import math
import re
from collections import Counter
if __package__ and __package__.startswith('spanver'):
    from . import pair65 as old
else:
    from pair import pair65 as old
ev=old.ev
SIZE=(16,48)
def avg(values):
    return math.fsum(values)/len(values) if values else 0.
def stats(z):
    if not z:return (0.,0.,0.,0.)
    mid=avg(z)
    return mid,min(z),max(z),math.sqrt(avg([(x-mid)**2 for x in z]))
def atoms(s):
    for m in re.finditer(r'\d+(?:[.,]\d+)?|[^\W\d_]+',s):
        word=m[0].casefold().replace('ё','е')
        num=word[0].isdigit()
        if num:
            key=word.replace(',','.')
        else:
            if len(word)<2 or word in ev.STOPWORDS:continue
            key=ev.stem(word)
            if not key:continue
        yield key,m.start(),m.end()-1,int(num),int(m[0][0].isupper())
def starts(n,w):
    if n<=w:return (0,)
    step=max(1,w//2)
    out=tuple(range(0,n-w+1,step))
    return out if out[-1]==n-w else out+(n-w,)
def local(words,whole,w,i,j):
    # Score only actual overlapping words. Repeated words have sublinear influence.
    source=[r[0]for r in whole]
    count=Counter(source)
    windows=starts(len(source),w)
    maps=[Counter(source[l:l+w]) for l in windows]
    candidates={}
    for t,h in enumerate(maps):
        for key in h:candidates.setdefault(key,[]).append(t)
    rows=[];top_positions=[]
    for l in starts(len(words),6):
        part=words[l:l+6]
        needed=Counter(r[0] for r in part)
        global_score=denom=0.
        weights={}
        matches=[0.]*len(windows)
        for key,n in needed.items():
            ids=candidates.get(key,())
            value=(1.+math.log((1.+len(windows))/(1.+len(ids))))/math.sqrt(n)
            weights[key]=value
            denom+=value*n
            global_score+=value*min(n,count[key])
            for t in ids:matches[t]+=value*min(n,maps[t][key])
        denom=max(1.,denom)
        b=max(range(len(windows)),key=matches.__getitem__)
        best=matches[b]/denom
        total=global_score/denom
        pos=windows[b]
        backup=max((m for u,m in zip(windows,matches,strict=True)if abs(u-pos)>=w),default=0.)/denom
        outside=math.fsum(weights[t]*min(n,count[t]-maps[b][t])for t,n in needed.items())/denom
        inside=any(i<=a<=j or i<=h<=j for _,a,h,*_ in part)
        rows.append((total,best,total-outside,best-backup,total-best,float(inside)))
        if best>0:top_positions.append(pos)
    out=[]
    for col in (1,2,3,4):out.extend(stats([r[col]for r in rows]))
    for col in (1,2,4):
        x=[r[col]for r in rows]
        active=[r[col]for r in rows if r[-1]]
        tail=[r[col]for r in rows if not r[-1]]
        out.extend((avg(active),avg(active)-avg(tail),
                    avg([abs(v-t) for v,t in zip(x,x[1:])])))
    scale=max(1,len(source))
    jumps=[(b-a)/scale for a,b in zip(top_positions,top_positions[1:])]
    out.extend((avg([abs(x)for x in jumps]),avg([float(x<0.)for x in jumps]),
                (max(top_positions)-min(top_positions))/scale if top_positions else 0.))
    return out
def base(a,d,clean,span,g,scores,view):
    i,j=span
    words=list(atoms(a))
    src=list(atoms(clean))
    bag=Counter(r[0]for r in src)
    active=[r for r in words if i<=r[1]<=j or i<=r[2]<=j]
    remainder=[r for r in words if not(i<=r[1]<=j or i<=r[2]<=j)]
    def absent(group):
        return avg([float(r[0]not in bag)for r in group])
    n=max(1,len(words))
    (p,w,m),items=scores
    vals=[x[2]for x in items]
    center=sorted(vals,reverse=True)+[0.,0.]
    by_sent=[view.wu(t)for _,_,t in view.sentences]
    u=view.wu(a)
    inside=[x for l,h,x in items if i<=h and l<=j]
    outside=[x for l,h,x in items if i>h or l>j]
    length=(j-i+1)/max(1,len(a))
    x=[max(-1.5,min(1.5,g-.7)),float(g>=.70),p,w,m,w/max(.0001,p),p-w,
       p*max(0.,min(1.,g)),u,p*u,float(g>=.7)*p,math.log1p(len(words)),math.log1p(len(src)),
       math.log1p(len(view.sentences)),math.log1p(len(d)/max(1,len(a))),
       len(set(r[0]for r in words))/n,absent(words),absent(active),absent(remainder),
       length,len(active)/n,float(i==0),float(j==len(a)-1),m-length,
       max(vals,default=0.)-p,center[0]-center[1],avg(inside),avg(inside)-avg(outside),
       *stats(by_sent),*stats(vals)]
    for j0 in (3,4):
        pool=[r for r in words if r[j0]]
        x.extend([len(pool)/n,absent(pool),float(any(t[0]not in bag for t in pool))])
    return tuple(x),words,src
def vector(a,d,clean,span,g,scores,view,extended=True):
    x,w,s=base(a,d,clean,span,g,scores,view)
    assert len(x)==42
    if extended:
        x+=tuple(v for size in SIZE for v in local(w,s,size,*span))
        assert len(x)==98
    return tuple(round(t,9)for t in x)
def posterior(xs,model,k):
    order,norm,weights=model['heads'][k]
    q=model['scale']
    x=[max(-3.,min(3.,(v-m/q)*(s/q)))for v,m,s in zip(xs[:order],norm[0],norm[1],strict=True)]
    logits=[row[0]/q+math.fsum(a*b/q for a,b in zip(row[1:],x,strict=True))for row in weights]
    return tuple(round(1./(1.+math.exp(-max(-35.,min(35.,v)))),10)for v in logits)
