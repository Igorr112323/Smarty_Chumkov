"""AA. Resolve directed conditions when the main predicate can be aligned."""
import re
import math
from .entry63 import _lib_facts as f
from .entry63 import _lib_scope as sc
from .entry63 import _lib_ground as base
from .entry63 import _lib_resolve as res
from . import dual64 as du
from .entry63 import _lib_reach as q

_CLAUSE=re.compile(r'\b(?:только\s+если|даже\s+если|если|за\s+исключением|при\s+(?:условии|наличии|соблюдении|получении|предъявлении|отсутствии|выполнении)|в\s+случае|до\s+тех\s+пор\s*,?\s*пока|кроме|за\s+вычетом|лишь\s+при|только\s+при|при\s+том\s+условии|при\s+достижении)\b',re.I)
_LIMIT=re.compile(r'\b(?:на\s+условиях|при\s+подаче|в\s+пределах|после\s+(?:регистрации|одобрения|получения|проверки|предъявления|подтверждения))\b',re.I)
_ABSENT=re.compile(r'\b(?:не\s+(?:обязан\w*|должн\w*|обязательн\w*|требуется)|без\s+обязанности|необязательно|не\s+требу\w*)\b',re.I)
_FORBIDDEN=re.compile(r'\b(?:запре\w+|нельзя|недопустим\w*|исключает\w*|не\s+(?:вправе|разреш\w+|допуск\w+))\b',re.I)
_OBLIGED=re.compile(r'\b(?:должен|должн\w+|обязан\w*|необходимо|требуется|следует|подлежит|обязательно)\b',re.I)
_POSSIBLE=re.compile(r'\b(?:может|могут|могла|могли|могло|по\s+оценке|по\s+прогнозу|ожид\w*|планир\w*|вероятн\w*|возмож\w*|предполож\w*|не\s+исключ\w+|собира\w+|намерен\w*|допускается|запланир\w+|проект\w*\s+предусматривает)\b',re.I)
_DONE=re.compile(r'\b(?:уже|заверш\w+|исполне\w+|выполн\w+|состоял\w+|прош[её]л|прошл[аио]|нача[лт]\w*|реализова\w+|достиг\w+|получи\w+|произош\w+|сдела\w+|провед\w+|пров[её]л\w*|введ[её]н\w*|утвер\w+|заключ[её]н\w*)\b',re.I)
_APPROX=re.compile(r'\b(?:около|порядка|примерн\w+|приблизительн\w+|ориентировочн\w+|почти|чуть\s+(?:более|меньше))\b',re.I)
_APPL=re.compile(r'\b(?:ровно|точно|строго|в\s+точности|всегд[аы]|обязательно|независимо|в\s+любом\s+случае|без\s+условий|автоматически)\b',re.I)
_RANGED=re.compile(r'\b(?:от\s+\d+[^.,;\n]{0,35}\s+до\s+\d+|не\s+(?:позднее|ранее)|в\s+интервале)\b',re.I)
_DEFS=re.compile(r'\b(?:как\s+минимум|по\s+меньшей\s+мере|не\s+меньше|не\s+ниже|не\s+менее)\b',re.I)
_CEILING=re.compile(r'\b(?:как\s+максимум|не\s+более|не\s+больше|не\s+выше|не\s+превышает)\b',re.I)
def mode(t):
    if _ABSENT.search(t):return 'optional'
    if _FORBIDDEN.search(t):return 'ban'
    if _OBLIGED.search(t):return 'must'
    return ''
def limit(t):
    m=_CLAUSE.search(t) or _LIMIT.search(t)
    if not m:return '',t
    if m.start()<=2:
        p=t.find(',',m.end())
        body=t[p+1:] if p>=0 else ''
    else:body=t[:m.start()]
    return m.group().lower(),body
def flags(t):
    return (mode(t),limit(t),bool(_POSSIBLE.search(t)),bool(_DONE.search(t)),bool(_APPROX.search(t)),
            bool(_APPL.search(t)),bool(_RANGED.search(t)),bool(_DEFS.search(t)),bool(_CEILING.search(t)))
