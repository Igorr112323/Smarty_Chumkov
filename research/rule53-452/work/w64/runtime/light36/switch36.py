"""Exact k=1 evidence for a single request. No input-dependent state escapes its call."""
import math,re
from collections import Counter,defaultdict
from operator import itemgetter,mul,gt,lt
from itertools import count,repeat
from codecs import utf_16_le_encode
_series36=re.compile(rb'(?=(?=(.{9}))(.{4}(?=(.{5}))(.{3}(?=(.{2}))(.{3}))))',re.S)
_prefix36=itemgetter(slice(None,-1))
_words33=re.compile(r'[a-zа-я\d]+')
def _texts33(text):
    words=[q for q in _words33.findall(text.lower().replace('ё','е')) if q.isalpha()]
    order=words[::2]+words[1::2] if len(words)>=4 else words[::-1]
    return tuple(utf_16_le_encode(' '.join(v))[0][::2] for v in (words,order))
def _mean33(xs):
    return math.fsum(xs)/len(xs) if xs else 0.
def _dev33(x):
    m=_mean33(x)
    return math.sqrt(max(0.,math.fsum(map(mul,x,x))/len(x)-m*m))
def _grams33(raw):
    if not raw:return [((),{}, {})]*3
    data=_series36.findall(b'\0'*9+raw)
    return [(tags,Counter(prefix),Counter(tags))for i in (4,2,0)
        for tags,prefix in ((tuple(map(itemgetter(i+1),data)),map(itemgetter(i),data)),)]
def _transfer33(src,tgt,grams,reverse):
    raw=src[0]
    n=len(tgt)
    log=math.log2
    denom=len(raw)+.5*59
    counts=Counter(raw)
    prob={u:(counts.get(u,0)+.5)/denom for u in set(tgt)}
    initial={u:log(x) for u,x in prob.items()}
    means=[-_mean33(list(map(initial.__getitem__,tgt)))]
    shift=[]
    dev=[]
    width=1
    prev={bytes((u,)):(x,x) for u,x in prob.items()}
    for i,nk in enumerate((6.,3.,1.5)):
        _,a,b=grams[raw][i]
        _,c,d=grams[src[1]][i]
        keys,_,units=grams[tgt][i]
        table={}
        absent={}
        for unit in units:
            context=unit[:-1]
            old=prev[unit[-width:]]
            l=a.get(context,0)
            r=c.get(context,0)
            if not l and not r:
                known=absent.get(old)
                if known is not None:
                    table[unit]=known
                    continue
            x=(b.get(unit,0)+nk*old[0])/(l+nk)
            y=(d.get(unit,0)+nk*old[1])/(r+nk)
            px=log(x)
            table[unit]=(x,y,px-log(y),-px)
            if not l and not r:absent[old]=table[unit]
        rows=list(map(table.__getitem__,keys))
        delta=list(map(itemgetter(2),rows))
        length=list(map(itemgetter(3),rows))
        means.append(_mean33(length))
        shift.append(_mean33(delta))
        dev.append(_dev33(delta))
        width=(3,6,10)[i]
        prev=table
    signs=sum(map(gt,delta,repeat(0.)))/n,sum(map(lt,delta,repeat(0.)))/n
    if reverse:return (*means,*shift,*dev,*signs)
    factors={k:log(v[0]/prob[k[-1]]) for k,v in table.items()}
    gain=list(map(factors.__getitem__,keys))
    return (*means,*shift,*dev,_dev33(gain),_dev33(length),*signs,
            _mean33(list(map(abs,delta))),sum(map(gt,gain,repeat(1.)))/n),length
def _previous36(seq):return map(next,map(defaultdict(count).__getitem__,seq))
def _self33(raw,gm):
    log=math.log2
    p=[(v+.5)/(i+.5*59)for i,v in enumerate(_previous36(raw))]
    means=[-_mean33(list(map(log,p)))]
    for (keys,_,_),nk in zip(gm,(6.,3.,1.5)):
        den=_previous36(map(_prefix36,keys))
        num=_previous36(keys)
        p=[(c+nk*x)/(d+nk)for c,x,d in zip(num,p,den)]
        means.append(-math.fsum(map(log,p))/len(p))
    return means,[-log(x)for x in p]
def evidence33(doc,answer,clean_document):
    source=_texts33(clean_document(doc))
    reply=_texts33(answer)
    if not source[0] or not reply[0]:return (0.,)*16,(0.,)*24
    grams={t:_grams33(t) for t in dict.fromkeys(source+reply)}
    direct,real=_transfer33(source,reply[0],grams,False)
    reverse=_transfer33(reply,source[0],grams,True)
    own,sequential=_self33(reply[0],grams[reply[0]])
    diff=[x-y for x,y in zip(sequential,real)]
    extra=(*reverse,*own,direct[3]-reverse[3],direct[6]-reverse[6],direct[9]-reverse[9],
           _mean33(diff),_dev33(diff),sum(map(gt,diff,repeat(0.)))/len(diff),
           _mean33(list(map(max,repeat(0.,len(diff)),diff))),_mean33([max(0.,-x)for x in diff]))
    return direct,extra
def _clip33(x,limit):return max(-limit,min(limit,x))
def vector33(coding,g,w):
    first,extra=coding
    link=(first[3],first[6],first[12]-first[13],extra[11],extra[19],extra[21])
    m=_clip33(5.*(g-.70),1.)
    vals=[*first,*extra]
    vals.extend(m*x for x in link)
    vals.extend((w-.5)*x for x in link)
    return tuple(round(v*4096.) for v in vals)
def _offset33(x,s,head):
    mu,scale,plus,minus=head
    values=tuple(_clip33((v-u)*r,3.) for v,u,r in zip(x,mu,scale,strict=True))+(1.,)
    weights=plus if s>0 else minus
    return tuple(math.fsum(q*r for q,r in zip(values,line,strict=True)) for line in weights)
def prior33(g):
    s=1 if g<.70 else -1
    p=1./(1.+math.exp(-_clip33(math.log(13./27.)+9.*(g-.70),6.)))
    return (s*(2.*p-.65),s*(p-1.),0.,0.,0.)
def _take33(g,offset):
    s=1 if g<.70 else -1
    v,f,t,h,j=(s*(x+.25*u) for x,u in zip(prior33(g),offset,strict=True))
    value=v+.1*f+.1*t+.2*h+.1*j
    return value>=-.08 if g>=.70 else value>0.
def _take34(g,offset):
    return g>=.70 and not (prior33(g)[0]+.85*offset[0]>.05)
def switch33(a,coords,g,on,model,context,clean_document):
    if context[3] is None:context[3]=evidence33(context[0],a,clean_document)
    w=sum(any(l<=x<=h or l<=y<=h for l,h in on) for x,y in coords)/len(coords)
    x=vector33(context[3],g,w)
    return _take33(g,_offset33(x,1 if g<.70 else -1,model['xz'][1]))
def switch34(a,coords,g,on,model,context,clean_document):
    if context[3] is None:context[3]=evidence33(context[0],a,clean_document)
    w=sum(any(l<=x<=h or l<=y<=h for l,h in on) for x,y in coords)/len(coords)
    x=vector33(context[3],g,w)
    return _take34(g,_offset33(x,-1,model['switch']))
def switch36(a,coords,g,on,model,context,clean_document):
    if context[3] is None:context[3]=evidence33(context[0],a,clean_document)
    w=sum(any(l<=x<=h or l<=y<=h for l,h in on) for x,y in coords)/len(coords)
    x=vector33(context[3],g,w)
    return _take34(g,_offset33(x,-1,model['xz'][1]))
