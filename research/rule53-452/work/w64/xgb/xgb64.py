"""XGB: width and conditional location for decisions with a known answer gate.

Inference uses the standard library and fold-local parameters only. Coordinates
are inclusive Unicode positions. The separate E2 route is selected upstream.
"""
import math
from bisect import bisect_left,bisect_right
from . import xx64 as xx
xm=xx.xm
xp=xx.xp
prep64=xx.prep64
CONTROL=((2,-1,0,0,0,0,0),(1,-1,0,0,0,0,0),(2,1,1,0,1,1,2),(2,1,1,0,2,2,2),(0,-1,0,0,0,0,0))
ALPHA=(0.,.5,1.)
BIAS=(-1.,0.,1.)
UTILITY=((.15,.15,0.),(1.,.15,0.),(2.,.35,0.),(.25,0.,1.),(.25,0.,2.))
BONUS=(0.,.12)
COLUMNS=(1,2,3,4,7,9,11,12,13,16,17,20,22,25,26,27,28,30,31,33,37,38)

def _width(rec):
    coords=rec[0]
    return coords[-1][1]+1-coords[0][0]

def _narrow(rec):
    length=_width(rec)
    return [i for i,(_,_,l,h) in enumerate(rec[2]) if 2*(h-l+1)<length]

def local_rows(rec,ids,design):
    values=[]
    for i in ids:
        u,v,_,_=rec[2][i]
        z=design[i]
        source=rec[1][u:v]
        stats=tuple(math.fsum(row[c] for row in source)/(v-u) for c in (5,0,4,12))
        row=tuple(z[j] for j in COLUMNS)+stats+(z[22]*z[13],.5*(z[26]*z[11]+z[27]*z[12]))
        assert len(row)==28
        values.append(row)
    return values

def _front(rec):
    left,right=zip(*rec[0])
    half=(_width(rec)+1)//2
    for x in sorted({t[2] for t in rec[2]}):
        j=bisect_left(right,x+half-1)
        if j<len(right):yield x,right[j]
    for y in sorted({t[3] for t in rec[2]}):
        j=bisect_right(left,y+1-half)-1
        if j>=0:yield left[j],y

def _law(rec,model,design,logits,v,local):
    """z interpolates a marginal, not two aligned grids."""
    scores=[q-float(row[0]) for q,row in zip(logits,design)]
    narrow=_narrow(rec)
    small=set(narrow)
    wide=[j for j in range(len(scores)) if j not in small]
    def norm(x):
        m=max(x)
        mass=[math.exp(y-m) for y in x]
        s=math.fsum(mass)
        return [y/s for y in mass],m+math.log(s)
    broad,t=norm([scores[j] for j in wide])
    if not narrow:return wide,broad,[],{},(0.,v)
    short,r=norm([scores[j] for j in narrow])
    probs={0:short}
    if local!=0:
        rows=local_rows(rec,narrow,design)
        trained,_=norm([xx._dot(row,model['narrow']) for row in rows])
        probs[1]=trained
        probs[2]=[.5*(x+y) for x,y in zip(short,trained)]
    return wide,broad,narrow,probs,(t-r,v)

def _expected(columns,width,rec,idx,weights):
    iou,dice,coverage=columns
    def average(t):
        return math.fsum(p*t[i] for p,i in zip(weights,idx))
    n=len(rec[0])
    matched=math.fsum(p*dice[i]*.5*(width+(rec[2][i][1]-rec[2][i][0])/n)
                      for p,i in zip(weights,idx))
    return average(iou)+.20*average(coverage),average(dice),matched

