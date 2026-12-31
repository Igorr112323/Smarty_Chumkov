"""XGK. Sparse posterior of copy chains for two alignments of the same input."""
import math,itertools,re
from . import xgd64 as d
z=d.z;xm=d.xm;xx=d.xx
REG=48.
ALPHA=(.25,.50,1.)
MOVE=(-.05,-.025,0.,.025,.05)
CTRL=(1,2,2,0,2,1,1)
avg=xm._mean
def menu64():
    return [(-1,j,0,0,0,0) for j in range(5)]+list(itertools.product(range(3),range(3),
          range(5),range(3),range(5),range(2)))+[(p,h,-1,0,2,1) for p in range(3) for h in range(3)]
PART=re.compile(r'[а-я]+|[a-z]+|[0-9]+')
DECAY=tuple(.25*math.exp(-.5*u) for u in range(17))
def token(w,stem):
    v=max(PART.findall(w.lower().replace('ё','е')),key=len,default='')
    if v.isdigit():return v
    if len(v)<3:return ''
    return v[:max(4,len(v)-2)] if stem and len(v)>=5 else v

def _apply(p,x):
    return tuple(u/p for u in x)
def _norm(x):
    return _apply(math.fsum(x),x)
def _walk(left,right,delta,n):
    if delta>16:return ()
    result=[]
    for i,p in enumerate(left):
        for j,q in enumerate(right):
            u=q-p-delta
            if abs(u)<=16:
                result.append((i,j,DECAY[abs(u)]*n,1 if not u else 2 if q<p else 3 if u<0 else 4))
    return tuple(result)
def _go(msg,edges,n,invert=False):
    vals=[1.]*n
    if invert:
        for a,b,c,k in edges:vals[a]+=msg[b]*c
    else:
        for a,b,c,k in edges:vals[b]+=msg[a]*c
    return _norm(vals)
def align(idx,entries,n):
    if not idx:return [],[]
    edges=[_walk(entries[a],entries[b],b-a,min(n,512)) for a,b in zip(idx,idx[1:])]
    left=[_norm([1.]*len(entries[idx[0]]))]
    for edge,b in zip(edges,idx[1:],strict=True):
        left.append(_go(left[-1],edge,len(entries[b])))
    right=[_norm([1.]*len(entries[idx[-1]]))]
    for edge,a in zip(reversed(edges),reversed(idx[:-1]),strict=True):
        right.append(_go(right[-1],edge,len(entries[a]),True))
    right.reverse()
    confidence=[max(_norm([a*b for a,b in zip(x,y,strict=True)])) for x,y in zip(left,right,strict=True)]
    flows=[]
    for x,y,edge in zip(left[:-1],right[1:],edges,strict=True):
        z=[0.]*5
        for a,b,w,tag in edge:
            term=x[a]*y[b]*w
            z[tag]+=term
            z[0]+=term
        flows.append(_apply(1.+z[0],z))
    return confidence,flows

def surface(source,response,stem):
    index={}
    for i,w in enumerate(source):
        k=token(w,stem)
        if k:index.setdefault(k,[]).append(i)
    keys=[token(w,stem) for w in response]
    entries=[index.get(k,()) for k in keys]
    n=len(keys)
    assert n
    idx=[i for i,a in enumerate(entries) if 0<len(a)<=32]
    absent=[bool(k and not a) for k,a in zip(keys,entries,strict=True)]
    many=sum(len(a)>32 for a in entries)
    ambiguous=sum(len(entries[i])>1 for i in idx)
    conf,flows=align(idx,entries,len(source))
    L=[v[0] for v in flows]
    risk=[.5*y for y in absent]
    gap=[];fine=[]
    for a,b,q in zip(idx[:-1],idx[1:],flows,strict=True):
        for t in range(a+1,b):
            if absent[t]:
                risk[t]+=.5*q[1]
                gap.append(q[0]);fine.append(q[1])
    for j,i in enumerate(idx):
        risk[i]=1.-avg(L[max(0,j-1):j+1]) if L else .5
    local=[avg(risk[max(0,i-2):i+3]) for i in range(n)]
    combined=[avg([v[k] for v in flows]) for k in range(5)]
    out=(len(idx)/n,sum(absent)/n,ambiguous/n,many/n,avg(conf),min(conf,default=0.),
         *combined,min(L,default=0.),max(L,default=0.),avg([r<.25 for r in L]),
         math.fsum(gap)/n,math.fsum(fine)/n,max(fine,default=0.),avg(local),max(local),avg(risk),
         max(risk),avg([r>=.75 for r in risk]))
    assert len(out)==22 and all(-1.e-10<=a<=1.+1.e-10 for a in out)
    return out,tuple(risk)

