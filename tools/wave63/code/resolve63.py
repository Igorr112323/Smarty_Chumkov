"""Agreement checks for single-slot substitutions and distributed unsupported answers."""
import ground63 as base
import density63 as density
import facts63 as facts

def test_one(sentence,code,src,previous):
    if code=='=':return 4
    a=facts.parse(sentence,src.cache)
    terms=a[0]
    level=0
    for b in src.possible(a):
        other=b[0]
        n=len(terms&other)
        if not n:continue
        item,_=facts.judge(a,b)
        if not item or item=='=':continue
        missing=len(terms)-n
        extra=len(other)-n
        if missing<=1 and extra<=1:
            # A nearly unchanged predicate with one numeric, name, role or scope substitution.
            exact=(not missing and not extra or (n>=2 and (a[1] or a[2] or a[6])) or
                   item=='entity' and n>=1 and missing==extra==1)
            level=max(level,3 if exact else 2)
        elif not missing and item in ('contradiction','temporal','number') and n>=2:
            level=max(level,1)
    if previous and (not terms&src.all or code=='unsupported_addition') and len(terms-src.all)>=2 and (a[6] or a[1]):
        level=max(level,2)
    if a[1] and set(a[1])-src.nums and len(terms&src.all)>=2 and len(terms-src.all)<=1:level=max(level,1)
    return level

def statements(a,d):
    text=base._HDR.sub('\n',d)
    if a.strip() in text:
        if a:return [(0,len(a)-1,'=',4)]
        return []
    src=facts.Index(text)
    previous=False
    outputs=[]
    cache={}
    for l,r in facts.split(a):
        sentence=a[l:r+1]
        key=(sentence,previous)
        if key in cache:code,value=cache[key]
        else:
            code=src.verdict(sentence)
            if not code and previous and not facts.neutral(sentence):
                p=facts.parse(sentence,src.cache)
                if p[6] and len(p[0]-src.all)>=2 and len(p[0]&src.all)*2<=len(p[0]):code='unsupported_addition'
            value=test_one(sentence,code,src,previous) if code else 0
            if len(cache)<8192:cache[key]=(code,value)
        outputs.append((l,r,code,value))
        previous=code=='='
    return outputs
def slices(events,bounds):
    j=0
    for units in bounds:
        if not units:
            yield []
            continue
        low,high=units[0][2],units[-1][3]
        while j<len(events) and events[j][1]<low:j+=1
        out=[]
        while j<len(events) and events[j][0]<=high:
            l,r,code,x=events[j]
            out.append((max(low,l),min(high,r),code,x))
            if r>high:break
            j+=1
        yield out
def data(events,bounds):
    cover=sum(r+1-l for l,r,code,x in events if code=='=')/(bounds[-1][3]+1-bounds[0][2])
    complete=all(code and (code=='=' or x>=2) for _,_,code,x in events)
    clean=bool(events and all(code=='=' for l,r,code,x in events))
    strong=[(l,r) for l,r,code,x in events if code and code!='=' and x>=2]
    sharp=[(l,r) for l,r,code,x in events if code and code!='=' and x==3]
    loose=[(l,r) for l,r,code,x in events if code and code!='=' and x>=1]
    return (cover,complete,clean,tuple(strong),tuple(sharp),tuple(loose))
def harmonize(spans,e,policy):
    support,complete,clean,strong,sharp,loose=e
    if clean:return ()
    if complete and strong:return tuple(map(tuple,strong))
    forced=sharp if policy==0 else strong if policy==1 else loose
    if not forced:return tuple(spans)
    output=[]
    for l,r in sorted([*spans,*forced]):
        if output and l<=output[-1][1]:
            output[-1]=(output[-1][0],max(output[-1][1],r))
        else:output.append((l,r))
    return tuple(output)
def modulation(local,bounds,risk,share):
    mx=max((v*(r-l)/(r-l+5) for v,(l,r,_,_,skip) in zip(local,bounds) if not skip),default=0.)
    y=risk-.18*share
    return (risk,y,max(risk,mx-.04),max(y,mx-.04))
def features(f,events):
    b,delta,u,local=f
    modifiers=data(events,b)
    rates=[modulation(v,b,z,modifiers[0]) for v,z in zip(local,u)]
    return (f,modifiers,rates)
def decide(x,recipe):
    key,term,mod,cut,local,extent,policy=recipe
    f,modifiers,rates=x
    b,delta,u,v=f
    row=density.KEYS.index(key)
    raw=()
    if rates[row][mod]>=cut+delta[term]:
        raw=base.offsets(b,density.options(b,v[row],local)[extent])
    return harmonize(raw,modifiers,policy)

