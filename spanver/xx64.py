"""XX. Inference for one document and answer, without training dependencies."""
from .evidence34 import _once66
import math,re
from operator import mul as _mul66
from . import xp64 as xp
from .entry63 import _lib_ground as ground
xm=xp.xm
RIDGE=(.8,4.)
BROAD=(-1.,0.,1.)
UTILITY=((.15,.15),(1.,.30),(2.,.50))
PENALTY=(0.,.15,.35,.60)
BONUS=(0.,.045,.12)
CONTROLS=((12,.70,1),(15,.69,0),(12,.70,3))
_PUNCT=re.compile(r'[,;:—–](?:["»)]*)$')
def _average(seq):
    return math.fsum(seq)/len(seq) if seq else 0.
def _support(doc):
    cache={}
    words=[ground._norm(m.group(),cache) for m in ground._TOK.finditer(doc)]
    exact=set()
    stems={}
    prefixes=set()
    adjacent=set()
    skip=set()
    prev=[]
    for raw,key,*_ in words:
        exact.add(raw)
        stems[key]=stems.get(key,0)+1
        if len(key)>=4:prefixes.add(key[:4])
        if prev:adjacent.add((prev[-1],key))
        skip.update((earlier,key) for earlier in prev)
        prev.append(key)
        if len(prev)>6:prev.pop(0)
    return exact,stems,prefixes,adjacent,skip
def contrasts(words,document):
    """Symmetric context only. No end markers, punctuation classes or absolute coordinates."""
    exact,stems,prefixes,adjacent,skip=document
    n=len(words)
    repeats={}
    for _,root,*_ in words:repeats[root]=repeats.get(root,0)+1
    values=[]
    for i,(form,key,_,content,number,_) in enumerate(words):
        count=stems.get(key,0)
        new=float(not count)
        part=float(len(key)>=4 and key[:4] not in prefixes)
        exact_miss=float(form not in exact)
        edges=[];links=[];important=[]
        for j in range(max(0,i-3),min(n,i+4)):
            if i==j:continue
            pair=(words[min(i,j)][1],words[max(i,j)][1])
            m=float(pair not in skip)
            if abs(i-j)==1:edges.append(float(pair not in adjacent))
            links.append(m)
            if words[j][3]:important.append(m)
        near=_average(edges);window=_average(links)
        one=1./(1.+count)
        values.append((new,exact_miss,part,one,new*content,new*number,near,window,
                  _average(important),content*one,content*near,content*window,float(content),float(number),
                  min(1.,len(form)*.1),1./repeats[key],new*min(1.,len(form)*.1),float(count==1)))
    cols=(0,1,2,3,4,6,7,8)
    prefix=[[0.]*len(cols)]
    for row in values:prefix.append([prefix[-1][k]+row[j] for k,j in enumerate(cols)])
    result=[]
    for i,row in enumerate(values):
        f=list(row)
        for r in (1,3,7):
            x=max(i-r,0);y=min(i+r+1,n)
            f.extend((v-u)/(y-x) for u,v in zip(prefix[x],prefix[y]))
        result.append(tuple(f))
    return result
