"""Conservative Russian directed events. No files, trained parameters or cross-request state."""
import re

_KEEP=('keep',0,0)
_CLEAR=('clear',0,0)
_END=re.compile(r'[.!?…]+[»”"]*|[\r\n]+')
_WORD=re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*|\d+(?:[,.]\d+)?|[^\s]")
_BLOCK=set(('возможно якобы предположительно вероятно ли бы будто если еслиб поскольку пока неизвестно '
    'нельзя никогда ни только без никто что или чтобы прежде вовсе всегда '
    'видимо наверное можно нужно должен должна должны условно по-видимому из-за '
    'сказано например гипотетически возможно совсем вряд вместо даже вопрос').split())
_SKIP=set(('для к от на по при в у с без за до под после над перед из и а но пусть что он она они это '
           'я ты вы мы ее кто чей ему ей их им меня мне тебя тебе нас вам нам себя его нее который которой кому его не').split())
_ADV=set(('вчера сегодня утром вечером ночью днем недавно иногда затем после уже теперь снова еще позже '
          'позднее раньше сначала вновь вслед далее сначала впереди сзади вперед назад тогда дважды '
          'потом случайно всегда часто тут здесь там прежде сразу после только через скоро лично лишь').split())
_ACTION={}
def _add(kind,form,paradigm):
    for word,g in zip(paradigm.split(),'mfnp'):
        _ACTION[word]=(kind,form,g)
def _put(kind,mode,values):
    for x in values.split():
        if x.endswith('лся'):
            b=x[:-2];forms=(x,b+'ась',b+'ось',b+'ись')
        else:forms=(x,x+'а',x+'о',x+('ы' if x.endswith('н') else 'и'))
        _add(kind,mode,' '.join(forms))
_put('delivery','give','передал вручил')
_put('delivery','take','получил принял')
_put('delivery','pass','передан вручен')
_put('send','give','отправил направил выслал послал')
_put('send','pass','отправлен направлен выслан послан')
for _k,_v,_p in (('issue','выдал','выдан'),('sale','продал','продан'),
                 ('return','вернул','возвращен'),('gift','подарил','подарен'),
                 ('passon','переслал','переслан'),('pay','выплатил','выплачен')):
    _put(_k,'give',_v)
    _put(_k,'pass',_p)
_put('sale','take','купил приобрел')
_put('win','obj','победил обыграл')
_put('win','lose','проиграл уступил')
_put('win','lost','побежден обыгран')
_put('order','dat','предшествовал')
_put('order','next','последовал')
_put('order','when','состоялся')
_add('order','when','произошел произошла произошло произошли')
_add('order','when','прошел прошла прошло прошли')
_put('motion','go','следовал двигался ехал бежал')
_add('motion','go','шел шла шло шли')
_CYR=re.compile(r'[а-я]{3,}').findall
_ACTION_KEYS=_ACTION.keys()
def _possible(line):
    return not _ACTION_KEYS.isdisjoint(_CYR(line))
_AUX={'был':'m','была':'f','было':'n','были':'p'}
_SUFFIX={
 'd':('у//о','ю/й/ь/е','е/а/я','и/ь/я','ам/и/ы/а','ям/и/я','ому/ый/ой/ое','ему/ий/ее','ым/ые','им/ие'),
 'g':('а//о','я/е/й/ь','ы/а','и/ь/я/а','ов/ы/и','ев/и','ей/и/ь','ого/ый/ой/ое','его/ий/ее'),
 'i':('ом//о','ем//й/ь/е','ой/а','ей/я','ью/ь','ами/ы/и/а','ями/и/я','ым/ый/ой/ое','им/ий/ее'),
 'a':('у/а','ю/я','а/','я/й/ь','ов/ы/и','ев/и','ей/и','ого/ый/ой','его/ий','ую/ая')}
_ENDINGS={k:[s.split('/') for s in v] for k,v in _SUFFIX.items()}
# Temporal arguments may have one agreeing adjective. Both words must match.
_ADJ_N={'m':('ый','ий','ой'),'f':('ая','яя'),'n':('ое','ее'),'p':('ые','ие')}
_ADJ_CASE={
 'g':('ого/ый/ой/ое','его/ий/ее','ой/ая','ей/яя/ая','ых/ые','их/ие'),
 'd':('ому/ый/ой/ое','ему/ий/ее','ой/ая','ей/яя/ая','ым/ые','им/ие'),
 'i':('ым/ый/ой/ое','им/ий/ее','ой/ая','ей/яя/ая','ыми/ые','ими/ие')}
