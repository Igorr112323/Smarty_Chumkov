"""Short-answer XF. All inputs are local. Coordinates are inclusive."""
import math
import re
from .product import token_rows64

_HEADER = re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')
_NUM = re.compile(r'\d')
_WORD = re.compile(r'\S+')
_TRIM = '.,:;!?…«»"“”„\u201c()[]{}*/~_•·\\|\''
_CLOSE = '"\'»”)]}*'
_STOP = frozenset((
    'от на по для в во до за под над при об о или но и как так с со из без а ли же '
    'что например это эту эта этот того только уже более также чем тоже себя со через '
    'бы быть были был была будут будет есть можно своих иными мы он они его их ее она '
    'то кроме еще где когда который эта которые этом после вверх между здесь туда '
    'у меня этом эти тому этих них такой них которого тем свое те всем есть'
).split())
_DENY = frozenset('не ни нет нельзя невозможно запрещено запрещен запрещена отсутствует'.split())
_IF = frozenset('если лишь при случае кроме кроме исключением условии только пока после до когда иначе иначе хотя'.split())
_BOUND = frozenset('не более менее свыше минимум максимум примерно около раньше позже строго больше меньше ровно почти включая без'.split())
_MODAL = frozenset((
    'возможно может могут могли мог могла было предположительно вероятно приблизительно '
    'должен должна должны нужно можно необходимо разрешено требуется следует планируется намерен '
    'якобы сообщил заявляет опроверг опровергла ошибочно неверно всегда иногда никогда часто'
).split())
_SCOPE = _DENY | _IF | _BOUND | _MODAL
_EDGE = frozenset('и а но хотя однако затем причем поэтому который которая которые в из также лишь вместе потому кроме'.split())
_REFUSE = re.compile(r'\b(?:нет (?:точных |таких |достаточных )?(?:сведений|данных|информации|ответа)|'
                     r'не (?:указан[аыо]?|говорится|известно|упоминается|сообщается|сказано|приведено|удалось найти)|'
                     r'недостаточно (?:данных|информации|сведений)|невозможно (?:определить|установить|ответить))\b')
_NUMBERS = dict(zip(
    'ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать двадцать'.split(),
    [str(i) for i in range(21)]))
_NUMBERS.update({'одна':'1','одно':'1','две':'2','одного':'1','двух':'2','трех':'3','четырех':'4',
                 'пяти':'5','шести':'6','семи':'7','восьми':'8','девяти':'9','десяти':'10'})
_SYNS={}
_DIRECT=set()
_OPPOSITE={}
for _desc in (
    'дал передал вручил', 'получил принял', 'предоставил выделил',
    'продал реализовал','купил приобрел','оплатил заплатил',
    'построил возвел', 'основал учредил', 'послал отправил выслал',
    'увеличил повысил поднял', 'уменьшил понизил сократил снизил',
    'разрешил допустил одобрил', 'запретил отклонил', 'победил обыграл одолел',
    'встретил', 'заменил сменил', 'обвинил', 'назначил', 'направил',
    'поддержал', 'спас', 'обогнал', 'посетил', 'открыл', 'закрыл',
    'пригласил', 'подписал', 'отменил', 'предупредил', 'поздравил', 'выбрал',
    'проверил', 'привез доставил', 'осмотрел', 'проинформировал уведомил',
    'начал приступил', 'закончил завершил','возглавил','создал','помог',
    'наградил', 'отклонил', 'одобрил', 'проиграл уступил',
    'ранее раньше прежде', 'позже позднее', 'выше', 'ниже', 'старше', 'младше',
    'больше', 'меньше', 'южнее', 'севернее', 'восточнее', 'западнее',
    'передает вручает', 'покупает приобретает', 'передает отдает',
    'продает', 'платит', 'снабжает', 'принадлежит', 'опережает', 'заменяет'
):
    _keys=_desc.split()
    for _v in _keys:
        for _suffix in (('','а','и','о') if _v.endswith('л') else ('',)):
            _key=_keys[0]+_suffix
            _SYNS[_v+_suffix]=_key
            _DIRECT.add(_key)
