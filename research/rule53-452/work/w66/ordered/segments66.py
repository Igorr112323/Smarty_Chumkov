"""Deployable lexical support and structure. No trained vocabulary or identifiers."""
import math,re
from collections import Counter,defaultdict
if __package__=='spanver':
    from . import claim66 as c
else:
    from judgment import claim66 as c
LOG=math.log1p
def div(a,b):return a/max(1,b)
def frac(xs):return div(sum(xs),len(xs))
def words(text):
    for m in c.WORD.finditer(text):
        org=m[0];x=c.normalized(org)
        yield x,c.root(x),x[0].isdigit(),org[0].isupper(),x not in c.STOP and (x[0].isdigit() or len(x)>2)
def trigrams(x):
    return {w[i:i+3]for w in x if len(w)>=3 for i in range(len(w)-2)}
class Doc:
    def __init__(self,d):
        self.words=set();self.at=defaultdict(list);self.short=set()
        self.grams=set();self.numeric=set();self.terms=Counter()
        self.before=set();self.near=set();self.neighbors=set();self.tail=[]
        self.len=len(d);self.total=0
        cuts=c.units(d,0,480);self.n=len(cuts)
        for k,(start,end)in enumerate(cuts):
            prev=[]
            for x,r,num,upper,key in words(d[start:end+1]):
                self.words.add(x);self.short.add(r[:3]);self.at[r].append((k,self.total))
                self.total+=1
                if num:self.numeric.add(x)
                if not key:continue
                self.terms[r]+=1
                if prev:self.before.add((prev[-1],r))
                for y in prev[-4:]:
                    self.near.add((y,r))
                    if num or y[0].isdigit():self.neighbors.add((y,r))
                prev.append(r)
        self.grams=trigrams(self.words)
def runmax(seq):
    high=streak=0
    for x in seq:
        streak=streak+1 if x else 0
        if streak>high:high=streak
    return high
def features(t,doc):
    tokens=list(words(t))
    allw=[x for x,r,n,u,k in tokens]
    xs=[x for x,r,n,u,k in tokens if k]
    roots=[r for x,r,n,u,k in tokens if k]
    proper=[r for i,(x,r,n,u,k)in enumerate(tokens)if u and k and i>0]
    nums=[x for x,r,n,u,k in tokens if n]
    years=[x for x in nums if len(x)==4 and x.isdigit()and ('1700'<=x<='2200')]
    distinct=set(roots);missing=distinct-doc.terms.keys()
    unigrams=[r in doc.at for r in roots]
    listed=[x in doc.words for x in xs]
    flag=[r[:3] in doc.short for r in roots]
    unsupported=[x for x in nums if x not in doc.numeric]
    names=[r for r in proper if r not in doc.at]
    n=len(roots);size=len(tokens);letters=len(t)
    grams=trigrams(xs);plain=set(allw)
    big=list(zip(roots,roots[1:]))
    near=[x in doc.near for x in big]
    local=Counter();mass=Counter();ordered=0;last=-1;atstart=0;total=0.
    rarity=[1./(1.+doc.terms[r])for r in roots]
    for r,w in zip(roots,rarity):
        occur=doc.at.get(r,())
        hit=False;pk=-1;total+=w
        for index,pos in occur[:48]:
            if not hit and pos>last:ordered+=1;last=pos;hit=True
            if index!=pk:
                if index<2:atstart+=1
                local[index]+=1;mass[index]+=w
                pk=index
    loc=local.most_common(2)
    top1=loc[0][1]if loc else 0;top2=loc[1][1]if len(loc)>1 else 0
    typed=[(x,y)for x,y in big if x[0].isdigit()or y[0].isdigit()]
    length=[len(x)for x in allw]
    feat=[
        LOG(letters),LOG(size),LOG(n),LOG(len(distinct)),div(n,size),div(len(distinct),n),
        div(letters,doc.len),div(size,doc.total),div(sum(length),size),max(length,default=0),
        frac(unigrams),frac(listed),frac(flag),div(len(grams&doc.grams),len(grams)),
        div(len(missing),len(distinct)),LOG(len(missing)),div(runmax(unigrams),n),
        div(runmax(not x for x in unigrams),n),div(ordered,n),frac(rarity),
        div(top1,n),div(top1-top2,n),div(len(local),doc.n),div(atstart,n),
        max(mass.values(),default=0.)/(total or 1.),frac(near),div(runmax(near),n),
        div(sum(x in doc.before for x in big),len(big)),
        div(sum((y,x) in doc.near and (x,y)not in doc.near for x,y in big),len(big)),
        LOG(len(nums)),LOG(len(unsupported)),div(len(unsupported),len(nums)),
        LOG(len(proper)),LOG(len(names)),div(len(names),len(proper)),
        LOG(len(years)),sum(x not in doc.numeric for x in years),LOG(len(set(nums)-doc.numeric)),
        div(sum(x not in doc.neighbors for x in typed),len(typed)),
        float(not missing and bool(n)),float(bool(unsupported)and bool(doc.numeric)),
        div(sum(x in doc.words for x in allw),size),div(sum(doc.terms[r]==1 for r in roots),n),
        float(bool(plain&c.POL)),float(bool(plain&c.BOUND)),float(bool(plain&c.TIME)),
        float(bool((plain&c.POL)-doc.words)),float(bool((plain&c.BOUND)-doc.words)),
        float(bool((plain&c.TIME)-doc.words)),div(len(plain),size),LOG(t.count(',')),LOG(t.count(':')),
        LOG(t.count('-')+t.count('—')),LOG(t.count('«')+t.count('"')),LOG(t.count('%')),
        float('?' in t),float('\n'in t),float(t.rstrip().endswith('.')),
        float(t[0].isupper()),float(t[0].isdigit()),float(t[-1].isdigit()),
        LOG(doc.total),LOG(len(doc.numeric)),LOG(doc.n),LOG(len(doc.terms)),
        LOG(sum(len(x)>9 for x in xs)),div(sum(not x.isascii()for x in xs),n),div(len(set(nums)),size),
        LOG(sum(i>0 and u for i,(x,r,b,u,k)in enumerate(tokens))),LOG(len(typed))]
    return feat
