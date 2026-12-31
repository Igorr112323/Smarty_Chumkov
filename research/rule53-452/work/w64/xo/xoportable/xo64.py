"""XO. Bind amounts to their arguments, check quoted evidence and separate list markers."""
import re,math
from . import sem64 as sem
from . import xm64 as xm

MARK=re.compile(r'(?m)^[ \t]*(?:\d{1,3}[.)]|[-*–—•])[ \t]+')
CITE=re.compile(r'["«“„]([^»”"\r\n]{1,1024})[»”"]')
REFUSAL=re.compile(r'\b(?:не (?:содерж|упом|указ|сообщ|объясн|говор|представ|отраж|определ|извест)|нет (?:сведен|информац|данн)|неизвест|отсутств|недостаточ|невозможн|нельзя сказ)')
LIMIT=re.compile(r'\b(?:лишь|только|исключительн|всегда|кажд|половин|трет[ьи]|больше|менее|нескольк|превыш|значительн|меньше|более|миним|максим|как правило|никто|никогда|ровно|точно|почти|около|свыше|приблизит|ниже|выше)')
START=re.compile(r'\d|[%₽«“"„]|(?m:^[ \t]*[-–—*•][ \t]+)')
CARD=re.compile(r'\b(?:'+'|'.join(sorted(sem._CARD))+r')\b')
WORDS=re.compile(r'\w+')
_RANGE=re.compile(r'(?<![\w.,\-])(\d{1,9}(?:[,.]\d{1,5})?)[ \t]{0,4}[–—-][ \t]{0,4}(\d{1,9}(?:[,.]\d{1,5})?)(?![\d./-])')
_SKIP=sem._DROP|set(sem._UNITS)|set(sem._MULT)|set(sem._CARD)|set(sem._BOUND)|set(sem._MONTH)
def _fold(t):
    return t.casefold().replace('ё','е')

def _words(t):
    return ' '+' '.join(WORDS.findall(t))+' '

def _tokens(t):
    return sem._TOK.findall(_RANGE.sub(r'от \1 до \2',t))

def _avg(xs):
    return math.fsum(xs)/max(1,len(xs))

def _ratio(x,y):
    return x/max(1,y)

def _key(w,cache):
    k=cache.get(w)
    if k is None:
        k=sem._stem(w) if len(w)>=3 and w not in _SKIP and w[0].isalpha() else ''
        cache[w]=k
    return k

def _terms(seq,cache):
    return [k for w in seq if (k:=_key(w,cache))]

def _positions(seq,cache,limit):
    """Represent a typed quantity by an interval, its context and a format hint."""
    slots=[];anchors=[];i=0
    while i<len(seq):
        w=seq[i]
        if w in sem._BOUND or sem._numeric(w):
            try:amount=sem._quantity(seq,i)
            except sem._Unknown:amount=None
            if amount:
                if len(slots)>=limit:raise sem._Unknown
                j,value=amount
                kind,l,h,lc,hc,approx=value
                raw=' '.join(seq[i:j])
                year=kind=='year' or (not kind and l==h and 1000*sem._SCALE<=l<2100*sem._SCALE)
                if not kind and year:value=('year',l,h,lc,hc,approx)
                slots.append((len(anchors),value,year or kind=='date',raw))
                i=j
                continue
        k=_key(w,cache)
        if k:anchors.append(k)
        i+=1
    out=[]
    for j,value,date,raw in slots:
        left=frozenset(anchors[max(0,j-10):j]);right=frozenset(anchors[j:j+10])
        out.append((value,left,right,left|right,date,raw))
    return out

def _links(qs,ds):
    """Max entailment and contradiction evidence. Never infer a contradiction solely from absence."""
    links=[]
    for x,L,R,U,date,raw in qs:
        yes=no=0.
        positive=negative=weak=literal=0
        for y,p,q,u,_,fmt in ds:
            if x[0]!=y[0]:continue
            truth=sem._entails(y,x)
            if truth is None:
                weak+=1
                continue
            cover=_ratio(len(L&p)+len(R&q)+len(U&u),len(L)+len(R)+len(U))
            if truth:
                yes=max(yes,cover);positive+=1
                literal+=int(raw==fmt)
            else:
                no=max(no,cover);negative+=1
        links.append((yes,no,
            max(0.,no-yes),max(0.,yes-no),
            bool(positive),bool(negative and not positive and not weak),
            bool(positive and negative),bool(not positive and not negative and not weak),
            int(positive>=2),bool(positive and not literal),bool(x[0]),date,
            bool(x[1]!=x[2] or x[-1]),bool(no>yes and positive),bool(weak)))
    return links

