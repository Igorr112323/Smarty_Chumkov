"""Likelihood of an annotated region. The decoder uses text and predicted scores only."""
from .pivot_target import vector
from .pivot_features import claims,terms,DENY,CAVEAT
from .claim_policy import overlap
import re,math
from collections import Counter

CUE=re.compile(r'\b(?:однако|таким образом|следовательно|поскольку|поэтому|то есть|что|котор\w+|в частност\w+|также|можно|вероятно|предполож\w*|скорее всего|помимо|в частности|но|ведь)\b',re.I)
MARK=re.compile(r'\b(?:ответ\w*|вопрос\w*|предоставл\w*|документ\w*|источник\w*|текст\w*|информаци\w*|контекст\w*)\b',re.I)

def anatomy(a,d,parts,lm):
    n=max(1,len(a));ss=claims(a)
    refs=[set(terms(t)) for l,h,t in claims(d)]
    freq=Counter(w for r in refs for w in r)
    pos=[(m.start(),m.end()-1,w) for m in re.finditer(r'\w+',a) for w in terms(m[0])]
    def support(t):
        s=set(t)
        if not s:return [0.]*7
        if not refs:return [0.,0.,0.,1.,1.,0.,0.]
        b=sorted((len(s&r) for r in refs),reverse=True)+[0]
        weights={w:1./math.sqrt(max(1,freq[w])) for w in s}
        rare=sum(y for w,y in weights.items() if w not in freq)/sum(weights.values())
        return [b[0]/len(s),b[1]/len(s),(b[0]-b[1])/len(s),rare,len(s-set(freq))/len(s),
                sum(freq[v]>=2 for v in s)/len(s),len(s)]
    outside=support([w for _,_,w in pos])
    for (l,h),base in vector(a,d,parts,lm):
        t=a[l:h+1];pct=(h-l+1)/n
        body=[w for b,e,w in pos if b>=l and e<=h]
        rest=[w for b,e,w in pos if b<l or e>h]
        b=support(body);s=support(rest)
        extra=[l==0 and h==n-1, pct<.5, abs(pct-.5), n<180, len(ss), t.count(':'),
             len(MARK.findall(a)),len(MARK.findall(t)),len(CUE.findall(t)),bool(CUE.match(t)),
             bool(CAVEAT.search(t)),bool(DENY.search(t)),bool(DENY.search(a[:l])),
             bool(DENY.search(a[h+1:])),bool(CUE.search(a[:l])),t[:1].islower(),
             a[:l].rstrip()[-1:] in ',;:' if l else 0, t[-1] in ',;:',a.count('\n'),t.count('\n'),
             len(set(rest)&set(body))/max(1,len(set(body))),
             sum(w not in freq and w not in rest for w in body)/max(1,len(body))]
        extra+=b+s+[u-v for u,v in zip(b,s)]+[u-v for u,v in zip(b,outside)]
        yield (l,h),base+extra

def posterior(values,model):
    avg,dev,b,w=model
    z=b+sum(v*max(-4.,min(4.,(x-c)/s)) for x,c,s,v in zip(values,avg,dev,w,strict=True))
    return 1./(1.+math.exp(-max(-32.,min(32.,z))))
def evaluate(a,d,parts,lm,model):
    return [(lr,[posterior(x,h) for h in model]) for lr,x in anatomy(a,d,parts,lm)]
