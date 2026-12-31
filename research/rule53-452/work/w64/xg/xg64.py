"""XG 64. Structured answer and interval policy. Standard library only.

The lexical channels and proposal features follow XA and wave 63. All
fitted parameters and normalizers belong to the supplied XG model.
Inference keeps every temporary lookup inside the current call.
"""
import math
import re
import zlib
from bisect import bisect_left

ENDINGS = (
    "иями", "ями", "ами", "ыми", "ими", "ов", "ев", "ий", "ый", "ая", "ое", "ые", "ей", "ом", "ем", "ах", "ях",
    "ую", "юю", "ия", "ии", "ой", "ть", "тся", "ться", "ешь", "ишь", "ует", "ают", "ять", "ать", "ить", "ла",
    "ло", "ли", "ет", "ут", "ют", "ит", "ат", "ят", "ся", "сь", "а", "е", "и", "о", "у", "ы", "ь", "я", "й",
)

EXCEPTIONS = {
    "россии": "росси",
    "россия": "росси",
    "люди": "люд",
    "человек": "человек",
    "годы": "год",
    "лет": "год",
    "года": "год",
    "году": "год",
    "время": "врем",
    "имени": "имен",
}

NUMBER_WORDS_DIGITS = {
    "ноль": "0", "один": "1", "одна": "1", "одно": "1", "два": "2", "две": "2", "три": "3",
    "четыре": "4", "пять": "5", "шесть": "6", "семь": "7", "восемь": "8", "девять": "9",
    "десять": "10", "одиннадцать": "11", "двенадцать": "12", "тринадцать": "13", "четырнадцать": "14",
    "пятнадцать": "15", "шестнадцать": "16", "семнадцать": "17", "восемнадцать": "18", "девятнадцать": "19",
    "двадцать": "20", "тридцать": "30", "сорок": "40", "пятьдесят": "50", "шестьдесят": "60",
    "семьдесят": "70", "восемьдесят": "80", "девяносто": "90", "сто": "100", "двести": "200",
    "триста": "300", "четыреста": "400", "пятьсот": "500", "тысяча": "1000", "тысячи": "1000",
    "тысяч": "1000", "миллион": "1000000", "миллиона": "1000000", "миллионов": "1000000",
    "миллиард": "1000000000", "миллиарда": "1000000000", "миллиардов": "1000000000",
}

ALIASES = {
    "км": "километр",
    "кг": "килограмм",
    "млн": "миллион",
    "млрд": "миллиард",
    "тыс": "тысяча",
    "гг": "год",
    "г": "год",
    "вв": "век",
    "в": "век",
    "проц": "процент",
    "руб": "рубль",
    "шт": "штука",
}


# Preserve suffix precedence and avoid testing unrelated final characters.
_ENDINGS_BY_LAST = {key: tuple(s for s in ENDINGS if s[-1] == key)
                    for key in {s[-1] for s in ENDINGS}}


def stem(token):
    lowered = token.lower()
    if lowered in EXCEPTIONS:
        return EXCEPTIONS[lowered]
    if lowered in ALIASES:
        lowered = ALIASES[lowered]
    if lowered in NUMBER_WORDS_DIGITS:
        return NUMBER_WORDS_DIGITS[lowered]
    for ending in _ENDINGS_BY_LAST.get(lowered[-1:], ()):
        if lowered.endswith(ending) and len(lowered) - len(ending) >= 4:
            return lowered[: -len(ending)]
    return lowered


_TOK = re.compile(r'\S+')
_HDR = re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')
_CLEAN = re.compile(r"[^\w.,/'+—–-]",re.UNICODE)
_DEC = re.compile(r'\d')
_END = re.compile(r"""[.!?…]["»')\]]*$""")
_SPLIT = re.compile(r'[\n\r]')
_ABBR = frozenset('г. гг. т. е. д. с. стр. кв. млн. тыс. в. вв. руб. др. им. см. н. доц. проф. п. ун-т. ул.'.split())
_STOP = frozenset(('это этою как так что этот того этом этом того тот для при его их ее от или когда если есть был были было была будет '
 'чтобы только уже более также мог этом как могут после быть она они из где может между над ещё но как который которая которое которые '
 'эти этом среди также по через такого может который при этом например либо какой ничего даже своих тех них тем том этот всех другой '
 'части его ее был стать чего там того может этом значит может даже стало всё него том они при этом тоже можно даже через особенно таких '
 'является находится имеет этом только еще при этом также таких какой некоторых другими случае виде более того').split())
