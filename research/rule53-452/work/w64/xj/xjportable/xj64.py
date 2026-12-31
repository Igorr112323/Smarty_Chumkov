"""XJ. Verified source-position relations and a shared hidden witness model.

All features belong to one (document, answer) request. There is no training
corpus, ID, global vocabulary or fitted state in this module.
"""
import math
import re
from .product import token_rows64
from .sem64 import inspect64

_HEADER=re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')
_END=re.compile(r'[.?!;…]+[»"”\')\]]*$')
_NUMBER=re.compile(r'(?<!\d)\d+(?:[.,]\d+)?')
_TRIM=' \t\r\n\f.,;:!…?()[]\'"/\\«»“”„<>{}—-–‒*%•=~|#№_`^@'
_ABBR=frozenset('г. гг. т. к. д. н. в. вв. е. др. ул. им. см. ст. руб. стр. млн. тыс. проф. рис. ч. п. напр. пр. акад.'.split())
_STOP=frozenset(('а без бы был была было были быть будет будут бывать в во вот всего для его ее если есть же '
 'за и из или их к как ко которая которое которые который которого ли мне на над не ни но о об от по '
 'под при с со такой также что чтобы это этот том то где уже тоже да до даже здесь он она они мы там '
 'все всех только чем тем еще ведь через например можно однако этом этой того эти нет вопрос ответ '
 'данный данный этом согласно частности сам свою себя любой более этом является обычно который очень').split())
_STYLES=(
 ('отсутств','невозмож','недостаточ','неизвест','затрудн','сведен','нет'),
 ('текст','источник','документ','предоставлен','информац','упомин','содерж','указан'),
 ('соответств','ответ','вопрос','следует','явля','исходя','согласно'),
 ('можно','возмож','может','могут','служ','быть','вероят','рекоменд'),
 ('однако','дополнит','кроме','также','например','включ','друг','частност'),
 ('обеспеч','использ','позвол','результат','важн','долж','необходим','влия'),
 ('для','чтобы','связ','завис','относ','услови','помощ'),
 ('котор','где','чем','среди','данн','между','после','кажд','более'),
 ('ни','нет','никогда','только','нельзя','запре','разреш','отлич','исключ'),
)
_LIMIT=4096.
def _norm(x):return x.strip(_TRIM).lower().replace('ё','е')
def _root(s):
    if len(s)<5 or not s.isalpha():return s
    if len(s)>8:return s[:6]
    if len(s)>6:return s[:5]
    return s[:4]
def _clip(z,k=1.):return max(-k,min(k,z))
def _q(x):return int(round(x*_LIMIT))
def _span(s,j,k):
    """Run of non-space tokens j..k-1 in the original Unicode string."""
    return (s[j][0],s[k-1][1])
def _split(a,coords,words):
    start=0;out=[]
    for i,((l,h),raw) in enumerate(zip(coords,words)):
        if i>start:
            gap=a[coords[i-1][1]+1:l]
            if '\n' in gap or '\r' in gap:
                out.append((start,i));start=i
        if i-start>=79 or (_END.search(raw) and raw.lower() not in _ABBR and not
                (len(raw)==2 and raw[0].isupper() and raw[1]=='.')):
            out.append((start,i+1));start=i+1
    if len(coords)>start:out.append((start,len(coords)))
    if len(out)>32:
        stride=(len(out)+31)//32
        out=[(out[j][0],out[min(j+stride,len(out))-1][1]) for j in range(0,len(out),stride)]
    return tuple(out)
def _spread(x):
    """Bitsets for occurrences with source distance 1..4 and 1..16."""
    y=x|(x<<1)
    y|=y<<2
    short=y<<1
    y|=y<<4
    y|=y<<8
    return short,y<<1,short>>5,y>>16
