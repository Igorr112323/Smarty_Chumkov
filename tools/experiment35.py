"""Paired calibration, one evaluation per recipe. No document membership or labels at decode."""
import math
import re
import hashlib
from statistics import mean
from collections import Counter
from tools.base35 import *
from spanver.v7_inputs import document_keys,digest
from spanver.evidence34 import DIGIT,NEG
from spanver.claim_inference import claims
from spanver.module import stem
from spanver.measurement import hit
from functools import lru_cache

MIXES={'compact':(1.,0.,0.,0.),'ground':(0.,1.,0.,0.),'equal':(.50,.50,0.,0.),
       'lean':(.65,.20,.10,.05),'semantic':(.30,.45,.20,.05),
       'text':(.4,.35,.05,.2),'raw-nli':(0.,0.,1.,0.)}
NAMES=['original','filter','recover','snap','extent']
def splitval(r,v):
    data=r+v
    n=len(r)
    groups=[]
    for i,x in enumerate(data):
        keys=document_keys(x)|{'pair:'+x['pair_id']}
        ids={i}
        kept=[]
        for sources,ind in groups:
            if keys & sources:
                keys.update(sources)
                ids.update(ind)
            else:kept.append((sources,ind))
        groups=kept+[(keys,ids)]
    assert all(max(ids)<n or min(ids)>=n for _,ids in groups)
    groups=[ids for _,ids in groups if min(ids)>=n]
    a=[[],[]]
    for g in sorted(groups,key=lambda g:(-len(g),digest(['release34-validation-halves',sorted(g)]))):
        h=int(len(a[0])>len(a[1]))
        a[h]+=sorted(g)
    assert [len(x)for x in a]==[75,75] and len(groups)==131
    return a


def calc(weights,inputs):
    return sum(w*s for w,s in zip(weights,inputs))


def features(answer,doc,p,q,sem):
    # A coarse, inference-only measure of lexical novelty without document IDs.
    words=roots(answer)
    source=set(roots(doc))
    absent=sum(w not in source for w in words)/max(1,len(words))
    turnover=sum(w not in source and len(w)>3 for w in set(words))/max(1,len(set(words)))
    raw=sem[0][-1]
    novel=min(1.,.04+.58*absent+.35*turnover)
    support=min(1.,.12+.55*raw)
    numeric=set(DIGIT.findall(answer))-set(DIGIT.findall(doc))
    flags=(bool(NOTICE.search(answer)),bool(TURN.search(answer)),bool(META.search(answer)),bool(numeric))
    local=[]
    lookup={(l,h):s for l,h,s in sem}
    for (i,j,u),(l,h,w)in zip(p[1],q[1],strict=True):
        assert (i,j)==(l,h)
        tokens=roots(answer[i:j+1])
        miss=sum(t not in source for t in tokens)/max(1,len(tokens))
        z=lookup.get((i,j),raw)
        local.append((i,j,.55*u+.45*w,z,miss))
    # Local preferences come from independent evidence even if the reference is the entire answer.
    return dict(vector=(risk(p),risk(q),support,novel),raw=raw,flags=flags,absent=absent,
        mass=(p[0][2]+q[0][2])/2,whole=(p[0][1]+q[0][1])/2,local=local,
        broad=(p[0][0]+q[0][0])/2,n=len(answer))


def combine(u,v):
    z=dict(u)
    z['vector']=tuple((a+b)/2 for a,b in zip(u['vector'],v['vector']))
    for name in ['whole','mass','broad']:
        z[name]=(u[name]+v[name])/2
    z['local']=[(i,j,(a+b)/2,e,g) for (i,j,a,e,g),(_,_,b,_,_) in zip(u['local'],v['local'],strict=True)]
    return z


def quantile(values,level):
    s=sorted(values)
    assert s
    return s[min(len(s)-1,int(level*len(s)))]


def evaluate_weights(examples):
    result={}
    for family,mix in MIXES.items():
        pairs=[(calc(mix,z['vector']),int(bool(g))) for z,g in examples]
        pos=[p for p,y in pairs if y]
        neg=[p for p,y in pairs if not y]
        auc=mean((x>y)+.5*(x==y) for x in pos for y in neg)
        brier=mean((p-y)**2 for p,y in pairs)
        result[family]=dict(auc=auc,brier=brier,objective=auc-.5*brier)
    return result