def _event_name(t,case,g):
    if len(t)==1:return _forms(t[0],case,g)
    if len(t)!=2:return set()
    adj,head=t
    if len(adj)<4 or not adj.isalpha():return set()
    forms=set()
    if case=='n':
        if adj.endswith(_ADJ_N[g]):forms.add(adj)
    else:
        for suffixes in _ADJ_CASE[case]:
            ending,*rest=suffixes.split('/')
            if adj.endswith(ending) and len(adj)>len(ending)+1:
                forms.update(adj[:-len(ending)]+tail for tail in rest)
    return {a+' '+b for a in forms for b in _forms(head,case,g)}
def _forms(w,case,g=''):
    if isinstance(w,tuple):return _event_name(w,case,g)
    if len(w)<2 or w in _SKIP or w in _ADV or w in _BLOCK or not w.isalpha():return set()
    if case=='n':
        last=w[-1]
        if g=='f' and last not in 'аяь':return set()
        if g=='m' and last in 'еиоуыэю':return set()
        if g=='p' and last not in 'ыияа':return set()
        if g=='n' and last not in 'оея':return set()
        return {w}
    choices=set()
    for suffix,*rest in _ENDINGS[case]:
        if not w.endswith(suffix):continue
        x=w[:-len(suffix)]
        if len(x)<2:continue
        if suffix=='ем' and x.endswith('ь'):choices.add(x[:-1]+'ей')
        if '' in rest and (3<=len(x)<=6 or x.endswith('ьц')) and x[-2]=='ь':choices.add(x[:-2]+'е'+x[-1])
        if '' in rest and x.endswith('йц'):choices.add(x[:-2]+'ец')
        for t in rest:
            if not t and suffix=='ем' and x[-1] not in 'жшчщц':continue
            choices.add(x+t)
            if not t and x[-2] not in 'аеёиоуыэюяй':
                if x[-1] in 'лцкс':choices.add(x[:-1]+'е'+x[-1])
                if x[-1] in 'кцл':choices.add(x[:-1]+'о'+x[-1])
    return choices
def _split(s):
    # Consume whole stops first, then test the boundary without regex backtracking.
    start=0;n=len(s)
    for match in _END.finditer(s):
        i,j=match.span()
        if s[i] in '\r\n':right=i
        elif j<n and not s[j].isspace():continue
        else:right=j
        u=s[start:right].lstrip()
        if u:
            text=u.rstrip();left=right-len(u)
            yield left,left+len(text),text
        start=j
    if start<n:
        u=s[start:].lstrip()
        if u:
            text=u.rstrip();left=n-len(u)
            yield left,left+len(text),text

_LIMIT={'наличии','согласии','отсутствии','выполнении','условии','предъявлении','одобрении','соблюдении'}
_TIME={'утром','сегодня','вчера','днем','завтра','вечером','ночью','недавно','позже','позднее','сначала','затем'}
_REFLEX=set('себе себя собой собою свой своя своё свое свои своего своей своему своих своим своими свою'.split())
_PRELUDE={'а','и','после','затем','вскоре','после','потом','сразу','далее','чего','тогда','еще','вновь','он','она','они'}
def _past(w):
    if w.endswith(('ся','сь')):w=w[:-2]
    if w.endswith(('ла','ли','ло')):w=w[:-1]
    if w.endswith(('несл','везл')):w=w[:-1]
    return w if len(w)>3 and w.endswith(('ал','ил','ыл','ел','ул','ял','ол','нес','вез')) else ''
def _guard(t,kind):
    # Keep condition, temporal modifier and second predicate in separate fields.
    guard=tail=clock=()
    strong=t[:2]==('только','при')
    if strong:
        if len(t)<4:return None
        t=t[1:]
    if t[0] in ('если','при'):
        if t[0]=='при' and t[1] not in _LIMIT:return None
        if ',' in t:
            i=t.index(',')
            if i<2:return None
            guard=t[:i];t=t[i+1:]
            if t[:1]==('то',):t=t[1:]
        elif t[0]=='при' and len(t)>=6 and t[2].isalpha():
            guard=t[:3];t=t[3:]
        else:return None
        if strong:guard=('только',)+guard
    if not t:return None
    if t[0] in _TIME:
        clock=t[:1];t=t[1:]
    elif kind not in ('order','motion') and len(t)>1 and t[0] in ('после','до','перед') and t[1].isalpha():
        clock=t[:2];t=t[2:]
    if ',' in t:
        i=t.index(',')
        rest=t[i+1:];t=t[:i]
        if len(rest)<2 or ',' in rest:return None
        if rest[0]=='если' or (rest[0]=='при' and rest[1] in _LIMIT):
            if guard:return None
            guard=rest
        else:tail=rest
    if 'при' in t:
        i=t.index('при')
        if not i or guard or i+2>=len(t) or not (t[i-1]=='только' or t[i+1] in _LIMIT):return None
        i-=int(t[i-1]=='только')
        guard=t[i:];t=t[:i]
    if 'и' in t:
        if tail or t.count('и')>1:return None
        i=t.index('и')
        tail=t[i:];t=t[:i]
    if tail:
        i=0
        while i<len(tail) and tail[i] in _PRELUDE:i+=1
        if i>=len(tail) or not _past(tail[i]):return None
        if any(w in _BLOCK or w in _ACTION or w=='не' for w in tail):return None
    if not t or set(t)&_BLOCK or any(w in _ACTION for w in guard):return None
    if set(guard)&{'якобы','бы','возможно','наверное','навряд','будто','ли'}:return None
    return t,guard,tail,clock