def _graph(ids,terms,source,total):
    """Evidence for ordered neighbors and triples of content words."""
    if not ids:return (0.,)*13
    a=[source.get(terms[i],0) for i in ids]
    n=len(a)
    spans=[_spread(x) for x in a]
    freq=[x.bit_count() for x in a]
    seen=0;repeated=0;order=0.;loose=0.;exact=0.;chance=0.;onlyback=0.
    triple=0;lost=0;both=0;base=0;best=curr=0
    for j in range(n):
        if not a[j]:curr=0;continue
        seen+=1
        repeated+=freq[j]>=2
        if not j or not a[j-1]:curr=1;best=max(curr,best);continue
        prev=spans[j-1]
        short=a[j]&prev[0];long=a[j]&prev[1]
        exact+=int(bool(a[j]&(a[j-1]<<1)))
        order+=int(bool(short))
        loose+=int(bool(long))
        base+=1
        onlyback+=int(not long and bool(a[j]&prev[3]))
        if long:
            curr+=1
            strength=total/(16*freq[j]*freq[j-1])
            chance+=math.log1p(strength)/math.log1p(total/16.)
        else:curr=1
        best=max(curr,best)
        if j+1<n and long:
            nxt=a[j]&spans[j+1][3]
            if nxt:
                both+=1
                together=long&nxt
                triple+=int(bool(together))
                lost+=int(not together)
    pairs=max(1,n-1);triples=max(1,n-2)
    return (seen/n,repeated/n,base/pairs,exact/pairs,order/pairs,loose/pairs,
            chance/pairs,onlyback/pairs,triple/triples,lost/triples,both/triples,
            best/n,loose/max(1,base))
def _simple(ids,x,roots,raw,have,source,number):
    n=len(ids)
    keys=[roots[j] for j in ids]
    unique=set(keys)
    lacks=[j for j in ids if not source.get(roots[j])]
    notseen=sum(x[i] not in have for i in ids)
    names=lost_names=values=lost_values=0
    peak=run=0
    for i in ids:
        fresh=not source.get(roots[i])
        f=(raw[i][:1].isupper() and i>ids[0]) or (len(x[i])>=2 and raw[i].isupper())
        if f:
            names+=1;lost_names+=fresh
        if any(c.isdigit() for c in x[i]):
            values+=1;lost_values+=int(any(m.replace(',','.') not in number for m in _NUMBER.findall(x[i])))
        if fresh:run+=1;peak=max(run,peak)
        else:run=0
    novel_unique=sum(not source.get(z) for z in unique)
    size=max(n,1)
    return (len(lacks)/size,notseen/size,novel_unique/max(1,len(unique)),
            len(unique)/size,min(1.,novel_unique/10.),peak/size,min(1.,peak/4.),
            names/size,lost_names/size,int(bool(lost_names)),values/size,
            int(bool(values)),lost_values/size,int(bool(lost_values)))
def _style(raw,x,l,h):
    words=x[l:h]
    n=h-l
    text=' '.join(raw[l:h])
    feats=[]
    for prefixes in _STYLES:
        found=sum(t.startswith(prefixes) for t in words)
        feats.extend((int(bool(found)),min(1.,found/math.sqrt(n))))
    feats.extend((int('не' in words),int('нет' in words),int('.' in text),int(':' in text),
                 int(',' in text),int('(' in text),int('«' in text or '"' in text),
                 int('*' in text),int('?' in text),int(text.startswith(('-','•','*'))),
                 int(bool(words and words[0] in ('нет','да','однако','в','также','кроме')))))
    return tuple(feats)
def _support(raw,x,roots,have,source,number,nd,l,h):
    ids=[j for j in range(l,h) if (len(x[j])>1 and x[j] not in _STOP) or x[j].isdigit()]
    if not ids:ids=list(range(l,h))
    content=_simple(ids,x,roots,raw,have,source,number)
    style=_style(raw,x,l,h)
    total=sum(x[j] not in have for j in range(l,h))/(h-l)
    obs=content+(total,len(ids)/(h-l),math.log1p(h-l),sum(map(len,x[l:h]))/(h-l)/10.)+style
    return obs,_graph(ids,roots,source,nd)
