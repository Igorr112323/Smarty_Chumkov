"""Evidence-bound measurements, including plausible new attributes not present in the source."""
import re
from .pivot_features import context,terms,bindings,claims,DENY,EXCLUDE
CAVEAT=re.compile(r'\b(?:допустим|пусть|вычисл\w*|пример\w*|сравнен\w*|вероят\w*|гипотез\w*|оценочн\w*|не|нет|никак\w*|без|если|ли|равнял\w* бы|может|могл\w*)\b',re.I)
def detect(a,d):
    doc=context(d)
    buckets,attr,_,_=doc[0]
    rows=claims(a)
    def grounded(s):
        words=terms(s)
        if len(words)<3:return False
        return max((sum(x in b for x in words) for b in doc[0][-1]),default=0)>=.75*len(words) and any(
            (u,v) in doc[-1] for u,v in zip(words,words[1:]))
    linked=[grounded(s) for l,h,s in rows]
    for j,(l,h,s) in enumerate(rows):
        if len(s)>175 or '?' in s or DENY.search(s) or EXCLUDE.search(s) or CAVEAT.search(s):continue
        if not any(hit for t,hit in enumerate(linked) if t!=j and abs(t-j)<=1):continue
        for val,key,unit in bindings(s):
            unit=unit or bool(re.search(r'(?<!\d)'+re.escape(val)+r'\s*(?:килограмм\w*|экземпляр\w*|гектар\w*|квадратн\w* метр\w*|кубическ\w* метр\w*)\b',s,re.I))
            if key and unit and key not in attr and val not in buckets:
                return [(l,h)]
    return None
