"""U. Local entailment across directed clauses and structured responses."""
import math
import re
import facts63 as f
import scope63 as sc
import reach63 as reach
import residual63 as rs
import resolve63 as res
import ground63 as base

_HEDGE=re.compile(r'\b(?:по\s+(?:мнению|предварительным\s+данным)|предположител\w*|предполага\w*|не\s+исключ\w*|возмож\w*|вероятн\w*|гипотез\w*|приблизител\w*)\b',re.I)
_PROJECT=re.compile(r'\b(?:предсто\w*|планир\w*|намече\w*|собира\w*|намерен\w*|проектир\w*|ожида\w*|должн\w*\s+буд\w*|прогнозир\w*)\b',re.I)
_CONDITION=re.compile(r'\b(?:только\s+если|при\s+условии|за\s+исключением|кроме\s+случаев|кроме|не\s+всегда|если|пока\s+не)\b',re.I)
_MEASURES=re.compile(r'\b(?:достиг\w*|состав\w*|суммарн\w*|количеств\w*|итого|порядка|период\w*|стоимост\w*)\b',re.I)
_NUMERATION=re.compile(r'[\s\-—•]*(?:[1-9]\d{0,2}[.)]|[а-яА-Я]\))\s+')
_ADVERSE=re.compile(r'(?:[,;:]\s+|[ \t]+[—–][ \t]+)(?:(?:но|зато|однако|хотя|при этом|затем|при вс[её]м этом|тем не менее|кроме того|ещ[её]|вместе с тем|более того|также|напротив|в действительности)\s+)',re.I)
_ADDITION=re.compile(r'\b(?:затем|кроме того|также|при этом|одновременно|плюс|еще|более того|однако|вдобавок)\b',re.I)
def condition(text):
    return _CONDITION.sub('возможно',_PROJECT.sub('планируется',_HEDGE.sub('вероятно',text)))
def split(text):
    for start,end in sc.regions(text):
        pos=start
        number=_NUMERATION.match(text,pos,end+1)
        if number:pos=number.end()
        for mark in _ADVERSE.finditer(text,pos,end+1):
            l=mark.start()
            if l>pos and text[pos:l].strip():yield pos,l-1
            pos=mark.end()
        if pos<=end and text[pos:end+1].strip():yield pos,end

def assess(t,ctx,prev):
    if f.neutral(t):return '=',4
    raw=condition(t)
    if raw in ctx.literals:return '=',4
    pair=sc.directional(raw,ctx.cache)
    own=pair[0]
    terms,nums,names,ops,signs,seq,pivots,cause=own
    available=len(terms&ctx.words)
    absent=terms-ctx.words
    novel=set(nums)-ctx.nums
    status='';strength=0;best=None
    if not terms and not novel:return '=',4
    for alt in ctx.find(pair):
        b=alt[0]
        src=b[0]
        n=len(terms&src)
        if not n:continue
        tag,level,rank=sc.upper(pair,alt)
        lhs=len(terms)-n
        rhs=len(src)-n
        aligned=lhs<=1 and (rhs<=2 or n>=3)
        if aligned:
            if tag=='entity' and not (names or b[2]) and not (pivots and b[6] and n>=2):level=min(level,1)
            if tag in ('number','temporal') and nums and b[1]:level=3
            if tag in ('scope','contradiction','omission'):level=3
            if (not tag or tag=='=') and 'some' in b[3] and not ops&{'some','maybe'} and 'all' in ops:
                tag,level='scope',3
            if 'future' in b[3]-ops and len(terms&src)>=2 and not _PROJECT.search(t):tag,level='temporal',3
            if ('maybe' in b[3]-ops and not ops&{'some','future'} and not _HEDGE.search(t)
                and lhs==0):tag,level='scope',3
            if nums and b[1] and not set(nums)<=set(b[1]) and (lhs==0 or n>=2):tag,level='number',3
            if 'neg' in ops^b[3] and not (ops^b[3])&{'lt','le','gt','ge'}:tag,level='contradiction',3
        if tag=='=':return '=',4
        if tag and (best is None or (level,rank)>best):
            status=tag;strength=level;best=level,rank
    if novel and available and len(absent)<=1 and (available>=2 or not absent or _MEASURES.search(t)):
        strength=max(strength,2)
        if not status:status='temporal' if 'год' in terms else 'number'
    if prev and len(absent)>=2 and available<=len(absent) and (nums or names or pivots or _ADDITION.search(t)):
        if not status:status='unsupported_addition'
        strength=max(strength,3 if not available or novel or len(absent)>available else 2)
    return status,strength

def statements(a,d):
    text=base._HDR.sub('\n',d)
    if a.strip() in text:return [(0,len(a)-1,'=',4)] if a else []
    source=sc.Context(condition(text))
    events=[];memo={}
    previous=False
    for lo,hi in split(a):
        claim=a[lo:hi+1]
        key=(claim,previous)
        if key not in memo:
            tag=assess(claim,source,previous)
            if len(memo)<8192:memo[key]=tag
        else:tag=memo[key]
        kind,level=tag
        events.append((lo,hi,kind,level))
        previous=kind=='='
    return events

def inputs(a,b,w,events,theta):
    (bounds,adjustments,scores,local,m),ch=reach.inputs(a,b,w,events,theta)
    g=scores[1][3]-adjustments[3]
    h=scores[0][0]-adjustments[0]
    centers=(g,(3*g+h)/4,(g+h)/2,scores[1][0]-adjustments[3])
    u,v=local
    values=(v,tuple((3*x+y)/4 for x,y in zip(v,u)),tuple((x+y)/2 for x,y in zip(v,u)),v)
    n=len(w)
    r=max(-2.,min(2.,math.log2(n/40.)))
    s=max(-2.,min(2.,math.log2(max(1,b['lm'][0][0])/200.)))
    e,l,k=rs.style(a[bounds[0][2]:bounds[-1][3]+1])[:3]
    x=l*(1-e)
    missing=count=0
    pairs=set()
    for i,(word,t) in enumerate(zip(w,b['lm'])):
        if word[3]:
            count+=1;missing+=not t[5]
        if i and not t[6]:pairs.add((w[i-1][1],word[1]))
    z=missing/max(1,count)
    t=min(1.,math.log1p(len(pairs))/4.)
    p=m[0]
    add=(0.,.10*x,.08*l-.04*e-.04*k,.10*x+.035*r-.05*p,.04*r+.025*s-.07*p,.10*x+.10*(t-z)-.08*p)
    mods=[]
    cursor=0
    for _,_,lo,hi,_ in bounds:
        while cursor<len(events) and events[cursor][1]<lo:cursor+=1
        j=cursor
        covered=0;strong=False
        while j<len(events) and events[j][0]<=hi:
            left,right,tag,weight=events[j]
            if tag=='=':covered+=min(hi,right)+1-max(lo,left)
            elif tag and weight>=2:strong=True
            j+=1
        mods.append(-.15*covered/(hi+1-lo)+.08*strong)
    return (bounds,m,centers,add,values,mods),ch
def choices(bounds,m,v,mods,cut):
    standard=reach.options(bounds,v,cut,m)
    rate=tuple(min(1.,max(0.,x+y)) for x,y in zip(v,mods))
    extra=reach.options(bounds,rate,cut,m)[0]
    return standard+(extra,)
def decide(x,r):
    i,j,cut,b,form,policy=r
    bounds,m,centers,add,values,mods=x
    raw=()
    if centers[i]+add[j]>=cut:
        raw=base.offsets(bounds,choices(bounds,m,values[i],mods,b)[form])
    return res.harmonize(raw,m,policy)
