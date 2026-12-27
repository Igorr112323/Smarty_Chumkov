"""Directional entailment and local support for a conditional copy language model."""
import re
import facts63 as f
import resolve63 as res
import ground63 as base
import lean63 as lean
import monotone63 as mon
import density63 as den

_UNITS=(('миллиметр','мм',1,'length'),('сантиметр','см',10,'length'),('дециметр','дм',100,'length'),
    ('метр','м',1000,'length'),('километр','км',1000000,'length'),('грамм','гр',1000,'weight'),
    ('миллиграмм','мг',1,'weight'),('килограмм','кг',1000000,'weight'),('тонн','т',1000000000,'weight'),
    ('секунд','сек',1,'period'),('минут','мин',60,'period'),('час','ч',3600,'period'),('суток','сут',86400,'period'),
    ('сутк','сут',86400,'period'),('миллилитр','мл',1,'volume'),('литр','л',1000,'volume'),
    ('процент','%',1,'ratio'),('рубл','руб',100,'rubles'),('копей','коп',1,'rubles'))
_MONTHS=('январ','феврал','март','апрел','мая','июн','июл','август','сентябр','октябр','ноябр','декабр')
_ABBR={'янв':1,'фев':2,'февр':2,'мар':3,'апр':4,'май':5,'авг':8,'сен':9,'сент':9,'окт':10,'нояб':11,'дек':12}
_PASSIVE=re.compile(r'\b(?:обусловлен\w*|вызван\w*|объясня\w*|порожден\w*|спровоцирован\w*|связан\w* с|вследствие|из-за)\b',re.I)
_ACTION=re.compile(r'\b(?:передан[оаы]?|отправлен[оаы]?|награжден[оаы]?|получен[оаы]?|направлен[оаы]?|подписан[оаы]?|выдан[оаы]?|построен[оаы]?|основан[оаы]?)\b',re.I)
_NEG_BIND=re.compile(r'\bне\s+(?!только\b|люб\w*\b|кажд\w*\b|все\b|более\b|менее\b|раньше\b|позднее\b)([а-яa-z]+)',re.I)
_DATE=re.compile(r'\b([0-3]?\d)[./]([01]?\d)[./](\d{4})\b')
_WORDS=re.compile(r'\b(?:янв|фев|мар|апр|мая|май|ию[нл]|авг|сен|окт|ноя|дек)|\d|%|\b(?:один|дв[ае]|тр[ие]|четыр|пят|шест|сем|восем|девят|десят|одиннадц|двенадц|тринадц|сорок|сто|тысяч|миллион)',re.I)
_MARK=re.compile(r'(?:^|[\s,])(?:однако|хотя|но|зато|тем не менее|при этом|впрочем)\s+',re.I)

def multiply(value,scale):
    if len(value)>96:return value
    v=value.lstrip('+-')
    whole,_,frac=v.partition('.')
    if not (whole+frac).isdigit():return value
    amount=str(int(whole+frac)*scale).rjust(len(frac)+1,'0')
    y=(amount[:-len(frac)]+'.'+amount[-len(frac):]).rstrip('0').rstrip('.') if frac else amount
    return ('-' if value.startswith('-') and y!='0' else '')+y
def unit(s):
    for start,abbr,scale,name in _UNITS:
        if s==abbr or s.startswith(start) and s[len(start):] in ('','ь','ы','а','ов','ок','я','е','у','ах','ам','ами','ой','и','ек','ей','ом','ях','ем','ю','у','ка','ки'):
            return scale,name
    return 0,''
def month(s):
    if s in _ABBR:return _ABBR[s]
    for j,root in enumerate(_MONTHS,1):
        if s.startswith(root) and s[len(root):] in ('','я','ь','а','е','ю','ем','ом'):return j
    return None
