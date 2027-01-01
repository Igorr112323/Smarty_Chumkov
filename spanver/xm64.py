"""XM. Conditional corrections learned from inner document hold-outs. Runtime stdlib only."""
from .evidence34 import _once66
from .entry63 import _lib_lean as lean, _lib_resolve as res, _lib_residual as style
from . import proof64 as proof, cost64 as cost, dual64 as dual
from .sem64 import inspect64
import math
import re

HEADER = re.compile(r'(?m)^[ \t]*##[ \t]+(?:[a-zA-Z]+-)?[0-9]+[ \t]*\r?(?:\n|$)')
BULLET = re.compile(r'(?m)^[ \t]*(?:[0-9]{1,3}[.)]|[\-–—*•])(?=[ \t])')
QUOTE = re.compile(r'[«“"]([^«»“”"\n]{2,})[»”"]')
HEDGE = re.compile(r'\b(?:могут|мож\w+|мог\w* бы|редко|иногда|вероятн\w*|возможн\w*|обычно|скорее всего|наверное|некоторые|не всегда|например|зависит|как правило)\b')
EXACT = re.compile(r'\b(?:непременно|обязательно|строго|ровно|полностью|число|равно|гаранти\w+|абсолютно|исключительно|никто|всегда|никогда|все|кажд\w+|точно|именно|лучши\w+|сам\w{1,3})\b')
REF = re.compile(r'\b(?:источник\w*|контекст\w*|документ\w*|согласно|текст\w*|стать[еия]|привед[её]н\w*|сведения\w*|информаци\w*|указан\w*|материал\w*|предоставл\w*)\b')
DISCOURSE = re.compile(r'\b(?:однако|впрочем|несмотря|причём|но|хотя|несомненно|тем не менее|более того|в том числе|таким образом|следовательно|кроме того|также)\b')
FACTORS = ('E','H','R','mean','veto')
RANGES = (('base',0.),)+tuple((k,n/3.) for k in FACTORS for n in (1,2,3))
GATES = tuple(i/100. for i in range(58,83))
OPTIONS = tuple((adaptive,k,*params) for adaptive in (False,True) for k in (.5,1.)
                for params in ((.35,.10,.05),(1.,.20,.20)))
AE=(1,5,.10,4,.70,1)

def clean_document(doc):
    return HEADER.sub('\n',doc)

def prep64(doc,answer):
    d=clean_document(doc)
    stream=proof.statements(answer,d)
    blocks=list(lean.prepare(answer,d))
    evidence=res.slices(stream,[block['bounds'] for block,_ in blocks])
    return list(zip(blocks,evidence,strict=True)),inspect64(d,answer)

def sem_apply(spans,op):
    if op[0]=='clear':return ()
    if op[0]!='add':return spans
    x,y=op[1],op[2]-1
    return tuple(sorted([(l,h) for l,h in spans if h<x or l>y]+[(x,y)]))

def _mean(xs):
    return math.fsum(xs)/len(xs) if xs else 0.

def _summ(xs):
    return (_mean(xs),min(xs),max(xs),xs[-1]-xs[0])

def _longest(values):
    best=k=0
    for flag in values:
        k=k+1 if flag else 0
        if k>best:best=k
    return best

def _round(x):
    return int(round(4096.*x))

