"""Conservative, reversible checks for a complete statement and a missing prerequisite."""
import re
if __package__ and __package__.startswith('spanver'):
    from . import evidence34 as ev
else:
    from bridge import frame65 as f
    ev=f.ev

MARKERS=('при ','если ','только при ','лишь при ','при условии ','при наличии ','в случае ','за исключением ','кроме ')
START=r'(?:(?:только |лишь )?если|только при|лишь при|при условии|при наличии|в случае|за исключением|кроме|при(?= [а-я]{3,}(?:ии|ке|ости|тии)\b))'
AVOID=r'\b(?:не только|вряд ли|наверное|вероятно|возможно|предположительно|может быть|если бы|мог бы|по-видимому)\b'
def norm(text):
    return ' '.join(text.casefold().replace('ё','е').strip(' .;!?\r\n\t').split())
def form(s):
    if '?' in s:return None
    x=norm(s)
    if not x or re.search(AVOID,x):return None
    return x
def contents(s):
    return set(ev.roots(s))
def verbal(s,addition=False):
    # Productive past forms, without interpreting every noun in -ели as an action.
    if addition and re.fullmatch(r'[а-я]+(?:ый|ая|ой|ое|ий|яя|ее|ие|ые) [а-я]+',s):return False
    prefix=r'(?:в|во|взо|вы|до|за|из|на|над|о|об|обо|от|ото|пере|по|под|подо|при|про|раз|разо|с|со|у)?'
    if re.search(r'\b'+prefix+r'(?:ш(?:ел|л[иао])|(?:лет|сид|гор|гляд|смотр|шум)ел[аио]?)\b',s):return True
    if re.search(r'\b'+prefix+r'(?:вез|нес|гас|мерз|рос|исчез|лег|мок|плыл|брел|замер|сел|взял|был|стал|спал|вел)(?:ла|ли|ло|а|и|о)?\b',s):return True
    if not addition and re.search(r'\b[а-я]{3,}ен\b',s):return True
    return bool(re.search(r'\b(?:[а-я]{3,}(?:ает|яет|ует|ается|яется|уется|ится|ятся|ются|ется|ят|ют|ут|ит|ет|нули|нула|нуло|нул|али|или|ила|ала|ало|алось|илось|ились|ались|ался|ился|ал|ил|ан|ена|ены|ено)|есть|был|была|было|были|нет|можно|нельзя|доступен|открыт|закрыт)\b',s))
def restricted(conditioned):
    # Only an isolated leading or trailing condition, never an interior deletion.
    x=form(conditioned)
    if not x or x.count(',')>1:return None
    m=re.fullmatch('('+START+r') ([^,]+), (?:то )?([^,]+)',x)
    if m:
        marker,clause,main=m.groups()
    else:
        m=re.fullmatch(r'([^,]+?)(,?) ('+START+r') ([^,]+)',x)
        if not m:return None
        main,comma,marker,clause=m.groups()
        if marker=='если' and not comma:return None
    if marker=='при' and len(clause.split())<2:return None
    if not contents(clause) or len(main.split())<2 or not verbal(main):return None
    if any(x in main for x in MARKERS) or re.search(r'\b(?:или|либо)\b',clause):return None
    return main
META=r'\b(?:(?:данны[ех]|сведени[яй]|информаци[яию]|подтверждени[яй]|подробност[ие]й?)\b.{0,80}?\b(?:нет|отсутствуют|отсутствует|не найден[ыо]?)|не (?:сообщается|упоминается|сказано|говорится|указано|подтверждено)|нет (?:данных|информации|сведений)|неизвестно|недостаточно сведений|сомнительно|по неподтвержденным данным)\b'
RISK=r'\b(?:если|или|либо|не|нет|и|как|хотя|лишь|только|кажд\w*|все\w*|ни|нигде|никто|никому|ничто|никог\w+|ничег\w+|никак\w*|ничь\w*|до|после|раньше|позже|между|вместо|потому|чем|против|больше|меньше|без|из|по|при|над|в|во|на|со?|о|от|к|у|для|за)\b'
def uncertain(phrase):
    return not form(phrase) or bool(re.search(META,norm(phrase)))
def shared_subject(s,body):
    match=re.match(r'^([а-я]{3,})\s+(.*)$',s)
    if not match:return None
    first,tail=match.groups()
    if not any(x.split()[0]==first for x in body if x):return None
    return tail
