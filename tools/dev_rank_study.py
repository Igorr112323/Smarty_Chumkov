"""Development-only ranking experiment. No protected split, metadata or question as features."""
import json
import math
import re
from collections import Counter
from pathlib import Path
from spanver.measurement import check, hit, measure, match
from spanver.module import stem, STOPWORDS
from spanver.protocol_candidates import candidate_spans
from tools.check_ranks import read, diagnostic

WORD = re.compile(r'\d+(?:[.,]\d+)?|[a-zа-яё]+', re.I)
REFUSE = re.compile(r'нет (?:никакой |прямой |конкретной |такой |явной |точной )?(?:информац|сведен|данных|ответ)|не (?:указ|говор|упом|содерж|привод|представ|предостав|наш|най|име|опис|дан|могу|сообщ|раскры|определ)|отсутств|невозможно|недостаточ|уточнит|затрудня|к сожалению|неизвест',re.I)
CUE = re.compile(r'контекст|данн\w+ (?:документ|текст)|предоставлен|исходн\w+ текст|фрагмент|вопрос|информаци|отрывк|источник',re.I)
MODALS = ['не','нет','вправе','обязан','должен','может','более','менее','только','все','всегда','возможно','никогда']

def wordseq(t):
    return [w.lower().replace('ё','е') for w in WORD.findall(t)]

def content(seq):
    return [stem(w) for w in seq if len(w)>1 and w not in STOPWORDS]

def frac(x,y):
    return x/max(1,y)

def grams(seq,n):
    return set(zip(*(seq[i:] for i in range(n))))

def coverage(x,y):
    return frac(len(x & y),len(x))

def context(text):
    words=wordseq(text)
    seq=content(words)
    sentences=[]
    for raw in re.split(r'[.!?;\n]+',text):
        part=wordseq(raw)
        if part:
            sentences.append((set(content(part)),set(part),raw))
    return dict(words=set(words), stems=set(seq), freq=Counter(seq),seq=seq,
                ngrams=[grams(seq,n) for n in (2,3,5)], sentences=sentences,
                text=text.casefold().replace('ё','е'))

def compare(s,d):
    words=wordseq(s)
    seq=content(words)
    keys=set(seq)
    bag=set(words)
    folded=s.casefold().replace('ё','е')
    nums={x for x in bag if x[0].isdigit()}
    names={stem(x.casefold()) for x in WORD.findall(s)[1:] if x[0].isupper()}
    used=keys & d['stems']
    lost=keys-used
    bins=[x not in d['stems'] for x in seq]
    run=best=0
    for missing in bins:
        run=run+1 if missing else 0
        best=max(best,run)
    near=max(d['sentences'],key=lambda x:frac(len(keys & x[0]),len(keys | x[0])),default=(set(),set(),''))
    mod=set(MODALS)
    missing_nums=nums-d['words']
    flips=bool((mod & bag) ^ (mod & near[1]))
    lexical=[coverage(bag,d['words']),coverage(keys,d['stems']),frac(sum(bins),len(seq)),len(lost),best,
             frac(best,len(seq)),frac(sum(d['freq'][w] for w in keys),len(keys)),
             frac(sum(len(w) for w in lost),sum(len(w) for w in keys)),
             coverage(keys,near[0]),coverage(near[0],keys),coverage(bag,near[1]),
             len(nums),len(missing_nums),len(names),len(names-d['stems']),flips,
             len(mod & bag),len(mod & bag - near[1]),int(folded in d['text'])]
    lexical += [coverage(grams(seq,n),g) for n,g in zip((2,3,5),d['ngrams'])]
    style=[math.log1p(len(s)),len(words),len(keys),frac(len(keys),len(seq)),len(s.splitlines()),
           len(re.findall('[.!?]',s)),s.count(','),s.count(':'),s.count('-'),s.count('('),
           int(s[:1].isupper()),int(s.endswith(('.', '!', '?'))),len(REFUSE.findall(s)),
           len(CUE.findall(s)),int(bool(REFUSE.search(s[:95]))),int('однако' in folded or ' но ' in folded),
           int(bool(re.search('например|можно|обычно|является|таки[ехм]|включа',folded)))]
    edit=coverage(keys,near[0])>=.5 and (bool(missing_nums) or flips or bool(names-d['stems']))
    return [float(v) for v in lexical+style],float(edit)

