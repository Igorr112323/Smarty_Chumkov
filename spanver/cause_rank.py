"""Query-free evidence for recovering low-risk candidates. Inclusive offsets."""
import re
from collections import Counter
from math import log1p
import numpy as np
from .claim_policy import overlap
from .claim_inference import claims
from .compact_claims import span
from .support_windows import words,content,_HEADER,_SIGNALS
from . import multispan

def bag(text):
    return set(content(words(text)))

def cover(a,b):
    return len(a & b)/max(1,len(a))

def coords(s):
    return s['start'],s['end']

REF=re.compile(r'\b(?:указанн|соответствующ|перечисленн|названн|упомянут|вышеописанн|данн(?:ые|ых|ый|ой)|так(?:их|ие|ой|ая)|эт(?:их|от|ого|и|ой)\b)',re.I)
LIST=re.compile(r'(?m)^\s*(?:[*•–—-]|\d+[.)])\s+')
QUESTION=re.compile(r'\b(?:кто|когда|како\w*|где|почему|зачем|сколько|чем|куда|каки\w*|что такое)\b',re.I)
FIELDS=[(r'\b(?:когда|дата|год[ау]?|период)\b',r'\d{3,4}|век\w*|столет\w*'),
        (r'\b(?:сколько|количество|число|процент|размер)\b',r'\d|одн\w*|дв[ае]|три|четыр\w*|пят\w*'),
        (r'\b(?:почему|причин\w*)\b',r'из-за|поскольку|связано|обусловлен|причин|потому'),
        (r'\b(?:перечисли\w*|назовите|виды|факторы|список|этапы)\b',r'[,;:\n]| и ')]
def omission(a,d):
    # Only clues in the input. The actual user query is never read.
    d=_HEADER.sub('',d)
    parts=claims(a)
    first=parts[0][2] if parts else a
    q=[s for _,_,s in claims(d) if '?' in s or QUESTION.match(s)]
    clue=' '.join(q) if q else d[:180]
    A=bag(a)
    D=bag(d)
    count=Counter(w for _,_,s in claims(d) for w in bag(s))
    repeated={w for w,c in count.items() if c>=2}
    miss=[int(bool(re.search(src,clue,re.I)) and not re.search(dst,a,re.I)) for src,dst in FIELDS]
    linkage=bool(REF.search(first[:65]))
    deny=bool(_SIGNALS[0].search(first))
    rest=bag(_SIGNALS[1].sub(' ',_SIGNALS[0].sub(' ',first)))
    focus=cover(rest,D)
    intro=int(bool(re.search(r'\b(?:включают|следующ\w*|основн\w+|несколько|выделя\w*)\b',first,re.I)))
    marks=len(LIST.findall(a))
    gap=int(marks==1 or (intro and not re.search(r'[,;:\n]| и ',a)))
    ref=int(linkage and not re.search(r'[:«\n]',first[:65]))
    return [int(ref),sum(1 for _ in REF.finditer(a)),int(bool(q)),len(q),cover(bag(clue),A),
            *miss,sum(miss),gap,intro,marks,int(deny),focus,focus*deny,len(repeated),
            cover(repeated,A),cover(A,repeated),cover(A,D),cover(D,A),len(A)/max(1,len(D)),
            int(a.strip() in d),int('?' in a),int(a.rstrip().endswith((':',',','…','...'))),
            len(parts),len(a)/max(1,len(d)),log1p(len(d)),log1p(len(a))]

def filter_reason(e):
    for key in ('supported_numbers','supported_entities','logical_support','refusal_only'):
        if e[key]:
            return key
    return 'too_short' if e['content_words']<2 else 'content_aligned'