def same_claim(s,t):
    # Allow movement of the last argument, never a bag-of-words permutation.
    if s==t:return True
    if max(len(s),len(t))>340 or re.search(RISK,s+' '+t):return False
    if not all(re.fullmatch(r'[а-я]+(?: [а-я]+){2,13}',p)for p in (s,t)):return False
    a=s.split();b=t.split()
    if len(a)==len(b) and len(a)>=4:
        for u,v in ((a,b),(b,a)):
            if u[1:]==v[:-1] and u[0]==v[-1] and re.search(r'(?:у|ю|ом|ами|ение|ание|ий)$',u[0]):
                if re.fullmatch(r'[а-я]{3,}(?:л|ла|ли|ло|ет|ит|ют|ят)',v[1]) and len(set(a))==len(a):return True
    if len(a)==len(b) and 3<=len(a)<=5:
        for active,passive in ((a,b),(b,a)):
            if passive[0]!=active[-1] or not re.fullmatch(r'[а-я]{3,}(?:ан|ана|ано|аны)',passive[1]):continue
            verb=active[-2];stem=re.sub(r'л[ао]?$','',verb)
            if stem==verb or stem!=re.sub(r'н[аоы]?$','',passive[1]):continue
            def actor(base,instr):
                return len(base)>=3 and (base.endswith('а') and instr==base[:-1]+'ой' or
                    base.endswith('я') and instr==base[:-1]+'ей' or
                    base[-1] not in 'аеёиоуыэюя' and instr==base+'ом')
            if all(actor(x,y)for x,y in zip(active[:-2],passive[2:],strict=True)):return True
    return False
def scope(text,docs):
    t=form(text)
    hit=re.search(r'\b(?:все|всем|всех|всеми|каждый|каждая|каждое|любой|любому|любая|всегда|везде)\b',text,re.I)
    if not hit or not t:return None
    before,after=t.split(norm(hit[0]),1) if t.count(norm(hit[0]))==1 else ('','')
    if not before and not after:return None
    if len(t.split())<4 or not verbal(t):return None
    eligible=[]
    for phrase in docs:
        if before and not phrase.startswith(before):continue
        if after and not phrase.endswith(after):continue
        restrict=phrase[len(before):len(phrase)-len(after)]
        if re.fullmatch(r'(?:только|лишь|исключительно)(?: [а-я]{3,}){0,3}',restrict):
            eligible.append(phrase)
    if len(set(eligible))==1:return hit.span()
    return None
def evaluate(answer,document,direct):
    if not 0<len(answer)<=2500 or not 0<len(document)<=24000:return direct
    if answer.strip()==document.strip():return []
    left=ev.claims(answer)
    right=ev.claims(document)
    if not left or not right or len(left)*len(right)>4096:return direct
    if any(uncertain(s)for _,_,s in left):return direct
    valid={x for _,_,s in right if (x:=form(s)) and not uncertain(s)}
    if all(form(t) in valid for _,_,t in left):return []
    if __package__ and __package__.startswith('spanver'):
        from . import facts65
    else:
        from clauses import facts65
    verified=facts65.evidence(answer,document)
    if verified is not None:return wrap(verified,0)
    if facts65.conflict(answer,document):return direct
    levels={}
    for _,_,phrase in right:
        key=restricted(phrase)
        if key and form(phrase) in valid:levels.setdefault(key,set()).add(form(phrase))
    for _,_,stmt in left:
        x=form(stmt)
        if not x or len(x.split())<2 or not verbal(x) or x in valid:continue
        if re.search(r'\b(?:если|бы|не|или|либо)\b',x):continue
        for y in valid:
            if not y.startswith('при ') or not y.endswith(' '+x):continue
            lead=y[:-len(x)-1]
            if (re.fullmatch(r'при [а-я]{3,}(?:ании|ении|тии) [а-я-]+(?: [а-я-]+){0,4}',lead)
                and not re.search(r'\b(?:не|нет|либо|или|бы|если)\b',lead)
                and contents(lead.split(' ',2)[-1])):
                levels.setdefault(x,set()).add(y)
    support=0
    tags=[]
    unresolved=[]
    for l,r,t in left:
        x=form(t)
        if x in valid or any(same_claim(x,y) for y in valid):
            support+=1
            continue
        if x in levels:
            if len(levels[x])!=1:return direct
            tags.append(ev.span(l,r,.90,'omission'))
            continue
        area=scope(t,valid)
        if area:
            tags.append(ev.span(l+area[0],l+area[1]-1,.95,'scope'))
            continue
        changes=None if len(left)==1 else facts65.evidence(t,document)
        if changes is not None:
            if not changes:support+=1
            tags.extend(wrap(changes,l))
            continue
        if ev.same_quantity(t,document):
            support+=1
            continue
        unresolved.append((l,r,t,x))
    if unresolved:
        if not support or len(left)<2:return direct
        bag=contents(document)
        for l,r,t,x in unresolved:
            if ev.NOTICE.search(t) or any(m in x for m in MARKERS) or re.search(r'\b(?:или|либо)\b',x):return direct
            probe=shared_subject(x,valid) or x
            roots=contents(probe)
            if len(roots)<2 or not verbal(probe,addition=True) or bag&roots:return direct
            tags.append(ev.span(l,r,.90,'unsupported_addition'))
    return sorted(tags,key=lambda v:v['start'])
def wrap(values,offset):
    return [ev.span(l+offset,r+offset,.95,t)for l,r,t in values]
def after_direct(spans,answer,document):
    return evaluate(answer,document,spans)
def decide(answer,document,direct):
    return evaluate(answer,document,direct)