for _desc in (
    'вырос увеличился повысился возрос поднялся', 'упал уменьшился сократился снизился',
    'возросла выросла увеличилась повысилась поднялась', 'упала снизилась уменьшилась сократилась',
    'составляет равняется', 'обязан должен', 'необходимо нужно следует',
    'возможно вероятно', 'разрешено допускается', 'запрещено нельзя',
    'стартовал начался', 'завершился закончился', 'работает функционирует',
    'находится расположен располагается', 'прибыл приехал', 'уехал отбыл покинул',
    'раньше ранее', 'позже позднее', 'год году года г', 'ч часа часов час',
    'км километр километров километра', 'руб рублей рубля рубль',
    '% процент процентов процента', 'дней дня день', 'месяцев месяца месяц'
):
    _keys=_desc.split()
    for _v in _keys:_SYNS[_v]=_keys[0]
for _pair in (
    'вырос упал','возросла упала','увеличил уменьшил','купил продал','открыл закрыл',
    'открыт закрыт','открыта закрыта','открыто закрыто','победил проиграл','начал закончил',
    'принимает отклоняет','разрешил запретил','одобрил отклонил','разрешено запрещено',
    'получил дал','прибыл уехал','завершился стартовал','работает остановлен',
    'раньше позже','перед после','до после','выше ниже','старше младше','больше меньше',
    'более менее','минимум максимум','всегда никогда','южнее севернее','восточнее западнее',
    'рост снижение','успешно неудачно','включен выключен','подписал отменил',
    'увеличение уменьшение','плюс минус','положительный отрицательный'
):
    _x,_y=_pair.split()
    for _suffix in (('','а','и','о') if _x.endswith('л') and _y.endswith('л') else ('',)):
        for _u,_v in ((_x,_y),(_y,_x)):
            _OPPOSITE.setdefault(_u+_suffix,set()).add(_v+_suffix)
_ENDINGS={}
for _ending in ('иями ями ами ого его ему ому ыми ими ыми ая яя ый ий ой ей ие ые ых их ую юю ое ее ам ям ах ях ом ем ов ев ой ей а я у ю е и ы о ь').split():
    if _ending not in _ENDINGS.setdefault(_ending[-1],[]):_ENDINGS[_ending[-1]].append(_ending)
_ABBR=frozenset('г гр тыс млн млрд руб ул лет им км кв т ч др стр мин ст тел пр см'.split())

def _read(raw):
    # Surface form, exact normal form, soft key, number, capitalized, content.
    s=raw.strip(_TRIM)
    w=s.lower().replace('ё','е')
    w=w.strip('–—')
    num=bool(_NUM.search(w))
    if num:
        word=w.replace(',','.').replace('−','-')
        if word.startswith('+'):word=word[1:]
        if word.count('.')==1 and word.replace('.','',1).isdigit():
            word=word.rstrip('0').rstrip('.')
    elif w in _NUMBERS:
        word=_NUMBERS[w]
        num=True
    else:word=_SYNS.get(w,w)
    key=word
    if not num and w==word and w not in _SCOPE and w not in _DIRECT and len(w)>=4:
        for ending in _ENDINGS.get(w[-1],()):
            if len(w)>=len(ending)+3 and w.endswith(ending):
                key=w[:-len(ending)]
                break
    name=bool(s and len(s)>1 and s[0].isupper() and not num)
    substantive=num or len(w)>2 and w not in _STOP
    return (w,word,key,num,name,substantive)

def _split(text,coords):
    sentences=[]
    clauses=[]
    tokens=[]
    cache={}
    i=j=0
    n=len(coords)
    for k,(l,r) in enumerate(coords):
        raw=text[l:r+1]
        item=cache.get(raw)
        if item is None:
            item=_read(raw)
            cache[raw]=item
        tokens.append(item)
        s=raw.rstrip(_CLOSE)
        final=(k==n-1 or '\n' in text[r+1:coords[k+1][0]] or s.endswith(('!','?','…',';')) or
               s.endswith('.') and item[0] not in _ABBR and (len(item[0])!=1 or item[3]))
        if final:
            sentences.append((i,k+1))
            i=k+1
        if final or s.endswith((',',':','—','–')):
            clauses.append((j,k+1))
            j=k+1
    return tokens,sentences,clauses

def _prepare(doc,answer,rows):
    src=_HEADER.sub('\n',doc)
    dc=[(m.start(),m.end()-1) for m in _WORD.finditer(src)]
    ac=[(l,h) for l,h,_,_ in rows]
    d,units,_=_split(src,dc)
    a,sent,clauses=_split(answer,ac)
    return src,d,units,ac,a,sent,clauses

def _abstention(answer,n):
    if n>24:return False
    t=answer.lower().replace('ё','е')
    found=_REFUSE.search(t)
    if not found or re.search(r'[,;:!?]|\b(?:но|однако|также|хотя|зато|кроме)\b',t):return False
    return (found.start()<=5 or any(u in t[:found.end()] for u in ('источник','текст','документ','материал','данн','контекст','сведени'))) and len(t[found.end():].split())<=4