_REF = ('нет информации','нет точн','не указан','не содержит','не упомина','нет данных','нет сведений','не предоставл',
 'не приводит','не называ','отсутствует','отсутствуют','не уточн','не опис','нет прям','не сообщ','не представлен',
 'неизвестн','недостаточ','невозможно','затруднительн','нельзя определ','трудно сказ','не могу','не удалось','уточните')
_SOURCE = ('документ','текст','контекст','информац','предоставлен','представленн','материал','сведен','согласно')
_MODAL = ('могут','может','часто','например','возможно','мог бы','в частности','зависит','обычно','иногда','в целом',
 'можно','различн','вероятн','предполож','некотор','включая','среди','как правило','считается','бывает','возможн','однако')
_CAUSE = ('так как','поскольку','поэтому','связано','способств','позволя','чтобы','вследствие','приводит','результат',
 'влияет','связи','в связи','из-за','благодаря','обеспеч','необходимо','для того','использу')
_NEG = frozenset('не нет никогда нигде нельзя запретил запрещено невозможно без отсутствует ни никто'.split())
_SCOPE = frozenset('все каждый всегда только исключительно любой некоторые иногда многие единственный первый последний самый'.split())
_PUN = "–-—_.,:;?!…«»[](){}“”\\\"'*=<>|/~+•●"
def _norm(token,cache):
    cached=cache.get(token)
    if cached is not None:
        return cached
    clean=token.strip(_PUN)
    name=int(bool(clean) and clean[0].isupper() and len(clean)>1)
    lower=clean.lower().replace('ё','е')
    digit=bool(_DEC.search(lower))
    if digit: lower=lower.replace(',','.')
    key=stem(lower) if len(lower)>3 and not digit else lower
    h=zlib.crc32((key or token).encode())&65535
    out=(lower,key,h,int(len(lower)>2 and lower not in _STOP or digit),int(digit),name)
    if len(cache)<16000 and len(token)<=256:cache[token]=out
    return out

def _segments(a):
    """One inclusive unit per sentence or line. Never split a protocol token."""
    st=0
    locations=[]
    units=[]
    last=0
    for m in _TOK.finditer(a):
        token=m.group()
        if locations and len(locations)>st and _SPLIT.search(a,last,m.start()):
            units.append((st,len(locations)))
            st=len(locations)
        locations.append((m.start(),m.end(),token))
        last=m.end()
        if (len(locations)-st>=96 or
                (_END.search(token) and not (token.lower() in _ABBR or
                 (len(token)==2 and token[0].isupper() and token[-1]=='.')))):
            units.append((st,len(locations)))
            st=len(locations)
        if len(locations)>=256:
            if st<len(locations):units.append((st,len(locations)))
            yield locations,units
            st=0
            locations=[]
            units=[]
    if locations:
        if st<len(locations):units.append((st,len(locations)))
        yield locations,units