def basis64(doc,answer,coords):
    """Request-local support. Training passes only unlabelled fields."""
    source=_HEADER.sub('\n',doc)
    raw=[answer[l:h+1] for l,h in coords]
    n=len(raw)
    pieces=_split(answer,coords,raw)
    x=[_norm(z) for z in raw];terms=[_root(z) for z in x];want=set(terms)
    index={};vocabulary=set()
    words=source.split();nd=max(1,len(words))
    for i,w in enumerate(words):
        t=_norm(w)
        if not t:continue
        vocabulary.add(t)
        a=_root(t)
        if a in want:index[a]=index.get(a,0)|(1<<i)
    number={z.replace(',','.') for z in _NUMBER.findall(source)}
    args=(raw,x,terms,vocabulary,index,number,nd)
    global_obs=_support(*args,0,n)
    local=tuple(_support(*args,l,h) for l,h in pieces) if len(pieces)>1 else (global_obs,)
    a=answer.strip()
    op=('clear',0,0) if not a or a in source else inspect64(doc,answer)
    if op[0]=='add':forced=((op[1],op[2]-1),)
    elif op[0]=='clear':forced=()
    else:forced=None
    extra=(len(vocabulary)/nd,len(set(x))/n,math.log1p(nd),math.log1p(len(pieces)),
           int('\n' in a),min(1.,a.count('\n')/5.),min(1.,a.count(':')/4.),
           min(1.,a.count(',')/6.),int(a.startswith(('Нет','К сожалению','Не '))),
           int(a.endswith('.')),int(len(pieces)==1))
    return n,nd,forced,_span(coords,0,n),pieces,tuple(_span(coords,l,h) for l,h in pieces),extra,global_obs,local
def _channels(ch):
    vals=[]
    for j,col in enumerate(zip(*ch)):
        d=14. if j==3 else 1.
        m=sum(col)/len(col)
        v=math.sqrt(max(0.,sum(t*t for t in col)/len(col)-m*m))
        vals.extend((m/d,v/d))
    return tuple(vals)
def prior64(n,nd,global_obs,ch,graph):
    """Fixed continuous offset. A model may learn a positive or negative residual."""
    obs,links=global_obs
    d=_clip(math.log2(nd/200.),2.);l=_clip(math.log2(n/40.),2.)
    # Blend the absent-lemma evidence with channels and the relation test.
    novelty=1.45*obs[0]+.5*obs[1]+.65*obs[4]+.3*obs[6]
    issue=.33*obs[9]+.65*obs[13]
    ordered=1.05*(1.-links[5])+.4*(1.-links[8])-.3*links[6] if graph else 0.
    return -2.05+novelty+issue+ordered+.35*d+.30*l+.25*(1.-ch[8])
def _distribution(x):
    return min(x),max(x),max(x)-min(x),x[-1]-x[0]
def design64(static,channels):
    n,nd,forced,full,pieces,points,extra,broad,local=static
    m=len(pieces)
    d=_clip((math.log2(n/24.)+.7*math.log2(m/2.))/2)
    ch=_channels(channels)
    base=extra+broad[0]+ch;graph=broad[1]
    h=[];graphs=[];relative=[];relgraphs=[];parts=[]
    for j,(l,r) in enumerate(pieces):
        obs,links=local[j]
        sig=_channels(channels[l:r])
        parts.append(obs+sig)
        h.append(obs+sig+(int(j==0),int(j==m-1),(r-l)/n))
        graphs.append(links)
    base_indices=(0,1,2,4,6,9,13,14,16,18,20,26,30,34)
    graph_indices=(1,2,3,5,6,8,9,11,12)
    main=[tuple(b[j] for b in parts) for j in base_indices]
    bit=[tuple(b[j] for b in graphs) for j in graph_indices]
    base+=tuple(n for col in main for n in _distribution(col))
    graph+=tuple(n for col in bit for n in _distribution(col))
    for j,(l,r) in enumerate(pieces):
        geometry=(int(j==0),int(j+1==m),(j+.5)/m,(r-l)/n,l/n,r/n,
                  (r-l)/n-.25,int(m>=3),int(r-l>8),int(r-l>18))
        def differences(cols):
            return tuple(value for col in cols for value in
                         (col[j]-sum(col)/m,col[j]-col[0],col[j]-max(col)))
        relative.append(geometry+differences(main))
        relgraphs.append(differences(bit))
    def q(x):return tuple(map(_q,x))
    def split(left,right):
        return q(left),q(right)
    return dict(meta=(n,forced,full,points),d=_q(d),prior=tuple(_q(prior64(n,nd,broad,ch,enabled)) for enabled in (False,True)),
                g=split(base,graph),h=tuple(map(split,h,graphs)),r=tuple(map(split,relative,relgraphs)))