def _profile(answer,pair,events,rec,model,recipe=None):
    sample=xm.sample64(answer,pair,events,model)
    state,r,x=sample
    control=xx._control(sample,model)
    order,spans=xx._options(state,rec,control)
    answers=[control[t[0]][0] for t in CONTROL]
    paths={}
    idx=range(2) if recipe is None else (recipe[0],) if recipe[1]>=0 else ()
    active=[j for j in idx if len(order[2-j])>1]
    base=recipe is None or (recipe[1]<0 and recipe[0] in (2,3))
    if not active and not (base and len(order[2])>1):return answers,paths
    rank,heads=model['locator'][1]
    design=xx.design(rec,rank)
    den=math.log(max(1,len(rec[2])-1))
    scores=[xx._dot(row,heads[1])-(0. if row[0] else den) for row in design]
    if base and len(order[2])>1:
        m=xx._risk_matrix(rec,spans)
        expected=xx._expected(scores,[row[0] for row in design],-1.,m)
        profile=(order,spans,{(1,1,0):expected})
        for j in (2,3):answers[j]=xx._decision(profile,CONTROL[j])
    if not active:return answers,paths
    v=.5*(xm._logit(x,model['whole'])+xp._eval(x,model['forest']['W']))
    local=None if recipe is None else recipe[1]
    wide,probs,narrow,short,z=_law(rec,model,design,scores,v,local)
    expanded=list(spans);front=[]
    if recipe is None or recipe[6]!=0:
        for l,h in _front(rec):
            out=tuple(xm.proof.agree(((l,h),),state[1],state[5],2))
            if len(out)!=1:continue
            if out not in expanded:expanded.append(out)
            j=expanded.index(out)
            if j not in front:front.append(j)
    matrix=xx._risk_matrix(rec,expanded)
    length=_width(rec)
    data={}
    for i,(part,info) in enumerate(zip(expanded,matrix)):
        if info is None:continue
        cols,d=info
        l,h=part[0]
        broad=_expected(cols,d,rec,wide,probs)
        other={j:_expected(cols,d,rec,narrow,values) for j,values in short.items()}
        data[i]=(part,2*(h-l+1)>=length,d,broad,other)
    gates=xm.gate64(sample,model)
    t=max(.60,min(1.75,math.sqrt(len(rec[0])/40.)))
    for c in active:
        g=gates[12 if c==0 else 15]
        p=1./(1.+math.exp(-max(-3.,min(3.,9.*(g-.70)-.55))))
        ids=order[2-c]
        assert data[ids[0]][0]==answers[c]
        choices=[data[i] for i in ids]+[data[i] for i in front if i not in ids]
        paths[c]=(choices,len(ids),any(q[1] for q in choices),bool(narrow),z,p,t)
    return answers,paths

def _decision(profile,recipe):
    c,local,alpha,bias,u,bns,geometry=recipe
    answers,paths=profile
    if local<0 or c not in paths:return answers[c]
    choices,n0,exists,has_short,(z,v),p,t=paths[c]
    a=ALPHA[alpha]
    x=(1.-a)*z+a*v+BIAS[bias]
    mass=1./(1.+math.exp(-max(-700.,min(700.,x)))) if has_short else 1.
    must=geometry==2 and exists and mass>=.5
    beta,gamma,eta=UTILITY[u]
    best=-math.inf
    q=1.-mass
    for i,(action,broad,d,(h1,f1,a1),short) in enumerate(choices):
        if not geometry and i>=n0:break
        if must and not broad:continue
        h0,f0,a0=short[local] if has_short else (0.,0.,0.)
        value=(mass*h1+q*h0+beta*(mass*f1+q*f0)-gamma*d+
               eta*t*(2.*p*(mass*a1+q*a0)-.58*d)+(BONUS[bns] if not i else 0.))
        score=round(value,12)
        if score>best:best=score;out=action
    return out

def generate64(answer,storage,model):
    blocks,op,records=storage
    return [_profile(answer,pair,ev,rec,model)
            for (pair,ev),rec in zip(blocks,records,strict=True)],op

def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((_decision(p,recipe) for p in profiles),()),op)

def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,records=prep64(doc,answer)
    if op[0]=='clear':return ()
    recipe=model['recipe']
    out=[]
    for (pair,ev),rec in zip(blocks,records,strict=True):
        out.extend(_decision(_profile(answer,pair,ev,rec,model,recipe),recipe))
    return xm.sem_apply(tuple(out),op)
