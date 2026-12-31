"""Optional exact-context edit evidence. All offsets refer to the unmodified answer."""
import re

_NO=(),False
_END=re.compile(r'\.(?=\s|\Z)|[\r\n]+|\Z')
_NUM=re.compile(r'(?<![\w.,])[+\-−]?(?:[0-9]{1,3}(?:[ \xa0\u202f][0-9]{3})+|[0-9]+)(?:[.,][0-9]+)?(?!\w)')
_RISK=re.compile(r'[+−\-–—~≈<>=≤≥*×:/|#№"«»“”()\[\]…;]|'
 r'\b(?:не|ни|нет|без|ли|бы|если|пока|или|либо|от|до|по|около|почти|свыше|порядка|между|приблиз\w*|'
 r'ник\w*|примерн\w*|бол(?:ьше|ее)|менее|меньше|выше|ниже|миним\w*|максим\w*|ранее|раньше|позже|позднее|'
 r'иногда|часто|редко|порой|едва|чуть|многие|часть|некотор\w*|одни|другие|кто|'
 r'номер\w*|код\w*|модел\w*|артикул\w*|плюс|минус|возмож\w*|долж\w*|вероят\w*|мож\w*|мог\w*|буд\w*|все|всё|всегда|только)\b',re.I)
_NEG=re.compile(r'([А-ЯЁа-яё]{2,}(?: [А-ЯЁа-яё]{2,}){0,2}) не '
 r'([а-яё]+(?:[аяуе][ею]т|о[ия]т|[жшчщз]ит|[дзсвчр]ёт|[аяи]л[аои])(?:ся|сь)?)')

def _clean(s):return ' '.join(s.split())

def _parts(s):
    i=0
    for m in _END.finditer(s):
        part=s[i:m.start()]
        if part.strip():yield i,part
        i=m.end()

def _value(s):
    if len(s)>64:raise ValueError
    a,_,b=''.join(s.lstrip('+-−').split()).replace(',','.').partition('.')
    if len(a)<=3 and a.strip('0') and len(b)==3:raise ValueError
    if len(a)==2 and a[0]=='0' and len(b)==2 and '.' in s:raise ValueError
    a,b=a.lstrip('0'),b.rstrip('0')
    return bool((a or b) and s[0] in '-−'),a,b

def _parse(p,s):
    hits=list(_NUM.finditer(s))
    if re.search(r'\d',_NUM.sub('',s)):raise ValueError
    vals=tuple(_value(m[0]) for m in hits)
    if len(hits)!=1:return _clean(s),vals,None
    l,h=hits[0].span()
    return (_clean(s[:l]),_clean(s[h:])),vals,(p+l,p+h-1)

def details64(document,answer):
    if not (isinstance(document,str) and isinstance(answer,str) and
            0<len(answer)<=4096 and 0<len(document)<=65536):return _NO
    if answer==document or re.search('[!?]',answer+document):return _NO
    numeric=re.search(r'\d',answer)
    if not numeric and 'не' not in answer:return _NO
    ds=list(_parts(document))
    qs=list(_parts(answer))
    if len(ds)!=len(qs):return _NO
    if len(ds)==1:
        m=_NEG.fullmatch(_clean(qs[0][1]))
        base=_clean(ds[0][1])
        if m and ' '.join(m.groups())==base and not _RISK.search(base):return (),True
    if not numeric:return _NO
    seen=set()
    old=set()
    new=set()
    out=[]
    try:
        for d,q in zip(ds,qs):
            k,x,_=_parse(*d)
            j,y,pos=_parse(*q)
            if k!=j:return _NO
            if pos:
                anchor=k[0] if len(k[0].split())>=2 else k
                if anchor in seen:return _NO
                seen.add(anchor)
            old.update(x)
            if x==y:continue
            if not pos:return _NO
            ctx=' '.join(k)
            if _RISK.search(ctx) or len(re.findall(r'[^\W\d_]{2,}',ctx))<2:return _NO
            new.update(y)
            out.append(pos)
    except ValueError:return _NO
    return (tuple(out),False) if new.isdisjoint(old) else _NO
