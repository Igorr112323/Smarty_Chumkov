"""XK paired-evidence scorer. All public coordinates are inclusive."""
import re
import math
from .product import token_rows64
from .sem64 import inspect64

_XHEAD=re.compile(r'(?m)^[ \t]*##[ \t]*\d+[ \t]*\r?(?:\n|$)')
_XTOK=re.compile(r'\S+')
_XEND=re.compile(r'[.;?!…]+[»”\'")\]}]*$')
_XWORD=re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+',re.U)
_XABBR=frozenset('г. гг. ст. н. ч. доц. др. р. см. т. д. т.д. т.е. им. е. ил. в. пр. проф. ул. руб. т.п. тыс. экз. млн. мин. с. стр.'.split())
_XFILL=frozenset(('с во в на от к у за и о да нет да не его это а для из по как уже бы об без ли что же или '
                  'они том для во были был было при там после может что ее так он из но даже из их чтобы тот это '
                  'она этот это такая этой есть является через между также таким которого своих эти могут который '
                  'например который которой котором которая только главных будет при если она эту все от до тем над однако').split())
_XMETA=('источник','текст','сведен','привед','фрагмент','информац','данн','представлен','документ','контекст','предостав')
_XCUES=(
 _XMETA,
 ('упомина','отсутств','говори','написан','содержа','содержи','указа','касает','описыва','слово','сообща'),
 ('можно','могут','возмож','скорее','вероят','существу','мог','может','могл','происходи','зависи','позвол'),
 ('следоват','однако','итак','также','помимо','кроме','поскольку','поэтому','например','особенно','таким','причин'),
 ('именно','абсолют','долж','необходим','только','всегда','всех','единствен','наиболее','самый','больш','особен','полност'),
 ('значител','широк','различн','влияни','важн','одним','перв','друг','явля','разви','использ','результат','включа'),
 ('был','стал','год','век','состав','период','числ','откры','появ','созда','называ','объем','имен','более','назва'),
)
_XNEG=frozenset('не ни нет без нельзя никогда никакой невозможно отсутствует запрещено запрещается недопустимо'.split())
_XDECLINE=('нет информац','нет данн','нет упомина','нет указан','нет сведени','не содер','не говор','не указан','не упомян','не сообщает','неизвест','отсутств','невозможно','не упомина','не представлен','недостаточно','не дан','не привод','сложно сказ','не раскры','нельзя опред','не опис','не уточн','нет ответ')
_XSUFFIX=('иями','ения','иями','ение','енный','ание','ных','ная','ным','ный','ность','ному','ого','его','ими','ыми','ями','ами','ках','ов','ой','ий','ым','им','ый','ую','ое','ая','ые','ая','ях','ах','ой','ом','ам','ия','ие','ем','ет','ть','яя','ся','ую','ьи','ов','ет','ут','ую','ке','а','ы','я','е','и','у','ю','о','ь')
_XALIASES={'лет':'год','года':'год','году':'год','годах':'год','годы':'год','годов':'год','человека':'человек','людей':'человек','люди':'человек'}
_XRHO=(.2,.4,.6,1.1)
_XGATES=tuple(i/100 for i in range(16,65,2))
def _windows(text,tokens,bound):
    groups=[];start=0
    for j,(_,h) in enumerate(tokens):
        raw=text[tokens[j][0]:h+1]
        done=j+1==len(tokens)
        stop=(_XEND.search(raw) and raw.lower() not in _XABBR and not (len(raw)==2 and raw[:1].isupper()))
        if done or stop or j-start+1>=bound or '\n' in text[h+1:tokens[j+1][0]]:
            groups.append((start,j+1));start=j+1
    return groups
def windows64(answer):
    coords=tuple((t.start(),t.end()-1) for t in _XTOK.finditer(answer))
    spans=_windows(answer,coords,72)
    if len(spans)>32:
        step=(len(spans)+31)//32
        spans=[(spans[i][0],spans[min(len(spans),i+step)-1][1]) for i in range(0,len(spans),step)]
    return coords,tuple(spans)
def _prefix(x):
    f=_XALIASES.get(x)
    if f is not None:return f
    if len(x)>=5 and x[0].isalpha():
        for h in _XSUFFIX:
            if len(x)-len(h)>=4 and x.endswith(h):return x[:-len(h)]
    return x