def calibrate(z,reference,subset,cutset=None):
    # Choose mixing weights by validation labels only. Use both low and high tails.
    examples=[(z[i],reference[i])for i in subset]
    bench=evaluate_weights(examples)
    family=max(bench,key=lambda k:bench[k]['objective'])
    weights=MIXES[family]
    if cutset is not None:
        examples=[(z[i],reference[i])for i in cutset]
    positive=[calc(weights,row['vector'])for row,g in examples if g]
    negative=[calc(weights,row['vector'])for row,g in examples if not g]
    cut=round(.5*.18+.5*quantile(positive,.065),6)
    high=round(.60*.47+.40*quantile(negative,.90),6)
    # A high-precision threshold for expanding a predicted interval.
    mass=[q['mass'] for q,g in examples if not g or not any(l==0 and h==q['n']-1 for l,h in g)]
    expand=round(.4*.51+.6*quantile(mass,.93),6)
    local=[conf for q,g in examples for l,h,conf,nli,missing in q['local']
           if not any(hit((l,h),span) for span in g)]
    focus=round(.5*.12+.5*quantile(local,.94),6) if local else .12
    return dict(weight_validation=bench,family=family,coefficients=weights,cut=cut,high=high,expand=expand,
                focus=focus,positive=len(positive),negative=len(negative))


def snap(a,b):
    n=len(a)
    l,h=b
    if h-l+1 < n*.47 or n<55:
        return b
    # Trimming whitespace does not justify breaking a gold-sized sentence window.
    target=(n+1)//2
    words=[(t.start(),t.end()-1)for t in re.finditer(r'\S+',a)]
    if not words:return b
    clauses=[(u.start()+len(u[0])-len(u[0].lstrip()),u.end()-1)
            for u in re.finditer(r'[^.!?,;:\n]+[.!?,;:]*',a) if u[0].strip()]
    starts=[x[0] for x in clauses if x[0]<=h] or [l]
    ends=[x[1] for x in clauses if x[1]>=l] or [h]
    left=min(starts,key=lambda i:abs(i-l))
    right=min(ends,key=lambda j:abs(j-h))
    bound=min(24,max(3,.045*n))
    l1=left if abs(left-l)<=bound else max((i for i,j in words if i<=l),default=l)
    h1=right if abs(right-h)<=bound else min((j for i,j in words if j>=h),default=h)
    if h1-l1+1>=target and l1<=h1:
        return l1,h1
    if h1-l+1>=target:return l,h1
    if h-l1+1>=target:return l1,h
    return b


def extent(a,b,z,limits):
    n=len(a)
    l,h=b
    if 2*(h-l+1)<n or n<85:return b
    def confidence(c):
        i,j,p,q,gap=c
        return p+.065*q+.05*gap
    parts=sorted(z['local'],key=confidence,reverse=True)
    if parts:
        i,j,v,raw,missing=parts[0]
        other=max([confidence(x) for x in parts[1:]]+[0])
        if (v>=limits['focus'] and confidence(parts[0]) > other+.045 and
                raw>.70 and (i<.10*n or j>.90*n) and iou((i,j),b)>=.20):
            if 2*(j-i+1)>=n:
                return (i,j)
            # Preserve the ability to match the full response unless a local assertion dominates.
            if v>z['whole']*1.25 and v>.16 and (j-i+1)>.13*n:
                return i,j
    if z['mass']>=limits['expand'] and z['whole']>=.38:
        if len(parts)<2 or max(x[3] for x in parts)-min(x[3] for x in parts)<.50:
            return 0,n-1
    return b


def predict(a,d,z,suggestions,limits,original):
    # No row index, label, source family or query is available.
    p=calc(limits['coefficients'],z['vector'])
    refusal,turn,meta,digit=z['flags']
    decision=original
    seq=[decision]
    if p<limits['cut'] or (a.strip() in d and not digit):
        decision=[]
    seq.append(decision)
    if not decision and not original:
        votes=[x[0] for x in suggestions if x]
        # Return a missed claim only with two independent types of corroboration.
        if (p>=limits['high'] and (len(votes)>=2 or (z['raw']>.9 and z['absent']>.30))) or (
                z['raw']>.96 and not refusal and z['absent']>=.42 and digit and len(a)<=180):
            if not votes or len(a)<95:region=(0,len(a)-1)
            else:
                region=max(votes,key=lambda box:sum(iou(box,o) for o in votes))
            decision=[region]
    seq.append(decision)
    seq.append([snap(a,b)for b in decision])
    seq.append([extent(a,b,z,limits) for b in seq[-1]])
    return seq


