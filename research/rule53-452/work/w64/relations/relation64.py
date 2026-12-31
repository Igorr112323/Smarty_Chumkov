"""Conservative, pair-local Russian directed-event matching. No trained parameters."""
import re

_KEEP=('keep',0,0)
_CLEAR=('clear',0,0)
_END=re.compile(r'[.!?…]+[»”"]*(?=\s|$)|[\r\n]+')
_WORD=re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*|\d+(?:[,.]\d+)?|[^\s]")
_BLOCK=set(('возможно якобы предположительно вероятно ли бы будто если еслиб поскольку пока неизвестно '
    'нельзя никогда ни только без никто что или чтобы прежде вовсе всегда '
    'видимо наверное можно нужно должен должна должны условно по-видимому из-за '
    'сказано например гипотетически возможно совсем вряд вместо даже вопрос').split())
_SKIP=set(('для к от на по при в у с без за до под после над перед из и а но пусть что он она они это '
           'ему ей их им меня мне тебя тебе нас вам нам себя его нее который которой кому его не').split())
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
_PIECES=tuple(sorted({w[:4] for w in _ACTION}))
_AUX={'был':'m','была':'f','было':'n','были':'p'}
_SUFFIX={
 'd':('у//о','ю/й/ь/е','е/а/я','и/ь/я','ам/и/ы/а','ям/и/я','ому/ый/ой/ое','ему/ий/ее','ым/ые','им/ие'),
 'g':('а//о','я/е/й/ь','ы/а','и/ь/я/а','ов/ы/и','ев/и','ей/и/ь','ого/ый/ой/ое','его/ий/ее'),
 'i':('ом//о','ем/й/ь/е','ой/а','ей/я','ью/ь','ами/ы/и/а','ями/и/я','ым/ый/ой/ое','им/ий/ее'),
 'a':('у/а','ю/я','а/','я/й/ь','ов/ы/и','ев/и','ей/и','ого/ый/ой','его/ий','ую/ая')}
_ENDINGS={k:[s.split('/') for s in v] for k,v in _SUFFIX.items()}
def _forms(w,case,g=''):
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
        for t in rest:
            choices.add(x+t)
            if not t and x[-2] not in 'аеёиоуыэюяй':
                if x[-2]=='ь' and len(x)==3:choices.add(x[:-2]+'е'+x[-1])
                elif x[-1] in 'лцкс':choices.add(x[:-1]+'е'+x[-1])
    return choices
def _split(s):
    start=0
    for m in _END.finditer(s):
        r=m.start() if m[0][0] in '\r\n' else m.end()
        t=s[start:r]
        if t.strip():
            yield start+len(t)-len(t.lstrip()),start+len(t.rstrip()),t.strip()
        start=m.end()
    if start<len(s) and s[start:].strip():yield start+len(s[start:])-len(s[start:].lstrip()),len(s.rstrip()),s[start:].strip()
def _guard(tokens):
    guard=tail=()
    main=tokens
    if tokens[0] in ('если','при'):
        if ',' not in tokens:return None
        i=tokens.index(',')
        guard=tokens[:i]
        if len(guard)<2:return None
        main=tokens[i+1:]
        if main[:1]==('то',):main=main[1:]
    elif ',' in tokens:
        i=tokens.index(',')
        rest=tokens[i+1:]
        if not rest:return None
        main=tokens[:i]
        if rest[0] in ('если','при') and len(rest)>1:guard=rest
        elif rest[0] in ('возможно','если','наверное','видимо','будто','что','якобы','но','хотя'):return None
        else:tail=rest
    if 'при' in main:
        i=main.index('при')
        if i and not guard and i+1<len(main) and (main[i-1]=='только' or main[i+1] in ('наличии','условии','отсутствии','согласии')):
            i-=int(main[i-1]=='только')
            guard=main[i:];main=main[:i]
        else:return None
    if set(main)&_BLOCK or any(t in _ACTION for t in tail):return None
    return main,guard,tail