def ensure(a,x,b,source,tag,k,cache):
    terms,nums,names,ops,signs,seq,pivots,cause=a
    vocab,amount,actors,other,polarity,way,heads,reason=b
    common=terms&vocab
    if not common:return tag,k
    n=len(common)
    missing=len(terms)-n
    extra=len(vocab)-n
    m,(condition,core),poss,done,ap,force,interval,ge,le=x
    control,(restriction,head),may,complete,approx,certain,bounded,lo,hi=source
    tight=missing<=1 and extra<=1 and (not missing or n>=2)
    if restriction and not condition and head:
        subject=f.parse(head,cache,False)[0]
        if subject and subject<=terms and len(terms-subject)<=1 and (len(subject)>=2 or force or m):
            return 'omission',3
    if not tight:return tag,k
    if m and control and m!=control:return ('contradiction' if 'ban' in (m,control) else 'scope'),3
    if may and not poss and not complete and (done or force) and n>=2:return 'temporal',3
    if nums and amount:
        if approx and not ap and (force or n>=2):return 'scope',3
        if bounded and not interval and len(nums)<len(amount) and not missing:return 'omission',3
        if not set(nums)<=set(amount):return ('temporal' if 'год' in terms else 'number'),3
        if (lo and le) or (hi and ge):return 'scope',3
        if (ge and lo or hi and le) and terms==vocab and nums==amount and signs==polarity:
            if not (ops^other)-{'ge','gt','le','lt','neg'}:return '=',4
        if 'год' in common and len(nums)==len(amount) and set(nums)==set(amount) and nums!=amount:
            if seq!=way and terms==vocab:return 'temporal',3
    if terms==vocab and nums==amount:
        if bool('neg' in ops)!=bool('neg' in other) and not (lo or hi or le or ge):
            return 'contradiction',3
        if signs==polarity and f.causal(a,b)>0 and ops==other:return '=',4
        if len(actors&names)>=2 and live_roles(seq,names)!=live_roles(way,actors):
            if live_roles(seq,names)==live_roles(way,actors)[::-1] and pivots and heads:return 'contradiction',3
    if tag=='entity' and k>=2 and len(names^actors)>0 and n>=2 and pivots and heads:
        return tag,3
    return tag,k

def live_roles(seq,names):return tuple(v for v in seq if v in names)
class Context(sc.Context):
    def __init__(self,text):
        super().__init__(text)
        self.side={}
    def candidates(self,x):
        hits={}
        words=x[0][0]|set(x[0][1])
        for _,term in sorted((len(self.by[v]),v) for v in words if self.by.get(v))[:7]:
            for j in self.by[term]:hits[j]=hits.get(j,0)+1
        for j in sorted(hits,key=lambda i:(-hits[i],i))[:7]:
            y=self.docs[j] or sc.directional(self.raw[j],self.cache)
            info=self.side.get(j)
            if info is None:
                info=flags(self.raw[j])
                if len(self.side)<4096:self.side[j]=info
            yield y,info
    def match(self,text,previous):
        if text in self.literals or f.neutral(text):return '=',4
        pair=sc.directional(text,self.cache)
        a=pair[0]
        x=flags(text)
        verdict=''
        priority=None
        value=0
        for candidate,info in self.candidates(pair):
            tag,v,score=sc.upper(pair,candidate)
            tag,v=ensure(a,x,candidate[0],info,tag,v,self.cache)
            if tag=='=':return tag,4
            if tag and (priority is None or (v,score)>priority):
                priority=(v,score);verdict=tag;value=v
        novel=set(a[1])-self.nums
        covered=len(a[0]&self.words)
        missing=len(a[0])-covered
        if novel and (covered>=2 and missing<=1 or covered and not missing):
            value=max(value,2)
            if not verdict:verdict='temporal' if 'год' in a[0] else 'number'
        if previous and (a[6] or a[1] or a[2]) and missing>=2 and covered*2<=len(a[0]):
            value=max(value,2)
            if not verdict:verdict='unsupported_addition'
        if not a[0] and not novel:return '=',4
        return verdict,value
def statements(a,d):
    doc=base._HDR.sub('\n',d)
    if a.strip() in doc:return [(0,len(a)-1,'=',4)] if a else []
    src=Context(doc)
    result=[];memo={};previous=False
    for l,r in sc.regions(a):
        clause=a[l:r+1]
        key=(clause,previous)
        if key in memo:tag,v=memo[key]
        else:
            tag,v=src.match(clause,previous)
            if len(memo)<8192:memo[key]=tag,v
        previous=tag=='='
        result.append((l,r,tag,v))
    return result

VARIANTS=((3,1,.10),(0,2,.25),(2,2,.10),(0,1,.25),(3,0,.10),(0,0,0.))
def inputs(a,b,w,e,model):
    (bounds,m,g,v,mean,local),ch=du.inputs(a,b,w,e,model)
    length=max(-2.,min(2.,math.log2(len(w)/40.)))
    rates=tuple((1-x)*g[j]+x*mean[h] for h,j,x in VARIANTS)
    return (bounds,m,rates,v,local,.015*length,e),ch
def agree(raw,m,events,policy):
    if policy!=2:return res.harmonize(raw,m,policy)
    if not raw or m[1]:return res.harmonize(raw,m,0)
    out=[]
    for l,r in raw:
        inside=[(max(l,x),min(r,y)) for x,y,t,k in events if y>=l and x<=r and t!='=']
        if inside:out.append((inside[0][0],inside[-1][-1]))
        elif not any(y>=l and x<=r for x,y,t,k in events):out.append((l,r))
    return res.harmonize(out,m,0)
def decide(state,r):
    j,k,c,w,b,mode,policy=r
    bounds,m,rates,v,local,offset,e=state
    raw=()
    if rates[j]+k*offset>=c:
        scores=du.blend(v,local[VARIANTS[j][0]],w)
        raw=base.offsets(bounds,q.options(bounds,scores,b,m)[mode])
    return agree(raw,m,e,policy)
