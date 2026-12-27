"""Monotone, training-isolated alignment estimators. No package weights."""
import ground63 as base
import math,re
_REFUSAL = re.compile(r'(?:\bнет\s+(?:(?:точн\w+|прям\w+|подробн\w+|достаточн\w+|конкретн\w+)\s+)?'
 r'(?:информац\w*|ответ\w*|упоминан\w*|данных|сведени\w*)|'
 r'\bне\s+(?:указан[оаы]?|говорится|известно|представлен[аоы]?|содержит(?:ся|ся ли)?|упомянут[оаы]?|сообщается|описывается|'
 r'приводится|упомина\w+|назван[оаы]?|дается|даётся|уточняется|приведен[оаы]?|приведён[оаы]?|удалось найти)|'
 r'\bотсутству\w+\s+(?:сведен\w+|информац\w+|данные)|'
 r'\b(?:нельзя|невозможно)\s+(?:точно\s+)?(?:сказать|установить|определить|ответить)|недостаточно\s+(?:сведений|данных|информации))\b',re.I)
_CONTRAST=re.compile(r'\b(?:но|хотя|однако|зато|впрочем|тем не менее|при этом|кроме того|также)\b|[;:]',re.I)
_ATTRIBUTION=re.compile(r'(?:текст|информац|документ|предостав|контекст|источник|данн|ответ|материал)',re.I)
def abstains(s):
    m=_REFUSAL.search(s)
    if not m:return False
    if _CONTRAST.search(s,m.end()):return False
    return m.start()<9 or bool(_ATTRIBUTION.search(s[:m.end()])) and not _CONTRAST.search(s,0,m.start())

def summary(s,rows,lm,ch,n_doc,extra=True):
    n=len(rows)
    bi=tri=zero=total=m=names=lost=nums=0
    real=miss=negnum=0
    longest=run=orders=0
    for i,(x,t) in enumerate(zip(rows,lm)):
        found=bool(t[5])
        bi+=i>0 and bool(t[6])
        tri+=i>1 and bool(t[7])
        if x[3]:
            total+=1
            m+=not found
            if x[5] and i:
                names+=1
                lost+=not found
            if x[4]:
                nums+=1
                negnum+=not found
        if x[0]:
            real+=1
            miss+=not found
        if not found:
            run+=1
            zero+=1
            if run>longest:longest=run
        else:run=0
    M=zero/n
    B=1.-bi/(n-1) if n>1 else M
    T=1.-tri/(n-2) if n>2 else B
    U=m/max(1,total)
    N=m/(m+4)
    X=1.-sum(x[2] for x in ch)/n
    Y=1.-sum(x[4] for x in ch)/n
    L=min(1.,math.log1p(n)/4.394449154672439)
    P=int(negnum>0)
    Q=int(lost>0)
    features=(B,T,M,U,N,X,Y,L,P,Q)
    if not extra:return features
    # Nondecreasing hinges plus direct support deficits. Negative evidence,
    # style and modality are distinct dimensions with non-negative effects.
    code=s.lower()
    hinges=tuple(max(0.,x-y) for x in features[:8] for y in (.25,.5,.75))
    words=(sum(z in code for z in base._MODAL),sum(z in code for z in base._CAUSE),
           sum(z in code for z in base._SOURCE))
    ln=sum(x[3] and len(x[0])>=7 for x in rows)
    unsupported_long=sum(x[3] and len(x[0])>=7 and not t[5] for x,t in zip(rows,lm))
    signals=(miss/max(1,real),min(1,miss/12),min(1,miss/3),min(1,n/64),longest/(longest+2),
            lost/max(1,names),negnum/max(1,nums),min(1.,math.log1p(n_doc)/7.),n/(n+n_doc),float(nums>0),
            float(names>0),float(':' in code),float('\n' in code),float('*' in code),float('однако' in code),
            float('например' in code),float('необходимо' in code),float('различн' in code),float('можно' in code),
            float('предоставлен' in code),float('информац' in code),float('также' in code),
            float(not abstains(s)),float('?' not in code),min(1.,words[0]/3.),min(1.,words[1]/3.),
            min(1.,words[2]/3.),unsupported_long/max(1,ln),sum(x[3] for x in ch)/(14*n),
            max(x[0] for x in ch),1.-min(x[1] for x in ch))
    return features+hinges+signals

def design(a,b,channels,extra=True,word_cache=None):
    if word_cache is None:word_cache={}
    rows=[base._norm(a[l:r+1],word_cache) for l,r in b['coords']]
    n_doc=b['lm'][0][0]
    broad=summary(a[b['coords'][0][0]:b['coords'][-1][1]+1],rows,b['lm'],channels,n_doc,extra)
    bounds=[]
    units=[]
    for l,r,start,end,copied in b['bounds']:
        text=a[start:end+1]
        veto=copied or abstains(text)
        bounds.append((l,r,start,end,veto))
        local=broad if r-l==len(rows) else summary(text,rows[l:r],b['lm'][l:r],channels[l:r],n_doc,extra)
        units.append(local)
    return bounds,broad,units
def project(x,key):
    if key=='R':return x
    return x[:10]
def logistic(x,w):
    t=sum(k*y for k,y in zip(x,w))+w[-1]
    return 1./(1.+math.exp(-max(-40.,min(40.,t))))
def score(x,name):
    B,T,M,U,N,X,Y,L,P,Q=x[:10]
    if name=='K':return .62*B+.12*T+.12*U+.08*X+.06*Y
    if name=='V':return .34*B+.26*M+.10*U+.16*N+.08*X+.06*Y
    if name=='D':return min(1.,.42*B+.15*T+.13*M+.10*N+.10*X+.05*Y+.05*L+.14*P+.06*Q)
    raise KeyError(name)
def predict(des,model,name):
    bounds,broad,units=des
    if name in 'KVD':
        u=score(broad,name)
        v=[score(x,name) for x in units]
    else:
        p,q=model[name]
        features=project(broad,name)
        u=logistic(features,p)
        v=[logistic(project(x,name)+features,q) for x in units]
    return (0. if all(b[4] for b in bounds) else u,tuple(0. if b[4] else y for y,b in zip(v,bounds)))
def local(u,v,cut,mode):
    if mode==0 or mode==2 and u<cut+.075:return v
    if mode==1:return tuple((u+x)/2 for x in v)
    return tuple(max(u,x) for x in v)
def decide(bounds,output,recipe):
    name,cut,mode,threshold,policy=recipe
    u,v=output[name]
    if u<cut:return ()
    return base.offsets(bounds,base.regions(bounds,local(u,v,cut,mode),threshold)[policy])