def _next_counts(doc,rows,history):
    """Return exact mass cardinalities and position-specific context cosine.

    Positions of the same group share a logit. Group expansion is analytical.
    Projections in the aligned five-slot contexts use (offset, word bucket)
    coordinates. Causal gate sizes use no current or future answer symbol.
    """
    text,words,roots,pre,seq,dc,db,dt,anchors,before,after,signs,parts=doc
    n=len(seq)
    tail1=seq[-1] if n else -1
    tail2=(seq[-2]<<16|seq[-1]) if n>1 else -1
    hist,pairs,total,prev,older=history
    keys=[u[2] for u in rows]
    size=len(rows)
    lm=[]
    links=[]
    for i,h in enumerate(keys):
        pb=older<<16|prev
        p=prev<<16|h
        q=pb<<16|h
        dn=dc.get(prev,0)-(prev==tail1) if prev>=0 else 0
        tn=db.get(pb,0)-(pb==tail2) if pb>=0 else 0
        an=hist.get(prev,0)-1 if prev>=0 else 0
        hits=dc.get(h,0)
        du=db.get(p,0)
        dv=dt.get(q,0)
        j=-1
        cosine=0.
        part=-1
        if hits:
            if dv:
                j,part=after[q]
            elif du:
                j,part=before[p]
            elif i+1<size and (h<<16|keys[i+1]) in before:
                k,part=before[h<<16|keys[i+1]]
                j=k-1
            else:
                j,part=anchors[h]
            al=min(2,i)+min(2,size-i-1)+1
            dl=min(2,j)+min(2,n-j-1)+1
            equal=1
            if i and j and seq[j-1]==keys[i-1]:equal+=1
            if i>1 and j>1 and seq[j-2]==keys[i-2]:equal+=1
            if i+1<size and j+1<n and seq[j+1]==keys[i+1]:equal+=1
            if i+2<size and j+2<n and seq[j+2]==keys[i+2]:equal+=1
            cosine=equal/math.sqrt(al*dl)
        links.append((j,part))
        lm.append((n,dn,tn,total,an,hits,du,dv,hist.get(h,0),pairs.get(p,0),cosine))
        hist[h]=hist.get(h,0)+1
        if prev>=0:pairs[p]=pairs.get(p,0)+1
        older,prev=prev,h
        total+=1
    history[2:]=[total,prev,older]
    return lm,links

def channels(lm,theta):
    """One 5-D feature vector per protocol token. Exact normalized attention."""
    # Gate logits are b_i + c_i/(1+n_i); a zero-sized group is masked.
    exp=math.exp
    log=math.log
    offset=theta[:5]
    slope=theta[5:]
    features=[]
    for row in lm:
        norm=1.
        mass=0.
        pd=0.
        pa=1./65536
        entropy=0.
        outputs=1
        for i in range(5):
            n=row[i]
            if n:
                z=offset[i]+slope[i]/(1+n)
                weight=exp(z)
                norm+=weight
                entropy+=weight*(log(n)-z)
                outputs+=n
                evidence=weight*row[5+i]/n
                if i<3:
                    mass+=weight
                    pd+=evidence
                else:
                    pa+=evidence
        l=log(norm)
        probability=(pd+pa)/norm
        features.append(((l+entropy/norm)/log(outputs) if outputs>1 else 0.,
                         mass/norm,row[10],-log(probability),pd/(pd+pa)))
    return features

def docindex(source,cache,literal,identical):
    letters=[]
    one={}
    two={}
    three={}
    positions={}
    pairs={}
    triples={}
    prev=older=-1
    witness=_Witness(source)
    for loc,units in _segments(source):
        witness.add(loc,units,cache)
        if not identical:
            for l,r in units:
                literal.add(source[loc[l][0]:loc[r-1][1]])
        for _,_,raw in loc:
            item=cache.get(raw)
            h=item[2] if item is not None else _norm(raw,cache)[2]
            j=len(letters)
            position=(j,0)
            letters.append(h)
            positions[h]=position
            one[h]=one.get(h,0)+1
            if prev>=0:
                pair=prev<<16|h
                two[pair]=two.get(pair,0)+1
                pairs[pair]=position
                if older>=0:
                    triple=older<<32|pair
                    three[triple]=three.get(triple,0)+1
                    triples[triple]=position
            older,prev=prev,h
    return (None,None,None,None,letters,one,two,three,positions,pairs,triples,None,witness)
def prepare(a,d):
    src=_HDR.sub('\n',d)
    identical=a.strip() in src
    cache={}
    copied=set()
    idx=docindex(src,cache,copied,identical)
    history=[{},{},0,-1,-1]
    for loc,us in _segments(a):
        rows=[_norm(x,cache) for _,_,x in loc]
        lm,_=_next_counts(idx,rows,history)
        units=[]
        for l,r in us:
            start=loc[l][0]
            end=loc[r-1][1]
            units.append((l,r,start,end-1,identical or a[start:end] in copied))
        yield dict(bounds=units,coords=[(l,r-1) for l,r,_ in loc],lm=lm,witness=idx[-1]),rows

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

