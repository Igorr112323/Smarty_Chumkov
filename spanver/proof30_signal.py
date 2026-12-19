"""Evidence ablation and contrastive verification of individual claims."""
from .claim_inference import claims
from .pivot_features import terms
from .cross23_align import DENIAL,TRANS
from .support_windows import _HEADER
import math,re
from collections import Counter
import numpy as np
from difflib import SequenceMatcher
WORD=re.compile(r'\b(?:\d+(?:[.,]\d+)?|[А-Яа-яЁёA-Za-z-]+)\b')
TACTIC=re.compile(r'\b(?:может|могут|составля\w*|име\w+|явля\w+|был\w*|буд\w+|стал\w*|игра\w+|содерж\w+|включа\w+)\b',re.I)
def challenge(text,other):
    digit=re.search(r'(?<!\d)\d{1,8}(?!\d)',text)
    if digit:
        return text[:digit.start()]+str(int(digit[0])+1)+text[digit.end():]
    m=TACTIC.search(text)
    if m:return text[:m.start()]+'не '+text[m.start():]
    words=[t for t in WORD.finditer(text) if len(t[0])>4]
    diff=[t[0] for t in WORD.finditer(other) if len(t[0])>4 and t[0].lower() not in text.lower()]
    if words and diff:
        x=max(words,key=lambda w:len(w[0]))
        return text[:x.start()]+min(diff,key=lambda s:abs(len(s)-len(x[0])))+text[x.end():]
    return 'Неверно, что '+text
def evidence(a,d):
    d=_HEADER.sub(' ',d)
    doc=[t for _,_,t in claims(d) if len(t)>5] or [d]
    keys=[terms(t) for t in doc];bags=list(map(set,keys))
    counts=Counter(v for line in bags for v in line)
    segments=[(l,h,t) for l,h,t in claims(a) if len(t)>=8] or [(0,len(a)-1,a)]
    result=[]
    for l,h,t in segments:
        words=terms(t)
        vocab=set(words);weights={k:1+math.log((len(doc)+1)/(counts[k]+1)) for k in vocab}
        def match(i):
            return sum(weights[k] for k in sorted(vocab&bags[i]))/max(1,sum(weights[k] for k in sorted(weights)))
        ordered=sorted(range(len(doc)),key=lambda i:match(i)/math.sqrt(1+len(keys[i])*.01),reverse=True)
        best=ordered[0]
        top=sorted(ordered[:2])
        context=' '.join(doc[i] for i in top)
        rest=doc[ordered[1]] if len(ordered)>1 else ''
        control=challenge(t,rest)
        # Keep the sentence structure while hiding claim-specific anchor words.
        def mask(m):
            return '[MASK]' if set(terms(m[0]))&vocab else m[0]
        ablated=WORD.sub(mask,context)
        pairs=[(context,t),(rest,t),(ablated,t),(context,control),(doc[best],t)]
        anchors=set(terms(context))
        odd=sum(w not in anchors for w in words)/max(1,len(words))
        seq=SequenceMatcher(None,words,terms(context),autojunk=False)
        contiguous=max((k for i,j,k in seq.get_matching_blocks()),default=0)/max(1,len(words))
        copied=sum(k for i,j,k in seq.get_matching_blocks())/max(1,len(words))
        num=re.findall(r'\d+(?:[.,]\d+)?',t)
        mismatch=float(any(v not in context for v in num))
        result.append((l,h,pairs,[1-odd,match(best),copied,contiguous,mismatch]))
    return result

def compute(batch,model):
    items=[evidence(a,d) for a,d in batch]
    raw=iter(model.batch([pair for group in items for l,h,pairs,x in group for pair in pairs]))
    return [[[l,h,*x,*[float(next(raw)) for _ in pairs]] for l,h,pairs,x in group] for group in items]