def _slots(kind,form,g,l,r):
    # Each argument keeps its own grammatical case. The remaining words are the payload.
    if form=='give':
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
            yield l[0],'d',r[-1],'i',r[:-1]
    elif form in ('go','when','next'):
        if len(l)==1 and len(r)==2:x,c,y=l[0],r[0],r[1]
        elif len(l)==2 and len(r)==1:c,y,x=l[0],l[1],r[0]
        else:return
        if c=='за' and form in ('go','next'):yield y,'i',x,'n',()
        elif (form=='go' and c=='впереди') or (form=='when' and c in ('до','ранее','раньше')):
            yield x,'n',y,'g',()
        elif (form=='go' and c=='позади') or (form=='when' and c in ('после','позже','позднее')):
            yield y,'g',x,'n',()
    elif len(l)==1 and len(r)==1:
        if form=='obj':yield l[0],'n',r[0],'a',()
        elif form=='dat':yield l[0],'n',r[0],'d',()
        elif form=='lose':yield r[0],'d',l[0],'n',()
        elif form=='lost':yield r[0],'i',l[0],'n',()
def _events(text):
    if len(text)>1536 or any(ch in text for ch in '?«»":;()…'):return ()
    tokens=tuple(_WORD.findall(text.rstrip('.!').lower().replace('ё','е')))
    if not 3<=len(tokens)<=120 or max(map(len,tokens))>96:return ()
    ids=[i for i,x in enumerate(tokens) if x in _ACTION]
    if len(ids)!=1:return ()
    op=_guard(tokens)
    if op is None:return ()
    facts,guard,tail=op
    verb=tokens[ids[0]]
    if verb not in facts:return ()
    p=facts.index(verb)
    kind,form,g=_ACTION[verb]
    l=facts[:p];r=facts[p+1:]
    passive=form in ('pass','lost')
    neg=False
    if l[-1:]==('не',):
        neg=True;l=l[:-1]
    if passive and l and l[-1] in _AUX:
        if _AUX[l[-1]]!=g:return ()
        l=l[:-1]
        if l[-1:]==('не',):
            if neg:return ()
            neg=True;l=l[:-1]
    if not l or not r or 'не' in l or 'не' in r or ',' in facts:return ()
    out=[]
    for a,ca,b,cb,item in _slots(kind,form,g,l,r):
        u=_forms(a,ca,g)
        if not u:continue
        v=_forms(b,cb,g)
        if not v or u&v:continue
        if item and (item[0] in _SKIP or item[-1] in _SKIP or 'и' in item or not all(w.isalnum() for w in item)):continue
        out.append((kind,u,v,item,passive,guard,neg,tail))
    return out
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
def _match(a,d):
    if a[0]!=d[0] or a[-1]!=d[-1] or not _same(a,d):return 0
    if a[5] and a[5]!=d[5]:return 0
    if a[1]&d[1] and a[2]&d[2]:
        if a[5]!=d[5] and a[6]!=d[6]:return 0
        return 1 if a[5:]==d[5:] else 2
    if not a[6] and not d[6] and a[1]&d[2] and a[2]&d[1]:return 2
    return 0
def inspect64(doc,answer):
    """Conflict -> ('add', start, stop); support -> ('clear',0,0); otherwise abstain."""
    if not isinstance(answer,str) or not 0<len(answer)<=4096:return _KEEP
    if not isinstance(doc,str) or not 0<len(doc)<=65536:return _KEEP
    q=answer.lower().replace('ё','е')
    if not any(s in q for s in _PIECES):return _KEEP
    parts=[(i,j,s,_events(s)) for i,j,s in _split(answer)]
    if len(parts)>64 or not any(x[3] for x in parts):return _KEEP
    known=set();events={}
    for _,_,s in _split(doc):
        if s in known:continue
        if len(known)>=384:return _KEEP
        known.add(s)
        line=s.lower().replace('ё','е')
        if not any(key in line for key in _PIECES):continue
        for x in _events(s):
            seq=events.setdefault(x[0],[])
            if len(seq)>=96:return _KEEP
            seq.append(x)
    best=None;complete=True
    for i,j,s,hypotheses in parts:
        if not hypotheses:
            if s not in known:complete=False
            continue
        bits=0
        for x in hypotheses:
            for y in events.get(x[0],()):bits|=_match(x,y)
        if bits==2 and (not best or j-i>best[1]-best[0]):best=(i,j)
        if bits!=1:complete=False
    if best:return ('add',*best)
    return _CLEAR if complete else _KEEP
