"""Empirical prior pooling for answer activation and localization. Runtime stdlib."""
import re,math,itertools
from . import xgd64 as d
z=d.z;xm=d.xm;xx=d.xx;xp=xx.xp
GG=(0,0,2,0,2,2,3)
Z1=(1,2,2,0,2,1,1)
SETS=((.4,.4,.2),(0.,.35,.65),(1.,0.,0.))
REG=(4.,16.)
SCALE=(.5,1.,2.)
GOALS=((1.,0.,0.,0.),(1.,.35,.1,0.),(1.,.7,.25,.05),(1.,1.,.35,.1),(1.,.4,.6,.15))
COST=(float('inf'),.04,0.)
LIMIT=(-.16,-.08,-.04,0.,.04,.08,.16)
SIZES=(6,4,4,4,4,24,24,24,24,12,18,18,24,16,16)
WIDTH=sum(SIZES)
def menu64():
    return [(-1,i,0,0,0,0,0) for i in range(5)]+list(itertools.product(
            range(3),range(2),range(3),range(5),range(3),range(3),range(7)))
def _q(x):return xm._round(x)/4096.
def _bin(x,*edges):return sum(x>t for t in edges)
def words(text):
    return set(re.findall(r'[^\W\d_]+',text.casefold().replace('ё','е')))
def cells(sample,pair,positions,g,docwords,answer,model):
    state,r,x=sample
    bounds=state[0]
    lm=pair[0]['lm'];tokens=pair[1]
    reply=words(answer[bounds[0][2]:bounds[-1][3]+1])
    m=len(reply-docwords)
    key=[j for j,t in enumerate(tokens) if t[3] or t[4] or t[5]]
    p=sum(not lm[i][5] for i in key)
    copy=sum(bool(t[6]) for t in lm[1:])
    G=_bin(_q(g),.51,.61,.70,.78,.87)
    N=_bin(m/max(1,len(reply)),0.,.25,.5)
    T=_bin(len(tokens),20,40,80)
    V=_bin(p/max(1,len(key)),0.,.2,.5)
    L=_bin(copy/max(1,len(tokens)-1),.15,.45,.75)
    W=_bin(_q(.5*(xm._logit(x,model['whole'])+xp._eval(x,model['forest']['W']))),-.5,.75)
    A=_bin(positions[0][2],.5,.9)
    B=len(set(t[0] for t in positions if t[0]))
    S=int(len(bounds)>1)
    local=(G,N,T,V,L,4*G+N,4*G+T,4*G+V,4*G+L,2*G+S,3*G+W,3*G+A,4*G+B,4*N+T,4*V+L)
    indexes=[];lo=0
    for i,width in zip(local,SIZES,strict=True):
        assert 0<=i<width
        indexes.append(lo+i);lo+=width
    return tuple(indexes)
def measure(sample,pair,rec,model,op,lexicon,answer):
    state=sample[0]
    g,w,off,on,possible,ae=z.observed(sample,pair[0]['coords'],op,model)
    localized=z.localize(sample,rec,model,on)
    wide=xm._whole(state)
    geom=(localized,ae,wide)
    coords=pair[0]['coords'];n=coords[-1][1]-coords[0][0]+1
    def describe(spans):
        length=sum(any(l<=x<=r or l<=y<=r for l,r in spans) for x,y in coords)
        fraction=sum(h+1-l for l,h in spans)/n
        return spans,length,fraction
    points=tuple(map(describe,geom))
    keys=cells(sample,pair,points,g,lexicon,answer,model)
    p=_q(1./(1.+math.exp(-math.log(13./27.)-max(-4.,min(4.,9.*(g-.70))))))
    prior=(p,)+tuple(_q(k) for act,length,width in points for k in ((.76,.8) if width>=.5 else (.38,.55)))
    return (keys,prior,points),(g,w,off,on,possible,ae)
def deviations(sufficient,indices):
    leaf=[sufficient[i] for i in indices]
    return tuple(tuple(tuple(
       math.fsum(v[2*j+1]/(v[2*j]+4096.*alpha) for v in leaf[5*h:5*h+5])/5.
       for j in range(7)) for h in range(3)) for alpha in REG)
def utility(estimate,delta,blend,strength):
    indices,prior,points=estimate
    def adjust(i):
        value=prior[i]+strength*math.fsum(k*row[i] for row,k in zip(delta,blend,strict=True))
        return max(.01,min(.99,value))
    p=adjust(0)
    seen=set()
    actions=[]
    for k,(action,n,fraction) in enumerate(points):
        if not action or action in seen:continue
        seen.add(action)
        j=adjust(1+2*k);q=adjust(2+2*k)
        amount=min(2.,n/40.)
        values=(2.*p-.65,2.*p*j-.55*len(action),(2.*p*q-.58)*amount,-(1.-p*q)*amount)
        actions.append((action,values))
    return actions
def _winner(actions,coef,cost):
    best=None
    for pos,(act,values) in enumerate(actions):
        if pos and math.isinf(cost):break
        score=round(math.fsum(v*w for v,w in zip(values,coef,strict=True))-(cost if pos else 0.),12)
        if best is None or score>best[0]:best=score,act
    return best
def result(best,anchor,threshold):
    if best is None:return ()
    cutoff=threshold+(0. if anchor is None else -.12 if anchor else .12)
    return best[1] if best[0]>=round(cutoff,12) else ()
def _signals(measured,raw,code,model):
    g,w,off,on,possible,ae=raw
    main=measured[2][0][0]
    item=z.compute(g,1,w,code,(),model['xz'][1],possible)
    first,second=(g>=.70),z.choose(item,Z1)
    third=d._take(first,possible,d._value(item,.25,w)[2],2,0)
    a=main if first else ()
    b=main if second else ()
    controls=(main if first else off,a,(main if first else ae) if third else (),main if second else off,b)
    return controls,(None,bool(a),bool(b))
def _element(answer,pair,e,op,rec,code,lexicon,model):
    sample=xm.sample64(answer,pair,e,model)
    measured,raw=measure(sample,pair,rec,model,op,lexicon,answer)
    controls,bases=_signals(measured,raw,code,model)
    return controls,bases,measured,deviations(model['grouped'],measured[0])
def prep64(doc,a):
    return z.prep64(doc,a),words(xm.clean_document(doc)),z.code.evidence(doc,a)
def generate64(answer,storage,model):
    (blocks,op,rec),lexicon,code=storage
    return [_element(answer,pair,e,op,r,code,lexicon,model) for (pair,e),r in zip(blocks,rec,strict=True)],op
def decide_one(profile,recipe):
    g,h,t,u,c,a,j=recipe
    controls,bases,measured,delta=profile
    if g<0:return controls[h]
    actions=utility(measured,delta[h],SETS[g],SCALE[t])
    winner=_winner(actions,GOALS[u],COST[c])
    return result(winner,bases[a],LIMIT[j])
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    (blocks,op,records),lex,code=prep64(doc,answer)
    if op[0]=='clear':return ()
    values=(_element(answer,pair,e,op,r,code,lex,model) for (pair,e),r in zip(blocks,records,strict=True))
    return decide64(values,op,model['recipe'])
