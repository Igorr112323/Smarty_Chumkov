"""XN. Evidence-conditioned uncertainty about the location of an unsupported claim."""
import math,itertools,re
from collections import Counter
from . import xm64 as xm
from . import premise64 as support
GATES=(0,9,12,15)
CUTS=tuple(i/100. for i in range(62,79))
MODES=(None,'old')+tuple(itertools.product(range(4),(0.,.5),(.30,.60,1.),((.15,.10,.025),(.65,.2,.15),(1.2,.30,.25)),(False,True)))
_DISJ=re.compile(r'\b(?:но|хотя|также|кроме|согласно|так|тем|однако|особенно|например|следовательно|поэтому|некоторые|вероятно|возможно)\b',re.I)
def _mean(z):return math.fsum(z)/max(1,len(z))
def _cov(a,b):return len(a&b)/max(1,len(a))
def _seq(obs):
    return (obs[0],obs[-1],len(obs))
def _surface(a,b,lookup):
    bounds=b['bounds'];start=bounds[0][2];width=bounds[-1][3]-start+1
    group=(len(bounds)+15)//16
    units=[(bounds[j][2],bounds[min(j+group,len(bounds))-1][3]) for j in range(0,len(bounds),group)]
    if len(units)==1:return units,[]
    words=[tuple(support._words(a[l:h+1])) for l,h in units]
    reference=[{support._stem(x) for x in t if len(x)>=4 or x[0].isdigit()} for t in words]
    freq=Counter(x for seq in reference for x in seq)
    signals=[];series=[]
    for i,((l,h),seq,q) in enumerate(zip(units,words,reference)):
        t=a[l:h+1];left=reference[i-1] if i else set();right=reference[i+1] if i+1<len(words) else set()
        ev,(local,multi,_)=support._support(t,lookup)
        look=lookup[1];fragment=set(support._stem(x) for x in support._words(local))
        new=[k for k in q if not look[k]]
        specific=[k for k in q if freq[k]==1]
        unsupported=[k for k in specific if not look[k]]
        unverified_numbers=[k for k in new if k[0].isdigit()]
        n=max(1,len(seq));w=max(1,len(q))
        gaps=[not look[support._stem(x)] for x in seq]
        names=[support._stem(x) for x in support._SPAN.findall(t)[1:] if x[:1].isupper()]
        symbols=tuple(min(1.,t.count(x)/max(1,n/6)) for x in ('-',',',':',';','(',')','«','?','!','*'))
        score=(len(q)/n,len(new)/w,len(new)/n,len(specific)/w,len(unsupported)/w,
           len(unsupported)/max(1,len(specific)),len(unsupported)/max(1,len(new)),
           float(bool(unverified_numbers)),len(unverified_numbers)/n,_cov(q,left),_cov(q,right),_cov(left,right),
           _cov(q,fragment),_cov(fragment,q),_cov(q,left|right),_cov(set(new),left|right),
           xm._longest(gaps)/n,xm._longest([not x for x in gaps])/n,
           len(names)/n,_mean([not look[x] for x in names]),_mean([not x in fragment for x in names]),
           n/40.,math.log1p(n),len(t)/width,len(t)/(n*10.),len(seq[0])*.1 if seq else 0.,
           float(t.endswith('.')),float(t[:1].isdigit()),float(bool(_DISJ.match(t))),
           float(t[:1].isupper()),*symbols,
           *[float(bool(m.search(t.casefold()))) for m in (xm.REF,xm.DISCOURSE,xm.EXACT,xm.HEDGE)],
           *ev[:18])
        signals.append(score)
        series.append((i/(len(units)-1),float(i==0),float(i+1==len(units)),float(0<i<len(units)-1),
           float(i+2==len(units)),(l-start)/width,(h+1-start)/width,float(l>0 and a[l-1]=='\n'),
           float(i and '\n' in a[units[i-1][1]+1:l])))
    means=[_mean(col) for col in zip(*signals)]
    out=[]
    for i,(prefix,row) in enumerate(zip(series,signals)):
        left=signals[i-1] if i else means
        right=signals[i+1] if i+1<len(units) else means
        delta=[abs(x-y) for x,y in zip(row,means)]
        gradient=[x-y for x,y in zip(left,right)]
        x=(*prefix,*row,*delta[:26],*gradient[:20])
        out.append(tuple(round(4096*v) for v in x))
    return units,out
def prep64(doc,a):
    b,o=xm.prep64(doc,a)
    lookup=support._passages(xm.clean_document(doc))
    return (b,o),[_surface(a,pair[0],lookup) for pair,e in b]
def _soft(x):
    b=max(x)
    return _norm([math.exp(max(-80.,v-b)) for v in x])
def _norm(x):
    z=math.fsum(x)
    return [v/z for v in x]
def _type(i,n):return 0 if i==0 else 1 if i==n-1 else 2
def _rank(model,rows,s):
    if s==3:return _norm([1.]*len(rows))
    if s==2:return _norm([model['freq'][_type(j,len(rows))] for j in range(len(rows))])
    mean=tuple(_mean(x) for x in zip(*rows))
    coef=model['coefficients'][s]
    scale=model['inv']
    return _soft([math.fsum(w*max(-3.,min(3.,(x-m)*h)) for w,h,x,m in zip(coef,scale,row,mean,strict=True)) for row in rows])
