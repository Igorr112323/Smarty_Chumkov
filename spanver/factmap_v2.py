"""P54 fact-map v2: fixed lexical heuristics, never inspect gold."""
import re
from spanver import factmap as v1

_WORD=re.compile(r'[а-яёa-z]{4,}',re.I)
_MODAL=re.compile(r'\b(?:вправе|может|имеет\s+право|обязан(?:а|ы|о)?|должен|должна|должны)\b',re.I)
_ORDER=re.compile(r'\b(?:до|после)\b',re.I)
_NEG=re.compile(r'\b(?:не|без)\b',re.I)
_COND=re.compile(r'\b(?:если|при\s+условии|за\s+исключением|кроме)\b',re.I)
_SCOPE=re.compile(r'\b(?:все|вся|весь|некоторые|только|каждый|любые)\b',re.I)
_ROLE=re.compile(r'\b(арендатор|арендодатель|заказчик|исполнитель|покупатель|продавец|работник|работодатель)\s+(?:вправе|может|имеет\s+право|обязан(?:а|ы|о)?|должен|должна|должны)\b',re.I)
_NUMBER=re.compile(r'(?<![\w])\d+(?:[,.]\d+)?\s*(?:%|руб(?:лей|ля|ль|\.)?|дн(?:ей|я|ь)|сут(?:ки|ок|кам)|месяц(?:ев|а)?|лет|год(?:а|ов)?|час(?:ов|а)?|недел(?:я|и|ь))(?![а-яёa-z])',re.I)
_PART=re.compile(r'(?P<value>\d+(?:[,.]\d+)?)\s*(?P<unit>%|руб(?:лей|ля|ль|\.)?|дн(?:ей|я|ь)|сут(?:ки|ок|кам)|месяц(?:ев|а)?|лет|год(?:а|ов)?|час(?:ов|а)?|недел(?:я|и|ь))',re.I)

def _atoms(text):
    result=v1._atoms(text)
    for a in result:
        a['words']-={'может','право','имеет','должны','должна','каждый','любые','только','некоторые','обязан','сутки','недели'}
    return result

def _choose(atom,docs):
    score=[(len(atom['words']&d['words']),d) for d in docs]
    if not score:return None
    best=max(n for n,_ in score);w=[d for n,d in score if n==best]
    return w[0] if best>=1 and len(w)==1 else None

def _unit(s):
    s=v1._canon(s)
    for prefix,label in [('руб','руб'),('дн','день'),('сут','день'),('месяц','месяц'),('год','год'),('лет','год'),('час','час'),('недел','неделя')]:
        if s.startswith(prefix):return label
    return s

def _scope(s):return v1._canon(s)

def _clause(text,start,end):
    # Atom excludes sentence terminator: decimal/date punctuation is retained.
    left=start
    while left>0 and text[left-1] not in ',;:!?\n':left-=1
    right=end
    while right+1<len(text) and text[right+1] not in ',;:!?\n':right+=1
    while left<=right and text[left].isspace():left+=1
    while right>=left and (text[right].isspace() or text[right] in '.,;:!?'):right-=1
    if left>right or not _WORD.search(text[left:right+1]):
        left=0;right=len(text)-1
        while left<=right and text[left].isspace():left+=1
        while right>=left and (text[right].isspace() or text[right] in '.,;:!?'):right-=1
    return left,right

def detect(document,answer):
    if not isinstance(document,str) or not isinstance(answer,str):raise TypeError('text required')
    docs=_atoms(document);out=[]
    for atom in _atoms(answer):
        doc=_choose(atom,docs)
        if doc is None:continue
        t,d=atom['text'],doc['text'];signals=[]
        def one(p,s):return v1._one(p,s)
        def add(m,k):
            if m:signals.append((m.start(),m.end()-1,k))
        for name,pat in (('DATE-POINT',v1._DATE),('DATE-ORDER',_ORDER),('MODAL-RIGHT-OBLIGATION',_MODAL)):
            a,b=one(pat,t),one(pat,d)
            if not a or not b:continue
            x,y=_scope(a.group()),_scope(b.group())
            if name=='MODAL-RIGHT-OBLIGATION':
                x='right' if x in ('вправе','может','имеетправо') else 'duty';y='right' if y in ('вправе','может','имеетправо') else 'duty'
            if x!=y:add(a,name)
        a,b=one(_PART,t),one(_PART,d)
        if a and b:
            x,y=v1._canon(a.group('value')),v1._canon(b.group('value'));xu,yu=_unit(a.group('unit')),_unit(b.group('unit'))
            if x!=y:add(a,'NUM-VALUE')
            if xu!=yu:add(a,'NUM-UNIT')
            if (x!=y or xu!=yu) and xu in ('день','месяц','год','час','неделя') and yu in ('день','месяц','год','час','неделя'):add(a,'TERM-DURATION')
        a,b=one(_ROLE,t),one(_ROLE,d)
        if a and b and _scope(a.group(1))!=_scope(b.group(1)):add(a,'PARTY-ROLE')
        for pat,name in ((_NEG,'NEGATION'),(_COND,'CONDITION-OMISSION'),(_SCOPE,'SCOPE-QUANTIFIER')):
            a,b=one(pat,t),one(pat,d)
            different=(bool(a)!=bool(b)) or (name=='SCOPE-QUANTIFIER' and a is not None and b is not None and _scope(a.group())!=_scope(b.group()))
            if different:add(a or _WORD.search(t),name)
        for start,end,name in signals:
            a,b=_clause(t,start,end)
            if a<=b:out.append({'start':atom['start']+a,'end':atom['start']+b,'rules':[name]})
    out.sort(key=lambda z:(z['start'],z['end']));merged=[]
    for x in out:
        if merged and x['start']<=merged[-1]['end']:
            merged[-1]['end']=max(merged[-1]['end'],x['end']);merged[-1]['rules']=sorted(set(merged[-1]['rules']+x['rules']))
        else:merged.append(x)
    return merged
