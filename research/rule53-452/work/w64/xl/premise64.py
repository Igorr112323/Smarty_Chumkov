"""Input-only query and premise construction. No corpus index."""
import re,math
from collections import Counter
from . import entry63 as ent
from . import cost64 as cost
from . import proof64 as proof
from . import dual64 as dual
from .sem64 import inspect64
_HEAD=re.compile(r'(?m)^[ \t]*##[ \t]+(?:[a-zA-Z]+-)?[0-9]+[ \t]*\r?(?:\n|$)')
_SPAN=re.compile(r"\d+(?:[.,]\d+)*|[^\W_\d]+")
_BASE=((1,5,.10,4),(1,2,.06,4),(0,5,.10,4))
_L=(0.,.12,.30,.60)
_THRESH=tuple(x/100 for x in range(56,85,2))
_DIFF=(.15,.30,.50)
def _avg(x):return math.fsum(x)/max(1,len(x))
def _r(x,y):return x/max(1,y)
def _words(x):return _SPAN.findall(x.casefold().replace('ё','е'))
def _stem(t):return t if len(t)<5 or t[0].isdigit() else t[:5]
def _grams(t,k):return set(zip(*(t[i:] for i in range(k))))
def _terms(t):
    items=_words(t)
    terms=tuple(map(_stem,items))
    return set(items),set(terms),_grams(terms,2),_grams(terms,3),set(x for x in terms if x[0].isdigit()),terms
def _passages(doc):
    result=[]
    for loc,units in ent._lib_ground._segments(doc):
        for begin,end in units:
            for l in range(begin,end,44):
                r=min(end,l+44)
                txt=doc[loc[l][0]:loc[r-1][1]]
                terms=_terms(txt)
                if terms[1]:result.append((txt,terms))
    if not result:result=[('',_terms(''))]
    freq=Counter(k for s,t in result for k in t[1])
    weights={x:(.35+1.7*(len(x)>=4)+1.2*x[0].isdigit())/math.sqrt(y) for x,y in freq.items()}
    return result,freq,weights
def _passscore(query,passage,weights):
    common=query[1]&passage[1]
    return (math.fsum(weights[x] for x in sorted(common))+.45*len(query[0]&passage[0])
             +1.7*len(query[2]&passage[2])+1.1*len(query[3]&passage[3])+1.2*len(query[4]&passage[4]))/(5+len(passage[1]))**.23
def _support(sentence,lookup):
    result,fr,ws=lookup
    q=_terms(sentence)
    scores=[_passscore(q,p,ws) for text,p in result]
    ids=sorted(range(len(scores)),key=lambda i:-scores[i])[:4]
    best=ids[0]
    local=result[best][0]
    multi=' '.join(result[j][0] for j in sorted(ids))
    top=result[best][1]
    pool=[set().union(*(result[i][1][j] for i in ids)) for j in range(5)]
    main=[s for s in q[5] if len(s)>=4 or s[0].isdigit()]
    a=scores[best];b=scores[ids[1]] if len(ids)>1 else 0.
    row=[math.log1p(len(q[5])),math.log1p(len(q[4])),min(1.,len(q[5])/50.),len(q[1])/max(1,len(q[5])),
         _r(sum(fr[x]>0 for x in main),len(main)),_r(sum(fr[x]==1 for x in main),len(main)),
         _r(sum(fr[x]==0 for x in q[4]),len(q[4])),a/(1+len(q[5])),(a-b)/(a+.01),int(a==0.),
         _r(sum(x in top[1] for x in main),len(main)),_r(sum(x in pool[1] for x in main),len(main))]
    for j in range(5):
        common=len(q[j]&top[j])
        row.extend((_r(common,len(q[j])),_r(common,len(top[j])),_r(common,len(q[j]|top[j])),
                    _r(len(q[j]&pool[j]),len(q[j])),int(q[j]<=top[j] and bool(q[j])),int(bool(q[j]))))
    num=q[4];row.extend([int(bool(num and top[4] and not num<=top[4])),
                         int(bool(num and pool[4] and not num<=pool[4]))])
    for phrase in (('не','нет','без','нельз','никог'),('тольк','все','любой','всегд','исклю'),('может','могут','можно','долже','обяза')):
        x=int(any(t in q[1] for t in phrase));z=int(any(t in top[1] for t in phrase))
        row.extend((x,z,x!=z))
    return tuple(row),(local,multi,sentence)
def positions(a,b):
    bs=b['bounds']
    seq=[(l,r,x,y) for l,r,x,y,flag in bs]
    if len(seq)==1:return seq
    return [(seq[0][0],seq[-1][1],seq[0][2],seq[-1][3])]+seq
def queries(doc,a):
    d=_HEAD.sub('\n',doc)
    lookup=_passages(d)
    for b,_ in ent._lib_lean.prepare(a,d):
        yield [_support(a[x:y+1],lookup)[1] for l,r,x,y in positions(a,b)]
def prep64(doc,a):
    d=_HEAD.sub('\n',doc)
    lookup=_passages(d)
    pairs=list(ent._lib_lean.prepare(a,d))
    events=ent._lib_resolve.slices(proof.statements(a,d),[b['bounds'] for b,w in pairs])
    out=[]
    for (b,w),ev in zip(pairs,events,strict=True):
        units=[]
        for l,r,x,y in positions(a,b):
            features,_=_support(a[x:y+1],lookup)
            units.append((l,r,x,y,features))
        out.append((b,w,ev,units))
    return out,inspect64(d,a)
