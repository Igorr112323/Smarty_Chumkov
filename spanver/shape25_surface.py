"""Estimate the chance of a hit for answer-relative windows. No row or source identity."""
import re,math
from collections import Counter
import numpy as np
from .cross23_align import DENIAL,TRANS,form
from .pivot_features import terms
from .steady24_coverage import topics
from .support_windows import _HEADER
from .claim_policy import overlap
from .steady24_features import text_features
from .cross23_cond import probability

def windows(a):
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)] or [(0,len(a)-1)]
    n=len(a);out=[]
    for frac,count in [(.5,11),(.67,5),(.82,3),(1.,1)]:
        width=math.ceil(n*frac)
        spans=[]
        j=0
        for l,_ in words:
            while j<len(words) and words[j][1]+1-l<width:j+=1
            if j<len(words):spans.append((l,words[j][1]))
        for pos in np.linspace(0,n-width,count):
            out.append(min(spans,key=lambda s:abs(s[0]-pos)+.24*(s[1]+1-s[0]-width),default=(0,n-1)))
    out[-1]=(0,n-1)
    return out

def structure(a,d):
    def split(t):return [s.strip() for s in re.split(r'[.?!;\n]+',t) if len(s.strip())>=8] or [t]
    sentences=split(d);pieces=split(a)
    src=[terms(s) for s in sentences];vocab=Counter(t for s in src for t in s)
    pairs=set((x,y) for s in src for x,y in zip(s,s[1:]))
    near=set((x,y) for s in src for i,x in enumerate(s) for y in s[i+1:i+6])
    groups=[set(s) for s in src];allwords=set(vocab)
    def embedding(line):
        w=terms(line)
        words=set(w)
        total=max(1,len(words))
        joint=words&allwords
        scores=[len(g&words)/total for g in groups]
        at=int(np.argmax(scores));best=scores[at]
        frequent=[t for t in words if vocab[t]>1]
        ngrams=list(zip(w,w[1:]))
        names=re.findall(r'\b[А-ЯЁA-Z][\w-]{2,}|\d+',line)
        odd=sum(form(t.lower()) not in d.lower() for t in names)
        return np.array([len(w)/30,len(words)/max(1,len(w)),len(joint)/total,len(frequent)/total,
                sum(t in pairs for t in ngrams)/max(1,len(ngrams)),sum(t in near for t in ngrams)/max(1,len(ngrams)),
                best,at/len(groups),np.mean(scores),np.std(scores),len(joint)/total-best,
                len(groups[at]-words)/max(1,len(groups[at])),len(names)/10,odd/max(1,len(names)),
                float(DENIAL.search(line) is not None),float(TRANS.search(line) is not None)])
    F=np.vstack([embedding(s) for s in pieces])
    pos=np.flatnonzero(F[:,2]<.5)
    show=[len(a)/300,len(d)/1200,len(a)/max(1,len(d)),len(pieces)/6,len(sentences)/10,
          len(pos)/len(F),int(not len(pos)),np.ptp(F[:,7]),np.mean(np.diff(F[:,7])<0) if len(F)>1 else 0]
    for t in [a,d]:
        show.extend([t.count(u)/5 for u in ('\n','*','—',':','«','(',';','%','?')])
    return np.r_[show,embedding(a),F[0],F[-1],F[-1]-F[0],F.mean(0),F.std(0),F.min(0),F.max(0),
                 embedding(a[:len(a)//2]),embedding(a[len(a)//2:])]
def features(a,d,rec):
    d=_HEADER.sub(' ',d)
    (context,lexical,dense),_,_=text_features(a,d,rec)
    shape=structure(a,d)
    return [np.r_[shape,topics(a,d)],lexical,context,dense]
def kernel_input(xs,model):
    z=[]
    for x,(mu,std) in zip(xs,model['scales'],strict=True):
        s=np.clip((x-np.asarray(mu))/np.asarray(std),-3,3)
        z.append(s/math.sqrt(len(mu)*len(xs)))
    return np.concatenate(z,axis=-1)
def predict(xs,model):
    x=kernel_input(xs,model)
    b=np.asarray(model['coef'])
    lin=np.asarray(model['mean'])+x@b
    tree=probability(np.concatenate(xs[:3]),model['forest'])
    return np.clip(.36*lin+.64*np.asarray(tree),.01,.99).tolist()
