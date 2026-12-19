"""Word alignment across the passage. Refusals and positive assertions have different support."""
import re,math
import numpy as np
from .pivot_features import STOP,normal
from .cross23_cond import apply,probability
from .cross23_span import CUE,MARK
WORD=re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+')
DENIAL=re.compile(r'\b(?:нет|отсутству\w*|не\s+(?:привед\w*|найден\w*|содерж\w*|упом\w*|представ\w*|сказ\w*|указ\w*|рассмотр\w*|дан\w*|сообщ\w*|уточн\w*|говор\w*|раскры\w*)|невозмож\w*)\b',re.I)
TRANS=re.compile(r'\b(?:однако|зато|но|тем не менее|при этом|таким образом|поэтому|возможно|например|кроме того|также|можно предположить)\b',re.I)
def tokenize(text):
    return [(m.start(),m.end()-1,normal(m[0])) for m in WORD.finditer(text)]
def form(w):
    if w[:1].isdigit():return w
    return w[:4] if len(w)<=6 else w[:len(w)-3]
def describe(a,d):
    # Drop numeric retrieval headers. Only use words, their offsets and local support.
    d=re.sub(r'(?m)^##\s*\d+\s*$','',d)
    aa=tokenize(a) or [(0,0,'_')]
    dd=tokenize(d) or [(0,0,'?')]
    n=len(aa);m=len(dd)
    starts=np.array([x for x,y,w in aa]);ends=np.array([y for x,y,w in aa])
    def grams(w):return set(w[i:i+3] for i in range(max(1,len(w)-2)))
    vocab=set(w for _,_,w in dd);tri=set().union(*(grams(t) for t in vocab))
    positions={}
    for i,(_,_,s) in enumerate(dd):positions.setdefault(form(s),[]).append(i)
    facts=[];ix=[]
    for j,(l,h,s) in enumerate(aa):
        digit=s[:1].isdigit()
        content=(len(s)>2 and s not in STOP) or digit
        ids=positions.get(form(s),[])
        ix.append(ids)
        g=grams(s)
        facts.append([float(content),float(content and not ids),float(not ids),float(s not in vocab),
          len(g-tri)/len(g),float(digit and not ids),float(a[l:l+1].isupper() and not ids),len(s)/10,
          len(ids)/m,min(ids,default=0)/m, max(ids,default=0)/m, float(s in STOP),float(digit)])
    F=np.asarray(facts)
    # Longest exact contiguous run in the source and consistent offset in a local word window.
    def run(inc):
        result=[{} for _ in range(n)]
        for j in (range(n) if inc==1 else reversed(range(n))):
            prev=result[j-inc] if 0<=j-inc<n else {}
            result[j]={t:1+prev.get(t-inc,0) for t in ix[j]}
        return result
    left,right=run(1),run(-1)
    chain=[]
    for j in range(n):
        a1=max(left[j].values(),default=0);a2=max(right[j].values(),default=0)
        best=max((left[j][t]+right[j][t]-1 for t in ix[j]),default=0)
        hood=range(max(0,j-5),min(n,j+6))
        align=max((sum(any(abs(p-t-(i-j))<=2 for p in ix[i]) for i in hood) for t in ix[j]),default=0)
        chain.append([min(a1,8)/8,min(a2,8)/8,min(best,12)/12,align/len(hood),best>=3,best>=7])
    F=np.column_stack((F,chain))
    def avg(t):return t.mean(axis=0) if len(t) else np.zeros(F.shape[1])
    denial=DENIAL.search(a);continued=TRANS.search(a,denial.end()) if denial else None
    prev=[x.start() for x in re.finditer(r'[.!?;\n]',a)]
    cues=[x.start() for x in CUE.finditer(a)]
    trans=[x.start() for x in TRANS.finditer(a)]
    u=np.arange(n)
    def mean(lo,hi):
        lo=np.maximum(0,lo);hi=np.minimum(n,hi)
        return (prefix[hi]-prefix[lo])/np.maximum(1,hi-lo)[:,None]
    prefix=np.vstack((np.zeros(F.shape[1]),np.cumsum(F,axis=0)))
    small=mean(u-2,u+3);long=mean(u-6,u+7)
    prior=mean(u-7,u);post=mean(u+1,u+8)
    def before(z):return np.searchsorted(z,starts)
    sent=before(prev);bounds=np.r_[0,np.flatnonzero(np.diff(sent))+1,n]
    which=np.searchsorted(bounds,u,side='right')-1
    sentence=mean(bounds[which],bounds[which+1])
    markers=[len(a)/500,len(d)/1000,n/70,m/150,n/m,len(prev)/4,len(cues)/3,len(trans)/3,
             float(bool(denial)),float(bool(continued)),float(bool(denial) and len(prev)<2),
             float(bool(denial) and not continued and n<32),a.count('\n')/3,a.count(':')/2,
             len(MARK.findall(a))/3,float('?' in d),float('?' in a),float('«' in a),float('**' in a),
             float('например' in a.lower()),float(n<25),float(n>=65)]
    head=avg(F[:min(n,9)]);tail=avg(F[-min(n,9):]);overall=avg(F)
    content=F[F[:,0]>0]
    mark=np.array(markers)
    after=avg(F[starts>denial.end()]) if denial else np.zeros(F.shape[1])
    denialpart=(after-overall)*int(bool(denial))
    global_x=np.concatenate((mark,overall,avg(content),head,tail,tail-head,
       long.max(0),long.min(0),small.std(0),sentence.std(0),after,denialpart,
       overall*int(bool(denial)),overall*int(n<25),overall*int(n>=65)))
    offset=np.column_stack(((u+.5)/n,u<3,n-u<=3,sent==0,sent==sent[-1],before(cues)>0,
        before(trans)>0,bounds[which]==u,bounds[which+1]==u+1,
        (u-bounds[which])/np.maximum(1,bounds[which+1]-bounds[which]),(u+.5)/n>.5))
    local_x=np.column_stack((F,small,long,sentence,long-overall,sentence-overall,prior,post,
        post-prior,offset,np.tile(mark,(n,1))))
    return global_x,local_x,np.column_stack((starts,ends))

def predict(record,model):
    x,X,lr=record
    head=apply(x,model['head'])
    tree=probability(x,model['tree'])
    tokens=np.column_stack([apply(X,h) for h in model['words']])
    return [list(head),list(tree),tokens.tolist(),lr.tolist()]
