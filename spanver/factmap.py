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
