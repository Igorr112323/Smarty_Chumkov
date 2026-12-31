"""XGI source deletions. All state is local to the current pair."""
import re,math
from .entry63 import _lib_ground as ground
CLOSE=re.compile(r'[.!?;…]+[»"”)\]]*$')
CUT=re.compile(r'[,:;—–][»"”)]*$')
_NEG=frozenset('не ни нет без нельзя нету никогда никто никакой невозможно кроме исключая запрещено вопреки ошибочно вряд'.split())
_MOD=frozenset('почти только лишь менее более возможно ли может могут мог могла могли можно вероятно например примерно около обычно иногда редко часто всегда каждый все вся никто далеко именно по чаще минимум максимум ровно единственный исключительно обязательно придется необходимо должна должен должны считается предположительно принято заявляет считают словам'.split())
_CON=frozenset('если при когда пока но хотя иначе однако кроме только либо или до после для над между среди чем из несмотря поскольку согласно лишь бы чтобы иначе случае зависимости благодаря зато одновременно'.split())
def key(t,first=False):
    form,root,_,use,digit,name=t
    guard=(1 if form in _NEG else 2 if form in _MOD else 3 if form in _CON else
           4 if digit else 5 if name and not first else 0)
    wt=7 if use or guard else 3
    return form,root,use,guard,wt

