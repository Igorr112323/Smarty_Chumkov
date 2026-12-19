"""Detect incomplete lists, document topic transitions and incompatible relations."""
import numpy as np
from collections import Counter,defaultdict
import re,math
from .pivot_features import terms,NUMBER
from .cross23_align import DENIAL,TRANS
from .support_windows import _HEADER
from .pivot_syntax import pieces
from .steady24_features import predict
from .cross23_cond import probability

ROLE=[r'\b(?:был\w*|явля\w+|стал\w*|состав\w+|называ\w+)\b',
 r'\b(?:мож\w+|долж\w+|необходимо|буд\w+|бы|мог\w+)\b',
 r'\b(?:только|любо\w+|исключительно|основн\w+|вс[её]\w*|перв\w+|одн\w+)\b',
 r'\b(?:а|но|однако|кроме|также|например|либо|или|поскольку|поэтому)\b',
 r'\b(?:не|без|нет|никогда|ни|отсутств\w+)\b',r'\b(?:вопрос\w*|текст\w*|документ\w*|ответ\w*|контекст\w*)\b',
 r'\b(?:информаци\w+|сведени\w+|данны\w+)\b',r'\b(?:известно|согласно|указан\w*|упом\w+)\b',
 r'\b(?:когда|сколько|какой|каким|что|где|почему|чем|зачем|как)\b']
def topics(a,d):
    d=_HEADER.sub(' ',d)
    def fragments(t):return [t[l:h+1] for l,h in pieces(t,r'[^;.!?\n]+[;.!?]*') if h-l>8] or [t]
    doc=fragments(d);claims=fragments(a)
    src=[set(terms(x)) for x in doc];ans=[set(terms(x)) for x in claims]
    x=set().union(*ans);y=set().union(*src)
    freq=Counter(w for line in src for w in line)
    def ratio(a,b):return a/max(1,b)
    def describe(seq):
        seq=np.asarray(seq if seq else [0.])
        return [float(seq.min()),float(seq.mean()),float(seq.max()),float(seq.std()),float(seq[0]),float(seq[-1])]
    missing=bool(DENIAL.search(a));listing=bool(re.search(r'\n|:|(?:,\s+\w+){2}',a))
    stats=[len(x)/60,len(y)/100,len(doc)/10,len(claims)/5,ratio(len(x),len(y)),len(a)/500,
       ratio(len(x&y),len(x)),ratio(len(x&y),len(y)),missing,listing,TRANS.search(a) is not None]
    for pat in ROLE:
        p=len(re.findall(pat,a,re.I));q=len(re.findall(pat,d,re.I))
        stats.extend([min(4,p),min(4,q),p>0 and q==0,ratio(p,len(claims))-ratio(q,len(doc))])
    for pat in (r'\b[А-ЯЁA-Z][а-яёa-z]{3,}',r'\b[А-ЯЁA-Z]{2,}',r'\b\d+\b',r'[«"](.*?)[»"]'):
        s={t[:5].lower() for t in re.findall(pat,a)};t={w[:5].lower() for w in re.findall(pat,d)}
        stats.extend([len(s)/4,len(t)/8,ratio(len(s&t),len(s)),ratio(len(t-s),len(t)),len(t)>1 and len(t&s)==1])
    def focus(t):
        q=[ratio(len(t&s),len(t)) for s in src]
        return max(q),max(range(len(src)),key=q.__getitem__),sum(x>0 for x in q)
    focal=[focus(t) for t in ans]
    covered=[ratio(len(x&r),len(r)) for r in src]
    unpack=[]
    for j,(t,words) in enumerate(zip(doc,src)):
        first=len(x&words)
        parts=[set(terms(t[l:h+1])) for l,h in pieces(t,r'[^,;:]+')]
        if first==0 or len(parts)<2:continue
        hits=[len(q&x)>0 for q in parts]
        unpack.append(sum(hits)/len(hits) if not all(hits) else 0.)
    gap=[abs(r[1]-s[1])/len(src) for r,s in zip(focal,focal[1:])]
    for seq in [covered,unpack,gap,[z[0] for z in focal],[z[2]/len(src) for z in focal],
        [ratio(len(s-y),len(s)) for s in ans],
        [ratio(sum(freq[w]==1 for w in s),len(s)) for s in ans],
        [ratio(sum(freq[w]>1 for w in s),len(s)) for s in ans]]:
        stats+=describe(seq)
    pos=defaultdict(list)
    for j,s in enumerate(src):
        for w in s:pos[w].append(j)
    distances=[]
    for t in claims:
        words=[w for w in terms(t) if w in pos]
        for u,v in zip(words,words[1:]):
            distances.append(min(abs(i-j) for i in pos[u] for j in pos[v])/len(src))
    stats+=describe(distances)
    for part in [x,y,x&y]:
        stats.extend([ratio(sum(freq[w]>1 for w in part),len(part)),ratio(sum(freq[w]==1 for w in part),len(part))])
    focus_vec=np.array(stats,float)
    return np.r_[focus_vec,focus_vec*missing,focus_vec*listing,focus_vec*(len(a)<200)]
def target(r):
    g=r['spans']
    broad=any(2*(s['end']-s['start']+1)>=len(r['model_output']) for s in g)
    omitted=any(set([s.get('type_src')]+[e.get('type_src') for e in s.get('source_spans',[])])&
                {'Missing','Partial','Oversight'} for s in g)
    return [bool(g),broad,bool(g) and not broad,omitted,broad and omitted,bool(g) and not omitted]
def evaluate(x,model):
    lr=predict(x,model['linear'])
    # Separate regression forest for the six binary targets.
    tree=probability(x,model['trees'])
    return [list(lr),tree]
