"""Conditional span likelihood with source-copy chains and five attention channels."""
import math,re
from .product import token_rows64
from .sem64 import inspect64

_HEADER=re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')
_CLEAN=re.compile(r'[^\w]+')
_END=re.compile(r'[.!?…]+[»”"’)\]]*$')
_LINK=re.compile(r'[,;:—–]+[»”"’)\]]*$')
_NAMES=re.compile(r'\b[А-ЯA-ZЁ][а-яa-zё]{2,}')
_NUMBER=re.compile(r'\d+(?:[.,]\d+)?')
_SMALL=frozenset('на в не с о за бы и как что а же при быть были был есть если по еще их этом им из то от для до все он или который которая но это мы ли его к об тем эта так того также однако может кроме под через со себя уже кого также только чем между после этой их без они у когда про том да нужно нет такой она можно такой я он сам во они этом надо вас себя них какой где во когда даже который eе ее будет'.split())
_ABBR=frozenset('г. гг. т. д. к. стр. изд. им. пер. ст. проф. др. млн. тыс. рис. руб. е. кв. пр. см.'.split())
_SPECIAL=(
 ('информац','документ','текст','отрыв','приведен','источник','контекст','вопрос','ответ'),
 ('данные','данных','упомина','сведени','говорит','назван','содерж','указыв','указан','следует'),
 ('нет','невозможно','отсутств','неизвест','недостаточ','нельзя','непримени','сложно','затрудн'),
 ('не','ни','никогда','никак','только','исключитель','люб','всегда','все','кажд','без'),
 ('однако','хотя','кроме','но','также','поэтому','тем','вместе','более','несмотря','дополнит'),
 ('явля','результат','вследств','необходим','позвол','использ','связан','применя','характер'),
 ('составля','величин','год','период','люд','процент','врем','количеств','средн','привод'),
 ('может','могут','долж','мог','вероят','возмож','например','друг','значитель','одн'),
)
WEIGHTS=(1.,.65,1.35)
CUTS=(0.,.06)
GATES=tuple(i/100 for i in range(14,61,2))
BIAS=(.25,.50,1.,1.5)
def _atom(x):
    return _CLEAN.sub('',x.casefold().replace('ё','е')) or '_'
def _short(x):
    if len(x)<5 or x[:1].isdigit():return x
    return x[:max(4,min(6,len(x)-2))]
def _q(v):return int(round(v*4096))
def _mean(x):return sum(x)/len(x) if x else 0.
def _summary(x):
    if not x:return [0.]*5
    m=sum(x)/len(x)
    return [m,min(x),max(x),math.sqrt(max(0.,sum(v*v for v in x)/len(x)-m*m)),sum(v>=.5 for v in x)/len(x)]
def _copy(s,t):
    """Maximum length at every position of an uninterrupted, copied phrase."""
    doc=' '+' '.join(s)+' '
    bag=set(s);n=len(t)
    f=[0]*n;r=[0]*n;v=[0]*n
    for i,x in enumerate(t):
        if x not in bag or x=='_':continue
        k=1
        while k<8 and i+k<n and ' '+' '.join(t[i:i+k+1])+' ' in doc:k+=1
        f[i]=k
        for j in range(i,i+k):
            r[j]=max(r[j],j-i+1);v[j]=max(v[j],k)
    found=cnt=i=0
    while i<n:
        if f[i]>=2:found+=f[i];i+=f[i]
        else:i+=1
        cnt+=1
    return f,r,v,(found/n,cnt/n,sum(z>=2 for z in v)/n,sum(z>=4 for z in v)/n,
                  sum(z>=7 for z in v)/n,sum(1/(1+z) for z in v)/n,1-min(v)/8)
def _chunks(ans,coords,raw):
    n=len(raw);sentence={0,n};stops={0,n}
    for j in range(1,n):
        x=raw[j-1]
        if ('\n' in ans[coords[j-1][1]+1:coords[j][0]] or '\r' in ans[coords[j-1][1]+1:coords[j][0]] or
            (_END.search(x) and x.lower() not in _ABBR and not (len(x)==2 and x[0].isupper()))):sentence.add(j)
        if _LINK.search(x) or raw[j] in ('—','–','-') or x in ('—','–','-'):stops.add(j)
    marks=[0]
    for i in range(1,n):
        if i in sentence or (i in stops and i-marks[-1]>=3 and n-i>=2) or i-marks[-1]>=18:marks.append(i)
    marks.append(n)
    if len(marks)>17:
        step=(len(marks)-2)//16+1
        marks=marks[:-1:step]+[n]
    return tuple(zip(marks,marks[1:])),sentence,stops