def source(document):
    cache={};seq=[];ends=[0];prev=0
    for word in ground._TOK.finditer(document):
        if seq and '\n' in document[prev:word.start()] and ends[-1]<len(seq):ends.append(len(seq))
        t=word.group()
        seq.append(key(ground._norm(t,cache),len(seq)==ends[-1]))
        if CLOSE.search(t):ends.append(len(seq))
        prev=word.end()
    if ends[-1]<len(seq):ends.append(len(seq))
    windows=[];lookup={}
    for i,j in zip(ends,ends[1:]):
        start=i
        while start<j:
            stop=min(j,start+64)
            # Small adjacent context, including a possible qualifier just before the sentence.
            extra=64-stop+start
            a=max(0,start-min(4,extra//2))
            b=min(len(seq),stop+min(4,extra-(start-a)))
            assert 1<=b-a<=64
            loc=len(windows)
            item=seq[a:b]
            windows.append(item)
            for r in dict.fromkeys(t[1] for t in item if t[1]):
                lookup.setdefault(r,[]).append(loc)
            if stop==j:break
            start+=44
    return windows,lookup

def top(piece,reference):
    windows,lookup=reference
    if not windows:return [[]]
    weighted={}
    for t in piece:
        root=t[1]
        if not root:continue
        ids=lookup.get(root,())
        if ids:
            w=(2+3*t[2]+int(t[3]!=0))/math.sqrt(len(ids))
            weighted[root]=w
    value={}
    for root,score in weighted.items():
        for j in lookup[root]:
            value[j]=value.get(j,0.)+score
    if not value:return [[]]
    ids=sorted(value,key=lambda i:(-value[i],i))[:2]
    return [windows[i] for i in ids]

def penalty(token):
    return (0,9,6,4,7,4)[token[3]]

def match(a,b):
    if a[0] and a[0]==b[0]:return 0
    if a[1] and a[1]==b[1]:return 1
    if min(len(a[1]),len(b[1]))>=6 and a[1][:5]==b[1][:5] and a[3]!=4 and b[3]!=4:return 3
    return 9

def swap(x,y,i,j):
    return (i>=2 and j>=2 and x[i-2][1] and x[i-1][1] and x[i-1][1]!=x[i-2][1]
           and x[i-2][1]==y[j-1][1] and x[i-1][1]==y[j-2][1])

def costs(y,h):
    return [1+b[2]+h*penalty(b) for b in y]
def diag(a,b,d,h):
    q=match(a,b)
    if q<9:return q
    return a[4]+d-1+h*penalty(a)

def path(x,y,h):
    """Semiglobal alignment, free document prefix/suffix. Prefer diagonal, swap, insert, skip."""
    m=len(y)
    prev=[0]*(m+1);prev2=None
    links=[]
    gap=costs(y,h)
    for i,a in enumerate(x,1):
        cost=a[4]+h*penalty(a)
        row=[prev[0]+cost];trace=[2]
        for j,b in enumerate(y,1):
            d=gap[j-1]
            best=prev[j-1]+diag(a,b,d,h)
            mode=0
            if swap(x,y,i,j):
                alt=prev2[j-2]+3
                if alt<best:best=alt;mode=1
            ins=prev[j]+cost
            if ins<best:best=ins;mode=2
            skip=row[j-1]+d
            if skip<best:best=skip;mode=3
            row.append(best);trace.append(mode)
        links.append(trace)
        prev2,prev=prev,row
    end=prev.index(min(prev))
    val=prev[end]
    steps=[];i=len(x);j=end
    while i:
        t=links[i-1][j]
        if t==0:
            steps.append((i-1,j-1,t));i-=1;j-=1
        elif t==1:
            steps.extend(((i-1,j-2,t),(i-2,j-1,t)));i-=2;j-=2
        elif t==2:
            steps.append((i-1,None,t));i-=1
        else:
            steps.append((None,j-1,t));j-=1
    return val,j,end,steps[::-1]

def used(y,indices,x):
    guards={e[3] for e in x if e[3] in (1,2,3)}
    return any(y[i][3] in (1,2,3) and y[i][3] not in guards for i in indices)

def evidence(piece,reference):
    options=top(piece,reference)
    variants=[path(piece,y,0) for y in options]
    take=min(range(len(options)),key=lambda j:variants[j][0])
    y=options[take];n=len(piece)
    value,start,end,steps=variants[take]
    protected,_,_,trace=path(piece,y,1)
    assert protected>=value
    alt={i:j for i,j,t in trace if i is not None}
    cost=sum(t[4] for t in piece)
    # Per-token channels. A skipped source prefix belongs to the next retained token.
    rows=[[0.]*16 for t in piece]
    skipped=[]
    for i,j,tag in steps:
        if i is None:
            skipped.append(j);continue
        a=piece[i];row=rows[i]
        q=match(a,y[j]) if j is not None else 9
        row[0]=float(q==0)
        row[1]=float(0<q<9)
        row[2]=float(tag==2)
        row[3]=float(tag==0 and q==9)
        row[4]=float(tag==1)
        row[5]=float(a[3]!=0 and q==9)
        row[6]=min(1.,len(skipped)/4.)
        lost=skipped+([j] if q==9 and j is not None else [])
        flags=[y[t][3] for t in lost]
        row[7]=float(1 in flags)
        row[8]=float(2 in flags or 3 in flags)
        row[9]=float(4 in flags or 5 in flags)
        row[10]=float(alt[i]!=j)
        row[11]=float(q==9 and a[1] in reference[1])
        row[12]=value/cost
        row[13]=min(1.,(protected-value)/cost)
        row[14]=(max(r[0] for r in variants)-value)/cost
        skipped=[]
    assert not skipped and len(alt)==n
    rows[0][15]=float(used(y,range(max(0,start-3),start),piece))
    rows[-1][15]=max(rows[-1][15],float(used(y,range(end,min(end+2,len(y))),piece)))
    return rows

def units(b):
    n=len(b['coords'])
    ends=sorted({0,n}|{row[1] for row in b['bounds'] if 0<row[1]<n})
    return [(i,min(i+48,r)) for l,r in zip(ends,ends[1:]) for i in range(l,r,48)]

def observe(answer,pair,rec,reference):
    b,words=pair
    parts=units(b);mask=[];spots={0,len(words)}
    for l,r in parts:
        mask.extend(evidence([key(words[i],i==l) for i in range(l,r)],reference))
        spots.add(r)
    assert len(words)==len(mask)==len(rec[0]) and words
    for i,(l,h) in enumerate(rec[0],1):
        if CUT.search(answer[l:h+1]):spots.add(i)
    cut=sorted(spots)
    spans=list(zip(cut,cut[1:]))+parts+[(a,d) for (a,b),(c,d) in zip(parts,parts[1:])]
    risk=[]
    for row,t in zip(mask,rec[1],strict=True):
        q=.45*t[0]+.27*t[7]+.18*t[6]+.22*row[2]+.39*row[3]+.6*row[4]+.6*row[5]+.16*row[6]
        risk.append(q+.85*row[7]+.43*row[8]+.35*row[9]+.25*row[10]+.18*row[11]+.37*row[13]+.26*row[15])
    for i in sorted(range(len(words)),key=lambda j:(-risk[j],j))[:3]:
        for size in (1,3,7):
            spans.append((max(0,i-size),min(len(words),i+size+1)))
    def priority(pair):
        i,j=pair
        avg=math.fsum(risk[i:j])/(j-i)
        return (-round(avg*min(1.,math.sqrt((j-i)/5.)),9),i,j)
    ordered=sorted(dict.fromkeys(spans),key=priority)
    frac=sum(int(t[0]) for t in rec[1])/len(words)
    return tuple(map(tuple,mask)),ordered,parts,frac