def _slots(kind,form,g,l,r):
    # Each argument keeps its own grammatical case. The remaining words are the payload.
    if kind=='order':
        if form=='dat':yield l,'n',r,'d',()
        else:
            if l[0] in ('за','до','ранее','раньше','после','позже','позднее'):
                x,c,y=r,l[0],l[1:]
            else:x,c,y=l,r[0],r[1:]
            if form=='next' and c=='за':yield y,'i',x,'n',()
            elif form=='when' and c in ('до','раньше','ранее'):yield x,'n',y,'g',()
            elif form=='when' and c in ('после','позже','позднее'):yield y,'g',x,'n',()
    elif form=='give':
        if len(l)==1 and len(r)>=2:
            yield l[0],'n',r[0],'d',r[1:]
            yield l[0],'n',r[-1],'d',r[:-1]
        elif len(l)==2 and r:
            yield l[0],'n',l[1],'d',r
            yield l[1],'n',l[0],'d',r
    elif form=='take':
        src='у' if kind=='sale' else 'от'
        if len(l)==1 and len(r)>=3:
            if r[0]==src:yield r[1],'g',l[0],'n',r[2:]
            if r[-2]==src:yield r[-1],'g',l[0],'n',r[:-2]
        elif len(l)==3 and l[0]==src and r:yield l[1],'g',l[2],'n',r
    elif form=='pass':
        if l and len(r)==2:
            yield r[0],'i',r[1],'d',l
            yield r[1],'i',r[0],'d',l
        if len(l)==1 and len(r)>=2:
            yield l[0],'i',r[-1],'d',r[:-1]
            yield r[-1],'i',l[0],'d',r[:-1]
    elif form=='go':
        if len(l)==1 and len(r)==2:x,c,y=l[0],r[0],r[1]
        elif len(l)==2 and len(r)==1:c,y,x=l[0],l[1],r[0]
        else:return
        if c=='за':yield y,'i',x,'n',()
        elif c=='впереди':
            yield x,'n',y,'g',()
        elif c=='позади':
            yield y,'g',x,'n',()
    elif len(l)==1 and len(r)==1:
        if form=='obj':yield l[0],'n',r[0],'a',()
        elif form=='lose':yield r[0],'d',l[0],'n',()
        elif form=='lost':yield r[0],'i',l[0],'n',()

def _parse(tokens,verb):
    kind,form,g=_ACTION[verb]
    op=_guard(tokens,kind)
    if op is None:return ()
    facts,guard,tail,clock=op
    if verb not in facts:return ()
    p=facts.index(verb)
    l=facts[:p];r=facts[p+1:]
    passive=form in ('pass','lost')
    neg=False
    if l[-1:]==('не',):neg=True;l=l[:-1]
    if passive and l and l[-1] in _AUX:
        if _AUX[l[-1]]!=g:return ()
        l=l[:-1]
        if l[-1:]==('не',):
            if neg:return ()
            neg=True;l=l[:-1]
    if not l or not r or 'не' in l or 'не' in r or ',' in facts:return ()
    manner=''
    if form=='go':
        if verb.startswith('ех'):manner='ride'
        elif verb.startswith('беж'):manner='run'
        elif verb.startswith(('шл','шел')):manner='walk'
    out=[]
    for a,ca,b,cb,item in _slots(kind,form,g,l,r):
        u=_forms(a,ca,g)
        if not u:continue
        v=_forms(b,cb,g)
        if not v or u&v:continue
        if item and (item[0] in _SKIP or item[-1] in _SKIP or not all(w.isalnum() for w in item)):continue
        subject=0 if ca=='n' else 1 if cb=='n' else 2
        out.append((kind,u,v,item,passive,guard,neg,tail,clock,subject,manner))
    return out
