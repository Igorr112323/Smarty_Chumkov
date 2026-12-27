"""Lightweight local claim classification with closed-form lexical attention."""
from bisect import bisect_left
from collections import Counter
from math import exp,log,sqrt
import re
from .claim_inference import claims
from .support_windows import _WORD, _HEADER, _SIGNALS, divide
from .module import stem
from .answer_risk import attach

def align(answer,document):
    """Cosine on normalized (term, stem, prefix) one-hot vectors.
    Softmax scores 9*cos, with a single outside-document key of score 6.
    Exact, stem, prefix and remaining document tokens are counted by bin.
    """
    source = _WORD.findall(_HEADER.sub('',document).casefold().replace('ё','е'))
    lookup = {}
    def norm(w):
        if w not in lookup:
            lookup[w] = stem(w)
        return lookup[w]
    def signature(w):
        b = norm(w)
        return (b,b[:4])
    f,b,p = Counter(source),Counter(),Counter()
    for w,count in f.items():
        root,pref = signature(w)
        b[root] += count
        p[pref] += count
    seq = [norm(w) for w in source]
    bigrams = set(zip(seq,seq[1:]))
    n = len(source)
    weights = (exp(9),exp(6),exp(3),1.)
    outside = exp(6)
    repeated = {}
    out = []
    prev = None
    for match in _WORD.finditer(answer):
        original = match.group()
        w = original.casefold().replace('ё','е')
        root,prefix = signature(w)
        if w not in repeated:
            u,v,z = f[w],b[root],p[prefix]
            a,c,d,e = u*weights[0],(v-u)*weights[1],(z-v)*weights[2],n-z
            total = a+c+d+e+outside
            entropy = log(total)-(9*a+6*c+3*d+6*outside)/total
            repeated[w] = (entropy,1-outside/total,1. if u else 2/3 if v else 1/3 if z else 0.,
                           int(v==0))
        out.append((match.start(),(*repeated[w],int((prev,root) in bigrams)),len(w),
                    w[0].isdigit(),original[0].isupper()))
        prev = root
    return n,out

def encode(answer,document):
    n,tokens = align(answer,document)
    starts = [k[0] for k in tokens]
    def block(s,part):
        v = [len(s),len(part),s.count(','),s.count('\n'),s.count('.')]
        for column in zip(*(x[1] for x in part)) if part else [[]]*5:
            mean = divide(sum(column),len(column))
            v.extend((mean,min(column,default=0),max(column,default=0),
                      sqrt(max(0.,divide(sum(x*x for x in column),len(column))-mean*mean))))
        for select in (lambda x:x[2]>3,lambda x:x[3],lambda x:x[4]):
            values = [t[1][2] for t in part if select(t)]
            v.extend((len(values),sum(x<.5 for x in values),divide(sum(values),len(values))))
        v.extend(int(bool(rule.search(s))) for rule in _SIGNALS)
        return v
    full = block(answer,tokens)
    units = []
    for l,r,s in claims(answer):
        if len(s)<10 or len(s)==len(answer):
            continue
        units.append((l,r,block(s,tokens[bisect_left(starts,l):bisect_left(starts,r+1)])))
    summary = []
    for j in (5,9,13,17,21,27):
        numbers = [x[j] for _,_,x in units] or [full[j]]
        summary += [min(numbers),max(numbers),max(numbers)-min(numbers)]
    group = full + [n,len(units),divide(len(tokens),n)] + summary
    items = [(l,r,x+[divide(l,len(answer)),divide(r-l+1,len(answer)),int(r==len(answer)-1)]
              +[x[j]-full[j] for j in range(5,25,4)]+group) for l,r,x in units]
    return group, items

def probability(x,head):
    scores = head['base'].copy()
    for stage in head['rounds']:
        for i,tree in enumerate(stage):
            node = tree[0]
            while len(node)>1:
                f,t,l,r = node
                node = tree[l if x[f]<=t else r]
            scores[i] += node[0]
    if len(scores)==1:
        scores.insert(0,0.)
    z = [exp(x-max(scores)) for x in scores]
    return [v/sum(z) for v in z]

def result(answer,document,spans,name):
    from .share_calibration import estimate
    share,extra = estimate(answer,document)
    return attach(dict(spans=spans,ai_share=share,meta=dict(answer_len=len(answer),
            doc_len=len(document),n_spans=len(spans),backend=name,**extra)))

def span(l,r,risk):
    return dict(start=l,end=r,risk=round(risk,6),confidence=round(risk,6),type='unsupported_addition')

def compact(answer,document,head):
    g,items = encode(answer,document)
    broad = probability(g,head['whole'])[2]
    score,l,r = max(((probability(x,head['part'])[1],l,r) for l,r,x in items),default=(0.,0,0))
    spans = []
    if score>=head['part_cut'] and (broad<head['cut'] or score>broad):
        spans = [span(l,r,score)]
    elif broad>=head['cut'] and answer.strip():
        spans = [span(0,len(answer)-1,broad)]
    return result(answer,document,spans,'compact-claim-1')