def _atoms(text,cache):
    records=[]
    for q in _XWORD.finditer(text):
        raw=q[0];x=raw.lower().replace('ё','е').replace(',','.')
        digit=raw[0].isdigit()
        proper=not digit and ((raw[0].isupper() and len(raw)>1 and bool(records)) or raw.isupper() and len(raw)>1)
        if x not in cache:cache[x]=_prefix(x)
        key=cache[x]
        important=digit or proper or (len(x)>=3 and x not in _XFILL)
        records.append((x,key,digit,proper,important))
    return records
def _support(doc,cache):
    coords=tuple((m.start(),m.end()-1) for m in _XTOK.finditer(doc))
    parts=_windows(doc,coords,72)
    support=[];locations={};allwords=set();links=set();fmt=set();bigrams=set()
    for i,(a,b) in enumerate(parts):
        l,h=coords[a][0],coords[b-1][1]
        words=_atoms(doc[l:h+1],cache)
        anchors=[z[1] for z in words if z[4]]
        keys={r[1] for r in words}
        for k in keys:locations.setdefault(k,[]).append(i)
        allwords.update(r[0] for r in words)
        forms=[x[0] for x in words]
        bigrams.update(zip(forms,forms[1:]))
        fmt.update(zip(anchors,anchors[1:]))
        for j,x in enumerate(anchors):
            links.update((k,x) for k in anchors[max(0,j-5):j])
        support.append((l,h,keys,any(x[0] in _XNEG for x in words),any(x[2] for x in words),{x[1] for x in words if x[2]}))
    return support,locations,allwords,bigrams,links,fmt,len(coords)
def _avg(x):
    return sum(x)/len(x) if x else 0.
def _weighted(x,n):
    return sum(a*b for a,b in zip(x,n))/sum(n)
def _finite(x):
    return min(1.,max(0.,x))
def _context(text,records,index,source):
    supp,loc,wset,bi,links,fmt,doclen=source
    forms=[k[0] for k in records]
    terms=[k for k in records if k[4]]
    keys=[k[1] for k in terms]
    m=max(1,len(terms));n=max(1,len(forms))
    voters={};denom=0.
    for x,key,digit,proper,_ in terms:
        places=loc.get(key,())
        wt=(1.5 if digit or proper else 1.)/(1+min(3,len(places)-1)*.30 if places else 1.)
        denom+=wt
        for i in places:voters[i]=voters.get(i,0.)+wt
    best=max(voters,key=voters.get,default=-1)
    score=voters.get(best,0.)/max(1.,denom)
    second=max((v for k,v in voters.items() if k!=best),default=0.)/max(1.,denom)
    if best>=0:lo,hi,dic,neg,num,numbers=supp[best]
    else:lo=hi=-1;dic=numbers=();neg=num=False
    escaped=sum(k not in loc for k in keys)/m
    single=sum(len(loc.get(k,()))==1 for k in keys)/m
    rare=sum(len(loc.get(k,()))==1 and k in dic for k in keys)/m
    out=sum(k not in dic for k in keys)/m
    unique=min(1.,len(set(k for k in keys if k not in loc))/8.)
    edit=int(any(x[0] in _XNEG for x in records)!=neg and score>=.45)
    facts=[k for _,k,d,_,_ in terms if d]
    names=[k for _,k,_,p,_ in terms if p]
    unknown=sum(k not in loc for k in facts)
    unheard=sum(k not in loc for k in names)
    conflict=bool((unknown or any(k not in numbers for k in facts)) and num and score>=.35)
    nc=sum(x not in wset for x in forms)/n
    joins=list(zip(keys,keys[1:]))
    joins_all=list(zip(forms,forms[1:]))
    big=sum(z not in bi for z in joins_all)/max(1,len(joins_all))
    missing=sum(z not in links for z in joins)/max(1,len(joins))
    reverse=sum((y,x) in links and (x,y) not in links for x,y in joins)/max(1,len(joins))
    split=sum((x,y) not in links and x in loc and y in loc for x,y in joins)/max(1,len(joins))
    fresh=sum(z not in fmt for z in joins)/max(1,len(joins))
    single_gap=sum(keys[i-1] in loc and keys[i] not in loc and keys[i+1] in loc for i in range(1,len(keys)-1))/m
    changed=0;longest=0;absent=0;gap=0
    for j,k in enumerate(keys):
        gap=gap+1 if k not in loc else 0
        absent=max(absent,gap)
        changed=changed+1 if j and (keys[j-1],k) in links else int(k in loc)
        longest=max(longest,changed)
    cue=[sum(x.startswith(p) for x in forms) for p in _XCUES]
    phrase=text.casefold().replace('ё','е')
    refusal=any(p in phrase for p in _XDECLINE)
    unknowns=int(cue[0]>0 and cue[1]>0 and refusal)
    related=int(text in index)
    numeric=int(unknown>0)
    prior=_finite(.09+.30*escaped+.20*nc+.20*big+.18*missing+.08*unique+.10*numeric+.10*conflict+.07*edit+
        .06*min(2,cue[4]+cue[5])-.09*score-.045*single-.22*unknowns-.12*refusal-.45*related)
    feats=(prior,score,score-second,second,rare,out,escaped,nc,big,missing,single,unique,reverse,split,fresh,
           single_gap,longest/m,absent/m,int(related),int(not joins),numeric,int(conflict),unknown/m,unheard/m,
           int(unknown>0 or unheard>0),int(unknown==0 and facts!=[]),len(names)/m,len(facts)/m,
           int(bool(names)),int(bool(facts)),int(neg),edit,unknowns,int(refusal),int(any(x in _XNEG for x in forms)),
           n/(n+25.),len(terms)/n,len(set(forms))/n,int(len(terms)==0),sum(len(x) for x in forms)/n/8.,
           int('?' in text),int(':' in text),int('«' in text or '"' in text),min(1.,text.count(',')/4),int('\n' in text),
           int(bool(forms) and forms[0] in ('нет','да','так','однако','согласно','поскольку','поэтому')),
           *(int(x>0) for x in cue),*(min(1.,x/3.) for x in cue))
    return feats,(lo,hi,score,second,rare)