def _payoff(pred,g,width):
    c,d=g
    j=h=v=p=0
    for a,b in pred:
        overlap=max(0,min(b,d)-max(a,c)+1)
        j|=int(2*overlap>=max(b,d)-min(a,c)+1)
        h|=int(2*overlap>=d-c+1)
        v+=overlap;p+=b-a+1
    return j-.32*max(0,len(pred)-1),2.*v/(p+d-c+1),h,p/width
def _avg_cost(seq,prob):
    return tuple(math.fsum(u*v for u,v in zip(column,prob)) for column in zip(*seq))
def _value(z,pay):return z[0]+pay[0]*z[1]+pay[1]*z[2]-pay[2]*z[3]
def _ranked(sample,model,on,units,rows,methods):
    if len(units)==1:return [on]*len(methods)
    state,_,x=sample
    bounds,m,_,_,_,events,*_=state
    u=units[0][0];v=units[-1][1];width=v-u+1
    whole=xm._whole(state)
    def adjust(item):return tuple(xm.proof.agree(item,m,events,2))
    spans=[on];seen={on}
    for z in [whole]+[adjust(((l,b),)) for j,(l,h) in enumerate(units) for a,b in units[j:]]:
        if z and z not in seen:spans.append(z);seen.add(z)
    hist=xm._distribution(state,model['hist'],True)
    def values(span):
        base=_payoff(span,(u,v),width)
        density=_avg_cost([_payoff(span,g,width) for g,p in hist],[p for g,p in hist])
        return base,density,[_payoff(span,g,width) for g in units]
    shared=[values(z) for z in spans]
    odds=math.exp(max(-60.,min(60.,xm._logit(x,model['whole']))))
    outputs=[]
    prep={}
    for s,alpha,k,pay,dual in methods:
        if s not in prep:
            prob=_rank(model['location'],rows,s)
            ls=sorted(range(len(prob)),key=lambda i:-prob[i])[:2]
            i,j=sorted(ls);extra=None
            if j-i>=2 and prob[ls[1]]>=.65*prob[ls[0]]:
                both=adjust((units[i],units[j]))
                if len(both)==2 and both not in seen:extra=both
            vals=list(shared)
            if extra is not None:vals.append(values(extra))
            local=[(a,b,_avg_cost(c,prob)) for a,b,c in vals]
            prep[s]=local,extra
        local,extra=prep[s]
        use=len(spans)+int(dual and extra is not None)
        def score(t):
            a,b,c=t
            return round((k*odds*_value(a,pay)+alpha*_value(b,pay)+(1.-alpha)*_value(c,pay))/(1.+k*odds),12)
        winner=max(range(use),key=lambda i:score(local[i]))
        outputs.append(spans[winner] if winner<len(spans) else extra)
    return outputs
def _options(sample,model,units,rows,modes):
    state=sample[0]
    off=tuple(xm.cost.action(state,1,1,False))
    on=tuple(xm.cost.action(state,1,1,True))
    if not on:return off,{j:on for j in modes}
    choices={}
    if 0 in modes:choices[0]=on
    if 1 in modes:
        choices[1]=xm._choose(sample,model,on,xm._whole(state),(xm.OPTIONS[5],))[0]
    selected=[i for i in modes if i>=2]
    if selected:
        out=_ranked(sample,model,on,units,rows,[MODES[i] for i in selected])
        choices.update(zip(selected,out,strict=True))
    return off,choices
def generate64(answer,storage,model,modes=None):
    (blocks,op),units=storage
    if modes is None:modes=range(len(MODES))
    profiles=[]
    for (pair,e),(u,z) in zip(blocks,units,strict=True):
        sample=xm.sample64(answer,pair,e,model)
        gates=xm.gate64(sample,model)
        off,on=_options(sample,model,u,z,modes)
        profiles.append((gates,off,on))
    return profiles,op
def decide64(profiles,op,recipe):
    g,cut,ix=recipe
    spans=sum((on[ix] if gate[g]>=cut else off for gate,off,on in profiles),())
    return xm.sem_apply(spans,op)
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    g,cut,ix=model['recipe']
    blocks,op=xm.prep64(doc,answer)
    if op[0]=='clear':return ()
    spans=[];lookup=None
    for pair,e in blocks:
        sample=xm.sample64(answer,pair,e,model)
        state,r,x=sample
        key,amount=xm.RANGES[g]
        if amount:
            active={k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)}
            r+=amount*xm._delta(key,active)
        mode=r>=cut
        p=tuple(xm.cost.action(state,1,1,mode))
        if mode and p and ix>0:
            if ix==1:p=xm._choose(sample,model,p,xm._whole(state),(xm.OPTIONS[5],))[0]
            elif len(state[0])>1:
                if lookup is None:lookup=support._passages(xm.clean_document(doc))
                u,z=_surface(answer,pair[0],lookup)
                p=_ranked(sample,model,p,u,z,(MODES[ix],))[0]
        spans.extend(p)
    return xm.sem_apply(tuple(spans),op)