# Compact evidence about ordinary inflections, claims and quantities.
_CUES = tuple(re.compile(s, re.I) for s in (
    r'\b(?:по данным|по мнению|согласно|в тексте|документ\w*|источник\w*|информац\w*|контекст\w*)\b',
    r'\b(?:привод\w*|позволя\w*|поскольку|влия\w*|поэтому|результат\w*|связан\w*|причин\w*|вследств\w*|чтобы)\b',
    r'\b(?:мог\w*|мож\w*|например|включая|иногда|вероятн\w*|обычн\w*|различн\w*|некотор\w*|часто|возможно|зависит)\b',
    r'\b(?:перв\w*|единствен\w*|все|весь|кажд\w*|сам\w*|люб\w*|всегда|только|исключительно|любой)\b',
    r'\b(?:следует|нужно|необходим\w*|обяз\w*|долж\w*|нельзя|запре\w*|рекоменд\w*)\b',
    r'\b(?:однако|таким образом|по сути|тем не менее|в частности|в том числе|в целом|также|кроме того|в итоге|в результате)\b',
    r'\b(?:то есть|и др|и так далее|как правило|а именно|возможно|и т\.д|в основном|всего|вроде)\b',
    r'\b(?:его|их|ее|её|они|он|она|оно|котор\w*|эт\w*|так\w*)\b',
))
_CLAUSE=re.compile(r'[,;:—–](?:["»]*)$')
_TOKEN_NUMBER=re.compile(r'\d+(?:[.,]\d+)?')
_NEGATOR=frozenset('нет не нельзя запрещено отказано никогда исключена исключено отказался'.split())

ETAS=(0.,.4,.8)
COSTS=(0.,.12)
CUT=tuple(k/100. for k in range(10,91,5))
def _q(k):
    return tuple(round(x*4096.) for x in k)

def _mean(v):
    return math.fsum(v)/max(1,len(v))

def _summary(token_unit):
    roots=[w[1] for w in token_unit if w[3] and not w[4]]
    names=[w[1] for w in token_unit if w[3] and w[5] and not w[4]]
    nums=tuple(v.replace(',','.') for w in token_unit if w[4] for v in _TOKEN_NUMBER.findall(w[0]))
    return (frozenset(roots),tuple(names),nums,any(w[0] in _NEGATOR for w in token_unit),
            tuple(w[1] for w in token_unit if w[0]))