def _slots(tokens,l,r):
    return [j for j in range(l,r) if tokens[j][1] and tokens[j][1] not in ('-','–','—')]

def _units(a,md,doc,units):
    # Accumulate a sparse token-to-sentence map. No document pairwise matrix.
    source={}
    whole=set()
    for k,(l,r) in enumerate(units):
        norm=tuple(doc[j][1] for j in range(l,r) if doc[j][1])
        if norm:whole.add(norm)
        for t in set(doc[j][2] for j in range(l,r) if doc[j][2]):
            source.setdefault(t,[]).append(k)
    indexes=[]
    lookup={}
    support=[]
    complete=True
    for l,r in md:
        norm=tuple(a[j][1] for j in range(l,r) if a[j][1])
        affirmed=bool(norm and norm in whole)
        complete=complete and affirmed
        roots={a[j][2] for j in range(l,r) if a[j][5]}
        if not roots:roots={a[j][2] for j in range(l,r) if a[j][2]}
        key=tuple(sorted(roots))
        if key not in lookup:
            scores={}
            for w in key:
                for k in source.get(w,()):scores[k]=scores.get(k,0)+1
            best=sorted(scores,key=lambda k:(-scores[k],k))[:8]
            if best:
                x,y=units[best[0]]
                known={doc[j][2] for j in range(x,y)}
            else:known=set()
            lookup[key]=best,known
        best,known=lookup[key]
        indexes.append(best)
        support.extend((a[j][2] in known,affirmed) for j in range(l,r))
    return indexes,support,complete,source

def _mismatch(a,d,source):
    # Return an error in lexical coordinates [start,end), () for supported.
    A=[w[1] for w in a]
    D=[w[1] for w in d]
    m,n=len(A),len(D)
    if not m or not n:return None
    if A==D:return ()
    if m==n:
        diff=[j for j in range(m) if A[j]!=D[j]]
        if len(diff)==1 and m>=3:
            j=diff[0]
            u,v=a[j],d[j]
            if (u[3] and v[3] or D[j] in _OPPOSITE.get(A[j],()) or
                u[4] and v[4] and u[2]!=v[2] or
                u[0] in _SCOPE and v[0] in _SCOPE and u[0]!=v[0]):
                return j,j+1
        if m>=3:
            for j,p in enumerate(A):
                if not j or j+1==m or p not in _DIRECT or p!=D[j]:continue
                roots=[t[2] for t in a]
                dr=[t[2] for t in d]
                change=[i for i in range(m) if roots[i]!=dr[i]]
                if len(change)==2:
                    x,y=change
                    if x<j<y and roots[x]==dr[y] and roots[y]==dr[x] and a[x][5] and a[y][5]:
                        return 0,m
    if n>=3 and m>=2:
        for start in range(n-m+1):
            if D[start:start+m]!=A:continue
            left=d[:start]
            right=d[start+m:]
            outside=left+right
            if any(w[0] in _SCOPE for w in outside):return 0,m
            if m>=3 and all(not w[5] for w in outside):return ()
        u=0
        while u<min(m,n) and A[u]==D[u]:u+=1
        tail=0
        while tail<min(n,m)-u and A[m-1-tail]==D[n-1-tail]:tail+=1
        da=a[u:m-tail]
        dd=d[u:n-tail]
        if u+tail>=2:
            if not da and any(w[0] in _SCOPE for w in dd):
                if len(dd)<=3 or u==0 or not tail:return 0,m
            if not dd and da and all(w[0] in _DENY|_BOUND|_MODAL for w in da):
                return u,m-tail
            if len(da)==len(dd)==1 and da[0][3] and dd[0][3]:return u,u+1
        if u==n and n>=3 and len(da)>=2:
            extra=[w for w in da if w[5]]
            if extra and (da[0][0] in _EDGE or any(w[3] or w[4] for w in extra)):
                missing=sum(w[2] not in source for w in extra)
                if missing>=2 or any((w[3] or w[4]) and w[2] not in source for w in extra):
                    return u,m
    return None

