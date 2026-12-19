"""Observable claim features. No question, topic labels, identifiers or split metadata."""
import re,math
from .protocol_candidates import candidate_spans
from .claim_policy import overlap
WORD=re.compile(r'[^\W_]+',re.UNICODE)
SENT=re.compile(r'[^.!?\n]+[.!?]*')
FILTER=re.compile(r'(?im)^##\s*\d+\s*$')
DENY=re.compile(r'не (?:представ|привод|упомина|указ|содерж|дан|найд|говор|раскры|привед|описа|уда[её]т)|нет (?:информ|свед|данн|прям|конкрет|ответ|упомин)|отсутству|невозмож|недостаточ|нельзя (?:определ|сказ|ответ|сдела)|no (?:information|mention)|not (?:mention|provide|contain|specif|state)',re.I)
CAVEAT=re.compile(r'однако|вместе с тем|тем не менее|в то же время|в целом|при этом|но |хотя|however|nevertheless|although',re.I)
HEDGE=re.compile(r'возможно|вероятно|можно предположить|обычно|могут|может|в частности|например|по всей видимости|исходя из|таким образом|судя по|maybe|might|could|typically|usually|for example',re.I)
DOC=re.compile(r'документ|контекст|источник|в текст|материал|предоставлен|привед[её]н|passage|document|text|context|according to',re.I)
LIST=re.compile(r'(?m)^(?:\s*[*•–—-]|\s*\d+[.)])\s+')
NEG={'не','нет','ни','нельзя','никогда','без','нигде','запрещено','not','never','no','without'}
def frac(n,d):
    return n/max(d,1)
def roots(w):
    return [x[:5] if len(x)>5 else x for x in w if len(x)>3 or x.isdigit()]
def grams(w,n):
    return set(zip(*(w[i:] for i in range(n))))
def coverage(p,d):
    return frac(len(p&d),len(p))
def reps(t):
    fs=[len(z.findall(t)) for z in (DENY,CAVEAT,HEDGE,DOC,LIST)]
    return fs+[int(k>0) for k in fs]+[t.count('\n'),t.count(':'),t.count('('),t.count('«')+t.count('"'),
        t.count(','),t.count('**'),t.count(';'),len(SENT.findall(t)),int(bool(fs[0] and fs[1]))]

def inputs(a,d):
    d=FILTER.sub('',d)
    dw=WORD.findall(d.lower().replace('ё','е'))
    bag=set(dw)
    dr=roots(dw)
    keys=set(dr)
    big,tri=grams(dr,2),grams(dr,3)
    support=[set(roots(WORD.findall(m[0].lower().replace('ё','е')))) for m in SENT.finditer(d) if len(m[0])>10]
    by={}
    for j,s in enumerate(support):
        for w in s:
            by.setdefault(w,[]).append(j)
    def local(t):
        raw=WORD.findall(t)
        w=[x.casefold().replace('ё','е') for x in raw]
        rt=roots(w)
        u=set(rt)
        missing=u-keys
        names={x[:5] for x,c in zip(w,raw) if c[:1].isupper() and len(c)>3}
        nums={x for x in w if x.isdigit()}
        votes={}
        for x in u:
            for j in by.get(x,()):
                votes[j]=votes.get(j,0)+1
        winners=sorted(votes,key=votes.get,reverse=True)
        top=support[winners[0]] if winners else set()
        pair=top|(support[winners[1]] if len(winners)>1 else set())
        streak=peak=0
        for x in rt:
            streak=streak+1 if x in missing else 0
            peak=max(peak,streak)
        cv=coverage(u,keys)
        return [math.log1p(len(t)),cv,coverage(u,top),coverage(u,pair),
            coverage(set(w),bag),coverage(grams(rt,2),big),coverage(grams(rt,3),tri),
            len(missing),len(names-keys),len(nums-bag),len(names),len(nums),peak,
            frac(peak,len(rt)),int(not missing),len(set(w)&NEG),len((set(w)&NEG)-bag),
            frac(len(set(rt)),len(rt)),frac(len(rt),len(w)),len([x for x in missing if len(x)>=5]),
            frac(sum(1 for x in u if len(by.get(x,()))==1),len(u)),
            frac(len(votes),len(support)),cv-coverage(u,top),len(u)]
    whole=local(a)
    style=reps(a)
    info=[math.log1p(len(d)),frac(len(a),len(d)),len(support)]+whole+style
    spans=candidate_spans(a)
    out=[]
    for l,h,s in spans:
        part=local(s)
        f=frac(h-l+1,len(a))
        diff=[part[j]-whole[j] for j in (1,2,3,4,5,6,13)]
        desc=[f,frac(l,len(a)),frac(h+1,len(a)),l==0,h==len(a)-1,
              s[0].isupper(),s[-1] in '.!?',s[-1] in ',;:',s[0] in '*-—•',
              len(s)==len(a),f>=.5,int(a[:l].rstrip().endswith(('.','!','?',':')))]
        out.append(((l,h),[float(y) for y in info+desc+part+diff+reps(s)]))
    return out
