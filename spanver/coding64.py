"""Predictive code lengths for the current source and answer only. No fitted tables."""
import math,re
from collections import Counter
from .xm64 import clean_document

_TOKENS=re.compile(r'[a-zа-я\d]+')
_ALPHABET=59
_PREFIX=b'\0'*9
_WIDTH=16

def words(text):
    return [w.encode('cp1251') for w in _TOKENS.findall(text.lower().replace('ё','е')) if w.isalpha()]

def texts(wordlist):
    order=wordlist[::2]+wordlist[1::2] if len(wordlist)>=4 else wordlist[::-1]
    return b' '.join(wordlist),b' '.join(order)

def _counts(raw,h):
    seq=_PREFIX[:h]+raw
    n=len(raw)
    return (Counter(seq[i:i+h] for i in range(n)),Counter(seq[i:i+h+1] for i in range(n)))

def _avg(xs):
    return math.fsum(xs)/len(xs) if xs else 0.

def _deviation(values):
    m=_avg(values)
    return math.sqrt(max(0.,_avg([v*v for v in values])-m*m))

def _transfer(pair,tgt):
    src,other=pair
    n=len(tgt)
    raw=_PREFIX+tgt
    log=math.log2
    # The permutation preserves exactly the same unigram model.
    total=len(src)+.5*_ALPHABET
    zero=Counter(src)
    prob={symbol:(zero.get(symbol,0)+.5)/total for symbol in set(tgt)}
    p=[prob[k] for k in tgt]
    p0=p
    q=p
    initial=-_avg([log(v) for v in p])
    means=[initial]
    shift=[];dev=[]
    for h,nk in ((2,6.),(5,3.),(9,1.5)):
        a,b=_counts(src,h)
        c,d=_counts(other,h)
        parent=p;parent2=q
        p=[];q=[];delta=[];length=[]
        for i in range(n):
            unit=raw[9+i-h:10+i]
            context=unit[:-1]
            x=(b.get(unit,0)+nk*parent[i])/(a.get(context,0)+nk)
            y=(d.get(unit,0)+nk*parent2[i])/(c.get(context,0)+nk)
            px=log(x)
            p.append(x);q.append(y)
            delta.append(px-log(y))
            length.append(-px)
        means.append(_avg(length))
        shift.append(_avg(delta))
        dev.append(_deviation(delta))
    gain=[log(x/y) for x,y in zip(p,p0)]
    summary=(*means,*shift,*dev,_deviation(gain),_deviation(length),
             sum(v>0. for v in delta)/n,sum(v<0. for v in delta)/n,
             _avg([abs(x) for x in delta]),sum(x>1. for x in gain)/n)
    assert len(summary)==_WIDTH
    return summary,length

def _self(raw):
    history=[({},{}) for _ in range(3)]
    count={}
    s=_PREFIX+raw
    log=math.log2
    lengths=[[],[],[],[]]
    for i,symbol in enumerate(raw):
        seen=count.get(symbol,0)
        p=(seen+.5)/(i+.5*_ALPHABET)
        count[symbol]=seen+1
        lengths[0].append(-log(p))
        for j,(h,nk) in enumerate(((2,6.),(5,3.),(9,1.5))):
            prefix,exact=history[j]
            key=s[9+i-h:10+i]
            context=key[:-1]
            den=prefix.get(context,0)
            found=exact.get(key,0)
            p=(found+nk*p)/(den+nk)
            lengths[j+1].append(-log(p))
            prefix[context]=den+1
            exact[key]=found+1
    return tuple(map(_avg,lengths)),lengths[3]

def evidence(doc,answer,full=True):
    """Two nested views, both composed of statistics of a single request."""
    source=texts(words(clean_document(doc)))
    reply=texts(words(answer))
    if not source[0] or not reply[0]:
        return (0.,)*_WIDTH,(0.,)*24 if full else ()
    direct,real=_transfer(source,reply[0])
    if not full:return direct,()
    reverse,_=_transfer(reply,source[0])
    own,sequential=_self(reply[0])
    diff=[x-y for x,y in zip(sequential,real)]
    extra=(*reverse[:10],reverse[12],reverse[13],*own,
           direct[3]-reverse[3],direct[6]-reverse[6],direct[9]-reverse[9],
           _avg(diff),_deviation(diff),sum(x>0. for x in diff)/len(diff),
           _avg([max(0.,x) for x in diff]),_avg([max(0.,-x) for x in diff]))
    assert len(extra)==24
    return direct,extra