def static64(doc,answer):
    clean=_XHEAD.sub('\n',doc)
    cache={};source=_support(clean,cache)
    coords,pieces=windows64(answer)
    if not coords:return None
    text=answer.strip()
    global_feat,_=_context(text,_atoms(text,cache),clean,source)
    units=[];witness=[];bounds=[]
    for i,j in pieces:
        l,h=coords[i][0],coords[j-1][1];s=answer[l:h+1]
        local,info=_context(s,_atoms(s,cache),clean,source)
        units.append(local);witness.append(info);bounds.append((l,h))
    n=[j-i for i,j in pieces]
    risk=[x[0] for x in units]
    y=len(coords);m=source[-1]
    nr=max(-2.,min(2.,math.log2(y/40.)))
    nd=max(-2.,min(2.,math.log2((m+1)/200.)))
    density=_weighted([x[18] for x in units],n)
    r=_finite(.50*global_feat[0]+.28*max(risk)+.22*_weighted(risk,n)+.055*nr+.06*nd-.14*density)
    gen=[*global_feat,r,nr,nd,nr-nd,y/(y+m),math.sqrt(y)/10,min(1.,len(n)/6.),
         density,int(len(n)==1),int(len(n)>2),int(y<=14),int(y>=40),nd*global_feat[0],nr*global_feat[0],
         int(text.endswith('.')),int(text[:1].isupper()),_weighted(risk,n),risk[-1]-risk[0]]
    for column in (0,1,6,8,20,21,33):
        active=[x[column] for x in units]
        gen.extend((max(active),min(active),_weighted(active,n),max(active)-min(active)))
    return coords,pieces,bounds,witness,units,gen,r,text in clean
def _pool(ch):
    cols=list(zip(*ch))
    return [_avg(x) for x in cols]+[max(x)-min(x) for x in cols]+[max(x) for x in cols]
def features64(ob,channels):
    coords,pieces,bounds,witness,units,gen,r,copy=ob
    assert len(coords)==len(channels)
    code=lambda arr:tuple(int(round(x*4096)) for x in arr)
    shared=_pool(channels);x=code(gen+shared)
    z=[];n=len(pieces)
    for j,(i,k) in enumerate(pieces):
        local=units[j]
        size=(k-i)/len(coords)
        extras=[r,gen[0],gen[6],gen[8],gen[63],gen[64],gen[69],size,int(j==0),int(j==n-1),
             int(n==1),j/max(1,n-1),max(0,n-1-j)/max(1,n-1)]
        for m in (0,1,6,7,8,9,18,20,33):
            v=local[m]
            left=units[j-1][m] if j else v
            right=units[j+1][m] if j+1<n else v
            extras.extend((v-gen[m],v-left,v-right))
        pool=_pool(channels[i:k])
        z.append(code([*local,*extras,*pool,*[a-b for a,b in zip(pool[:5],shared)]]))
    return x,z