def cues(doc,answer,blocks):
    src=xm.clean_document(doc).split()
    result=[]
    for pair,e in blocks:
        words=[answer[l:h+1] for l,h in pair[0]['coords']]
        result.append(tuple(surface(src,words,opt) for opt in (False,True)))
    return result
def inputs(observations,g):
    def build(t):
        seq=t[0];gap=g-.70
        return tuple(xm._round(s) for s in (*seq,seq[19]*gap,seq[6]*gap))
    a,b=observations
    x=build(a);y=build(b)
    return (x,y,x+y),(a[1],b[1])
def estimate(features,model):
    mu,scale,coeffs=model
    x=[max(-3.,min(3.,(a-b)*s/1048576.)) for a,b,s in zip(features,mu,scale,strict=True)]
    e,t,j=(math.fsum(a*b for a,b in zip(x,w,strict=True))/4096. for w in coeffs)
    mix=(e+t+j)/3.
    return tuple(min(.16,max(-.16,t/9.)) for t in (e,.5*(e+t),.5*(e+j),mix,min(mix,0.)))
def _variants(sample,pair,rec,on,model,vals):
    if not on:return ((),)*4
    order,spans=xx._options(sample[0],rec,((on,True),))
    if len(order[0])==1:return (on,)*4
    matrix=xx._risk_matrix(rec,spans)
    rank,heads=model['locator'][1]
    scores=xx.logits(rec,rank,heads[1])
    wide=[r[0] for r in rec[3]]
    def solve(logits):
        expect=xx._expected(logits,wide,-1.,matrix)
        return xx._decision((order,spans,{(1,1,0):expect}),(0,*z.XX_RECIPE[1:]))
    result=[solve(scores)]
    u,v=vals
    for k in range(3):
        t=(u if k==0 else v if k==1 else tuple(.5*(l+r) for l,r in zip(u,v,strict=True)))
        mid=avg(t)
        logits=[v+max(-1.5,min(1.5,3.*(avg(t[l:h])-mid))) for v,(l,h,*_) in zip(scores,rec[2],strict=True)]
        result.append(solve(logits))
    assert all(result)
    return result
def _choose(i,g,raw,code,head):
    previous,w,off,on,possible,ae=raw
    if i==0 or not possible:return g>=.70
    initial=previous>=.70
    sign=-1 if initial else 1
    key=z.vector(1,code,(),g,w)
    shift=z._offset(key,sign,head)
    p=1./(1.+math.exp(-z.mf.clip(math.log(13./27.)+9.*(g-.70),6.)))
    item=(initial,True,sign,(sign*(2.*p-.65),sign*(p-1.),0.,0.,0.),shift)
    if i==1:return d._take(initial,True,d._value(item,.25,w)[2],2,0)
    return z.choose(item,CTRL)
def _profile(a,pair,e,record,op,coding,observations,model):
    sample=xm.sample64(a,pair,e,model)
    raw=z.observed(sample,pair[0]['coords'],op,model)
    g,w,off,on,possible,ae=raw
    features,values=inputs(observations,g)
    shifts=tuple(estimate(x,h) for x,h in zip(features,model['aligner'],strict=True))
    options=_variants(sample,pair,record,on,model,values)
    v=options[0]
    head=model['xz'][1]
    xa,xd,xe=(_choose(k,g,raw,coding,head) for k in range(3))
    basic=(v if xa else off,v if xa else (), (v if xa else ae) if xd else (), v if xe else off,v if xe else ())
    return basic,raw,coding,head,shifts,options
def prep64(doc,answer):
    base=z.prep64(doc,answer)
    return base,z.code.evidence(doc,answer),cues(doc,answer,base[0])
def generate64(answer,storage,model):
    (blocks,op,records),code,obs=storage
    return [_profile(answer,pair,e,r,op,code,q,model) for (pair,e),r,q in zip(blocks,records,obs,strict=True)],op
def decide_one(profile,recipe):
    i,k,j,u,h,b=recipe
    controls,raw,code,head,shifts,options=profile
    if i<0:return controls[k]
    g=raw[0]+MOVE[h]+(0. if j<0 else ALPHA[u]*shifts[k][j])
    if not _choose(i,g,raw,code,head):return ()
    if i==1 and raw[0]<.70:return raw[-1]
    return options[k+1 if b else 0]
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    profiles,op=generate64(answer,prep64(doc,answer),model)
    return decide64(profiles,op,model['recipe'])
