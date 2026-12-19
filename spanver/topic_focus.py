"""Infer likely topic reuse from the answer itself, and measure support for new content."""
from collections import Counter,defaultdict
import math,re
import numpy as np
from .support_windows import _WORD,_HEADER,_norm
from .module import STOPWORDS

def lexical(t):
    return [_norm(w.casefold().replace('ё','е')) for w in _WORD.findall(t)]

def token_matrix(a,d):
    docs=[lexical(t) for t in re.split(r'[.!?;\n]+',_HEADER.sub('',d)) if t.strip()]
    idx=defaultdict(set)
    freq=Counter()
    adjacency=set()
    for j,part in enumerate(docs):
        for w in part:
            idx[w].add(j)
            freq[w]+=1
        adjacency.update(zip(part,part[1:]))
    words=list(_WORD.finditer(a))
    seq=lexical(a)
    n=len(seq)
    ac=Counter(seq)
    result=[]
    for j,(m,k) in enumerate(zip(words,seq)):
        prev=seq[j-1] if j else ''
        after=seq[j+1] if j+1<n else ''
        token=m.group()
        result.append([j/max(n,1),math.log1p(j),math.log(n-j),int(j==0),int(j==n-1),
            len(token),int(token[0].isupper()),int(token[0].isdigit()),int(token.casefold() in STOPWORDS),
            int(prev in STOPWORDS),int(after in STOPWORDS),int(k in freq),math.log1p(freq[k]),
            math.log1p(len(idx[k])),len(idx[k])/max(1,len(docs)),ac[k],len(seq),math.log1p(len(d)),
            int((prev,k) in adjacency),int((k,after) in adjacency),int(prev in freq),int(after in freq),
            int(m.start()>0 and a[m.start()-1] in '«"('),int('\n' in a[:m.start()]),
            int(any(u in a[:m.start()] for u in '.!?')),int(',' in a[:m.start()]),
            int(m.end()<len(a) and a[m.end()] in ':,?;'),int(j<5 and token[0].isupper())])
    return seq,np.asarray(result,dtype=float).reshape(-1,28),[idx[w] for w in seq]

def aggregate(f,prob):
    seq,x,post=f
    if not len(seq):
        return np.zeros(34)
    weights=(1.-.8*x[:,8])
    intro=prob*weights
    detail=(1.-prob)*weights
    n=max([max(s,default=0) for s in post]+[0])+1
    votes=np.zeros((2,n))
    for items,l,r in zip(post,intro,detail):
        for j in items:
            votes[0,j]+=l
            votes[1,j]+=r
    votes/=np.array([[intro.sum()+1e-6],[detail.sum()+1e-6]])
    peak=np.argmax(votes,axis=1)
    out=[]
    for mass in (intro,detail):
        total=mass.sum()+1e-6
        out.extend([total,*[mass@x[:,i]/total for i in (0,5,6,7,11,12,13,15,18,19,24)],
                    mass@(1.-x[:,11]),mass@((1.-x[:,11])*x[:,5])])
    out.extend([votes[0,peak[0]],votes[1,peak[0]],votes[1,peak[1]],votes[0,peak[1]],
                np.max(votes[0]+votes[1]),float(peak[0]==peak[1])])
    return np.asarray(out)
