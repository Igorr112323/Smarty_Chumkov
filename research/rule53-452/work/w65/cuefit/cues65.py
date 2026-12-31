"""Rule53 calibration evidence. No identifiers or corpus state. Input strings only."""
import re,math,struct
from collections import Counter
if __package__ and __package__.startswith('spanver'):
    from . import gate65b as gate
else:
    from bridge import gate65b as gate
ev=gate.frame.ev
fix=gate.core
MARKS=(
    r'(?i)по (?:данным|словам|информации)|согласно|судя по|говорится|как сказано|из текста|исходя из',
    r'(?i)нет (?:сведений|информации)|не (?:дано|указан|уточня|сообща|содержи|говори|приведе|известно)|недостаточн|не могу|отсутству',
    r'(?i)возможно|можно|обычно|вероятно|могут|может|иногда|например|часто|как правило|видимо',
    r'(?i)однако|(?:^|\s)но\b|хотя|вместе с тем|несмотря|тем не менее|с другой стороны',
    r'(?i)всегда|никогда|все\b|только|кажд|именно|точно|исключительно|обязательн|перв(?:ый|ая|о)|наиболее',
    r'(?i)если|при условии|в случае|например|во[- ]первых|в частности|следует|таким образом|исключен',
    r'(?i)информац|документ|контекст|запрос|материал|источник|вопрос|отрывок|привед[её]н|предоставлен|текст',
    r'(?i)можно предположить|не могу|к сожалению|затрудн|возможн|точн[аоуы]|ответить|определить|сказать',
    r'\b(?:1[5-9]|20)\d{2}\b',
    r'[«»“”"]', r'\([^)]+\)',r'[?!…]',r':|;',r'\n|^\s*[-•*]|\d\)\s')
RX=tuple(re.compile(t) for t in MARKS)
def ratio(k,n):return k/n if n else 0.
def vector(a,d,*,state=None,fast=None):
    st=state or gate.sup.Support(a,d)
    if fast is None:fast=ev.fast_features(a,d)[0]
    z=list(fast[1:])
    z.extend(math.log1p(x) for x in (len(a),len(d),len(st.sentences)))
    arr=[st.wu(text) for l,r,text in st.sentences]
    lengths=[len(text) for l,r,text in st.sentences]
    blocks=len(arr)
    if not arr:arr=[st.wu(a)];lengths=[len(a)]
    weight=sum(lengths)
    whole=st.wu(a)
    highest=max(arr)
    mean=math.fsum(arr)/len(arr)
    m=max(range(len(arr)),key=arr.__getitem__)
    z.extend([whole,mean,min(arr),highest,highest-mean,max(arr)-min(arr),arr[0],arr[-1],
        math.fsum(v*w for v,w in zip(arr,lengths))/weight,
        (m+.5)/len(arr),lengths[m]/weight,highest-whole,mean-whole,arr[-1]-arr[0],
        target_variation(arr),len(set(arr))/len(arr),max(lengths)/len(a)])
    source=st.score.sent_stems
    ans=fix.rule44.stems(a)
    total=set().union(*source)
    missing=ans-total
    count=sum(len(x) for x in source)
    best=max((len(ans&t) for t in source),default=0)
    docmatch=len(ans&total)
    z.extend([math.log1p(len(source)),math.log1p(len(total)),math.log1p(count),math.log1p(len(ans)),math.log1p(len(missing)),
          ratio(len(missing),len(ans)),ratio(best,len(ans)),ratio(docmatch,len(total)),ratio(best,docmatch),whole-ratio(len(missing),len(ans))])
    a_num=fix.corrected(a);d_num=fix.corrected(d);novel=a_num-d_num
    z.extend([math.log1p(len(q)) for q in [a_num,d_num,novel,a_num&d_num]])
    z.extend([ratio(len(novel),len(a_num)),int(bool(novel)),int(bool(a_num)and novel==a_num)])
    names=[(t[0].casefold().replace('ё','е')) for _,_,s in ev.claims(a)
               for t in list(gate.frame.TOKEN.finditer(s))[1:] if t[0][0].isupper()]
    namehits=sum(t not in st.doc.replace('ё','е') for t in names)
    z.extend([math.log1p(len(names)),math.log1p(namehits),ratio(namehits,len(names))])
    copy=[(l,r) for l,r,x in st.sentences if gate.sup.normalized(x) in st.doc]
    z.extend([ratio(len(copy),blocks),sum(r-l+1 for l,r in copy)/len(a),int(gate.sup.normalized(a) in st.doc)])
    aa=ev.roots(a);dd=ev.roots(d)
    for n in (1,2,3,4,5):
        seq=list(zip(*(aa[k:] for k in range(n))))
        diff=set(zip(*(dd[k:] for k in range(n))))
        hits=[x in diff for x in seq]
        z.extend([ratio(sum(hits),len(hits)),ratio(ev.run(hits),len(hits)),ratio(ev.run(not h for h in hits),len(hits))])
    neg=len(ev.NEG.findall(a));dneg=len(ev.NEG.findall(d))
    z.extend([int(neg>0),int(dneg>0),int(neg>0 and dneg==0),ratio(neg,len(aa)),ratio(dneg,len(dd))])
    for rx in RX:
        i=rx.search(a)
        z.extend([int(bool(i)),(i.start()/len(a) if i else -1.)])
    z.extend([int(bool(ev.NOTICE.search(a))),int(bool(ev.TURN.search(a))),int(bool(ev.META.search(a))),int(bool(ev.NOTICE.search(a) and not ev.TURN.search(a)))])
    return z
def target_variation(arr):
    mean=math.fsum(arr)/len(arr)
    return math.sqrt(math.fsum((x-mean)**2 for x in arr)/len(arr))
def ridge(x,model):
    mean,sd,constant,coef=model
    vec=[max(-3.,min(3.,(v-m)/s))for v,m,s in zip(x,mean,sd,strict=True)]
    return tuple(max(0.,min(1.,b+math.fsum(p*q for p,q in zip(vec,row,strict=True)))) for b,row in zip(constant,coef,strict=True))
def forest(x,tree_list):
    fmt='<%df'%len(x)
    z=struct.unpack(fmt,struct.pack(fmt,*x))
    cols=[[],[],[],[]]
    for tree in tree_list:
        j=0
        while tree[j][0]!=-1:
            k,t,left,right=tree[j]
            j=left if z[k]<=t else right
        for col,value in zip(cols,tree[j][1],strict=True):col.append(value)
    return tuple(math.fsum(q)/len(q) for q in cols)
def channels(x,models):
    assert len(x)==models['columns']
    return ridge(x,models['ridge']),forest(x,models['forest'])