def context(a,d,table,v,sem):
    policy=multispan.lexical_config()['policy']
    n=len(a)
    allowed=set(map(tuple,v['allowed']))
    active=1-v['p'][0]
    primary=v['base']
    base=next(iter(primary),None)
    leader=coords(base) if base else (-2,-1)
    global_score=sem[0][2]
    units=sem[1:] or sem[:1]
    probs=[u[2] for u in units]
    mean=float(np.average(probs,weights=[r+1-l for l,r,_ in units]))
    spread=max(probs)-min(probs)
    votes=np.array(v['v'],float).T
    avg=votes.mean(1)
    peak=max(avg,default=0.)
    omission_x=omission(a,d)
    danger=[active,v['p'][1],v['p'][2],v['q'],max(v['g']),min(v['g']),peak,global_score,mean,
            max(probs),min(probs),spread,global_score-mean,probs[0],probs[-1],len(probs),
            int(bool(primary)),(leader[1]-leader[0]+1)/max(n,1)]
    sentences=[(l,h,bag(s)) for l,h,s in claims(_HEADER.sub('',d))]
    whole=bag(a)
    group=dict(n=n,q=v['q'],base=primary,direct=v['direct'],traps=omission_x,signals=danger,
               units=units,any=active,broad=v['p'][2],local=v['p'][1],avg=mean,
               gl=global_score,spread=spread,items=[],a=a)
    for j,s in enumerate(table['rows']):
        lr=l,r=coords(s)
        text=a[l:r+1]
        width=(r-l+1)/max(n,1)
        e=s['precision_evidence']
        family=e['family']
        legal=lr in allowed
        support=legal and multispan.evidence_allowed(dict(s,precision_type=family),policy)
        risk=float(avg[j])
        cutoff=policy['thresholds'][family]+policy['margin']
        stage=('filter' if not legal else 'support' if not support else 'weak' if risk<cutoff else 'eligible')
        match,left,right,unsup=max((overlap(lr,(b,h)),b,h,u) for b,h,u in units)
        mass=[(max(0,min(r,h)-max(l,b)+1),u) for b,h,u in units]
        surrounding=sum(z*p for z,p in mass)/max(1,sum(z for z,p in mass))
        take=bag(text)
        align=[(cover(take,b),cover(b,take),k) for k,(_,_,b) in enumerate(sentences)]
        high,inverse,m=max(align,default=(0.,0.,0))
        nearby=set().union(*(b for _,_,b in sentences[max(0,m-1):m+2]))
        remainder=whole-take
        rec=e['aligned_content_recall']
        flags=[float(bool(e.get(t,False))) for t in ('operator_difference','role_difference','causal_inversion',
               'aligned_fact','supported_numbers','supported_entities','logical_support','refusal_only','missing_entities')]
        contrast=max(0.,unsup-mean)
        shape=[width,width**2,log1p(r-l+1),l/n,(r+1)/n,l==0,r==n-1,l==0 and r==n-1,
               l==left,r==right,match,text[-1:] in '.?!;',int(len(take)>1),log1p(len(take))]
        lexical=[high,inverse,cover(take,nearby),cover(remainder,nearby),cover(nearby,whole),
                 rec,high-rec,len(take)/max(1,len(whole)),len(sentences),m/max(1,len(sentences)),
                 max((z for z,w,k in align if k!=m),default=0.),len(e['missing_entities'] or [])]
        competition=[peak,risk,peak-risk,risk-cutoff,float(min(votes[j])),float(max(votes[j])),
                     float(votes[j].std()),float(votes[j][0]-risk),int(risk==peak),
                     float(np.mean(avg>risk)),int(legal),int(support),lr==leader,overlap(lr,leader),
                     int(width>=.5)*v['p'][2],int(width<.5)*v['p'][1],match*contrast]
        semantic=[unsup,contrast,unsup-global_score,unsup-mean,surrounding,surrounding-mean,
                  unsup*(1.-high),unsup*rec,unsup*match,high*match,active*unsup]
        vector=shape+lexical+competition+semantic+flags+danger+[int(family==f) for f in
                ('unsupported_addition','number','entity','contradiction','scope')]+[int(bool(f.search(text))) for f in _SIGNALS]
        group['items'].append(dict(lr=lr,x=vector,stage=stage,risk=risk,cut=cutoff,
                reason=filter_reason(e) if not legal else '',fraction=width,high=high,
                align=match,unsup=unsup,contrast=contrast,content=e['content_words'],unit=(left,right)))
    return group
