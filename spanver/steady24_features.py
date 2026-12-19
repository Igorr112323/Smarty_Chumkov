"""Contrastive features and lightweight prediction. Source headers and query are excluded."""
import numpy as np
import re
from .pivot_features import terms
from .cross23_align import DENIAL,TRANS,describe
from .support_windows import _HEADER
from .pivot_features import STOP
WORD=re.compile(r'\w+')
def average(f,l,h):
    z=np.vstack((np.zeros((1,f.shape[1])),np.cumsum(f,0)))
    return (z[h]-z[l])/np.maximum(1,h-l)[:,None]
def text_features(a,d,rec):
    d=_HEADER.sub(' ',d)
    offsets,F,D=rec
    # Quantize before deriving features identically in training and production.
    F=F.astype('f2').astype(float);D=D.astype('f2').astype(float)
    m=np.arange(len(F));n=max(1,len(a));b=offsets[:,0]
    marks=[x.start() for x in re.finditer(r'[.!?;\n]',a)]
    clauses=[x.start() for x in re.finditer(r'[,;:.!?\n]',a)]
    def pooled(points):
        i=np.searchsorted(points,b)
        lo=np.r_[0,np.flatnonzero(np.diff(i))+1,len(b)]
        j=np.searchsorted(lo,m,side='right')-1
        return average(F,lo[j],lo[j+1])
    avg=F.mean(0)
    local=average(F,np.maximum(0,m-4),np.minimum(len(F),m+5))
    sent=pooled(marks);clause=pooled(clauses)
    t=terms(a);s=set(terms(d))
    starts=DENIAL.search(a);rest=starts and TRANS.search(a,starts.end())
    new=[u for u in t if u not in s]
    fraction=len(new)/max(1,len(t))
    at=[float(len(a)/400),len(d)/800,len(t)/60,len(s)/120,len(marks)/5,len(clauses)/9,
        float(bool(starts)),float(bool(rest)),float(bool(starts and not rest)),fraction,len(new)/20,
        float(len(t)<15),float('?' in a),float('?' in d),float('.' not in a),a.count('\n')/5]
    shape=np.array(at)
    position=np.column_stack((b/n,1-b/n,m==0,m==len(b)-1,np.searchsorted(marks,b)==0,
            np.searchsorted(marks,b)==len(marks),m<4,m>=len(b)-4))
    contrasts=np.column_stack((F,local,local-avg,clause,clause-avg,sent,sent-avg,position,np.tile(shape,(len(b),1))))
    global_x=np.concatenate([shape,avg,F.std(0),F.min(0),F.max(0),local.min(0),local.max(0),sent.std(0),
        clause.std(0),local[0]-local[-1],D[-3:],avg*int(bool(starts)),avg*fraction])
    lexical=describe(a,d)[0]
    return [global_x,lexical,D[:-3]],contrasts,offsets
def predict(X,model):
    mean,scale,w,b=model
    x=np.clip((X-np.asarray(mean))/scale,-4.,4.)
    net=x@np.array(w)+b
    return 1/(1+np.exp(-np.clip(net,-22.,22.)))
def estimate(profile,model):
    x,y,lr=profile
    doc=np.concatenate(x)
    p=predict(doc,model['semantic'])
    linear=predict(np.concatenate(x[:2]),model['summary'])
    words=predict(y,model['words'])
    return [p.tolist(),linear.tolist(),words.round(6).tolist(),lr.tolist()]
