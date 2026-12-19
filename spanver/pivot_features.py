"""Input-only proposition alignment and word surprisal. No question or record metadata."""
from collections import Counter,defaultdict
from math import log,log1p
import re
from .claim_inference import claims
from .prec_context import DENY,CAVEAT,HEDGE,LIST,FILTER,WORD
from .protocol_candidates import candidate_spans
from .claim_policy import overlap

NAME=re.compile(r'\b[А-ЯЁA-Z][а-яёa-z]{3,}\b|\b[А-ЯЁA-Z]{2,}\b')
NUMBER=re.compile(r'(?<![\w])\d+(?:[.,]\d+)?')
TOK=re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+')
ATTR=re.compile(r'\b(высот|ширин|длин|глубин|площад|объ[её]м|диаметр|радиус|мощност|скорост|масс|вес|ёмкост|емкост|вместимост|стоимост|цен[аыу]|срок|вместит|выплат|дол[яеию]|зарплат|населен|населён|численност|расстоян|возраст|тираж|температур|доход|прибыл|расход|протяж[её]н|грузоподъ[её]мн|основа[нл]|откры[тл]|постро[еи]|введ[её]н|запущен|выпущен|изготов[ли]|производ[си]|созда[нл]|родил|умер|автор|архитектор|инженер|влад[её]л|руководител|директор|местоположен|расположен|столиц|материал)\w*',re.I)
UNIT=re.compile(r'^(?:%|процент\w*|[мкс]м|кг|тонн\w*|метр\w*|руб\w*|доллар\w*|евро|километр\w*|год\w*|г\.|лет|минут\w*|час\w*|месяц\w*|человек\w*|миллион\w*|млн|тыс\w*|киловатт\w*|градус\w*|мест\w*|м)\b',re.I)
EXCLUDE=re.compile(r'\b(?:например|гипотетич\w*|предположим|допустим|представим|воображаем\w*|неизвестн\w*|не\s+(?:указан|извест|сообщ|привед|упомян)|если\s+бы|возможно|условно|под\s+вопросом)\b',re.I)
STOP=set('этот этой это этого этом этих было были быть есть составляет также или так она них как при его для тот может него только что все весь было под после ему где который которая что является они тем для уже меня через как том ему если более можно следующие указан стране данных ответ может информации документах предоставленных контексте текст вопрос ответом может случае например согласно кроме известно того выше котором упоминается говорится разных однако документа контекста прямо нет данный такой предоставленном материалах'.split())
def normal(t):
    return t.casefold().replace('ё','е').replace(',','.')
def stem(t):
    if t[:1].isdigit():return t
    return t[:5] if len(t)>5 else t
def terms(t):
    return [stem(w) for w in map(normal,TOK.findall(t)) if w[:1].isdigit() or (len(w)>=3 and w not in STOP)]
def bag(t):
    return set(terms(t))
def props(s):
    out=[]
    for m in ATTR.finditer(s):
        p=normal(m[1])
        p={'протяжен':'длин','тоннаж':'масс','вес':'масс','цена':'стоимост','цену':'стоимост','цены':'стоимост',
           'емкост':'вместимост','местоположен':'расположен'}.get(p,p)
        out.append((m.start(),p))
    return out

def bindings(s):
    attrs=props(s)
    for num in NUMBER.finditer(s):
        if num.start()==0 and re.match(r'\d+[.)]\s',s):continue
        pos=num.start()
        key=min(attrs,key=lambda a:abs(pos-a[0])) if attrs else None
        prop=key[1] if key and abs(pos-key[0])<75 else ''
        suffix=s[num.end():].lstrip().casefold()
        unit=bool(UNIT.match(suffix) or suffix.startswith('%'))
        yield normal(num[0]),prop,unit

def facts(s,doc):
    buckets,attributes,strings,seq=doc
    counts=[0]*7
    for val,key,unit in bindings(s):
        counts[0]+=1
        missing=val not in buckets
        absent=bool(key and key not in attributes)
        counts[1]+=missing
        counts[2]+=int(bool(key and not missing and key not in buckets[val]))
        counts[3]+=int(absent)
        counts[4]+=int(bool(unit and missing))
        counts[5]+=int(bool(unit and absent and key))
        counts[6]+=int(bool(unit and key and (missing or (absent and any(buckets[val])))))
    names=[stem(normal(m[0])) for m in NAME.finditer(s) if m.start()>0 and normal(m[0]) not in STOP]
    pairs=[n for n in names if n not in strings]
    unsupported=sum(1 for x,y in zip(names,names[1:]) if x in strings and y in strings and not any(x in b and y in b for b in seq))
    guess=bool(counts[6]) and not (DENY.search(s) or EXCLUDE.search(s) or '?' in s)
    return [*counts,len(pairs),unsupported,int(bool(pairs and props(s))),int(guess)]
def language(texts):
    uni=Counter();bi=Counter()
    for text in texts:
        for _,_,s in claims(text):
            t=['^']+terms(s)
            uni.update(t);bi.update(a+' '+b for a,b in zip(t,t[1:]))
    return dict(total=sum(uni.values()),vocab=len(uni),uni={k:n for k,n in uni.items() if n>=2},
                bi={k:n for k,n in bi.items() if n>=2})