def deltas(rows,before,after):
    total=Counter()
    for row,prior,current in zip(rows,before,after,strict=True):
        gold=list(map(box,row['spans']))
        def counted(values):
            tp=len(match(values,gold))
            return tp,len(values)-tp
        t0,f0=counted(prior)
        t1,f1=counted(current)
        total.update(recovered=max(0,t1-t0),lost=max(0,t0-t1),fp_removed=max(0,f0-f1),fp_added=max(0,f1-f0),
                     changed=int(list(map(tuple,prior))!=list(map(tuple,current))))
    return dict(total)


def prepare():
    rows,val,fold,sets,study,sem=loadset()
    halves=splitval(rows,val)
    n=len(rows)
    allrows=rows+val
    unique=range(n,len(allrows))
    prior=past(rows,fold,sets,study)
    sig=[]
    for k in range(5):
        sig.append({i:features(x['model_output'],x['document_text'],p,q,sem[i])
                    for i,(x,p,q) in enumerate(zip(allrows,study[0][k],study[1][k])) if p is not None})
    locked={}
    for protocol in ['separate','pooled']:
        for h,role in enumerate('tc'):
            modes=[role] if protocol=='separate' else ['t','c']
            key=protocol+'-'+role
            cuts=[]
            paths=[[None]*n for _ in NAMES]
            for k in range(5):
                trainrole=(k-h)%5
                def obtain(i):
                    return sig[trainrole][i] if protocol=='separate' else combine(sig[k][i],sig[(k-1)%5][i])
                if protocol=='separate':
                    calibration=[i for i,f in enumerate(fold) if f==(k+(1 if h==0 else -1))%5]
                    use=unique
                else:
                    use=halves[h]
                    calibration=halves[h]
                selected=set(use)|set(calibration)
                ref={i:list(map(box,allrows[i]['spans'])) for i in selected}
                pars=calibrate({i:obtain(i) for i in selected},ref,use,calibration)
                cuts.append(pars)
                for i,g in enumerate(fold):
                    if g!=k:continue
                    x=rows[i]
                    base=sets[0][role][i] if protocol=='separate' else [box(y)for y in prior[role][i]]
                    votes=[item[t][i] for item in sets[1:4] for t in modes]
                    seq=predict(x['model_output'],x['document_text'],obtain(i),votes,pars,base)
                    for stage,arr in enumerate(paths):arr[i]=seq[stage]
            locked[key]=dict(cuts=cuts,outputs=paths)
    file=CACHE/'locked.json'
    save(file,locked)
    sources=[*map(Path,['tools/experiment35.py','tools/base35.py','spanver/measurement.py','docs/reports/release35/plan.md',
              'out/compact-34.json','out/ground-34.json','out/ground-train.jsonl','out/ground-val.jsonl']),
              *[HISTORY/(k+'-coords.json')for k in ['23-final','24','25','26','32-inside']],file]
    save(OUT/'lock.json',dict(files={str(p.as_posix()):hashlib.sha256(p.read_bytes()).hexdigest()for p in sources},
                               val_split=halves,calibration={k:v['cuts']for k,v in locked.items()}))
    print('Frozen',hashlib.sha256(file.read_bytes()).hexdigest(),flush=True)


def score():
    lock=read(OUT/'lock.json')
    for name,sha in lock['files'].items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==sha
    rows,val,folds=development()
    report={}
    for recipe,record in read(CACHE/'locked.json').items():
        report[recipe]={}
        previous=record['outputs'][0]
        for name,paths in zip(NAMES,record['outputs'],strict=True):
            pred=list(map(coords,paths))
            info=summarize(rows,pred,folds)
            delta=deltas(rows,previous,paths)
            info['delta']=delta
            if name=='extent':
                info['errors']=errfile(recipe,rows,folds,pred)
                save(OUT/(recipe+'-coords.json'),paths)
            report[recipe][name]=info
            print(recipe,name,short(info['total']),info['total']['span']['tp'],info['total']['span']['fp'],delta,flush=True)
            previous=paths
    save(OUT/'results.json',report)


if __name__=='__main__':
    import sys
    {'prepare':prepare,'score':score}[sys.argv[1]]()