def static64(doc,answer,coords):
    d=_HEADER.sub('\n',doc)
    a=answer.strip()
    raw=[answer[l:h+1] for l,h in coords];n=len(raw)
    chunks,sent,stop=_chunks(answer,coords,raw)
    s=[_atom(w) for w in d.split()];t=list(map(_atom,raw))
    b=list(map(_short,s));u=list(map(_short,t));m=len(b)
    freq={}
    for x in b:freq[x]=freq.get(x,0)+1
    exact=set(s)
    f,r,v,sumf=_copy(s,t);p,l,w,sump=_copy(b,u)
    content=[int(x not in _SMALL and len(x)>1) for x in t]
    pairs={};skip={}
    for j,x in enumerate(b):
        if j:pairs[(b[j-1],x)]=True
        for y in b[max(0,j-5):j-1] if j>=2 else ():skip[(y,x)]=True
    nums=set(_NUMBER.findall(d))
    row=[]
    for i,x in enumerate(t):
        nw=int(x not in exact)
        stem=int(u[i] not in freq)
        figures=_NUMBER.findall(raw[i])
        name=int(bool(_NAMES.search(raw[i])) and i not in sent)
        adjacent=(u[i-1],u[i])
        ok=int(i>0 and adjacent in pairs)
        loose=int(i>0 and adjacent in skip)
        special=int(any(number not in nums for number in figures))
        row.append((nw,stem,nw*content[i],stem*content[i],int(bool(figures)),special,name,name*stem,
                    int(w[i]<2),int(v[i]<2),1/(1+v[i]),1/(1+w[i]),1/(1+freq.get(u[i],0)),
                    1-ok,loose*(1-ok),min(1.,len(x)/14.),content[i],int(x in _SMALL),int(i in sent)))
    z=[int(x[2])+int(x[3])+int(x[5])+int(x[7])+int(x[8]) for x in row]
    allz=_mean(z)
    span_ranges={(chunks[i][0],chunks[j][1]) for i in range(len(chunks)) for j in range(i,len(chunks))}
    # Runs of tokens with little independent support. Include the two least supported runs.
    runs=[]
    for minimum in (2,3):
        start=None;end=None
        for i in range(n+1):
            if i<n and z[i]>=minimum:
                if start is None:start=i
                end=i
            if start is not None and (i==n or i-end>1):
                runs.append((sum(z[start:end+1]),start,end+1))
                start=end=None
    for _,i,j in sorted(set(runs),key=lambda h:(-h[0],h[1],h[2]))[:2]:span_ranges.add((i,j))
    span_ranges.discard((0,n))
    choices=tuple(sorted(span_ranges,key=lambda t:(t[0],t[1])))
    op=inspect64(doc,answer)
    xyz=[math.log1p(n),math.log1p(m),n/(n+m),len(set(t))/n,len(freq)/max(1,m),len(a)/n/10.,
         min(1.,len(chunks)/8),min(1.,(len(sent)-1)/6),min(1.,(len(stop)-1)/9),min(1.,a.count('\n')/5),
         min(1.,a.count(':')/3),min(1.,a.count(',')/8),int('?' in a),int('«' in a or '"' in a),int('*' in a),
         int(a[:1].isupper()),int(a.endswith('.')),int(bool(_NUMBER.search(answer))),
         int(a in d),int(' '+' '.join(t)+' ' in ' '+' '.join(s)+' '),int(op[0]=='add'),int(op[0]=='clear'),*sumf,*sump]
    for patterns in _SPECIAL:
        targets=[j for j,x in enumerate(t) if x.startswith(patterns)]
        xyz.extend((int(bool(targets)),int(any(j<=2 for j in targets)),len(targets)/math.sqrt(n)))
    xyz.extend(_mean(x) for x in zip(*row))
    for j in (1,3,5,7,10,11,13):
        aseq=[x[j] for x in row]
        weak=[_mean(aseq[q:h]) for q,h in chunks]
        xyz.extend((max(aseq),max(weak),max(weak)-min(weak),_mean(aseq[:5]),_mean(aseq[-5:])))
    risk=[_mean(z[i:j]) for i,j in chunks]
    xyz.extend(_summary(risk))
    xyz.extend((allz,risk[0],risk[-1],max(risk)-min(risk),max(risk)-allz))
    return tuple(coords),op,a in d,tuple(xyz),row,chunks,sent,stop,choices
def _running(seq):
    result=[0.]
    for value in seq:result.append(result[-1]+value)
    return result
def _geo(i,j,n,coords,sent,stop):
    size=j-i
    x,y=coords[i][0],coords[j-1][1]
    total=coords[-1][1]+1-coords[0][0]
    return x,y,(i/n,j/n,size/n,math.sqrt(size/n),(y+1-x)/total,math.log(1+size),
                int(i==0),int(j==n),int(i in sent),int(j in sent),int(i in stop),int(j in stop),
                int(i in sent and j in sent),int(size<=3),int(size>=10),int(size>=25))