def context(d):
    d=FILTER.sub(' ',d)
    chunks=[s for _,_,s in claims(d)]
    stems=[terms(x) for x in chunks]
    groups=[set(x) for x in stems]
    index=defaultdict(set)
    near=set(); adjacent=set()
    for j,t in enumerate(stems):
        for k,w in enumerate(t):
            index[w].add(j)
            near.update((w,q) for q in t[k+1:k+6])
        adjacent.update(zip(t,t[1:]))
    buckets=defaultdict(set)
    attributes=set()
    for s in chunks:
        attributes.update(k for pos,k in props(s))
        for val,p,unit in bindings(s):buckets[val].add(p)
    return (buckets,attributes,set(index),groups),index,near,adjacent

def ratio(x,y):return x/max(y,1)
def profile(s,dc,lm):
    doc,inv,pairs,bigrams=dc
    fact=facts(s,doc)
    t=terms(s);n=len(t)
    prev='^';cross=[];lost=[];sg=[];ng=0
    v=lm['total']+.5*lm['vocab']
    for w in t:
        p=(lm['uni'].get(w,0)+.5)/v
        surpr=-log((lm['bi'].get(prev+' '+w,0)+24*p)/(lm['uni'].get(prev,0)+24))
        cross.append(surpr)
        lost.append(surpr if w not in inv else 0.)
        if w not in inv:ng+=1
        if w in inv and prev in inv and (prev,w) not in pairs:sg.append(surpr)
        prev=w
    missing=[x for x in t if x not in inv]
    # Distance-weighted short dependencies and ordered phrase runs in one source sentence.
    exact=linked=reverse=split=unseen=0
    run=peak=0
    for x,y in zip(t,t[1:]):
        if (x,y) in bigrams:
            exact+=1;run+=1;peak=max(run,peak)
        else:run=0
        linked+=int((x,y) in pairs)
        reverse+=int((x,y) not in pairs and (y,x) in pairs)
        split+=int(x in inv and y in inv and not inv[x]&inv[y])
        unseen+=int(x not in inv or y not in inv)
    hits=Counter(j for x in t for j in inv.get(x,()))
    strongest=max(hits.values(),default=0)
    offset=sum(1 for k,x in enumerate(t) if k>0 and k+1<n and x not in inv and t[k-1] in inv and t[k+1] in inv)
    phrase=[ratio(ng,n),ratio(unseen,n-1),ratio(n-1-exact,max(1,n-1)) if n else 0,
        ratio(n-1-linked,n-1) if n else 0,ratio(reverse,n-1),ratio(split,n-1),ratio(peak,n),ratio(offset,n),
        ratio(strongest,n),ratio(n-ng-strongest,n),int(ng==0 and n>0),int(peak>=3)]
    surprise=[ratio(sum(cross),n),ratio(sum(lost),n),ratio(sum(lost),ng),max(lost,default=0.),
              ratio(sum(sg),n),max(sg,default=0.),ratio(sum(x>9. for x in lost),n),ratio(sum(lost),sum(cross))]
    return dict(bind=fact,phrase=phrase,lm=surprise)
def structure(a,d,dc):
    parts=[bag(s) for s in re.split(r'(?m)^##\s*\d+\s*$',d) if s.strip()]
    tok=terms(a);q=set(tok)
    focus={x for x,n in Counter(tok).items() if n>=2}
    found=[len(b&q) for b in parts];num=sum(found)
    top=sorted(found,reverse=True)+[0,0]
    contributors=[b for b in parts if len(b&q)>=2]
    anchors=[x for x in sorted(q) if sum(x in b for b in parts)>1]
    engaged=[len(b&focus) for b in parts]
    list_count=len(LIST.findall(a))
    span=[set(terms(t)) for _,_,t in claims(a) if len(t)>8]
    bestparts=[max(range(len(parts)),key=lambda j:len(t&parts[j])) for t in span] if parts else []
    return [log1p(len(a)),log1p(len(d)),log1p(len(tok)),ratio(len(q),len(tok)),len(span),list_count,
            int(bool(DENY.search(a))),int(bool(HEDGE.search(a))),int(bool(CAVEAT.search(a))),
            len(parts),len(contributors),ratio(top[0],num),ratio(top[1],top[0]),ratio(top[0],len(q)),
            len(anchors),ratio(len(anchors),len(q)),len(focus),ratio(max(engaged,default=0),len(focus)),
            len(set(bestparts)),sum(x!=y for x,y in zip(bestparts,bestparts[1:])),
            ratio(len(set(tok)-dc[0][2]),len(q)),int(a.endswith('?')),a.count(':'),int(len(a)<85)]

def extract(a,d,nli,lm):
    dc=context(d)
    grid=[(l,h) for l,h,s in candidate_spans(a)]
    assert len(grid)==len(nli)
    vals=[]
    for l,h,s in claims(a):
        if len(s)<5:continue
        x=profile(s,dc,lm)
        j=max(range(len(grid)),key=lambda i:overlap((l,h),grid[i]),default=None)
        ne,wi,we=nli[j] if j is not None and overlap((l,h),grid[j])>=.4 else (0.,0.,0.)
        x['nli']=[ne,wi,we,wi-ne,max(ne,wi)-we,1-max(ne,wi)]
        vals.append([l,h,x])
    full=profile(a,dc,lm)
    full['shape']=structure(a,d,dc)
    full['nli']=[0.]*6
    for g in ('bind','phrase','lm','nli'):
        if not vals:
            full[g]+=len(full[g])*3*[0.]
            continue
        for col in zip(*(t[2][g] for t in vals)):
            full[g].extend([max(col),sum(col)/len(col),max(col)-min(col)])
    return full,vals