class _Witness:
    """Per-document alignment and bounded sentence retrieval. No shared cache."""
    def __init__(self,text):
        self.text=text
        self.positions={}
        self.inv={}
        self.forms=set()
        self.prefix=set()
        self.units=[]
        self.tok=[]
        self.ng3=set()

    def add(self,loc,units,cache):
        items=[_norm(raw,cache) for _,_,raw in loc]
        for t in items:
            word,term=t[:2]
            self.forms.add(word)
            if t[3]:
                self.prefix.add(word[:5])
                if len(word)>4:self.ng3.update(word[j:j+3] for j in range(min(64,len(word)-2)))
            locations=self.positions.setdefault(term,[])
            if len(locations)<32:locations.append(len(self.tok))
            self.tok.append(term)
        for l,r in units:
            packet=_summary(items[l:r])
            for term in sorted(packet[0]):
                idx=self.inv.setdefault(term,[])
                if len(idx)<32:idx.append(len(self.units))
            self.units.append(packet)

    def compare(self,rows,copied,refusal):
        roots,actors,nums,neg,order=_summary(rows)
        if copied or refusal:
            return (1.,1.,0.,0.,0.,0.,1.,0.)
        counts={}
        for _,k in sorted((len(self.inv[k]),k) for k in roots if k in self.inv)[:9]:
            for i in self.inv[k]:
                counts[i]=counts.get(i,0)+1
        best=(-1.,-1.,-1,-1000000)
        result=(0.,0.,0.,0.,0.,0.,0.,0.)
        for j in sorted(counts,key=lambda q:(-counts[q],q))[:12]:
            terms,names,values,op,other=self.units[j]
            shared=len(terms&roots)
            absent=len(roots)-shared
            outside=len(terms)-shared
            support=shared/max(1,len(roots))
            fit=shared/max(1,len(terms|roots))
            close=shared>=1 and absent<=1 and outside<=1
            conflict=bool(nums and values and not set(nums)<=set(values))
            reversed_roles=len(actors)>=2 and actors!=names and actors==names[::-1]
            extra_name=bool(set(actors)-set(names))
            exact=bool(order and order==other)
            if exact:return (1.,1.,0.,0.,0.,0.,1.,0.)
            force=bool(close and (
                 (absent==outside==0 and (neg!=op or conflict or reversed_roles))
                 or (shared>=2 and conflict)
                 or (shared>=2 and actors and names and extra_name and absent==outside==1)))
            key=(support,fit,int(not conflict and not extra_name and neg==op),-j)
            if key>best:
                best=key
                result=(support,fit,float(conflict),float(neg!=op),float(extra_name),
                        float(reversed_roles),0.,float(force))
        return result

    def anchors(self,rows):
        keys=[x[1] for x in rows]
        n=len(rows)
        prev=[-1]*n
        nxt=[-1]*n
        anchor=-1
        for i,u in enumerate(rows):
            prev[i]=anchor
            if u[3] and keys[i] in self.positions:anchor=i
        anchor=-1
        for i in range(n-1,-1,-1):
            nxt[i]=anchor
            if rows[i][3] and keys[i] in self.positions:anchor=i
        def nearest(j,neighbor,left):
            if neighbor<0:return 0.,0.
            loc=self.positions[keys[neighbor]]
            index=bisect_left(loc,j)
            before=j-loc[index-1] if index else 99999
            after=loc[index]-j if index<len(loc) else 99999
            gap=before if left else after
            if gap==0 and index+1<len(loc):gap=loc[index+1]-j
            return float(min(before,after)<=12),float(0<gap<=8)
        result=[]
        for i,row in enumerate(rows):
            w,k,h,content,num,name=row
            locs=self.positions.get(k)
            if locs:
                support=(0.,0.,0.,0.)
                for j in locs[:12]:
                    a,b=nearest(j,prev[i],True)
                    d,e=nearest(j,nxt[i],False)
                    new=(a+d,b+e,min(b,e),min(a,d))
                    if new>support:support=new
                    if support[1]==2:break
                tri=1.
            else:
                support=(0.,0.,0.,0.)
                if content and len(w)>4:
                    length=min(64,len(w)-2)
                    tri=sum(w[j:j+3] in self.ng3 for j in range(length))/length
                else:tri=0.
            result.append((int(w in self.forms),int(bool(locs)),int(w[:5] in self.prefix),tri,
                           support[0]*.5,support[1]*.5,support[2],support[3]))
        return result

def _novel(rows,lm,ch,aligned,lo,hi):
    n=hi-lo
    num=name=lost=m=extra=tri=bi=count=0
    missing=set()
    for i in range(lo,hi):
        w=rows[i]
        e=lm[i]
        bi+=i>lo and bool(e[6])
        tri+=i>lo+1 and bool(e[7])
        lost+=not e[5]
        if w[3]:
            count+=1
            if not e[5]:
                missing.add(w[1])
                m+=1
                num+=w[4]
                name+=i>lo and w[5]
                extra+=not aligned[i][2]
    M=lost/n
    B=1-bi/(n-1) if n>1 else M
    T=1-tri/(n-2) if n>2 else B
    U=m/max(1,count)
    N=m/(m+4)
    X=1.-_mean([x[2] for x in ch[lo:hi]])
    Y=1.-_mean([x[4] for x in ch[lo:hi]])
    H=_mean([x[0] for x in ch[lo:hi]])
    D=1.-_mean([x[1] for x in ch[lo:hi]])
    Z=_mean([min(1.,t[3]/14.) for t in ch[lo:hi]])
    K=.62*B+.12*T+.12*U+.08*X+.06*Y
    V=min(1.,.42*B+.15*T+.13*M+.10*N+.10*X+.05*Y+.05*min(1.,math.log1p(n)/4.394449)+.14*bool(num)+.06*bool(name))
    prior=.8*K+.06*(K+V)+.08*(.30*Y+.18*H+.10*D+.26*X+.16*Z)
    return prior,(M,B,T,U,N,X,Y,K,V,H,D,Z,min(1.,len(missing)/10.),extra/max(1,count),
                   float(num>0),float(name>0),num/n,name/n,math.log1p(m))

