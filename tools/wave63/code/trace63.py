"""Evidence with order-aware support for content words.

No reference to identities, learned per-corpus statistics or external resources.
"""
import ground63 as base
import facts63 as facts
import resolve63 as res
import density63 as den
import residual63 as rs
import lean63 as lean

def prefix(key):
    return key if key.startswith(('@','#')) else key[:4]

def compact(seq):
    return tuple(prefix(k) for k in seq)

def relative(query,doc):
    A=set(query)
    B=set(doc)
    return len(A&B),len(A-B),len(B-A)

def review(a,b):
    """Opinion of one possible witness, including permissive and strict cases."""
    tag,key=facts.judge(a,b)
    T,nums,names,ops,signs,roots,actions,cause=a
    V,digits,people,scopes,dirs,seq,verbs,why=b
    common,miss,extra=relative(compact(T),compact(V))
    novel=set(nums)-set(digits)
    if (not common and not (cause and why)) or not T:
        return '',0,key
    directed=facts.causal(a,b)
    close=not miss or (miss==1 and common>=2)
    same=not miss and not extra
    bound=common>=2 and (not extra or extra<=max(2,common))
    almost=common and max(miss,extra)<=1
    # A statement cannot silently turn a forecast or a limited scope into an unconditional assertion.
    delta=facts.conflict(a,b)
    if not delta and ('some' in scopes-ops and not ops.intersection({'some','maybe'})):
        delta='omission'
    if not delta and ('future' in ops-scopes and 'maybe' not in scopes):
        delta='temporal'
    if not delta and ('require' in scopes-ops and 'maybe' in ops):
        delta='scope'
    if delta and close and (bound or almost):
        return delta,3 if same or bound and not miss else 2,key
    if directed<0 or close and facts.crossed(a,b):
        return 'contradiction',3,key
    numerical=bool(novel and (digits or common>=2)) or tag in ('number','temporal')
    if numerical and (close and (bound or almost) or same):
        return ('temporal' if 'год' in T else 'number'),3 if same or bound and not miss else 2,key
    if not novel and not delta and (tag=='=' or not miss or directed>0):
        return '=',4,key
    if tag=='entity' or miss==extra==1 and common and (names or people or actions and verbs):
        if almost and (names or people or common>=2):
            result=3 if (names and people and not names<=people and common>=2) else 2
            return 'entity',result,key
    if tag and tag!='=' and close and common>=2:
        return tag,2,key
    return '',0,key

def resolve(sentence,a,source,previous,heads):
    if sentence in source.literal or facts.neutral(sentence):return '=',4
    terms,nums,names,ops,signs,roots,verbs,cause=a
    if not roots:return '=',4
    status=''
    weight=0
    best=None
    for b in source.possible(a):
        tag,level,rank=review(a,b)
        if tag=='=':return '=',4
        k=(level,rank)
        if level and (best is None or k>best):
            best=k
            status=tag
            weight=level
    own=set(compact(terms))
    absent=own-heads
    known=len(own)-len(absent)
    if not status and set(nums)-source.nums and (known>=2 or known and not absent or previous and known):
        status='temporal' if 'год' in terms else 'number'
        weight=2
    if not status and names-source.all and known>=1 and len(absent)<=1 and (verbs or names&source.all or len(terms)<=3):
        status='entity'
        weight=2
    if not status and previous and len(absent)>=2 and len(absent)>=known and (verbs or nums or names or len(absent)>=3):
        status='unsupported_addition'
        weight=3
    if not status and not absent and known and not set(nums)-source.nums and not verbs and not signs and not ops and len(own)==1:
        return '=',4
    return status,weight

def dissonance(path,seen,edges):
    if not path:return 0.
    n=len(path)
    unknown=run=maximum=0
    unique=set(path)
    for w in path:
        run=run+1 if w not in seen else 0
        unknown+=int(bool(run))
        maximum=max(maximum,run)
    u=unknown/n
    v=1.-sum(pair in edges for pair in zip(path,path[1:]))/(n-1) if n>1 else u
    w=len(unique-seen)/len(unique)
    return .25*u+.5*v+.15*w+.1*maximum/(maximum+3)

def material(answer,document):
    text=base._HDR.sub('\n',document)
    if answer.strip() in text:return [(0,len(answer)-1,'=',4,0.)] if answer else []
    src=facts.Index(text)
    heads={prefix(k) for k in src.all}
    seen=heads|src.nums
    cache={}
    requests=set()
    records=list(facts.split(answer))
    def get(t):
        if t in cache:return cache[t]
        a=facts.parse(t,src.cache)
        val=(a,compact(a[5]))
        if len(cache)<4096:cache[t]=val
        return val
    for lo,hi in records:
        s=answer[lo:hi+1]
        if s in src.literal:continue
        p=get(s)[1]
        requests.update(zip(p,p[1:]))
    edges=set()
    if requests:
        for i in range(len(src.text)):
            path=compact(src.get(i)[5])
            for j,key in enumerate(path):
                for other in path[j+1:j+5]:
                    pair=(key,other)
                    if pair in requests:edges.add(pair)
            if len(edges)==len(requests):break
    responses={}
    results=[]
    previous=False
    for lo,hi in records:
        s=answer[lo:hi+1]
        key=(s,previous)
        rec=responses.get(key)
        if rec is None:
            if s in src.literal or facts.neutral(s):rec=('=',4,0.)
            else:
                a,path=get(s)
                tag,x=resolve(s,a,src,previous,heads)
                rec=(tag,x,dissonance(path,seen,edges))
            if len(responses)<8192:responses[key]=rec
        results.append((lo,hi,*rec))
        previous=rec[0]=='='
    return results

def parts(events,groups):
    j=0
    for b in groups:
        p,q=b[0][2],b[-1][3]
        while j<len(events) and events[j][1]<p:j+=1
        out=[]
        while j<len(events) and events[j][0]<=q:
            lo,hi,t,x,y=events[j]
            out.append((max(p,lo),min(q,hi),t,x,y))
            if hi>q:break
            j+=1
        yield out

def average(events,p,q):
    z=0.
    n=0
    for l,r,_,_,value in events:
        if r<p or q<l:continue
        length=min(q,r)+1-max(p,l)
        z+=length*value
        n+=length
    return z/max(1,n)

def features(a,f,events):
    b,delta,u,v=f
    p,q=b[0][2],b[-1][3]
    m=res.data([rec[:4] for rec in events],b)
    c=rs.style(a[p:q+1])
    e,l,h=c[:3]
    style=(0.,.05*l+.04*e-.05*(h and not e)-.04*c[5],
            .08*(l and e)+.04*(len(b)>=3)-.04*(len(b)==1))
    y=average(events,p,q)
    local=tuple(average(events,l,r) for _,_,l,r,_ in b)
    return (f,m,style,y,local)

def mix(entry,key,alpha):
    (b,delta,u,v),m,style,y,local=entry
    n=den.KEYS.index(key)
    risk=u[n]*(1.-alpha)+y*alpha
    values=tuple(x*(1.-alpha)+t*alpha for x,t in zip(v[n],local))
    rates=res.modulation(values,b,risk,m[0])
    return rates,values

def decide(entry,recipe):
    key,alpha,adjustment,mode,style,cut,low,policy=recipe
    (b,delta,_,_),m,mod,_,_=entry
    rates,values=mix(entry,key,alpha)
    raw=()
    if rates[mode]-delta[adjustment]+mod[style]>=cut:
        raw=base.offsets(b,den.options(b,values,low)[policy])
    return res.harmonize(raw,m,0)