USE=(0,1,5,10,11,13,14,15,16,17,18,19,20,21,24,25,27,28,29,30,31,32,33,34,36,38,40,41,43,44,46,47,50,51,58,59)
REGION=(10,11,13,14,15,17,18,19,20,24,25,27,30,31,33,36,38,40,43,44,46,47)
def encode(a,d):
    if not a.strip()or not d.strip()or len(a)>2500 or len(d)>24000:return
    pos=c.units(a,16)
    if not pos:return
    target=Doc(d)
    parts=[features(a[l:r+1],target)for l,r in pos]
    whole=parts[0][:]if len(pos)==1 else features(a,target)
    size=pos[-1][1]-pos[0][0]+1
    vec=whole+[LOG(len(parts)),LOG(a.count('.')),float(a.strip().casefold()in d.casefold())]
    for k in USE:
        q=[x[k]for x in parts]
        vec.extend((min(q),frac(q),max(q)))
    return vec,pos,parts
def regions(inputs):
    _,pos,f=inputs
    n=len(pos);size=pos[-1][1]-pos[0][0]+1
    if n==1:
        yield pos[0],[1.]* (14+4*len(REGION)),0,0
        return
    table=[[item[k]for item in f]for k in REGION]
    totals=[sum(row)for row in table]
    for i,(l,_)in enumerate(pos):
        for j in range(i,n):
            r=pos[j][1]
            nt=j+1-i;b=r-l+1
            row=[float(nt==n),float(i==0),float(j==n-1),float(i==j),i/n,(j+1)/n,nt/n,
                 (l-pos[0][0])/size,(pos[-1][1]-r)/size,b/size,LOG(b),LOG(nt),f[i][58],f[j][57]]
            for v,t in zip(table,totals):
                x=v[i:j+1];s=sum(x);m=s/nt
                row.extend((min(x),m,max(x),m-(t-s)/(n-nt)if nt<n else 0.))
            yield (l,r),row,i,j
def linear(params,x):
    means,scales,beta,bias=params
    delta=math.fsum(t*max(-5.,min(5.,(z-u)/s))for t,z,u,s in zip(beta,x,means,scales))
    return 1./(1.+math.exp(-max(-60.,min(60.,delta+bias))))
def forest(trees,x):
    p=0.
    for tr in trees:
        node=0
        while len(tr[node])>1:
            k,b,left,right=tr[node]
            node=left if x[k]<=b else right
        p+=tr[node][0]
    return p/len(trees)
def scores(features,w):
    x=features[0]
    p=[linear(w['R'],x),forest(w['E'],x),forest(w['P'],x)]
    p.append(sum(p)/3.)
    rank=[]
    for (l,r),row,i,j in regions(features):
        rank.append((l,r,i,j,tuple(math.fsum(a*b for a,b in zip(vec,row))for vec in w['rank'])))
    return p,rank
def iou(l,r,x):
    u=min(r,x['end'])-max(l,x['start'])+1
    return u/(r-l+1+x['end']-x['start']+1-u)if u>0 else 0.
def locate(features,rank,source,w,mode,h):
    if mode==2 and source:return
    def order(item):
        l,r,i,j,score=item
        bonus=w*max((iou(l,r,e)for e in source),default=0.)if mode==1 else 0.
        return score[h]+bonus,l-r,-l
    l,r,i,j,v=max(rank,key=order)
    overlap=lambda e:min(r,e['end'])-max(l,e['start'])+1
    best=max(source,key=overlap,default=None)
    if best and overlap(best)>0:kind=best['type']
    else:
        group=features[2][i:j+1]
        kind=next((name for k,name in [(30,'number'),(33,'entity'),(46,'contradiction')]if any(x[k]>0 for x in group)),'unsupported_addition')
    return l,r,kind
def predict(probs,point,source,prop):
    j,base,w,mode,t,h=point
    risk=(1.-w)*probs[j]+w*int(bool(source))
    if risk<t:return []
    if prop is None:return source
    l,r,typ=prop
    return [dict(start=l,end=r,type=typ,risk=round(risk,7),confidence=round(risk,7))]
def decode(features,weights,point,anchors):
    probs,rank=scores(features,weights)
    j,base,w,mode,t,h=point
    source=anchors[base]if base!='N'else []
    return predict(probs,point,source,locate(features,rank,source,w,mode,h))
