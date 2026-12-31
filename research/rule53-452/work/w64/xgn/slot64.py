"""Local conditional support within clauses. No learned parameters or side inputs."""
from .entry63 import _lib_ground as ground
from collections import defaultdict
import re

_END=re.compile(r'[.?!;…]+[»"”)\]]*$')
_EDGE=re.compile(r'[,:—–]+[»"”)\]]*$')
_BREAK=frozenset('а но однако хотя зато причем тогда напротив кроме'.split())
_NEG=frozenset('не ни без никогда невозможно нельзя нет никто ничего исключая'.split())
_MODAL=frozenset('возможно может могут мог могла могли должны должен должна должно необходимо следует планирует планируют вероятно примерно около почти лишь только неужели строго менее более иногда якобы часто обычно если при'.split())
_PREP=frozenset('из на в во со с для по от до после при между без через перед против под над у согласно за о об среди к ко около вокруг'.split())
_MARK=_NEG|_MODAL|_PREP
def _form(v):
    return v.strip(' \t\r\n.,;:!?…–—-()[]{}«»"\'').lower().replace('ё','е')

def groups(text,coords,words,fine):
    n=len(words)
    assert n==len(coords)
    seen=0;out=[];limit=24 if fine else 48
    for pos in range(1,n):
        l,r=coords[pos-1]
        prev=text[l:r+1]
        newline='\n' in text[r+1:coords[pos][0]]
        if (pos-seen>=limit or newline or _END.search(prev)
            or (fine and (_EDGE.search(prev) or _form(words[pos][0]) in _BREAK))):
            out.append((seen,pos));seen=pos
    if seen<n:out.append((seen,n))
    return tuple(out)

def slots(words,start,stop):
    """One slot per informative token. A preceding marker belongs only to the next anchor."""
    last=start
    for i in range(start,stop):
        raw,key,_,use,digit,capital=words[i]
        form=_form(raw)
        if not key or not form or form in _MARK or not (use or digit or capital or len(form)>=4):continue
        prior=[_form(words[q][0]) for q in range(max(last,i-3),i)]
        negative=bool(_NEG.intersection(prior))
        modal=bool(_MODAL.intersection(prior))
        prep=next((q for q in reversed(prior) if q in _PREP),'')
        unit=''
        if digit and i+1<stop:
            t=words[i+1]
            if t[3] and not t[4] and _form(t[0]) not in _MARK:unit=t[1]
        name=bool(capital and (i>start or raw.isupper()))
        kind=('quantity',unit) if digit else ('name','') if name else ('prep',prep) if prep else ('plain','')
        yield i,key,(prep,negative,modal,unit),kind
        last=i+1

def index(words,parts):
    refs=[];hits=defaultdict(list)
    for begin,end in parts:
        forms=defaultdict(set);classes=set()
        for _,root,sig,kind in slots(words,begin,end):
            forms[root].add(sig)
            if kind[0]!='plain':classes.add(kind)
        for root in forms:hits[root].append(len(refs))
        refs.append((dict(forms),classes))
    return refs,dict(hits)
def source(document):
    memo={};words=[];coords=[]
    for m in ground._TOK.finditer(document):
        words.append(ground._norm(m.group(),memo));coords.append((m.start(),m.end()-1))
    return tuple(index(words,groups(document,coords,words,mode)) for mode in (True,False))

def mass(n):
    return 4 if n<=1 else 2 if n<=4 else 1

def condition(seq,document):
    """Query order does not change retrieval once the local slots are defined."""
    refs,post=document
    weights={r:mass(len(post.get(r,()))) for _,r,_,_ in seq}
    sums={};known=0
    for root,w in weights.items():
        if root in post:known+=w
        for j in post.get(root,()):sums[j]=sums.get(j,0)+w
    candidates=[(n,*refs[j]) for j,n in sums.items()]
    den=sum(weights.values())+4
    fracture=(known-max(sums.values(),default=0))/den
    cache={}
    for pos,root,sign,kind in seq:
        k=root,sign,kind
        if k not in cache:
            value=weights[root]
            b=h=s=l=mark=prep=0
            for amount,forms,typed in candidates:
                support=forms.get(root,())
                rest=amount-(value if support else 0)
                if rest>b:b=rest
                if support:
                    if rest>h:h=rest
                    if sign in support:
                        if rest>s:s=rest
                        continue
                    if rest>mark and any(x[1:3]!=sign[1:3] for x in support):mark=rest
                    if rest>prep and any(x[0]!=sign[0] for x in support):prep=rest
                if (support or kind in typed) and rest>l:l=rest
            # A slot loses its full root, even if the root is repeated in the answer.
            assert 0<=s<=h<=b<den-value and 0<=l<=b
            cache[k]=(b,h,s,l,mark,prep,den-value,root in post,fracture)
        yield pos,cache[k]

def measurements(observation,kind):
    b,h,s,l,mark,prep,total,known,fracture=observation
    loss=(b-h)/total
    conflict=max(0,l-s)/total
    return (loss,loss*known,fracture,(h-s)/total,conflict,
            conflict if kind[0]=='quantity' else 0.,
            conflict if kind[0]=='name' else 0.,
            max(0,prep-s)/total,max(0,mark-s)/total)

def traces(answer,pair,document):
    b,words=pair;n=len(words)
    scales=[];boundaries=[]
    for mode,ref in zip((True,False),document,strict=True):
        result=[(0.,)*9]*n
        parts=groups(answer,b['coords'],words,mode)
        boundaries.append(parts)
        for start,stop in parts:
            seq=tuple(slots(words,start,stop))
            for item,(pos,obs) in zip(seq,condition(seq,ref),strict=True):
                assert item[0]==pos
                result[pos]=measurements(obs,item[-1])
        scales.append(result)
    features=[]
    for a,c in zip(*scales,strict=True):
        shared=tuple(.5*(u+v) for u,v in zip(a,c,strict=True))
        agreement=min(a[0]+a[3],c[0]+c[3])
        features.append((*shared[:3],max(0.,a[0]-c[0]),*shared[3:],agreement))
    return tuple(boundaries),tuple(zip(*features,strict=True))