def _raw(b,rows,answer):
    doc=b['witness']
    states=[]
    for lo,hi,l,h,copied in b['bounds']:
        text=answer[l:h+1]
        states.append(doc.compare(rows[lo:hi],copied,abstains(text)))
    return b,rows,states,doc.anchors(rows)

def prepare64(doc,answer):
    return [_raw(b,rows,answer) for b,rows in prepare(answer,doc)]

def _propose(answer,b,units):
    """Enumerate actions in token coordinates, with an inclusive character form."""
    edges=b['bounds']
    coord=b['coords']
    n=len(coord)
    forced=[(x[0],x[1]) for i,x in enumerate(edges) if units[i][2]]
    hard=bool(forced)
    # Keep a protected citation or a clean refusal out of every proposal.
    protected=[x[:2] for x,u in zip(edges,units) if u[1]]
    seen={}
    def add(z):
        if len(seen)>=16:return
        out=[]
        for l,r in sorted([*z,*forced]):
            if out and l<=out[-1][1]:out[-1]=(out[-1][0],max(out[-1][1],r))
            else:out.append((l,r))
        if protected:
            filtered=[]
            for lo,hi in out:
                cursor=lo
                for a,c in protected:
                    if c<=cursor:continue
                    if a>=hi:break
                    if cursor<a:filtered.append((cursor,a))
                    cursor=max(cursor,c)
                    if cursor>=hi:break
                if cursor<hi:filtered.append((cursor,hi))
            out=filtered
        if out:seen[tuple(out)]=None
    active=[j for j,u in enumerate(units) if not u[1]]
    if not active:return (),False
    add(((0,n),))
    if hard:add(())
    m=len(edges)
    ordered=sorted(active,key=lambda j:(-units[j][0],-int(units[j][2]),j))
    for j in ordered[:6]:add((edges[j][:2],))
    for j in ordered[:2]:
        if j+1<m:add(((edges[j][0],edges[j+1][1]),))
        if j>0:add(((edges[j-1][0],edges[j][1]),))
    if len(ordered)>1:add((edges[ordered[0]][:2],edges[ordered[1]][:2]))
    for j in ordered[:2]:
        if j+1<m:add(((0,edges[j][1]),))
        if j>0:add(((edges[j][0],n),))
    lo,hi=edges[ordered[0]][:2]
    first=lo
    for j in range(lo+2,hi-3):
        l,h=coord[j]
        if _CLAUSE.search(answer[l:h+1]):
            if j+1-first>=3:
                add(((first,j+1),))
                add(((j+1,hi),))
                first=j+1
    return tuple(seen),hard

def _spanfeat(ranges,unit_ranges,tok,unit_rows,n,support):
    """Compact averages over selected and unselected text, independent of labels."""
    mask=bytearray(n)
    for l,r in ranges:mask[l:r]=b'\1'*(r-l)
    inside=[j for j,v in enumerate(mask) if v]
    outside=[j for j,v in enumerate(mask) if not v]
    count=len(inside)
    def avg(ids):
        if not ids:return (0.,)*len(tok[0])
        return tuple(math.fsum(x)/len(ids) for x in zip(*(tok[j] for j in ids)))
    pos=avg(inside)
    neg=avg(outside)
    matched=[u for (l,r,*_),u in zip(unit_ranges,unit_rows) if any(mask[l:r])]
    overlap=[min(int(u[1]),1) for u in matched]
    inf=[v[0] for v in matched]
    return (count/n,math.log1p(count),len(ranges),inside[0]/n,(n-1-inside[-1])/n,
            int(not inside[0]),int(inside[-1]==n-1),len(matched),min(inf),max(inf),_mean(inf),
            min(overlap),max(overlap),_mean(overlap),int(any(v[2] for v in matched)),
            _mean([v for j,v in enumerate(support) if mask[j]]),*pos,*neg,
            *(u-v for u,v in zip(pos,neg)))