def _norm_vec(raw,stat,graph):
    merged=raw[0]+raw[1] if graph else raw[0]
    return tuple(_clip((a-m)*s,3.) for a,m,s in zip(merged,*stat))
def _dot(a,b):return math.fsum(x*y for x,y in zip(a,b))
def _hypotheses(points,local):
    first=local.index(max(local))
    lo=hi=first
    mass=local[first]
    while mass<.60 and (lo>0 or hi+1<len(local)):
        if lo>0 and (hi+1==len(local) or local[lo-1]>=local[hi+1]):
            lo-=1
            mass+=local[lo]
        else:
            hi+=1
            mass+=local[hi]
    return points[first],(points[lo][0],points[hi][1]),(points[first][0],points[-1][1])
def state64(data,head,mode):
    n,forced,full,points=data['meta']
    b,c,w,u,v,t,a=head['coef']
    gs,hs,rs=head['norm']
    graph=mode!=3
    g=_norm_vec(data['g'],gs,graph)
    prior=0. if mode==4 else data['prior'][int(graph)]/_LIMIT
    d=data['d']/_LIMIT
    z=prior+b+_dot(g,w)+(.5*d*_dot(g,u) if mode!=2 else 0.)-math.log(len(points))
    extra=c+_dot(g,a)
    wide=[];local=[]
    for row,rel in zip(data['h'],data['r']):
        value=z+_dot(_norm_vec(row,hs,graph),v)
        wide.append(value)
        local.append(value+extra+_dot(_norm_vec(rel,rs,graph),t))
    top=max(0.,max(wide),max(local))
    W=math.fsum(math.exp(x-top) for x in wide)
    loc=[math.exp(x-top) for x in local]
    L=math.fsum(loc)
    scale=W+L+math.exp(-top)
    probs=[q/L for q in loc] if L else [1./len(loc)]*len(loc)
    high,run,tail=_hypotheses(points,probs)
    return n,forced,full,high,run,tail,W/scale,L/scale
def menu64(state):
    n,force,full,high,run,tail,w,l=state
    p=w+l
    scores=tuple(tuple(x-c*_clip(math.log2(n/40.)) for c in (0.,.07)) for x in (p,p-.25*l,p+.25*l))
    shapes=[(full,)]
    for t in (.20,.40,.70,1.,1.5):
        shapes.extend(((high,),(run,)) if l>=t*w else ((full,),(full,)))
    shapes.append((tail,) if l>=.50*w else (full,))
    if force is not None:return scores,(force,)*12,force
    return scores,tuple(shapes),()
def choose64(state,recipe):
    key,p,c,gate,j=recipe
    scores,shapes,empty=menu64(state)
    return shapes[j] if scores[p][c]>=gate else empty
def features64(doc,answer,rows):
    coords=tuple((x[0],x[1]) for x in rows)
    static=basis64(doc,answer,coords)
    return design64(static,[row[2] for row in rows])
def infer64(doc,answer,model):
    """Return ordered, nonoverlapping, inclusive spans on the compact path."""
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Use shared E2 for larger inputs')
    if not answer.strip():return ()
    rows=token_rows64(answer,doc,theta=model['theta'])
    data=features64(doc,answer,rows)
    recipe=model['recipe']
    state=state64(data,model['heads'][str(recipe[0])],recipe[0])
    return choose64(state,recipe)