def _sentence(s):
    line=s.lower().replace('ё','е')
    if not _possible(line):return (),()
    if len(s)>1536:
        return (),{_ACTION[w][0] for w in _WORD.findall(line) if w in _ACTION}
    t=tuple(_WORD.findall(line.rstrip('.!')))
    verbs=[w for w in t if w in _ACTION]
    if len(verbs)==1 and 3<=len(t)<=120 and max(map(len,t))<=96 and not any(c in s for c in '?«»":;()…“”'):
        return _parse(t,verbs[0]),(_ACTION[verbs[0]][0],)
    return (),{_ACTION[v][0] for v in verbs}

def _same(x,y):
    if x[3]==y[3]:return True
    if x[4]==y[4] or len(x[3])!=len(y[3]):return False
    acc,nom=(y[3],x[3]) if x[4] else (x[3],y[3])
    for j,(a,b) in enumerate(zip(acc,nom)):
        if a==b:continue
        if j>1 or len(a)<3:return False
        if a.endswith('ую') and a[:-2]+'ая'==b:continue
        if a.endswith('юю') and a[:-2]+'яя'==b:continue
        if a[-1]=='у' and a[:-1]+'а'==b:continue
        if a[-1]=='ю' and a[:-1]+'я'==b:continue
        return False
    return True

def _aligned_tails(a,d):
    if a==d:return True
    if len(a)!=len(d):return False
    diff=[(x,y) for x,y in zip(a,d) if x!=y]
    if len(diff)!=1:return False
    x,y=diff[0]
    return bool(_past(x)) and _past(x)==_past(y)
def _match(a,d):
    # Bits: 1 support, 2 disagreement, 4 an alternative reading. Mixed bits abstain.
    if a[0]!=d[0] or not _same(a,d):return 0
    same=bool(a[1]&d[1] and a[2]&d[2])
    flip=bool(a[1]&d[2] and a[2]&d[1])
    if not same and not flip:return 0
    if same and flip or a[8]!=d[8] or (a[5]!=d[5] and (a[5] or a[6]!=d[6])):return 4
    if a[10]!=d[10] and (a[10] or a[6] or d[6]):return 4
    if same:
        if a[7]!=d[7] or a[9]!=d[9] and (a[7] or set(a[3]+d[3])&_REFLEX):return 4
        return 1 if a[5:7]==d[5:7] else 2
    if a[6] or d[6] or set(a[3]+d[3])&_REFLEX or not _aligned_tails(a[7],d[7]):return 4
    return 2
def _group(kind):
    return kind if kind in ('win','motion','order') else 'transfer'
def probe64(doc,answer):
    """Return operation and whether both texts mention a shared family of actions."""
    outside=(_KEEP,False)
    if not isinstance(answer,str) or not 0<len(answer)<=4096:return outside
    if not isinstance(doc,str) or not 0<len(doc)<=65536:return outside
    q=answer.lower().replace('ё','е')
    if not _possible(q):return outside
    parts=[];requested=set()
    for i,j,s in _split(answer):
        if len(parts)>=64:return outside
        facts,kinds=_sentence(s)
        requested.update(map(_group,kinds))
        parts.append((i,j,s,facts))
    if not requested:return outside
    if len(doc)>4096:
        line=doc.lower().replace('ё','е')
        if not _possible(line):return outside
    known=set();events={};blocked=set();scope=False
    for _,_,s in _split(doc):
        if s in known:continue
        if len(known)>=384:return _KEEP,scope
        known.add(s)
        facts,kinds=_sentence(s)
        if not kinds:continue
        if not requested.isdisjoint(map(_group,kinds)):scope=True
        if not facts:blocked.update(kinds)
        for x in facts:
            seq=events.setdefault(x[0],[])
            if len(seq)>=96:return _KEEP,scope
            seq.append(x)
    if not scope:return outside
    if '?' in answer:return _KEEP,True
    best=None;complete=True
    for i,j,s,hypotheses in parts:
        if not hypotheses:
            if s not in known:complete=False
            continue
        bits=0
        for x in hypotheses:
            if x[0] in blocked:bits|=4;break
            for y in events.get(x[0],()):bits|=_match(x,y)
        if bits==2 and (not best or j-i>best[1]-best[0]):best=(i,j)
        if bits!=1:complete=False
    if best:return ('add',*best),True
    return (_CLEAR if complete and any(p[3] for p in parts) else _KEEP),True
def inspect64(doc,answer):
    """Return ('add',start,stop), ('clear',0,0) or ('keep',0,0) in Python offsets."""
    return probe64(doc,answer)[0]