def _relation(links):
    cols=list(zip(*links)) if links else [()] * 15
    means=tuple(map(_avg,cols))
    lows=tuple(min(x,default=0.) for x in cols[:2])
    highs=tuple(max(x,default=0.) for x in cols[:4])
    flags=tuple(max(x,default=0.) for x in (cols[5],cols[7],cols[11],cols[13]))
    return means+lows+highs+flags

def _clip(x):
    return max(-.2,min(.2,x))

def evidence64(d,a):
    """Input only. d has already been passed through the common header filter."""
    t=_fold(a)
    denial=bool(REFUSAL.search(t))
    refer=bool(xm.REF.search(t))
    limit=bool(LIMIT.search(t))
    if not (denial or refer or limit or START.search(t) or CARD.search(t)):return None
    cite=CITE.findall(t)
    items=MARK.split(t)
    listed=len(items)>1
    body=MARK.sub(' ',t) if listed else t
    doc=MARK.sub(' ',_fold(d))
    lo=_tokens(body);src=_tokens(doc);cache={}
    try:
        query=_positions(lo,cache,64)
        slots=_positions(src,cache,512) if query else ()
    except sem._Unknown:
        return None
    # A written day with a year is evidence for the year, not conversely.
    if any(q[0][0]=='year' for q in query):
        extra=[]
        for (kind,l,h,lc,hc,approx),L,R,U,date,raw in slots:
            if kind=='date' and l==h and l and l>=10000000 and not approx:
                year=(l//10000)*sem._SCALE
                extra.append((('year',year,year,True,True,False),L,R,U,True,raw))
        if extra:slots=slots+extra
    links=_links(query,slots)
    source=_terms(src,cache)
    lex=set(source);bi=set(zip(source,source[1:]))
    def cover(seq):
        return (_ratio(sum(w in lex for w in seq),len(seq)),
                _ratio(sum((u,v) in bi for u,v in zip(seq,seq[1:])),len(seq)-1))
    def strength(s):
        x,y=cover(_terms(_tokens(s),cache))
        return .6*x+.4*y
    seq=_terms(lo,cache)
    words,pairs=cover(seq)
    if listed:
        taps=[strength(s) for s in items[1:]]
        majority=_avg(taps)
        low,high=min(taps),max(taps)
        first,last=taps[0],taps[-1]
    else:
        low=high=first=last=majority=0.
    authentic=invented=surround=0.
    all_exact=False
    if cite:
        corpus=_words(doc)
        valid=[_words(q).strip()!='' and _words(q) in corpus for q in cite]
        authentic=_avg(valid)
        invented=any(not v and len(WORDS.findall(q))>=3 for q,v in zip(cite,valid))
        all_exact=all(valid)
        other=CITE.sub(' ',body)
        surround=strength(other) if _terms(_tokens(other),cache) else 1.
    risk=max((z[2] for z in links),default=0.)
    novelty=any(z[5] for z in links)
    supported=min((z[0] for z in links),default=0.)
    prior=_clip(.15*risk+.06*novelty-.07*supported+.11*invented-.065*all_exact*surround-.14*majority)
    count=len(query)
    features=(*_relation(links),bool(count),min(count,6)/6.,int(count>1),
          listed,min(7,len(items)-1)/7.,majority,low,high,first,last,high-low,last-first,
          listed and not count,listed and bool(count),listed*(1.-words),listed*pairs,
          bool(cite),authentic,invented,surround,all_exact*surround,bool(cite and count),bool(cite and denial),
          denial,refer,limit,denial*words,denial*pairs,refer*words,refer*pairs,limit*words,limit*pairs,
          risk*words,novelty*words,risk*listed,novelty*listed,
          words,pairs,words-pairs,len(set(seq))/max(1,len(seq)),math.log1p(len(seq)),
          min(1.,len(seq)/80.),bool(':' in body),bool('(' in body),bool('\n' in body))
    group=0 if listed else 1 if query else 2 if cite else 3
    return (tuple(map(xm._round,features)),group,prior)

GATES=(0,12,15)
ADJUST=((0,0.),)+tuple((k,v) for k in range(1,8) for v in (.5,1.))
CUTS=tuple(k/100. for k in range(62,79))
NAMES=('', '', 'L','K','T','LK','LKT','KT')
OFFSETS=(0,7,9,7,7,7)

def _change(ev,m):
    if ev is None:return (0.,)*8,.0
    x,_,p=ev
    acc=m.get('extra',{})
    L,K,T=(_clip(xm._logit(x,acc[name])/9.) if name in acc else 0. for name in 'LKT')
    wide=max(-60.,min(60.,xm._logit(x,acc['B']))) if 'B' in acc else None
    b=1./(1.+math.exp(-wide)) if wide is not None else .0
    return (0.,p,L,K,T,.5*(L+K),.25*(p+L+K+T),min(0.,.5*(K+T))),b

def _mode(i,b):
    if i==3 and b>=.60 or i==4 and b>=.75:return 0
    if i==5 and b>=.60:return 9
    return OFFSETS[i]

def needed(g,o,mode):
    keys=NAMES[ADJUST[o][0]]+('B' if mode>=3 else '')
    return xm.needed(g,OFFSETS[mode]),keys

def active_model(m,recipe):
    g,o,cut,mode=recipe
    out=xm.active_model(m,(g,cut,OFFSETS[mode]))
    out['recipe']=recipe
    keys=needed(g,o,mode)[1]
    if keys:out['extra']={k:m['extra'][k] for k in keys if k in m['extra']}
    return out

def prep64(doc,a):
    pairs,op=xm.prep64(doc,a)
    clean=xm.clean_document(doc)
    return [(pair,events,evidence64(clean,a[pair[0]['coords'][0][0]:pair[0]['coords'][-1][1]+1]))
              for pair,events in pairs],op

def _action(sample,m,idx):
    state=sample[0]
    old=tuple(xm.cost.action(state,1,1,True))
    if not old or idx==0:return old
    return xm._choose(sample,m,old,xm._whole(state),(xm.OPTIONS[idx-2],))[0]

def one64(item,m):
    sample,ev=item
    g,o,c,mode=m['recipe']
    state,r,x=sample
    key,alpha=xm.RANGES[g]
    if alpha:
        changes={name:xm._logit(x,m['heads'][name]) for name in xm.needed(g,0)}
        r+=alpha*xm._delta(key,changes)
    adj,b=_change(ev,m)
    k,mult=ADJUST[o]
    if r+mult*adj[k]<c:return tuple(xm.cost.action(state,1,1,False))
    return _action(sample,m,_mode(mode,b))

def profile64(item,m):
    sample,ev=item
    old=xm.gate64(sample,m)
    adj,b=_change(ev,m)
    choices=[tuple(old[g]+alpha*adj[k] for k,alpha in ADJUST) for g in GATES]
    state=sample[0]
    off=tuple(xm.cost.action(state,1,1,False))
    raw=tuple(xm.cost.action(state,1,1,True))
    if not raw:return choices,off,(raw,)*6
    z7,z9=xm._choose(sample,m,raw,xm._whole(state),(xm.OPTIONS[5],xm.OPTIONS[7]))
    known={0:raw,7:z7,9:z9}
    return choices,off,tuple(known[_mode(k,b)] for k in range(6))

def generate64(answer,storage,m):
    pairs,op=storage
    return [profile64((xm.sample64(answer,pair,e,m),ev),m) for pair,e,ev in pairs],op

def decide64(profiles,op,recipe):
    g,o,c,mode=recipe
    j=GATES.index(g)
    spans=sum((on[mode] if risk[j][o]>=c else off for risk,off,on in profiles),())
    return xm.sem_apply(spans,op)

def infer64(doc,a,m):
    if len(doc)>65536 or len(a)>4096:
        raise ValueError('Shared E2 long path required')
    g,o,c,mode=m['recipe']
    pairs,op=xm.prep64(doc,a)
    if op[0]=='clear':return ()
    need=o!=0 or mode>=3
    clean=xm.clean_document(doc) if need else None
    found=[]
    for pair,e in pairs:
        sample=xm.sample64(a,pair,e,m,g!=0 or mode!=0)
        left,right=pair[0]['coords'][0][0],pair[0]['coords'][-1][1]
        ev=evidence64(clean,a[left:right+1]) if need else None
        found.extend(one64((sample,ev),m))
    return xm.sem_apply(tuple(found),op)