def features64(static,channels):
    coords,op,literal,xyz,row,chunks,sent,stop,choices=static
    assert len(coords)==len(channels)
    n=len(row);z=list(xyz)
    data=[]
    for j in range(5):
        col=[x[j] for x in channels]
        z.extend(_summary(col))
        weak=[_mean(col[i:r]) for i,r in chunks]
        z.extend((max(weak),min(weak),weak[-1]-weak[0]))
        data.append(col)
    extra=[_running(x) for x in [*[list(v) for v in zip(*row)],*data]]
    areas=[]
    for i,j in choices:
        l,h,geo=_geo(i,j,n,coords,sent,stop)
        feat=list(geo)
        for vec in extra:
            delta=vec[j]-vec[i]
            a=delta/(j-i)
            b=(vec[-1]-delta)/(n-(j-i))
            lead=max(0,i-4);tail=min(n,j+4)
            c=(vec[i]-vec[lead]+vec[tail]-vec[j])/(i-lead+tail-j)
            feat.extend((a,a-b,a-c))
        areas.append(((l,h),tuple(map(_q,feat))))
    return n,op,literal,(coords[0][0],coords[-1][1]),tuple(map(_q,z)),areas

def _scale(row,spec):
    return [max(-3.,min(3.,(x-avg)*inv)) for x,avg,inv in zip(row,*spec)]
def basis64(xs,mode,centers):
    if mode==0:return xs
    if mode==1:
        return xs+[max(0.,v-cut)*.75 for cut in (-1.,0.,1.) for v in xs]
    d=[sum((a-b/64.)**2 for a,b in zip(xs,c))/len(xs) for c in centers]
    return [v*.5 for v in xs]+[4.*math.exp(-t*r) for t in (1.5,.4) for r in d]
def _normalize(xs):
    top=max(xs)
    p=[math.exp(x-top) for x in xs]
    total=math.fsum(p)
    return tuple(x/total for x in p)
def _dot(x,z):return math.fsum(a*b for a,b in zip(x,z))
def _classify(x,heads,key,centers):
    b=basis64(x,key,centers)
    return _normalize([_dot(b,r)+r[-1] for r in heads[str(key)]])
def _span_scores(areas,model,full):
    if not areas:return full,full
    spec=model['regscale'];wt=model['beta']
    scores=[_dot(_scale(x,spec),wt) for _,x in areas]
    p=_normalize(scores)
    marks=[s for s,_ in areas]
    mass=[sum(w for (c,d),w in zip(marks,p) if 2*(min(b,d)+1-max(a,c))>=max(b,d)+1-min(a,c))
          for a,b in marks]
    return marks[p.index(max(p))],marks[mass.index(max(mass))]
def _apply(coords,op):
    if op[0]=='clear':return ()
    if op[0]!='add':return coords
    l,h=op[1],op[2]-1
    return tuple(sorted([(a,b) for a,b in coords if b<l or a>h]+[(l,h)]))
def state64(features,model,only=None):
    n,op,copy,full,z,areas=features
    heads=model['heads'];centers=model['centers']
    x=_scale(z,model['scale'])
    wanted=range(3) if only in (None,3) else (only,)
    probs={j:_classify(x,heads,j,centers) for j in wanted}
    if only in (None,3):probs[3]=tuple(sum(y)/3. for y in zip(*probs.values()))
    c=tuple(_apply((z,),op) for z in (full,*_span_scores(areas,model,full)))
    return max(-1.,min(1.,math.log2(n/40.))),copy,_apply((),op),c,probs
def risks64(state,method):
    long,copy,none,choices,probs=state
    _,w,l=probs[method]
    risk=[[-1. if copy else round(w+b*l-c*long,10) for c in CUTS] for b in WEIGHTS]
    shapes=[choices[0]]
    for bias in BIAS:shapes.extend(choices[1:] if l>=bias*w else (choices[0],choices[0]))
    return risk,shapes,none
def decide64(state,recipe):
    method,b,c,cut,shape=recipe
    scores,forms,none=risks64(state,method)
    return forms[shape] if scores[b][c]>=cut else none
def portable64(doc,answer,rows,model):
    coords=tuple((r[0],r[1]) for r in rows)
    if not coords:return ()
    obs=features64(static64(doc,answer,coords),[r[2] for r in rows])
    return decide64(state64(obs,model,model['recipe'][0]),model['recipe'])
def infer64(doc,answer,model):
    if len(answer)>4096 or len(doc)>65536:raise ValueError('Use the shared E2 path')
    return portable64(doc,answer,token_rows64(answer,doc,theta=model['theta']),model)