def _features(a,b,words,state,ch,r):
    bounds,m,rates,local,laws,events,scale,extra=state
    n=len(words)
    doc=b['lm'][0][0]
    tail=bounds[-1][3]+1
    start=bounds[0][2]
    fragment=a[start:tail]
    phrase=fragment.lower()
    lm=b['lm']
    numeric=[t[4] for t in words]
    marker={x.end()-len(x.group().lstrip()) for x in BULLET.finditer(fragment)}
    number=[j for j,x in enumerate(numeric) if x and b['coords'][j][0]-start not in marker]
    begin={x[0] for x in bounds}
    names=[j for j,t in enumerate(words) if t[5] and j not in begin and not t[4]]
    proper=[j for j,t in enumerate(words) if len(t[0])>=2 and t[5] and
            a[b['coords'][j][0]:b['coords'][j][1]+1].isupper()]
    important=[j for j,t in enumerate(words) if t[3] or t[4] or t[5]]
    novel=[not t[5] for t in lm]
    unknown=[j for j in important if novel[j]]
    rare=[j for j in important if lm[j][5]==1]
    holes=[j for j in unknown if 0<j<n-1 and not novel[j-1] and not novel[j+1]]
    interrupted=[j for j in holes if 1<j<n-2 and lm[j-1][6] and lm[j+2][6]]
    bi=[bool(t[6]) for t in lm]
    tri=[bool(t[7]) for t in lm]
    pos=[j for j in range(n) if tri[j] and not (j and tri[j-1])]
    unfinished=[j for j in range(2,n) if not novel[j] and not bi[j] and lm[j][2]]
    fresh=[j for j in unknown if not lm[j][8]]
    fixed=[j for j in unknown if len(words[j][0])>=7]
    long=[j for j in important if len(words[j][0])>=7]
    s=len(important) or 1
    def signals(ix):
        bad=sum(novel[j] for j in ix)
        return (int(bool(ix)),int(bool(bad)),bad/(1+len(ix)))
    def q1(ix):
        return len(ix)/n
    novelty=[sum(novel[l:h])/(h-l) for l,h,*_ in bounds]
    closeness=[sum(bi[l+1:h])/max(1,h-l-1) for l,h,*_ in bounds]
    supported=[x[4] for x in bounds]
    dubious=[p for p,c in zip(local,supported) if not c]
    gap=max(dubious,default=0.)-min(dubious,default=0.)
    copied=[h-l for l,h,_,_,clean in bounds if clean]
    total=len(bounds)
    idx=max(1,n//3)
    # All structural features are about the answer. No source identity, prefix or position.
    quantitative=(math.log1p(n),math.log1p(doc),math.log(total),math.log1p(n/(doc+1.)),
       math.log(tail-start),max(h-l for l,h,*_ in bounds)/n,len(fragment)/n,
       (len(fragment)-fragment.count(' '))/n, len(set(x[1] for x in words))/n,
       min(1.,len(marker)/3.),len(marker)>0, fragment.count(',')/n,
       bool(QUOTE.search(fragment)),len(names)/n,len(number)/n,
       len(unknown)/s,len(rare)/s,q1(fresh),q1(fixed),q1(long),q1(holes),bool(interrupted),q1(unfinished),
       int(bool(holes)),int(bool(unfinished)),len(holes)/max(1,len(unknown)),
       _mean(novel[:idx]),_mean(novel[-idx:]),_mean(bi[:idx]),_mean(bi[-idx:]),
       _mean(tri),q1(pos),_longest(tri)/n,_longest(novel)/n,_longest([not t for t in novel])/n,
       *signals(number),*signals(names),*signals(proper),*(int(any(novel[j] for j in subset if j in holes))
                              for subset in (number,names)),
       *map(float,style.style(fragment)[:10]),
       *[min(3,len(rx.findall(phrase))) for rx in (HEDGE,EXACT,REF,DISCOURSE)],
       int(bool(REF.search(phrase[:len(phrase)//2]) and DISCOURSE.search(phrase[len(phrase)//2:]))),
       *(v for col in zip(*ch) for v in (_mean(col),_mean(col[-idx:]))),
       *m[:3],bool(m[3]),bool(m[4]),bool(m[5]),
       sum(copied)/n,total/n,int(total==1),int(total>3),_mean(supported),
       *_summ(novelty),*_summ(closeness),*_summ(local),gap,
       int(sum(copied)>0 and sum(copied)<n),sum(copied)>n*.5,
       r,abs(r-.70),min(.70,r),math.log1p(n)*max(0.,r-.70),
       (len(unknown)/s)*(1.-_mean(bi)),(1.-m[0])*_mean(novelty))
    return tuple(map(_round,quantitative))

@_once66
def sample64(a,pair,events,model,features=True):
    b,words=pair
    state,ch=cost.inputs(a,b,words,events,model)
    r=state[2][1]-.10*state[6][5]+state[7][4]
    x=_features(a,b,words,state,ch,r) if features else ()
    return state,r,x

def _logit(x,head):
    mu,inv,w=head
    return math.fsum(max(-3.,min(3.,(v-u)*s))*t for v,u,s,t in zip(x,mu,inv,w))+w[-1]

def _delta(key,corrections):
    if key=='base':return 0.
    if key=='mean':z=math.fsum(corrections[k] for k in ('E','H','R'))/3.
    elif key=='veto':z=min(0.,.5*(corrections['H']+corrections['R']))
    else:z=corrections[key]
    return max(-.16,min(.16,z/9.))

def gate64(sample,model):
    _,r,x=sample
    changes={k:_logit(x,head) for k,head in model.get('heads',{}).items()}
    return tuple(r+amount*_delta(key,changes) for key,amount in RANGES)

def needed(i,mode):
    key=RANGES[i][0]
    return {'base':(),'mean':('E','H','R'),'veto':('H','R')}.get(key,(key,))

def active_model(model,recipe):
    i,cut,mode=recipe
    out={k:model[k] for k in ('theta','conditional')}
    out['recipe']=recipe
    keys=needed(i,mode)
    if keys:out['heads']={k:model['heads'][k] for k in keys}
    if mode>=2:out.update(whole=model['whole'],hist=model['hist'])
    return out

def _project(bounds):
    stride=(len(bounds)+11)//12
    return [(bounds[i][2],bounds[min(i+stride,len(bounds))-1][3])
            for i in range(0,len(bounds),stride)]

def _utility(A,G,width):
    a,b=A;c,d=G
    hit=max(0,min(b,d)-max(a,c)+1)
    j=float(2*hit>=max(b,d)-min(a,c)+1)
    v=2.*hit/(b+1-a+d+1-c)
    h=float(2*hit>=d-c+1)
    return j,v,h,(b-a+1)/width

def _distribution(state,hist,adaptive):
    bounds,_,_,raw,laws,*_=state
    l=bounds[0][2];n=bounds[-1][3]+1-l
    effects=dual.blend(raw,laws[0],.25)
    regions=[]
    for a,b,mass in hist:
        x=l+(n*a)//12
        y=l+(n*b+11)//12-1
        if adaptive:
            overlap=[max(0,min(v,y)-max(u,x)+1) for _,_,u,v,_ in bounds]
            adj=math.fsum(k*z for k,z in zip(overlap,effects))/max(1,sum(overlap))
            mass*=math.exp(3.*adj)
        regions.append(((x,y),mass))
    z=math.fsum(m for _,m in regions)
    return [(b,m/z) for b,m in regions]

def _expect(item,dist,width):
    rows=[(q,_utility(item,interval,width)) for interval,q in dist]
    return tuple(math.fsum(q*vec[j] for q,vec in rows) for j in range(4))

def _candidates(state,on,whole):
    bounds,m,_,_,_,events,*_=state
    choices=[on]
    seen={on}
    if whole and whole not in seen:
        choices.append(whole)
        seen.add(whole)
    clauses=_project(bounds)
    for j,(x,_) in enumerate(clauses):
        for _,y in clauses[j:]:
            out=tuple(proof.agree(((x,y),),m,events,2))
            if out and out not in seen:
                seen.add(out)
                choices.append(out)
    return choices

def _choose(sample,model,on,whole,options):
    state,_,x=sample
    if not model['hist']:return (on,)*len(options)
    spans=_candidates(state,on,whole)
    if len(spans)==1:return (on,)*len(options)
    full=(state[0][0][2],state[0][-1][3])
    width=full[1]-full[0]+1
    regions=[(row[0][0],row[-1][1]) for row in spans]
    ref=[_utility(t,full,width) for t in regions]
    zi=max(-60.,min(60.,_logit(x,model['whole'])))
    odds=math.exp(zi)
    profiles={}
    chosen=[]
    for adaptive,k,beta,eta,cost_l in options:
        if adaptive not in profiles:
            dist=_distribution(state,model['hist'],adaptive)
            profiles[adaptive]=[_expect(t,dist,width) for t in regions]
        p=(k*odds)/(1.+k*odds)
        def value(t):
            return t[0]+beta*t[1]+eta*t[2]-cost_l*t[3]
        scores=[round(p*value(e)+(1.-p)*value(h),12) for e,h in zip(ref,profiles[adaptive])]
        chosen.append(spans[scores.index(max(scores))])
    return tuple(chosen)

def _whole(state):
    bounds,m,_,_,_,events,*_=state
    return tuple(proof.agree(((bounds[0][2],bounds[-1][3]),),m,events,2))

def actions64(sample,model):
    state=sample[0]
    off=tuple(cost.action(state,1,1,False))
    on=tuple(cost.action(state,1,1,True))
    if not on:return off,(on,)*10
    whole=_whole(state)
    return off,(on,whole,*_choose(sample,model,on,whole,OPTIONS))

def profile64(sample,model):
    off,on=actions64(sample,model)
    return gate64(sample,model),off,on

def generate64(a,storage,model):
    blocks,op=storage
    return [profile64(sample64(a,pair,e,model),model) for pair,e in blocks],op

def decide64(profiles,op,recipe):
    g,cut,mode=recipe
    spans=sum((on[mode] if gate[g]>=cut else off for gate,off,on in profiles),())
    return sem_apply(spans,op)

def one64(sample,model):
    state,r,x=sample
    g,cut,mode=model['recipe']
    key,amount=RANGES[g]
    if amount:
        changes={k:_logit(x,model['heads'][k]) for k in needed(g,mode)}
        r+=amount*_delta(key,changes)
    active=r>=cut
    out=tuple(cost.action(state,1,1,active))
    if not out or not active or mode==0:return out
    whole=_whole(state)
    if mode==1:return whole
    return _choose(sample,model,out,whole,(OPTIONS[mode-2],))[0]

def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:
        raise ValueError('Shared E2 long path required')
    blocks,op=prep64(doc,answer)
    g,cut,mode=model['recipe']
    need=g!=0 or mode>=2
    out=sum((one64(sample64(answer,pair,e,model,need),model) for pair,e in blocks),())
    return sem_apply(out,op)