def design64(answer,entry,theta):
    """One global row, conditional rows, fixed prior, forced marker and channels."""
    b,rows,states,evidence=entry
    lm=b['lm']
    ch=channels(lm,theta)
    coords=b['coords']
    n=len(rows)
    nd=lm[0][0]
    bounds=b['bounds']
    u,core=_novel(rows,lm,ch,evidence,0,n)
    local=[]
    unitinfo=[]
    token=[]
    supports=[]
    for z,state in zip(bounds,states):
        lo,hi,l,h,direct=z
        risk=(u if hi-lo==n else _novel(rows,lm,ch,evidence,lo,hi)[0])
        match=bool(state[6])
        hard=bool(state[7])
        score=(0. if match else 1. if hard else risk)
        local.append((score,match,hard))
        unitinfo.append((score,(hi-lo)/n,*state))
        for j in range(lo,hi):
            w=rows[j]
            anchor=evidence[j]
            t=lm[j]
            token.append((int(w[3]),w[4],w[5],int(not t[5]),int(not t[6]),int(not t[7]),
                         int(t[5]==1),int(w[3] and not t[5]),int(w[4] and not t[5]),
                         int(w[5] and not t[5]),*ch[j],*anchor,score,*state[:4]))
            supports.append(state[0])
    s=answer[coords[0][0]:coords[-1][1]+1]
    low=s.lower()
    cues=[len(regex.findall(low)) for regex in _CUES]
    longest=run=0
    for t in lm:
        run=0 if t[5] else run+1
        longest=max(longest,run)
    style=(len(s)/n,len(s)/(1+len(b['witness'].text)),int(':' in s),int('*' in s),int('?' in s),
           s.count(','),s.count('\n'),s.count('"')+s.count('«'),s.count('('),int(abstains(s)),
           int(bool(_REFUSAL.search(s))),int(bool(_CONTRAST.search(s))),
           sum(x in low for x in _SOURCE),sum(x in low for x in _CAUSE),
           sum(x in low for x in _MODAL),*cues,*(v/n for v in cues))
    measures=[]
    for column in zip(*unitinfo):
        measures.extend((_mean(column),min(column),max(column),column[-1]-column[0]))
    content=[evidence[i] for i,w in enumerate(rows) if w[3]]
    topology=[_mean(c) for c in zip(*content)] if content else [0.]*8
    near=[min(c) for c in zip(*content)] if content else [0.]*8
    changed=sum(1 for i,w in enumerate(rows) if w[3] and not evidence[i][1] and not evidence[i][2])
    covered=sum(float(u[1])*(r-l) for u,(l,r,*_) in zip(local,bounds))/n
    peak=max(v[0]*(r-l)/(r-l+5) for v,(l,r,*_) in zip(local,bounds))
    prose=bool(cues[1] or cues[2])
    listing=len(bounds)>2 or '\n' in s or '*' in s
    r=max(-2.,min(2.,math.log2(n/40.)))
    d=max(-2.,min(2.,math.log2(max(1,nd)/200.)))
    adjusted=max(u-.18*covered,peak-.04)+.035*listing+.03*prose-.03*r+.03*d
    prior=.395+.385*math.tanh(3.2*(adjusted-.625))
    global_vec=(n,math.log1p(n),math.log1p(nd),r,d,r-d,n/max(1,nd),len(bounds),n/len(bounds),
                longest/(longest+2),changed/max(1,len(content)),len(content)/n,
                len({w[1] for w in rows if w[3]})/max(1,len(content)),covered,peak,u,adjusted,prior,
                *core,*style,*measures,*topology,*near,
                *(_mean(c) for c in zip(*token)))
    actions,forced=_propose(answer,b,local)
    lst=[]
    for action in actions:
        x=_spanfeat(action,bounds,token,local,n,supports)
        spans=tuple((coords[l][0],coords[r-1][1]) for l,r in action)
        tokens=sum(r-l for l,r in action)
        prior_scaled=4.*(prior-.395)
        extra=(x[0]*prior_scaled,x[0]*r,x[10]*prior_scaled,
               float(tokens==n),max(0,tokens-38)/38.)
        lst.append((spans,tokens,_q((*x,*extra))))
    return _q(global_vec),lst,prior,forced,n,ch

