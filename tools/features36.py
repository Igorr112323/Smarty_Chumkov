"""Development-only context features. No query, document ID, or gold boundaries at inference."""
from functools import lru_cache
from collections import Counter,defaultdict
from pathlib import Path
import re,math,json
from statistics import mean
import numpy as np
from tools.base35 import loadset, OUT as PREVIOUS
from spanver.evidence34 import META,NOTICE,TURN,DIGIT
from spanver.support_windows import _HEADER,_SIGNALS
from spanver.module import STOPWORDS,stem
from spanver.claim_inference import claims
from spanver.measurement import hit

OUT=Path('docs/reports/release36')
CACHE=Path('out/series36')
for directory in (OUT,CACHE):directory.mkdir(exist_ok=True,parents=True)

def dump(path,v):
    path.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8',newline='\n')

@lru_cache(maxsize=1)
def morphology():
    import pymorphy3
    return pymorphy3.MorphAnalyzer()

@lru_cache(maxsize=150000)
def morph(w):
    if w[:1].isdigit() or not re.match('[а-яё]',w):
        return (w,'DIG' if w[:1].isdigit() else 'LAT')
    m=morphology().parse(w)[0]
    return (m.normal_form.replace('ё','е'),str(m.tag.POS or 'UNK'))

word=re.compile(r'[а-яёa-z]+|\d+(?:[.,]\d+)?',re.I)
split=re.compile(r'(?:[;.!?]\s+|\n+)')
meta=re.compile(r'предоставлен|документ|представлен|контекст|текст|данных|содержит|информаци|упомянут|фрагмент|вопрос|сказано|требуется|нет|источник|указан|на основ|согласно|ответ|упомина|говорится',re.I)
neg=re.compile(r'(?<!\w)(не|нет|ни|никогда|нельзя|отсутств\w*)\b',re.I)

def tokens(t):
    out=[]
    for m in word.finditer(t):
        text=m[0]
        w=text.lower().replace('ё','е').replace(',','.')
        if w in STOPWORDS or (len(w)<2 and not w.isdigit()):continue
        term,pos=morph(w)
        if pos in ('CONJ','PRCL','PREP','NPRO'):continue
        out.append((term,pos,text[0].isupper() and m.start()>0,w))
    return out

def frac(x,y):return x/max(1,y)
def best_run(flags):
    n=best=0
    for f in flags:
        n=n+1 if f else 0
        best=max(best,n)
    return best
def avg(x):return sum(x)/max(1,len(x))
def stats(v):
    x=v or [0.]
    return [min(x),max(x),avg(x),x[0],x[-1],max(x)-min(x)]