def quantity(text):
    text=text.replace('ё','е').replace('Ё','Е')
    if not _WORDS.search(text):return text
    def convert(m):
        day,mo,year=m.groups()
        v=int(mo)
        return day+' month'+chr(96+v)+' '+year if 1<=v<=12 else m.group()
    text=_DATE.sub(convert,text)
    raw=f._SYMS.findall(text)
    words=[z.lower() for z in raw]
    nums=f.NUMBER_WORDS_DIGITS
    parts=[]
    i=0
    while i<len(words):
        z=words[i];key=raw[i];i+=1
        if z in nums or z in f._NUMBER_CASE:
            q=int(nums.get(z,f._NUMBER_CASE.get(z)))
            while i<len(words) and words[i] in nums and q>=20 and q%10==0:
                v=int(nums[words[i]])
                if v==0 or (v>=10 if q%100 else v>=100):break
                q+=v;i+=1
            value=str(q)
        elif z[-1:].isdigit():value=f.number(z,0)[1:]
        else:
            idx=month(z)
            parts.append('month'+chr(96+idx) if idx else key)
            continue
        if i<len(words) and words[i] in f._MULT:
            value=f.number(value,f._MULT[words[i]])[1:];i+=1
        scale,name=unit(words[i]) if i<len(words) else (0,'')
        if scale:
            value=multiply(value,scale)
            i+=1
        parts.append(value)
        if name:parts.append(name)
    return ' '.join(parts)
def directional(t,cache):
    raw=quantity(t)
    parsed=f.parse(raw,cache)
    terms,nums,names,ops,signs,seq,pivots,cause=parsed
    p=_PASSIVE.search(raw)
    if p and p.start()>0:
        x=f.parse(raw[:p.start()],cache,False)[0]
        y=f.parse(raw[p.end():],cache,False)[0]
        if x and y:cause=(y,x)
    if _ACTION.search(raw) and len(seq)>2:
        # In an explicit passive clause the last participant can be the agent.
        if len(names)>1 and seq[-1] in names:
            seq=(seq[-1],)+seq[1:-1]+(seq[0],)
    targets=frozenset(f.semantic_key(m[1].lower())[0] for m in _NEG_BIND.finditer(raw))-frozenset({''})
    return (terms,nums,names,ops,signs,seq,pivots,cause),targets
def regions(t):
    for start,end in f.split(t):
        # Keep adversative conjunctions on the second claim and never split a number.
        cursor=start
        for m in _MARK.finditer(t,start,end+1):
            if m.start()>cursor and mon._REFUSAL.search(t,cursor,m.start()):
                stop=m.start()
                while stop>cursor and t[stop-1].isspace():stop-=1
                if stop>cursor:yield cursor,stop-1
                cursor=m.end()
        if cursor<=end:yield cursor,end
def upper(x,y):
    a,ta=x
    b,tb=y
    vocab=a[0]
    d=b[0]
    n=len(vocab&d)
    missing=len(vocab)-n
    extra=len(d)-n
    item,rank=f.judge(a,b)
    close=n and missing<=1 and extra<=1
    if close:
        if ta and tb and ta!=tb and ta|tb<=vocab&d:item='contradiction'
        if a[1] and b[1] and a[1]!=b[1] and (not set(a[1])<=set(b[1]) or
             len(a[1])==len(b[1]) and a[0]==b[0] and not a[2]):item='number'
        if a[1] and b[1] and a[3]&{'gt','lt'} and b[3]&{'ge','le'}:item='scope'
        if a[2] and a[2]==b[2] and len(a[2])>=2:
            left=[v for v in a[5] if v in a[2]]
            right=[v for v in b[5] if v in a[2]]
            if left!=right and left==right[::-1] and a[4]==b[4]:item='contradiction'
        if not item and n>=2 and missing==extra==1 and a[5][:-1]==b[5][:-1]:
            item='entity'
    if item=='=':return item,4,rank
    level=0
    if item:
        if close:
            strong=(missing==extra==0 or n>=2 and (a[1] or a[2] or a[6]) or item=='entity' and n>=1 and missing==extra==1)
            level=3 if strong else 2
        elif not missing and n>=2 and item in ('contradiction','temporal','number','scope'):level=1
        if f.causal(a,b)<0:level=3
    return item,level,rank

