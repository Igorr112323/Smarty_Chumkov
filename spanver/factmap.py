"""Conservative, untrained semantic fact-map detector, P52.

Only explicit and locally matched contrasts are emitted. This is not legal
advice or an entailment system. Character coordinates are inclusive.
"""
import re

_SENTENCE = re.compile(r'(?:\d{1,2}[./]\d{1,2}[./]\d{4}|[^.!?\n])+(?:[.!?]+|$)')
_WORD = re.compile(r'[а-яёa-z]{4,}', re.I)
_DATE = re.compile(r'(?<!\d)(\d{1,2})[./](\d{1,2})[./](\d{4})(?!\d)')
_NUMBER = re.compile(r'(?<![\w])\d+(?:[,.]\d+)?\s*(?:%|руб(?:лей|ля|ль|\.)?|дн(?:ей|я|ь)|месяц(?:ев|а)?|лет|год(?:а|ов)?|час(?:ов|а)?)(?![а-яёa-z])', re.I)
_MODAL = re.compile(r'\b(?:вправе|обязан(?:а|ы|о)?|обязаны)\b', re.I)
_ORDER = re.compile(r'\b(?:до|после)\b', re.I)
_IGNORE = {'стороны','сторона','данный','также','должен','должна','право','вправе','обязан','обязана','обязаны','после','которые','который','договор','согласно','месяцев','месяца','месяц','лет','года','рублей','дней','срока','срок'}

def _atoms(text):
    atoms=[]
    for m in _SENTENCE.finditer(text):
        t=m.group();words={w.lower().replace('ё','е') for w in _WORD.findall(t)}-_IGNORE
        atoms.append({'start':m.start(),'end':m.end()-1,'text':t,'words':words})
    return atoms

def _choose(atom, document_atoms):
    # Require two exact content words and a unique strongest match. No guess on ties.
    scored=[(len(atom['words'] & doc['words']), doc) for doc in document_atoms]
    if not scored:return None
    best=max(x[0] for x in scored)
    winners=[d for n,d in scored if n==best]
    return winners[0] if best>=2 and len(winners)==1 else None

def _one(pattern, text):
    found=list(pattern.finditer(text))
    return found[0] if len(found)==1 else None

def _canon(s):return re.sub(r'\s+','',s.lower().replace('ё','е').replace(',','.'))

def detect(document, answer):
    """Return inclusive spans with rule IDs; only number, date, modal, order enabled.

    Party roles, omitted conditions, negation and quantifier rules intentionally
    remain disabled: the minimum deterministic anchor is insufficient to prove
    action/role polarity. Overlaps are merged to keep evaluator spans disjoint.
    """
    if not isinstance(document,str) or not isinstance(answer,str):raise TypeError('text required')
    docs=_atoms(document);result=[]
    for atom in _atoms(answer):
        doc=_choose(atom,docs)
        if doc is None:continue
        for name,pattern in (('DATE-POINT',_DATE),('NUM-VALUE',_NUMBER),('MODAL-RIGHT-OBLIGATION',_MODAL),('DATE-ORDER',_ORDER)):
            x,y=_one(pattern,atom['text']),_one(pattern,doc['text'])
            if not x or not y:continue
            left,right=_canon(x.group()),_canon(y.group())
            if name=='MODAL-RIGHT-OBLIGATION':
                left='right' if left=='вправе' else 'obligation';right='right' if right=='вправе' else 'obligation'
            if left==right:continue
            result.append({'start':atom['start']+x.start(),'end':atom['start']+x.end()-1,'rules':[name]})
    result.sort(key=lambda p:(p['start'],p['end']))
    merged=[]
    for p in result:
        if merged and p['start']<=merged[-1]['end']:
            merged[-1]['end']=max(merged[-1]['end'],p['end']);merged[-1]['rules']=sorted(set(merged[-1]['rules']+p['rules']))
        else:merged.append(p)
    return merged

# Additional independently preregistered contrasts. Conservative clause anchors
# and role grammar deliberately abstain rather than infer ambiguous semantics.
_NEG = re.compile(r'\b(?:не|без)\b', re.I)
_COND = re.compile(r'\b(?:если|при условии|за исключением|кроме)\b', re.I)
_SCOPE = re.compile(r'\b(?:все|вся|весь|некоторые|только)\b', re.I)
_ROLE = re.compile(r'\b(арендатор|арендодатель|заказчик|исполнитель|покупатель|продавец|работник|работодатель)\s+(?:вправе|обязан(?:а|ы|о)?|должен|должна)\b',re.I)
_NUMPART = re.compile(r'(?P<value>\d+(?:[,.]\d+)?)\s*(?P<unit>%|руб(?:лей|ля|ль|\.)?|дн(?:ей|я|ь)|месяц(?:ев|а)?|лет|год(?:а|ов)?|час(?:ов|а)?)',re.I)
_DURATION = re.compile(r'^(?:дн|месяц|лет|год|час)',re.I)
_base_detect=detect

def detect(document, answer):
    """P53 frozen P52-family extension; inclusive output offsets."""
    result=_base_detect(document,answer)
    docs=_atoms(document)
    for atom in _atoms(answer):
        doc=_choose(atom,docs)
        if doc is None:continue
        text,dt=atom['text'],doc['text']
        def emit(match,name):
            if match:result.append({'start':atom['start']+match.start(),'end':atom['start']+match.end()-1,'rules':[name]})
        a,b=_one(_NUMPART,text),_one(_NUMPART,dt)
        if a and b:
            av,bv=_canon(a.group('value')),_canon(b.group('value'))
            au,bu=_canon(a.group('unit')),_canon(b.group('unit'))
            if av==bv and au!=bu:emit(a,'NUM-UNIT')
            if (av!=bv or au!=bu) and _DURATION.match(au) and _DURATION.match(bu):emit(a,'TERM-DURATION')
        a,b=_one(_ROLE,text),_one(_ROLE,dt)
        if a and b and _canon(a.group(1))!=_canon(b.group(1)):emit(a,'PARTY-ROLE')
        # The matching action's clause is emitted when a qualifier is missing.
        # Scope is only a heuristic: it cannot establish logical entailment.
        for pat,name in ((_NEG,'NEGATION'),(_COND,'CONDITION-OMISSION'),(_SCOPE,'SCOPE-QUANTIFIER')):
            a,b=_one(pat,text),_one(pat,dt)
            different=(bool(a)!=bool(b)) if name!='SCOPE-QUANTIFIER' else ((bool(a)!=bool(b)) or (a and b and _canon(a.group())!=_canon(b.group())))
            if different:
                match=a or _WORD.search(text)
                emit(match,name)
    result.sort(key=lambda p:(p['start'],p['end']))
    merged=[]
    for p in result:
        if merged and p['start']<=merged[-1]['end']:
            merged[-1]['end']=max(merged[-1]['end'],p['end']);merged[-1]['rules']=sorted(set(merged[-1]['rules']+p['rules']))
        else:merged.append(p)
    return merged