def features(row):
    a=row['model_output']
    doc=row['document_text']
    d=context(doc)
    full=compare(a,d)[0]+[math.log1p(len(doc)),frac(len(a),len(doc))]
    cs=candidate_spans(a)
    items=[]
    for l,r,s in cs:
        own,edit=compare(s,d)
        rel=[l==0,r+1==len(a),len(s)==len(a),frac(len(s),len(a)),frac(l,len(a)),
             frac(r+1,len(a)),len(cs),edit]
        items.append(((l,r),own+rel+full+[x-y for x,y in zip(own,full)],edit))
    return full,items

def score(rows, rankings, values, t):
    pre=[[dict(start=l,end=r) for l,r in rank[:1]] if p>=t else [] for rank,p in zip(rankings,values)]
    return measure(rows,pre)

def analyse(rows,rank,values,grid):
    return {'ranks':diagnostic(rows,rank),'results':{str(t):score(rows,rank,values,t) for t in grid}}

def main():
    import numpy as np
    from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    trainfeat=[features(r) for r in train]
    valfeat=[features(r) for r in val]
    pairs,labels,local,y,weights=[],[],[],[],[]
    for row,(a,items) in zip(train,trainfeat):
        g=check(row['spans'],row['model_output'])
        pairs.append(a)
        labels.append(bool(g))
        for pt,vec,_ in items:
            local.append(vec)
            y.append(any(hit(pt,ref) for ref in g))
            weights.append(1/math.sqrt(len(items)))
    counts=dict(train=len(train),candidates=len(y),positive=sum(y),val=len(val))
    print(counts,flush=True)
    out={'sizes':counts,'experiments':{}}
    exp=out['experiments']
    edits=[sorted([pt for pt,_,edit in items if edit],key=lambda x:x[1]-x[0]) for _,items in valfeat]
    exp['edit']=analyse(val,edits,[bool(x) for x in edits],[.5])
    xval=[x for x,items in valfeat]
    vlocal=[v for a,items in valfeat for pt,v,_ in items]
    offsets=np.cumsum([0]+[len(items) for _,items in valfeat])
    def fit(name):
        if name=='et':
            return ExtraTreesClassifier(n_estimators=160,min_samples_leaf=3,max_features=.45,random_state=117812,n_jobs=1)
        return HistGradientBoostingClassifier(max_iter=65,max_leaf_nodes=10,l2_regularization=2,learning_rate=.07,random_state=117812,early_stopping=False)
    grid=[.15,.2,.25,.3,.35,.4,.45,.5,.55,.6,.65,.7,.75,.8]
    predictions=[]
    for name in ('et','hgb','average'):
        if name!='average':
            p=fit(name).fit(pairs,labels).predict_proba(xval)[:,1]
            c=fit(name).fit(local,y,sample_weight=weights).predict_proba(vlocal)[:,1]
            predictions.append((p,c))
        else:
            p,c=np.mean([x[0] for x in predictions],axis=0),np.mean([x[1] for x in predictions],axis=0)
        ranks=[]
        mx=[]
        for i,(_,items) in enumerate(valfeat):
            probs=c[offsets[i]:offsets[i+1]]
            ranks.append([items[j][0] for j in np.argsort(-probs,kind='stable')])
            mx.append(max(probs,default=0))
        whole=[[(0,len(row['model_output'])-1)] for row in val]
        exp[name+'_whole']=analyse(val,whole,p,grid)
        exp[name+'_rank']=analyse(val,ranks,mx,grid)
        exp[name+'_gate']=analyse(val,ranks,p,grid)
        exp[name+'_joint']=analyse(val,ranks,np.sqrt(p*np.array(mx)),grid)
    for name,result in exp.items():
        def objective(item):
            t,r=item
            return min(r[k]['f1'] or 0 for k in ['span','answer','token'])-max(0,max(r[k]['fpr'] or 0 for k in ['answer','token','candidate'])-.35)
        t,rec=max(result['results'].items(),key=objective)
        result['chosen']=t
        print(name,t,result['ranks']['top1'],[round(rec[k]['f1'] or 0,4) for k in ('span','answer','token')],[round(rec[k]['fpr'] or 0,4) for k in ('answer','token')],flush=True)
    Path('out/research.json').write_text(json.dumps(out,indent=1)+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