def _softplus(x):
    return max(0.,x)+math.log1p(math.exp(-abs(x)))
def _sigmoid(x):
    return math.exp(-_softplus(-x))
def _states(z,c):
    # Z for a two-state linear chain with negative switch energy.
    fs=[z[0]];base=0.
    for emission in z[1:]:
        stay0=_softplus(fs[-1]-c);base+=stay0
        fs.append(emission+_softplus(fs[-1]+c)-c-stay0)
    logz=base+_softplus(fs[-1])
    backwards=0.;prob=[0.]*len(z)
    for j in reversed(range(len(z))):
        prob[j]=_sigmoid(fs[j]+backwards)
        lead=backwards+z[j]
        backwards=_softplus(lead+c)-c-_softplus(lead-c)
    return _finite(-math.expm1(-logz)),_finite(math.exp(min(0.,sum(z)-logz))),prob
def _opt(z,c):
    prev={(False,0):(0.,()),(True,1):(z[0],(0,))}
    for i,val in enumerate(z[1:],1):
        nxt={}
        for (on,last),(score,path) in prev.items():
            for choose in (0,1):
                key=(on or bool(choose),choose)
                proposal=(score+val*choose-c*(last!=choose),path+(i,) if choose else path)
                if key not in nxt or proposal[0]>nxt[key][0]:nxt[key]=proposal
        prev=nxt
    return max((value for (on,_),value in prev.items() if on),key=lambda u:u[0])[1]
def _join(bounds,ix):
    spans=[];last=-2
    for j in ix:
        if j==last+1:spans[-1]=(spans[-1][0],bounds[j][1])
        else:spans.append(bounds[j])
        last=j
    return tuple(spans)
def _apply(spans,action):
    if action[0]=='keep':return spans
    if action[0]=='clear':return ()
    assert action[0]=='add'
    l,h=action[1],action[2]-1
    return tuple(sorted([(x,y) for x,y in spans if y<l or x>h]+[(l,h)]))
def _scale(x,stats):
    return [max(-3.,min(3.,(a-m)*s)) for a,m,s in zip(x,stats[0],stats[1])]
def _linear(w,x):
    return w[-1]+math.fsum(a*b for a,b in zip(w,x))
def decode64(ob,features,action,model,key):
    cords,pieces,bounds,_,units,gen,r,literal=ob
    x,z=features
    head=model['heads'][str(key)]
    x0=_scale(x,model['gscale'])
    p,v,h=(_sigmoid(_linear(w,x0)) for w in head['global'])
    logits=[_linear(head['local'],_scale(row,model['lscale'])) for row in z]
    c=head['switch']
    a,u,s=_states(logits,c)
    t=_weighted(s,[y-x for x,y in pieces])
    risks=(p,.5*p+.5*a,.35*p+.35*a+.15*v+.15*t,.5*p+.3*a+.2*h,.65*p+.35*r)
    length=.05*max(-1.,min(1.,math.log2(len(cords)/40.)))
    scores=tuple(tuple(round(v-penalty,10) if not literal else -1. for penalty in (0.,length)) for v in risks)
    full=((bounds[0][0],bounds[-1][1]),)
    viterbi=_join(bounds,_opt(logits,c))
    peak=.6*max(s)
    focus=_join(bounds,[j for j,prob in enumerate(s) if prob>=peak])
    proposal=[full]
    for alpha in _XRHO:
        proposal.extend((full,full) if u+h>=alpha*(a+p) else (viterbi,focus))
    return scores,tuple(_apply(p,action) for p in proposal),_apply((),action)
def choose64(signals,recipe):
    _,method,penalty,cut,kind=recipe
    scores,props,empty=signals
    return props[kind] if scores[method][penalty]>=cut else empty
def infer64(doc,answer,model):
    """Short-input plugin. Public runtime handles longer inputs with its original E2."""
    if len(answer)>4096 or len(doc)>65536:raise ValueError('Dispatch to shared long-input E2')
    channels=token_rows64(answer,doc,theta=model['theta'])
    if not channels:return ()
    op=inspect64(doc,answer)
    if op[0]=='clear':return ()
    ob=static64(doc,answer)
    features=features64(ob,[t[2] for t in channels])
    return choose64(decode64(ob,features,op,model,model['recipe'][0]),model['recipe'])