def _layout(a,b):
    loc=b['coords'];n=len(loc)
    strength={0:1.,n:1.}
    for _,y,*_ in b['bounds']:strength[y]=1.
    for i in range(1,n):
        if i in strength:continue
        text=a[loc[i-1][0]:loc[i-1][1]+1]
        nextword=a[loc[i][0]:loc[i][1]+1]
        if _PUNCT.search(text) or nextword in ('—','–','•','-'):strength[i]=.6
    points={0,n}
    points.update((n*j+1)//d for j,d in ((1,3),(1,2),(2,3)))
    candidates=set(strength)-points
    while len(points)<11 and candidates:
        i=max(candidates,key=lambda z:(strength[z],min(abs(z-k) for k in points),-z))
        points.add(i);candidates.remove(i)
    points=sorted(points)
    intervals=[]
    for j,x in enumerate(points):
        for y in points[j+1:]:
            intervals.append((x,y,loc[x][0],loc[y-1][1]))
    assert 1<=len(intervals)<=55
    start=loc[0][0]
    width=loc[-1][1]+1-start
    base=[]
    for x,y,l,h in intervals:
        w=(y-x)/n;v=(h+1-l)/width
        left=strength.get(x,0.);right=strength.get(y,0.)
        whole=x==0 and y==n
        base.append((float(whole),float(x==0),float(y==n),w,v,math.sqrt(w),w*w,
                    math.log1p(y-x)/5.,v-w,x/n,(n-y)/n,left,right,left*right,
                    float(w>=.5),float(w>=.75),min(1.,(y-x)/10.),float(y-x<=3),
                    float(whole)*math.log1p(n)/5.,float(x==0 or y==n)))
    return intervals,base
def record(a,pair,doc):
    b,words=pair
    intervals,base=_layout(a,b)
    return (b['coords'],contrasts(words,doc),intervals,base)
@_once66
def prep64(doc,answer):
    blocks,op=xm.prep64(doc,answer)
    support=_support(xm.clean_document(doc))
    return blocks,op,[record(answer,pair,support) for pair,e in blocks]
def _summaries(trace,intervals):
    n=len(trace)
    total=math.fsum(trace)
    out=[]
    for x,y,l,h in intervals:
        inside=trace[x:y]
        s=math.fsum(inside)
        local=s/len(inside)
        other=(total-s)/(n-len(inside)) if n>len(inside) else local
        prev=trace[max(0,x-3):x];after=trace[y:y+3]
        jump_l=_average(inside[:3])-_average(prev) if prev else 0.
        jump_r=_average(inside[-3:])-_average(after) if after else 0.
        out.append((local,other,local-other,s/n,min(inside),max(inside),jump_l,jump_r,
                    min(jump_l,jump_r),max(jump_l,jump_r),local*math.sqrt(len(inside)/n)))
    return out
def design(rec,rank):
    loc,x,intervals,shapes=rec
    scores=[math.fsum(w*t for w,t in zip(rank,row,strict=True)) for row in x]
    mean=_average(scores)
    z=[max(-6.,min(6.,t-mean)) for t in scores]
    evidence=_summaries(z,intervals)
    plain=_summaries([.6*r[0]+.4*r[7] for r in x],intervals)
    return [geometry+vec+basic for geometry,vec,basic in zip(shapes,evidence,plain,strict=True)]
def _dot(row,head):
    mu,scale,w=head
    return math.fsum(max(-3.,min(3.,(v-u)*s))*c for v,u,s,c in zip(row,mu,scale,w,strict=True))
@_once66
def logits(rec,rank,head):
    base=math.log(max(1,len(rec[2])-1))
    return [_dot(x,head)-(0. if x[0] else base) for x in design(rec,rank)]
def _control(sample,model):
    gates=xm.gate64(sample,model)
    off,on=xp._actions(sample,model,xp._eval(sample[2],model['forest']['W']))
    return tuple((on[k] if gates[g]>=u else off,gates[g]>=u) for g,u,k in CONTROLS)
def _options(state,rec,control):
    ordered=[];outputs=[];seen={}
    def add(z):
        if z not in seen:
            seen[z]=len(outputs);outputs.append(z)
        return seen[z]
    for raw,active in control:
        ordered.append((add(raw),))
    if not state[1][1] and not state[1][2] and any(active and len(raw)==1 for raw,active in control):
        alternatives=[]
        for _,_,l,h in rec[2]:
            z=tuple(xm.proof.agree(((l,h),),state[1],state[5],2))
            if len(z)==1 and z not in alternatives:alternatives.append(z)
        for i,(raw,active) in enumerate(control):
            if active and len(raw)==1:
                ordered[i]+=tuple(add(z) for z in alternatives if z!=raw)
    return tuple(ordered),tuple(outputs)
@_once66
def _risk_matrix(rec,spans):
    coords,_,latent,_=rec
    n=len(coords)
    out=[]
    for item in spans:
        if len(item)!=1:
            out.append(None);continue
        l,h=item[0]
        subset=[i for i,(x,y) in enumerate(coords) if l<=x<=h or l<=y<=h]
        a=subset[0] if subset else 0;b=a+len(subset)
        stats=[]
        for i,j,x,y in latent:
            overlap=max(0,min(y,h)-max(x,l)+1)
            matched=2*overlap>=max(y,h)-min(x,l)+1
            covered=2*overlap>=y-x+1
            dice=2.*max(0,min(j,b)-max(i,a))/(j-i+b-a)
            stats.append((int(matched),dice,int(covered)))
        out.append((tuple(zip(*stats)),(b-a)/n))
    return out
def _expected(scores,whole,bias,matrix):
    vals=[x+(bias if flag else 0.) for x,flag in zip(scores,whole)]
    peak=max(vals)
    weights=[math.exp(x-peak) for x in vals]
    den=math.fsum(weights)
    def one(item):
        if item is None:return (0.,0.,0.,0.)
        columns,length=item
        j,f,c=(math.fsum(map(_mul66,weights,col))/den for col in columns)
        return j,f,c,length
    return tuple(one(item) for item in matrix)
def _profile(answer,pair,events,rec,model,recipe=None):
    sample=xm.sample64(answer,pair,events,model)
    control=_control(sample,model)
    order,spans=_options(sample[0],rec,control)
    profile=(order,spans,{})
    if not any(len(t)>1 for t in order):return profile
    if recipe is not None and (recipe[1]<0 or len(order[recipe[0]])==1):return profile
    matrix=_risk_matrix(rec,spans)
    whole=[row[0] for row in rec[3]]
    for a in (range(2) if recipe is None else [recipe[1]]):
        rank,heads=model['locator'][a]
        design_rows=design(rec,rank)
        base=math.log(max(1,len(design_rows)-1))
        for m in (range(2) if recipe is None else [recipe[2]]):
            scores=[_dot(row,heads[m])-(0. if broad else base) for row,broad in zip(design_rows,whole)]
            for b in (range(3) if recipe is None else [recipe[3]]):
                profile[2][a,m,b]=_expected(scores,whole,BROAD[b],matrix)
    return profile
def generate64(answer,storage,model):
    blocks,op,records=storage
    profiles=[_profile(answer,pair,events,rec,model) for (pair,events),rec in zip(blocks,records,strict=True)]
    return profiles,op
def _decision(profile,recipe):
    order,spans,values=profile
    c,a,lam,b,u,p,d=recipe
    ids=order[c]
    pick=ids[0]
    if a<0 or len(ids)==1:return spans[pick]
    gains=values[a,lam,b]
    beta,eta=UTILITY[u]
    gamma=PENALTY[p]
    maximum=-math.inf
    for i in ids:
        j,t,h,w=gains[i]
        score=round(j+beta*t+eta*h-gamma*w+(BONUS[d] if i==ids[0] else 0.),12)
        if score>maximum:maximum=score;pick=i
    return spans[pick]
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((_decision(q,recipe) for q in profiles),()),op)
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,records=prep64(doc,answer)
    if op[0]=='clear':return ()
    terms=[]
    for (pair,events),rec in zip(blocks,records,strict=True):
        profile=_profile(answer,pair,events,rec,model,model['recipe'])
        terms.extend(_decision(profile,model['recipe']))
    return xm.sem_apply(tuple(terms),op)