class Context:
    def __init__(self,text):
        self.words=set()
        self.nums=set()
        self.cache={}
        self.by={}
        self.docs=[]
        self.raw=[]
        self.literals=set()
        for l,r in regions(text):
            clause=text[l:r+1]
            if clause in self.literals:continue
            j=len(self.raw)
            self.literals.add(clause)
            self.raw.append(clause)
            record=directional(clause,self.cache)
            self.docs.append(record if j<4096 else None)
            a=record[0]
            self.words.update(a[0])
            self.nums.update(a[1])
            for term in a[0]|set(a[1]):
                if term not in self.by:self.by[term]=[j]
                else:
                    row=self.by[term]
                    if row is None:continue
                    if len(row)<32:row.append(j)
                    else:self.by[term]=None
    def find(self,x):
        hits={}
        words=x[0][0]|set(x[0][1])
        for _,term in sorted((len(self.by[v]),v) for v in words if self.by.get(v))[:7]:
            for j in self.by[term]:hits[j]=hits.get(j,0)+1
        for j in sorted(hits,key=lambda i:(-hits[i],i))[:7]:
            yield self.docs[j] or directional(self.raw[j],self.cache)
    def match(self,text,previous):
        if text in self.literals or f.neutral(text):return '=',4
        pair=directional(text,self.cache)
        a=pair[0]
        verdict=''
        priority=-1
        value=0
        for candidate in self.find(pair):
            item,v,score=upper(pair,candidate)
            if item=='=':return item,4
            if item and (priority==-1 or (v,score)>priority):
                priority=(v,score);verdict=item;value=v
        novel=set(a[1])-self.nums
        covered=len(a[0]&self.words)
        missing=len(a[0])-covered
        if novel and (covered>=2 and missing<=1 or covered and not missing):
            value=max(value,2)
            if not verdict:verdict='temporal' if 'год' in a[0] else 'number'
        if (previous and (a[6] or a[1] or a[2]) and missing>=2 and covered*2<=len(a[0])):
            value=max(value,2)
            if not verdict:verdict='unsupported_addition'
        if not a[0] and not novel:return '=',4
        return verdict,value
def statements(a,d):
    doc=base._HDR.sub('\n',d)
    if a.strip() in doc:return [(0,len(a)-1,'=',4)] if a else []
    src=Context(doc)
    result=[]
    memo={}
    previous=False
    for l,r in regions(a):
        clause=a[l:r+1]
        key=(clause,previous)
        if key in memo:tag,v=memo[key]
        else:
            tag,v=src.match(clause,previous)
            if len(memo)<8192:memo[key]=(tag,v)
        previous=tag=='='
        result.append((l,r,tag,v))
    return result

def harmonize(raw,m,policy):
    if policy!=2:return res.harmonize(raw,m[:6],policy)
    if m[2]:return ()
    if m[1]:return tuple(m[3])
    out=[]
    j=0
    owner=-1
    for l,r,tag,level in m[6]:
        if tag=='=':owner=-1;continue
        if level>=2:
            out.append((l,r))
            owner=-1
            continue
        while j<len(raw) and raw[j][1]<l:j+=1
        z=j
        while z<len(raw) and raw[z][0]<=r:
            left,right=raw[z]
            if z==owner:out[-1]=out[-1][0],min(right,r)
            else:out.append((max(l,left),min(r,right)))
            owner=z
            z+=1
    return tuple(out)
def penalty(ch):
    return sum(.30*(1-p)+.18*h+.10*(1-d)+.26*(1-c)+.16*min(z/14.,1.) for h,d,c,z,p in ch)/len(ch)
def mix(v,x):
    return (.875*v[0]+.125*x,.70*v[0]+.30*x,.8*v[2]+.2*x)
def inputs(a,b,rows,events,theta):
    d,ch=lean.data(a,b,rows,theta)
    return features(d,ch,events),ch
def features(d,ch,events):
    bounds,delta,u,v=d
    m=res.data(events,bounds)+(tuple(events),)
    broad=mix(u,penalty(ch))
    local=tuple(zip(*(mix(x,penalty(ch[l:r])) for x,(l,r,*_) in zip(zip(*v),bounds))))
    rates=[res.modulation(x,bounds,y,m[0]) for x,y in zip(local,broad)]
    return (bounds,delta,rates,local,m)
def decide(pred,recipe):
    key,term,mod,cut,local,extent,policy=recipe
    bounds,delta,rates,values,modifiers=pred
    raw=()
    if rates[key][mod]>=cut+delta[term]:
        raw=base.offsets(bounds,den.options(bounds,values[key],local)[extent])
    return harmonize(raw,modifiers,policy)

