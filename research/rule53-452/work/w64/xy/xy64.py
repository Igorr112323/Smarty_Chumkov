"""XY. Uncertainty about where support comes from. Standard library only."""
import math
from collections import Counter
from . import xx64 as xx
xp=xx.xp
xm=xx.xm
GATES=(12,15)
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((k,v) for k in range(1,5) for v in (.5,1.))
NEG=frozenset(('не','без','нет','никогда','никак','никакой','никто','ни','нельзя','отсутствие','исключая'))
_FIXED=((2,1,1,0,1,1,2),(2,0,1,0,1,1,2),(2,1,1,0,2,2,2))
def _neg(words):return any(t[0] in NEG or t[1].startswith(('запре','отказ','невозм','отсутств','отмен','опроверг')) for t in words)
def _use(w):return w[3] or w[4] or w[5]
def _sentences(d):
    units=[];cache={}
    for loc,regions in xx.ground._segments(d):
        for l,h in regions:
            units.append([xx.ground._norm(loc[j][2],cache) for j in range(l,h)])
    if not units:units=[[]]
    if len(units)>192:
        n=len(units)
        units=[[u for row in units[n*i//192:n*(i+1)//192] for u in row] for i in range(192)]
    freq=Counter()
    source=[]
    for row in units:
        keys={t[1] for t in row if _use(t)}
        source.append((keys,_neg(row)))
        freq.update(keys)
    return source,freq
def _one(words,doc):
    source,freq=doc
    terms=[t for t in words if _use(t)]
    keys=[t[1] for t in terms]
    polarity=_neg(words)
    ns=len(source)
    weights=[(1.+math.log((ns+1.)/(freq[t[1]]+1.)))*(1.5 if t[4] else 1.) for t in terms]
    mass=math.fsum(weights) or 1.
    num=[j for j,t in enumerate(terms) if t[4]]
    names=[j for j,t in enumerate(terms) if t[5] and not t[4] and j]
    def weighted(mask):return math.fsum(weights[j] for j in mask)/mass
    def share(pos,mask):return sum(j in mask for j in pos)/max(1,len(pos))
    near=[(j-1,j) for j in range(1,len(keys))]
    far=[(j-i,j) for i in (3,6,9) for j in range(i,len(keys))]
    refs=[];values=[]
    for table,neg in source:
        hit={j for j,key in enumerate(keys) if key in table}
        a=weighted(sorted(hit))
        b=sum(k in hit and j in hit for j,k in near)/max(1,len(near))
        z=sum(k in hit and j in hit for j,k in far)/max(1,len(far))
        mismatch=float(neg!=polarity)
        values.append((6.*a+2.*b-mismatch*a,a,b,z,mismatch))
        refs.append(hit)
    top=max(range(ns),key=lambda i:values[i][0])
    v,a,b,c,neg=values[top]
    odds=[math.exp(s[0]-v) for s in values]
    total=math.fsum(odds)
    p=[z/total for z in odds]
    mu=math.fsum(t*r[1] for t,r in zip(p,values))
    rest=math.fsum(z for j,z in enumerate(odds) if j!=top)
    drop=mu-math.fsum(z*row[1] for j,(z,row) in enumerate(zip(odds,values)) if j!=top)/rest if rest else 0.
    gap=v-max((row[0] for j,row in enumerate(values) if j!=top),default=v)
    union=set().union(*refs)
    first=refs[top]
    remain=union-first
    many=first
    for _ in range(2):
        if not remain:break
        best=max(refs,key=lambda q:weighted(sorted(remain&q)))
        many=many|best
        remain=remain-best
    mx=weighted(sorted(many))
    known=weighted(sorted(union))
    words_missing=len(keys)-len(union)
    isolated=sum(j not in first and j in union and j-1 in first and j+1 in first for j in range(1,len(keys)-1))
    critique=(bool(num),1-share(num,union) if num else 0.,bool(names),1-share(names,union) if names else 0.,
              share(num,union)-share(num,first),share(names,union)-share(names,first),polarity,neg*a)
    vec=(known,a,mu,known-a,mx-a,known-mx,b,c,b-c,p[top],gap*.125,drop,
      -math.fsum(z*math.log(z) for z in p)/max(.1,math.log(ns)),math.fsum(z*z for z in p),
      math.fsum(r[4]*q*r[1] for r,q in zip(values,p)),words_missing/max(1,len(keys)),
      isolated/max(1,len(keys)),xm._longest([j not in union for j in range(len(keys))])/max(1,len(keys)),
      sum(freq[k]>1 for k in keys)/max(1,len(keys)),len(set(keys))/max(1,len(keys)),*critique)
    return top,vec
def _pre(pair,doc):
    b,w=pair
    selected=[_one(w[l:h],doc) for l,h,*_ in b['bounds']]
    allparts=selected[0] if len(selected)==1 else _one(w,doc)
    return selected,allparts
def prep64(doc,answer):
    blocks,op,rec=xx.prep64(doc,answer)
    source=_sentences(xm.clean_document(doc))
    return blocks,op,rec,[_pre(pair,source) for pair,_ in blocks]
def _features(a,pair,events,model,grid):
    b,words=pair
    state,channels=xm.cost.inputs(a,b,words,events,model)
    bounds,m,rates,local,laws,ev,scale,extra=state
    r=rates[1]-.10*scale[5]+extra[4]
    x=xm._features(a,b,words,state,channels,r)
    known,(best,full)=grid
    n=len(words);k=len(bounds)
    mass=[(h-l)/n for l,h,*_ in bounds]
    def mean(seq):return math.fsum(a*t for a,t in zip(mass,seq,strict=True))
    def diff(seq):return math.fsum(abs(a-b) for a,b in zip(seq,seq[1:]))/max(1,len(seq)-1)
    selected=[j for j,v in known]
    concentrated=math.fsum(mean([q==j for q in selected])**2 for j in set(selected))
    code=[]
    for ((l,h,u,v,copied),(src,vec),y) in zip(bounds,known,local,strict=True):
        phrase=a[u:v+1].lower()
        degree=float(bool(xm.EXACT.search(phrase) or xm.HEDGE.search(phrase)))
        bridge=float(bool(xm.DISCOURSE.search(phrase)))
        z=1.-vec[1]
        code.append((vec[0],vec[1],vec[2],vec[3],vec[6],vec[9],vec[11],vec[12],vec[15],vec[17],
             copied,y,y*z,degree*z,bridge*z,float(src==best)))
    pooled=[]
    for j,col in enumerate(zip(*code)):
        pooled.extend((mean(col),max(col)-min(col)))
        if j in (0,1,3,6,9,11,12,14):pooled.append(diff(col))
    joint=(r,min(.70,r),abs(r-.70),math.log1p(n),math.log1p(b['lm'][0][0]),math.log(k),
       concentrated,mean([j==best for j in selected]),sum(j!=i for i,j in zip(selected,selected[1:]))/max(1,k-1),
       m[0],*map(bool,m[1:]),mean([it[1][1] for it in known])-full[1],r*(1.-full[0]),r*(1.-full[1]),
       max(mass),math.fsum(t*t for t in mass),xm._longest([z[7]>0 for z in b['lm']])/n,
       *(v for t in zip(*channels) for v in (xm._mean(t),max(t)-min(t))))
    return (state,r,x),tuple(map(xm._round,(*joint,*full,*pooled)))
def _clip(r):return max(-3.,min(3.,9.*(r-.7)-.55))
def _moves(gates,feat,head):
    e,t=[xm._logit(feat,y) for y in head]
    avg=.5*(e+t)
    q=(0.,e,t,avg,min(0.,avg))
    additions=tuple(weight*max(-.16,min(.16,q[i]/9.)) for i,weight in MODES)
    return tuple(tuple(gates[g]+v for v in additions) for g in GATES)
def _oken(rec,matrix,spans,scores,whole,bias,options,p):
    values=[v+bias*t for t,v in zip(whole,scores)]
    high=max(values)
    weights=[math.exp(v-high) for v in values]
    den=math.fsum(weights)
    n=len(rec[0])
    def utility(i,b):
        (ious,dice,cov),d=matrix[i]
        exp=lambda ar:math.fsum(q*z for q,z in zip(weights,ar))/den
        a=exp(t*.5*((y-x)/n+d) for t,(x,y,l,r) in zip(dice,rec[2]))
        return round(exp(ious)+b*(2.*p*a-.58*d)+.3*exp(cov)+.12*int(i==options[0]),12)
    return tuple(spans[max(options,key=lambda j:utility(j,beta))] for beta in (1.,2.))
def _actions(sample,rec,model,gates):
    state,r,x=sample
    width=xp._eval(x,model['forest']['W'])
    off,on=xp._actions(sample,model,width)
    base=(on[1],on[0],on[3])
    control=tuple((t,True) for t in base)
    order,spans=xx._options(state,rec,control)
    if len(order[2])==1:return off,(*base,*(base[-1],)*7)
    matrix=xx._risk_matrix(rec,spans)
    whole=[t[0] for t in rec[3]]
    values={}
    def distribution(a):
        rank,heads=model['locator'][a]
        return xx.logits(rec,rank,heads[1])
    active=distribution(1)
    for t in (0,1):
        values[t,1,0]=xx._expected(active if t else distribution(0),whole,-1.,matrix)
    outs=tuple(xx._decision((order,spans,values),recipe) for recipe in _FIXED)
    logit=.5*(xm._logit(x,model['whole'])+width)
    change=.75*math.tanh(.5*logit)
    def alternate(d):
        values[1,1,0]=xx._expected(active,whole,-1.+d,matrix)
        return xx._decision((order,spans,values),_FIXED[0])
    p=1./(1.+math.exp(-_clip(gates[12])))
    options=_oken(rec,matrix,spans,active,whole,-1.+change,order[2],p)
    return off,(*base,*outs,alternate(change),alternate(2.*change),*options)
def profile64(sample,feat,record,model):
    gates=xm.gate64(sample,model)
    off,on=_actions(sample,record,model,gates)
    return tuple((_moves(gates,feat,h),off,on) for h in model['cdoc'])
def generate64(answer,storage,model):
    blocks,op,records,src=storage
    return [profile64(*_features(answer,pair,e,model,u),record,model)
           for (pair,e),record,u in zip(blocks,records,src,strict=True)],op
def decide64(profiles,op,recipe):
    j,g,v,cut,mode=recipe
    parts=[profile[j] for profile in profiles]
    pos=GATES.index(g)
    return xm.sem_apply(sum((on[mode] if risk[pos][v]>=cut else off for risk,off,on in parts),()),op)
def _action(sample,feat,rec,model):
    h,g,v,cut,mode=model['recipe']
    gates=xm.gate64(sample,model)
    risk=gates[g]
    if v:risk=_moves(gates,feat,model['cdoc'][h])[GATES.index(g)][v]
    if risk<cut:return tuple(xm.cost.action(sample[0],1,1,False))
    return _actions(sample,rec,model,gates)[1][mode]
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,recs,src=prep64(doc,answer)
    if op[0]=='clear':return ()
    pieces=sum((_action(*_features(answer,pair,e,model,v),rec,model)
                for (pair,e),rec,v in zip(blocks,recs,src,strict=True)),())
    return xm.sem_apply(pieces,op)