def grams(s,n):return list(zip(*(s[k:] for k in range(n))))
def summary(a,d,sem):
    d=_HEADER.sub('',d)
    lines=[x for x in split.split(d) if x.strip()]
    source=[tokens(x)for x in lines] or [[]]
    src=[i for line in source for i in line]
    base=[i[0]for i in src]
    freq=Counter(base)
    sentences=[{t[0]for t in items}for items in source]
    windows=[s|r for s,r in zip(sentences,sentences[1:]+[set()])]
    support=defaultdict(set)
    for k,terms in enumerate(sentences):
        for t in terms:support[t].add(k)
    numeric={k for k in freq if k[0].isdigit()}
    concepts=set(x[3]for x in src)
    contexts=defaultdict(set)
    for i,t in enumerate(base):
        contexts[t].update(base[max(i-4,0):i]+base[i+1:i+5])
    seqs=[set(grams(base,n))for n in [2,3,4]]
    lower=d.casefold().replace('ё','е')
    penta=Counter(lower[j:j+5]for j in range(len(lower)-4))
    def measure(text):
        items=tokens(text)
        ts=[m[0] for m in items]
        s=set(ts)
        missing=[t not in freq for t in ts]
        names={i[0] for i in items if i[2] or i[1]=='LAT'}
        nums={t for t in ts if t[0].isdigit()}
        content={t for t in ts if not meta.search(t)}
        full=sum(not b for b in missing)
        coverage=[len(x&s)for x in sentences]
        order=sorted(range(len(sentences)),key=lambda k:-coverage[k])
        top=order[0]
        union=set().union(*(sentences[k]for k in order[:2]))
        bag=sorted((frac(len(x&s),len(s))for x in windows),reverse=True)+[0,0]
        feats={'coverage':frac(full,len(ts)),'miss':sum(missing),'miss_run':best_run(missing),
               'hit_run':best_run(not m for m in missing),'direct':frac(sum(t[3] in concepts for t in items),len(items)),
               'support':frac(len(content&freq.keys()),len(content)),'distinct':frac(len(s&freq.keys()),len(s)),
               'focus':frac(len(s&sentences[top]),len(s)),'strongest':bag[0],'dispersion':bag[0]-bag[1],
               'second':frac(len(s&union),len(s)),'miss_top':len(s-union),
               'concentration':frac(len(s&sentences[top]),len(s&freq.keys())),
               'context_count':sum(x>0 for x in coverage),'low_frequency':sum(freq[t]==1 for t in ts),
               'digits':len(nums),'new_digits':len(nums-numeric),'names':len(names),'new_names':len(names-freq.keys()),
               'negation':int(bool(neg.search(text))!=bool(neg.search(lines[top] if lines else '')))}
        for label,tags in [('noun',('NOUN',)),('verb',('VERB','INFN','PRTF','GRND')),('modifier',('ADJF','ADJS','ADVB')),('term',('LAT','DIG'))]:
            chosen=[t for t,z,_,_ in items if z in tags]
            feats[label+'_count']=len(chosen)
            feats[label+'_new']=sum(t not in freq for t in chosen)
            feats[label+'_coverage']=frac(sum(t in freq for t in chosen),len(chosen))
        for n,known in enumerate(seqs,2):
            pair=grams(ts,n)
            flags=[g in known for g in pair]
            feats['g'+str(n)]=avg(flags)
            feats['count'+str(n)]=sum(flags)
            feats['run'+str(n)]=best_run(flags)
        near=[]
        local=[]
        for i,t in enumerate(ts):
            neighbors=set(ts[max(0,i-4):i]+ts[i+1:i+5])
            near.append(frac(len(contexts.get(t,set())&neighbors),len(neighbors)))
            local.append(max([frac(len(neighbors&sentences[k]),len(neighbors))for k in support.get(t,())]+[0]))
        feats['near']=avg(near)
        feats['local']=avg(local)
        feats['zero_near']=sum(x==0 for x in near)
        feats['supported_pairs']=avg([bool(support.get(x,set()) & support.get(y,set())) for x,y in grams(ts,2)])
        for group,terms in [('number',nums),('entity',names)]:
            links=[local[i]for i,t in enumerate(ts)if t in terms]
            feats[group+'_weak']=sum(x<.2 for x in links)
            feats[group+'_mean']=avg(links)
            feats[group+'_min']=min(links or [1.])
        chars=text.casefold().replace('ё','е')
        copies=[penta.get(chars[j:j+5],0)>0 for j in range(len(chars)-4)]
        feats['copied']=avg(copies)
        feats['exact_run']=best_run(copies)
        feats['free_run']=best_run(not b for b in copies)
        feats['exact']=int(chars in lower)
        return feats
    x=measure(a)
    spans=claims(a)
    local=[measure(text) if text!=a else x for _,_,text in spans] or [x]
    group=dict(x)
    for key in ('support','miss','local','near','copied','focus','g2','distinct','exact_run','free_run','hit_run','miss_run'):
        for j,t in enumerate(stats([i[key]for i in local])):
            group[key+'_'+str(j)]=t
    group.update(doc_size=len(base),answer_size=len(tokens(a)),n_lines=len(lines))
    probs=[s[-1] for s in sem[1:]] or [sem[0][2]]
    style=[len(a),len(d),len(a)/max(1,len(d)),len(spans),len(a)/max(1,len(spans)),
           len(set(a.lower().split()))/max(1,len(a.split())),int(bool(NOTICE.search(a))),int(bool(META.search(a))),int(bool(TURN.search(a))),
           len(meta.findall(a)),len(neg.findall(a)),sum(c.isupper()for c in a),sum(c.isdigit() for c in a),
           *[a.count(c)for c in ',.;:«()—*\n%'],*[len(z.findall(a)) for z in _SIGNALS],
           *stats([len(t) for _,_,t in spans]),sem[0][2],*stats(probs),
           *[sum(v>k for v in probs)for k in [.05,.5,.95]],*stats([math.log((p+.001)/(1.001-p))for p in probs])]
    return group,style

def cache():
    r,v,f,sets,study,sem=loadset()
    rows=r+v
    data=[]
    for i,x in enumerate(rows):
        g,s=summary(x['model_output'],x['document_text'],sem[i])
        data.append([list(g.values()),s])
        if i%75==0:print(i,len(g),len(s),flush=True)
    np.savez(CACHE/'signals.npz',support=[x[0] for x in data],nli=[x[1]for x in data],keys=list(g))
    print('complete',len(data),flush=True)
if __name__=='__main__':cache()
