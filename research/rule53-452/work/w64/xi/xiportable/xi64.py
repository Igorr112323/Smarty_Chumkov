"""Discriminate an unsupported answer, then rank sentences relative to their neighbours."""
from . import entry63 as ent
from . import dual64 as du
from . import proof64 as proof
from . import cost64 as cost
from .sem64 import inspect64
import math
BASES=((1,5,.10,4),(1,5,.10,5),(1,2,.06,4),(2,2,.06,4),(0,5,.10,4),(3,5,.10,4))
MIX=(0.,.08,.18)
GATES=tuple(i/100. for i in range(60,81))
BIASES=(.20,.40,.70,1.,1.50)
LEGACY=(1,5,.10,4,.70,1)
def _mean(a):return math.fsum(a)/len(a) if a else 0.
def _q(a):return int(round(a*4096.))
def overlap(a,b):
    lo=max(a[0],b[0]);hi=min(a[1],b[1])
    u=max(0,hi-lo+1)
    return u/(max(a[1],b[1])-min(a[0],b[0])+1)
def _ratio(raw):
    good=0
    for x in raw:
        if x:good+=1
    return good/max(1,len(raw))
def _profile(text,words,lm,ch,odds):
    key=[i for i,x in enumerate(words) if x[3] or x[4] or x[5]]
    novel=[i for i in key if not lm[i][5]]
    names=[i for i in key if i and words[i][5]]
    nums=[i for i in key if words[i][4]]
    missing=[i for i in nums if not lm[i][5]]
    s=(len(novel)/max(1,len(key)),len([i for i in key if lm[i][5]==1])/max(1,len(key)),
       _ratio([not lm[i][6] for i in range(1,len(lm))]),_ratio([not lm[i][7] for i in range(2,len(lm))]),
       _ratio([not lm[i][5] for i in names]),_ratio([not lm[i][5] for i in nums]),
       int(bool(nums)),int(bool(missing)),int(bool(names)),int(any(not lm[i][5] for i in names)),
       min(1.,len(set(words[i][1] for i in novel))/9.),len(key)/len(words),
       _mean(odds),_mean([odds[i] for i in key]),_mean(odds[len(odds)//2:]),
       _mean([odds[i] for i in range(len(odds)) if odds[i]>0.]),
       *( _mean(x) for x in zip(*ch) ),*map(float,ent._lib_residual.style(text)[:10]))
    return s
def suggest64(a,pair,events,model):
    b,words=pair
    state,ch=cost.inputs(a,b,words,events,model)
    bounds,m,risk,local,mixval,ev,scale,adj=state
    active=[risk[j]-k*scale[i]+adj[z] for j,i,k,z in BASES]
    odds=du.ratio(b['lm'],model['conditional'])
    n=len(words);head=bounds[0][2];tail=bounds[-1][3]
    units=[]
    # Collapsing adjacent units caps quadratic search, without removing text.
    g=(len(bounds)+15)//16
    for z in range(0,len(bounds),g):
        span=bounds[z:z+g]
        l=span[0][0];r=span[-1][1];x=span[0][2];y=span[-1][3]
        s=_profile(a[x:y+1],words[l:r],b['lm'][l:r],ch[l:r],odds[l:r])
        avg=_mean(local[z:z+g])
        flag=all(u[-1] for u in span)
        units.append(((x,y),s+(avg,_mean(mixval[0][z:z+g]),float(flag)),l,r))
    ref=_profile(a[head:tail+1],words,b['lm'],ch,odds)
    count=len(units)
    diff=[]
    for j in (0,2,7,10,12,15,16,17,18,19,20,-3):
        col=[v[1][j] for v in units]
        diff.extend((max(col)-min(col),col[-1]-col[0]))
    common=(math.log(n),math.log(1+b['lm'][0][0]),math.log(count),count/n,float(count<=1),
          min(1.,max(y-x for _,_,x,y in units)/n),min(y-x for _,_,x,y in units)/n,
          float(m[1]),float(m[2]),float(bool(m[3])),float(m[0]),*risk,*active,*ref,*diff)
    means=tuple(_mean(t) for t in zip(*(x[1] for x in units)))
    design=[]
    for i,(interval,row,l,r) in enumerate(units):
        left=units[i-1][1] if i else means
        right=units[i+1][1] if i+1<count else means
        x=(i/max(1,count-1),float(i==0),float(i==count-1),l/n,r/n,(r-l)/n,math.log(r-l),
           *row,*(v-p for v,p in zip(row,means)),*(v-p for v,p in zip(row,left)),*(v-p for v,p in zip(row,right)))
        design.append((interval,tuple(map(_q,x))))
    return state,active,tuple(map(_q,common)),design
def _scale(row,model):
    mean,inv,wt=model
    return tuple(max(-3.,min(3.,(x-m)*s)) for x,m,s in zip(row,mean,inv))
def _score(row,model):
    b=model[2]
    return math.fsum(v*z for v,z in zip(_scale(row,model),b))+b[-1]
def _p(x):return 1./(1.+math.exp(-max(-45.,min(45.,x))))
def _utility(interval,region):
    a,b=interval;c,d=region
    hit=max(0,min(b,d)-max(a,c)+1)
    dice=2.*hit/(b+1-a+d+1-c)
    mark=float(2*hit>=max(b,d)-min(a,c)+1)
    return mark+.2*dice,.6*mark+.4*dice+.2*hit/(d+1-c)
def _plans(design,rule,pw):
    labels=[span for span,_ in design]
    scores=[_score(row,rule) for _,row in design]
    top=max(scores)
    best=labels[scores.index(top)]
    exp=[math.exp(x-top) for x in scores];z=math.fsum(exp);p=[t/z for t in exp]
    full=(labels[0][0],labels[-1][1])
    candidates=[full]+[(a[0],b[1]) for i,a in enumerate(labels) for b in labels[i:] if (a[0],b[1])!=full]
    link=[]
    for item in candidates:
        ref=_utility(item,full)
        val=tuple(math.fsum(a*b for a,b in zip(p,col)) for col in zip(*(_utility(item,t) for t in labels)))
        link.append((ref,val))
    chosen=[]
    for w in range(2):
        for k in BIASES:
            # Common positive denominator omitted.
            scores=[pw*k*x[w]+(1.-pw)*y[w] for x,y in link]
            chosen.append(candidates[scores.index(max(scores))])
    return best,chosen
def profile64(item,model):
    state,gates,global_x,units=item
    m=state[1];events=state[5]
    e=_p(_score(global_x,model['exist']))
    w=_p(_score(global_x,model['whole']))
    off=cost.action(state,0,1,False)
    historical=cost.decide(state,LEGACY)
    prob=tuple(tuple(psi+alpha*(e-.35) for alpha in MIX) for psi in gates)
    on={}
    def apply(span):return tuple(proof.agree((span,),m,events,2))
    rankable=len(units)>1 and model['can_rank']
    if rankable:
        best,raw=_plans(units,model['order'],w)
        voted=tuple(map(apply,raw))
        local=apply(best)
    for k,param in enumerate(BASES):
        j=param[0]
        if j not in on:
            old=cost.action(state,j,1,True)
            on[j]=(old,local if w<.5 else old,local if w<.75 else old,*voted) if rankable else (old,)*13
    return prob,off,on,historical
def sem_apply(spans,op):
    if op[0]=='clear':return ()
    if op[0]!='add':return spans
    a,b=op[1],op[2]-1
    return tuple(sorted([(x,y) for x,y in spans if y<a or x>b]+[(a,b)]))
def decide64(profiles,op,recipe):
    if recipe[0]<0:return sum((s[3] for s in profiles),())
    k,r,cut,mode=recipe
    base=BASES[k][0]
    result=sum((on[base][mode] if probs[k][r]>=cut else off for probs,off,on,_ in profiles),())
    return sem_apply(result,op)
def prep64(doc,answer):
    statements=proof.statements(answer,doc)
    blocks=list(ent._lib_lean.prepare(answer,doc))
    evidence=ent._lib_resolve.slices(statements,[b['bounds'] for b,w in blocks])
    return list(zip(blocks,evidence,strict=True)),inspect64(doc,answer)
def generate64(answer,storage,model):
    blocks,op=storage
    return [profile64(suggest64(answer,b,t,model),model) for b,t in blocks],op
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    predictions,op=generate64(answer,prep64(doc,answer),model)
    return decide64(predictions,op,model['recipe'])