def _fact(answer,doc,units,ac,a,sent,indices,complete,source):
    if complete or _abstention(answer,len(a)):return ()
    if len(a)>48 or len(sent)!=1:return None
    pos=_slots(a,0,len(a))
    words=[a[j] for j in pos]
    conflicts=[]
    for k in indices[0]:
        l,r=units[k]
        if r-l>80:continue
        z=[doc[j] for j in _slots(doc,l,r)]
        trial=_mismatch(words,z,source)
        if trial==():return ()
        if trial:
            x,y=trial
            conflicts.append(((ac[pos[x]][0],ac[pos[y-1]][1]),))
    if conflicts and all(c==conflicts[0] for c in conflicts):return conflicts[0]
    return None

def _sig(v):
    return 1./(1.+math.exp(-max(-36.,min(36.,v))))

def _fixed(x):
    return tuple(round(4096.*v) for v in x)

def _number(x):
    return x/(x+4.)

def _runs(values):
    n=len(values)
    out=[]
    i=0
    while i<n:
        if not values[i]:
            i+=1
            continue
        j=i+1
        while j<n and values[j]:j+=1
        out.append((i,j))
        i=j
    return out

def _anchors(a,d,support,rows):
    n,m=len(a),len(d)
    dr=[z[2] for z in d]
    ar=[z[2] for z in a]
    positions={}
    adj=set()
    tri=set()
    for j,key in enumerate(dr):
        positions.setdefault(key,[]).append(j)
        if j:adj.add((dr[j-1],key))
        if j>=2:tri.add((dr[j-2],dr[j-1],key))
    pairs=[(ar[i-1],ar[i]) in adj for i in range(1,n)]
    triples=[(ar[i-2],ar[i-1],ar[i]) in tri for i in range(2,n)]
    words=[]
    seen=set()
    last=-1
    for i,(w,canon,key,digit,name,focus) in enumerate(a):
        places=positions.get(key,())
        freq=len(places)
        left=max(0,i-2)
        right=min(n,i+3)
        optimum=-1
        peak=0
        if places:
            if freq>24:places=[places[j*(freq-1)//23] for j in range(24)]
            for q in places:
                hit=1
                for k in range(left,right):
                    v=q+k-i
                    if k!=i and 0<=v<m and dr[v]==ar[k]:hit+=1
                if hit>peak or (hit==peak and last>=0 and abs(q-last-1)<abs(optimum-last-1)):
                    optimum=q
                    peak=hit
                if peak==right-left:break
        leap=optimum-last if optimum>=0 and last>=0 else None
        if optimum>=0:last=optimum
        context=peak/(right-left)
        edge=int(i>0)+int(i+1<n)
        hits=int(i>0 and pairs[i-1])+int(i+1<n and pairs[i])
        local=hits/edge if edge else float(bool(freq))
        present,confirmed=support[i]
        miss=not freq
        named=bool(i and name)
        a1,a2,a3,a4,a5=rows[i][2]
        normalized=(a1,a2,a3,a4/14.,a5)
        risk=rows[i][3]
        broken=min(1.,.32*risk+.25*miss+.20*(1.-local)+.13*(1.-context)+.10*(not present)
                   +.14*(digit and miss)+.07*(named and miss))
        words.append((broken,risk,miss,local,context,present,confirmed,focus,focus and miss,
                      digit,digit and miss,named,named and miss,*normalized,
                      freq==1,freq>=4,key in seen,leap is not None and leap<0,
                      leap is not None and 0<leap<=4,leap is not None and abs(leap)>24,
                      w in _DENY,w in _IF,w in _MODAL,w in _BOUND,w in _DIRECT,
                      min(1.,len(w)/12.),len(w)>=7 and miss))
        seen.add(key)
    return words,pairs,triples

def _prefix(seq):
    v=[0.]
    amount=0.
    for t in seq:
        amount+=t
        v.append(amount)
    return v

def _zs(words):
    return tuple(_prefix(t) for t in zip(*words))

def _unit_means(prefix,units):
    return [(prefix[r]-prefix[l])/(r-l) for l,r in units]

def _response(answer,src,a,doc,sent,clauses,pairs,triples,prefix):
    n=len(a)
    m=len(doc)
    means=[j[-1]/n for j in prefix]
    rate,risk,miss,local,context,near,cited,focus,unclear,numeral,numgap,named,namegap=means[:13]
    (_,_,cos,_,mass)=means[13:18]
    e=prefix[8][-1]
    total=prefix[7][-1]
    nonpair=1.-sum(pairs)/len(pairs) if pairs else miss
    nontri=1.-sum(triples)/len(triples) if triples else nonpair
    weak=e/max(1,total)
    scale=max(-2.,min(2.,math.log2(max(1,m)/200.)))
    prior=(.45*nonpair+.14*weak+.14*miss+.08*(1.-cos)+.08*(1.-mass)+.11*_number(e)
           +.14*(numgap>0)+.06*(namegap>0)-.04*scale)
    p0=_sig(8.*(prior-.66))
    misc=[math.log1p(n)/5.,math.log1p(m)/8.,n/(n+m),len(answer)/(len(answer)+len(src)),
          min(1.,len(answer)/(n*10.)),len(sent)/n,len(clauses)/n,
          len(sent)>1,len(clauses)>1,_number(len(sent)),_number(len(clauses)),
          _abstention(answer,n),answer.strip() in src,'\n' in answer,'*' in answer,':' in answer,
          '?' in answer,'«' in answer or '"' in answer,'(' in answer,
          prior,weak,_number(e),nonpair,nontri,numgap>0,namegap>0,
          numgap/max(1./n,numeral),namegap/max(1./n,named),
          (1.-cos)*nonpair,(1.-mass)*weak,weak*(1.-near),rate*(1.-cited),
          max(0.,nonpair-.5),max(0.,weak-.5),max(0.,rate-.5),
          min(1.,n/64.)*rate]
    for column in (0,1,8):
        values=prefix[column]
        for units in (sent,clauses):
            u=_unit_means(values,units)
            misc.extend((max(u),min(u),max(u)-min(u)))
    flags=tuple(([v[j+1]-v[j]>=limit for j in range(n)]) for v,limit in
                ((prefix[2],.5),(prefix[0],.55),(prefix[8],.5),(prefix[3],.999)))
    for flag in flags:
        runs=_runs(flag)
        longest=max((r-l for l,r in runs),default=0)
        misc.extend((longest/n,_number(longest),_number(len(runs))))
    return _fixed((*means,*misc)),p0

def features64(doc,answer,rows,hard_only=False):
    src,d,units,ac,a,sent,clauses=_prepare(doc,answer,rows)
    if not a:raise ValueError('Empty answer')
    indices,support,complete,source=_units(a,sent,d,units)
    op=_fact(answer,d,units,ac,a,sent,indices,complete,source)
    if hard_only and op is not None:return op,None,None,None
    words,pairs,triples=_anchors(a,d,support,rows)
    prefix=_zs(words)
    gate,prior=_response(answer,src,a,d,sent,clauses,pairs,triples,prefix)
    return op,gate,prior,(ac,sent,clauses,words,prefix)

def _windows(ac,sent,clauses,words,P):
    n=len(ac)
    head=ac[0][0]
    size=ac[-1][1]+1-head
    output=[(0,n)]
    q=P[0]
    weight=q[-1]
    center=(math.fsum((l+r+1-2*head)*w[0]*.5 for w,(l,r) in zip(words,ac))/weight if weight else size/2.)
    for coverage in (52,67,82,33,20):
        width=max(1,(size*coverage+99)//100)
        for pos in (0,(size-width)//2,size-width,round(center-width/2.)):
            start=head+max(0,min(size-width,pos))
            end=start+width
            x=0
            while x<n-1 and ac[x][1]<start:x+=1
            y=n
            while y>x+1 and ac[y-1][0]>=end:y-=1
            output.append((x,y))
    for test in ([bool(w[8]) for w in words],[w[0]>=.55 for w in words]):
        candidates=_runs(test)
        if not candidates:continue
        output.append((candidates[0][0],candidates[-1][1]))
        output.extend(sorted(candidates,key=lambda it:it[0]-it[1])[:6])
    for width in (1,3,7,15,31):
        if n<=width:continue
        best=sorted(range(n-width+1),key=lambda i:q[i]-q[i+width])[:2]
        output.extend((i,i+width) for i in best)
    for units in (sent,clauses):
        rank=sorted(units,key=lambda it:(q[it[0]]-q[it[1]])/(it[1]-it[0]))[:16]
        output.extend(rank)
    for j in range(len(sent)-1):
        output.append((sent[j][0],sent[j+1][1]))
    for pieces in (sent,clauses):
        for _,r in pieces[:-1]:
            output.extend(((0,r),(r,n)))
    return tuple(dict.fromkeys(output))[:96]

def _segment_design(ac,sent,clauses,words,P,candidates):
    n=len(ac)
    size=ac[-1][1]+1-ac[0][0]
    starts={l for l,_ in sent}
    ends={r for _,r in sent}
    s0={l for l,_ in clauses}
    s1={r for _,r in clauses}
    out=[]
    for l,r in candidates:
        m=r-l
        ratio=m/n
        other=n-m
        left,right=ac[l][0],ac[r-1][1]
        fraction=(right+1-left)/size
        core=[l==0,r==n,m==n,l/n,r/n,ratio,fraction,fraction>=.5,
              l in starts,r in ends,l in s0,r in s1,
              (l+r)/(2*n),math.log1p(m)/5.,math.log1p(n)/5.,
              fraction*(1.-fraction),min(l,n-r)/n,
              max(0.,fraction-.5),max(0.,.5-fraction)]
        u=max(l-3,0)
        v=min(n,r+3)
        neighbors=v-u-m
        for j in (0,1,2,3,4,5,6,8,10,12,13,14,15,16,17,23,24,25):
            prefix=P[j]
            value=prefix[r]-prefix[l]
            rest=prefix[-1]-value
            mean=value/m
            core.append(mean)
            if j in (0,1,2,3,4,5,6,8,10,12,15,16,17):
                core.extend((mean-rest/other if other else 0.,mean*fraction))
            if j in (0,2,3,5,8,10,12,15):
                core.append(value/prefix[-1] if prefix[-1]>0 else 0.)
            if j in (0,1,2,3,8):
                vicinity=prefix[v]-prefix[u]-value
                core.extend((mean-vicinity/neighbors if neighbors else 0.,
                             words[l][j]-(words[l-1][j] if l else 0.),
                             words[r-1][j]-(words[r][j] if r<n else 0.)))
        out.append((left,right,fraction,_fixed(core)))
    return out

def intervals64(view):
    return _segment_design(*view,_windows(*view))

def _linear(spec,x):
    mu,inv,coefs=spec
    a=[max(-3.,min(3.,(v/4096.-t)*s)) for v,t,s in zip(x,mu,inv,strict=True)]
    return tuple(_sig(math.fsum(w*u for w,u in zip(row[:-1],a,strict=True))+row[-1]) for row in coefs)

def _forest(trees,x):
    total=[0.,0.]
    for node in trees:
        while len(node)==4:
            node=node[2] if x[node[0]]<=node[1] else node[3]
        total[0]+=node[0]
        if len(node)>1:total[1]+=node[1]
    return tuple(y/len(trees) for y in total[:len(node)])

def _both(model,x):
    return _linear(model[0],x),_forest(model[1],x)

def _mix(u,v,w):
    return (1.-w)*u+w*v

def _prob(z,d,a):
    prior,logit,tree=z
    return _mix(_mix(logit,tree,d),prior,a)

_PAIRS=((0.,0.),(.25,0.),(.75,0.),(.25,.25),(.75,.5))
_WEIGHTS=(0.,.5,1.)

def _scores(view,spec):
    result=[]
    for left,right,fraction,features in intervals64(view):
        first,second=_both(spec,features)
        result.append((((left,right),),fraction,first,second))
    return result

def _winner(scores,e,policy):
    b,c=_PAIRS[policy]
    high=-math.inf
    for coords,length,(j1,v1),(j2,v2) in scores:
        j=_mix(j1,j2,e)
        v=_mix(v1,v2,e)
        value=j+b*v-c*length
        if value>high:
            high=value
            best=coords,j
    return best

def _test(p,r,j,h):
    return p*(1.-r+r*j)>=h

def state64(block,model):
    op,x,prior,view=block
    first,second=_both(model['gate'],x)
    g=(prior,first[0],second[0])
    values=_scores(view,model['span'])
    winner=tuple(tuple(_winner(values,e,p) for p in range(len(_PAIRS))) for e in _WEIGHTS)
    return op,g,winner,values[0][0]

def choose64(state,recipe):
    active,d,a,h,k,t,r=recipe
    op,g,winner,full=state
    if active and op is not None:return op
    p=_prob(g,d,a)
    if p<h:return ()
    if k<0:return full
    coords,j=winner[k][t]
    return coords if _test(p,r,j,h) else ()

def infer64(doc,answer,model):
    """The product switches to its long-input path above these limits."""
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Use the long-input router')
    rows=token_rows64(answer,doc,theta=model['theta'])
    active,d,a,h,k,t,r=model['recipe']
    op,x,prior,view=features64(doc,answer,rows,bool(active))
    if active and op is not None:return op
    first,second=_both(model['gate'],x)
    p=_prob((prior,first[0],second[0]),d,a)
    if p<h:return ()
    if k<0:return ((rows[0][0],rows[-1][1]),)
    coords,j=_winner(_scores(view,model['span']),_WEIGHTS[k],t)
    return coords if _test(p,r,j,h) else ()