def standardize64(row,norm):
    mean,inv=norm
    return tuple(round(max(-3.,min(3.,(v/4096.-m)*a))*4096.)
                 for v,m,a in zip(row,mean,inv,strict=True))

def prior64(h,alpha):
    h=max(.01,min(.99,h))
    return -.55+alpha*max(-2.,min(2.,math.log(h/(1.-h))+.55))

def region64(length,total,count):
    return .4*math.log1p(length/total)+.25*float(length==total)-.3*(count-1)

def _dot(beta,x):
    return sum(u*v for u,v in zip(beta,x,strict=True))

def _normalized(item,scales):
    global_vec,actions,h,forced,n,_=item
    x=standardize64(global_vec,scales[0])
    entries=tuple((spans,b,standardize64(local,scales[1]),
                   round(region64(b,n,len(spans))*1_000_000))
                  for spans,b,local in actions)
    return x,entries,h,forced,n

def _score(sample,head):
    x,entries,h,forced,n=sample
    alpha,beta0,beta,gamma=head
    answer_raw=round(prior64(h,alpha)*1_000_000)+beta0
    y=(answer_raw*4096+_dot(beta,x))/4_096_000_000
    p=1./(1.+math.exp(-max(-60.,min(60.,y))))
    actions=tuple((spans,b,(prior*4096+_dot(gamma,local))/4_096_000_000)
                  for spans,b,local,prior in entries)
    return p,actions,forced,n

def scores64(item,model,keys=None):
    sample=_normalized(item,model['scales'])
    heads=model['heads']
    if keys is None:keys=heads
    return {key:_score(sample,heads[key]) for key in keys}

def _best(scored,eta):
    p,entries,force,n=scored
    if not entries:return (),0.,0.,False
    best=-math.inf
    chosen=()
    penalty=0.
    for spans,b,z in entries:
        utility=round(z-eta*(b/n+.5*max(0,b-38)/38.),10)
        if utility>best:
            best=utility
            chosen=spans
            penalty=max(0,b-38)/b
    return chosen,p,penalty,force

def choose64(scores,recipe):
    key,eta,cost,cut=recipe
    chosen,p,extra,force=_best(scores[str(key)],eta)
    return chosen if force or round(p-cost*extra,10)>cut else ()

def infer_many64(document,answer,model,recipes):
    """Evaluate multiple locked policies on one input using shared immutable features."""
    if not isinstance(document,str) or not isinstance(answer,str):
        raise TypeError('Expected text document and answer')
    if len(document)>65536 or len(answer)>4096:
        raise ValueError('Larger inputs require the shared Q-18651 long-input path')
    if model['schema']!='xg64.1':raise ValueError('Unexpected XG schema')
    requested=tuple(recipes)
    keys=tuple(dict.fromkeys(str(row[0]) for row in requested))
    output=[[] for _ in requested]
    vectors=[]
    for block in prepare64(document,answer):
        item=design64(answer,block,model['theta'])
        vectors.extend(item[-1])
        z=scores64(item,model,keys)
        for spans,row in zip(output,requested):
            spans.extend(choose64(z,row))
    return tuple(map(tuple,output)),tuple(vectors)

def infer_features64(doc:str,answer:str,model:dict):
    """Return inclusive spans and five evidence channels per protocol token."""
    spans,vectors=infer_many64(doc,answer,model,(model['recipe'],))
    return spans[0],vectors

def infer64(doc:str,answer:str,model:dict)->tuple[tuple[int,int],...]:
    """Return zero-based inclusive spans with no persistent request state."""
    return infer_features64(doc,answer,model)[0]
