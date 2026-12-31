"""XL student. The four learned logits replace a large textual entailment model."""
import math
from . import premise64 as front
from .premise64 import prep64, cost, proof, dual, _r, _avg, _BASE, _L, _THRESH, _DIFF
def features(a,block,model):
    b,w,ev,parts=block
    state,channels=cost.inputs(a,b,w,ev,model)
    odds=dual.ratio(b['lm'],model['conditional'])
    n=len(w)
    rows=[]
    for l,r,x,y,row in parts:
        length=r-l
        signal=channels[l:r]
        odds_local=odds[l:r]
        lines=b['lm'][l:r]
        key=[j for j in range(l,r) if any(w[j][3:6])]
        names=[j for j in key if j>l and w[j][5]]
        nums=[j for j in key if w[j][4]]
        st=front.ent._lib_residual.style(a[x:y+1])
        vals=(*row,math.log(n),math.log(max(1,b['lm'][0][0])),math.log(length),length/n,l/n,r/n,
          float(l==0),float(r==n),math.log(len(parts)),(y+1-x)/(length*10),
          *[_r(len(g),length) for g in (key,names,nums)],
          *[_r(sum(not b['lm'][j][5] for j in g),len(g)) for g in (key,names,nums)],
          *[_r(sum(b['lm'][j][5]==1 for j in g),len(g)) for g in (key,names,nums)],
          *[float(any(not b['lm'][j][5] for j in g)) for g in (key,names,nums)],
          _r(sum(not line[6] for line in lines[1:]),length-1),_r(sum(not line[7] for line in lines[2:]),length-2),
          _avg(odds_local),max(odds_local),min(odds_local),_avg([max(0.,v) for v in odds_local]),
          *_channel_summary(signal),*st[:10],*state[2])
        rows.append([int(round(x*4096)) for x in vals])
    return state,rows
def _channel_summary(signal):
    return [num for seq in zip(*signal) for num in (_avg(seq),min(seq),max(seq))]
def _soft(z):return 1./(1.+math.exp(-max(-45.,min(z,45.))))
def _heads(features,par):
    mean,inv,heads=par
    x=tuple(max(-3.,min(3.,(v-m)*s)) for v,m,s in zip(features,mean,inv,strict=True))
    return [_soft(math.fsum(v*u for v,u in zip(x,b[:-1],strict=True))+b[-1]) for b in heads]
def _estimate(heads,s):
    e,c,f,d,p=heads
    u=1.-max(e,f)+.175*(c+d)
    return u if s==0 else (u+p)*.5 if s==1 else p
def _on(state,prob):
    bs,m,_,_,_,ev,_,_=state
    localized=[]
    high=max(prob);low=min(prob)
    where=prob.index(high)
    selected=[]
    tracked=None
    for j,p in enumerate(prob):
        if p>=(high+low)*.5:
            if tracked is None:tracked=j
            if j==len(prob)-1 or prob[j+1]<(high+low)*.5:
                selected.append((bs[tracked][2],bs[j][3]));tracked=None
    local=(bs[where][2],bs[where][3])
    for raw in ((local,),tuple(selected)):
        fixed=tuple(proof.agree(raw,m,ev,2))
        localized.extend(fixed if high-low>=delta else None for delta in _DIFF)
    return localized
def profile64(state,rows,par,teacher=None):
    off=tuple(cost.action(state,0,1,False))
    orig=tuple(tuple(cost.action(state,j,1,True)) for j,_,_,_ in _BASE)
    rv=tuple(state[2][j]-gamma*state[6][i]+state[7][k] for j,i,gamma,k in _BASE)
    heads=[_heads(x,par) for x in rows]
    if teacher is not None:
        heads=[tuple(k/1000000. for k in u)+(y[4],) for u,y in zip(teacher,heads,strict=True)]
    prob=[];policies=[]
    for s in range(2 if teacher is not None else 3):
        levels=[_estimate(line,s) for line in heads]
        block=levels[0]
        local=levels[1:] or levels
        assert len(local)==len(state[0])
        peak=max(local)
        prob.append((block,peak,(block+peak)*.5))
        alternatives=_on(state,local)
        policies.append([(base,)+tuple(base if u is None else u for u in alternatives) for base in orig])
    return rv,prob,off,policies
def sem_apply(spans,op):
    if op[0]=='clear':return ()
    if op[0]!='add':return spans
    l,h=op[1],op[2]-1
    return tuple(sorted([(x,y) for x,y in spans if y<l or x>h]+[(l,h)]))
def decide64(profiles,op,recipe):
    s,b,j,alpha,cut,typ=recipe
    spans=sum((on[s][j][typ] if prior[j]+alpha*(signal[s][b]-.5)>=cut else off for prior,signal,off,on in profiles),())
    return sem_apply(spans,op)
def generate64(answer,storage,model,teacher=None):
    blocks,op=storage
    responses=[]
    for j,b in enumerate(blocks):
        state,x=features(answer,b,model)
        responses.append(profile64(state,x,model['heads'],None if teacher is None else teacher[j]))
    return responses,op
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('shared E2 required')
    z,op=generate64(answer,prep64(doc,answer),model)
    return decide64(z,op,model['recipe'])
