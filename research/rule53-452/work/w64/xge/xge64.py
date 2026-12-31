"""XGE: predict the effect of replacing a positive answer's span. Standard library only."""
import itertools,math
from . import xgd64 as d,xgb64 as b
xx=d.xx;xm=d.xm;z=d.z;xp=xx.xp
GATE=(0,0,2,0,2,2,3)
B225=(0,0,2,1,1,1,1)
B230=(0,0,2,1,2,1,0)
COEF=((1.,0.,0.,0.),(1.,.15,.25,0.),(1.,.15,.5,.15),(1.,.2,1.,.25),(.5,.1,1.,.35),(0.,.1,1.,.35))
TOL=(0.,.025,.075,.15,.30)
prep64=d.prep64
def menu64():
    return ([(-1,-1,i,0,0) for i in range(7)]+[(g,-1,i,0,0) for g in range(5) for i in range(4)]+
            list(itertools.product(range(5),range(2),range(3),range(6),range(5))))
def _old(sample,rec,model,on):
    # XGB-225 and 230 with the gate open, strictly the local=0 branch.
    state,r,x=sample
    order,spans=xx._options(state,rec,((on,True),))
    if len(order[0])==1:return on,on
    rank,heads=model['locator'][1]
    design=xx.design(rec,rank)
    den=math.log(max(1,len(rec[2])-1))
    scores=[xx._dot(row,heads[1])-(0. if row[0] else den) for row in design]
    v=.5*(xm._logit(x,model['whole'])+xp._eval(x,model['forest']['W']))
    wide,probs,narrow,short,sz=b._law(rec,model,design,scores,v,0)
    expanded=list(spans)
    for l,h in b._front(rec):
        out=tuple(xm.proof.agree(((l,h),),state[1],state[5],2))
        if len(out)==1 and out not in expanded:expanded.append(out)
    mat=xx._risk_matrix(rec,expanded)
    choices=[]
    for action,(cols,width) in zip(expanded,mat,strict=True):
        l,h=action[0]
        main=b._expected(cols,width,rec,wide,probs)
        sub={j:b._expected(cols,width,rec,narrow,y) for j,y in short.items()}
        choices.append((action,2*(h-l+1)>=b._width(rec),width,main,sub))
    g=z._r(sample,model,12)
    p=1./(1.+math.exp(-max(-3.,min(3.,9.*(g-.70)-.55))))
    t=max(.60,min(1.75,math.sqrt(len(rec[0])/40.)))
    profile=([on],{0:(choices,len(spans),any(x[1] for x in choices),bool(narrow),sz,p,t)})
    return b._decision(profile,B225),b._decision(profile,B230)

def _take32(items):
    if len(items)<=32:return items
    return [items[i*(len(items)-1)//31] for i in range(32)]

def _options(sample,pair,rec,model,op):
    state=sample[0];bounds,m=state[:2];ev=state[5]
    ae=tuple(xm.cost.action(state,1,1,True))
    on=z._whole(sample,model,ae,True)
    orig=z.localize(sample,rec,model,on)
    old=_old(sample,rec,model,on)
    points=(orig,*old,on)
    if m[1] or m[2] or len(orig)!=1 or op[0] in ('clear','add'):
        return points,[orig],(1,1,1)
    choices=[]
    def add(action):
        if len(action)==1 and action not in choices:choices.append(action)
    for action in (*points,xm._whole(state)):add(action)
    n0=len(choices)
    atoms=[(l,r) for l,r,code,level in ev if code!='=']
    sentences=[(l,r) for x,y,l,r,safe in bounds if not safe]
    for l,r in _take32(atoms)+_take32(sentences):
        add(tuple(xm.proof.agree(((l,r),),m,ev,2)))
    n1=len(choices)
    for ((l,r),) in choices[:n0]:
        units=[(a,h,clean) for i,j,a,h,clean in bounds if h>=l and a<=r]
        if not units or units[0][2] or units[-1][2]:continue
        low,high=units[0][0],units[-1][1]
        if low<=l<=r<=high:
            add(tuple(xm.proof.agree(((low,high),),m,ev,0)))
    assert choices[0]==orig
    return points,choices,(n0,n1,len(choices))

def _rows(sample,rec,model,points,choices):
    state,raw,x=sample
    coords,trace=rec[:2]
    left=coords[0][0];width=coords[-1][1]+1-left
    n=len(coords);bounds,m=state[:2];events=state[5]
    sentences={(a,h) for i,j,a,h,_ in bounds}
    atoms={(a,h) for a,h,*_ in events}
    first={a for a,h in atoms};last={h for a,h in atoms}
    equal=[(a,h) for a,h,code,q in events if code=='=']
    v=.5*(xm._logit(x,model['whole'])+xp._eval(x,model['forest']['W']))
    w=math.tanh(v*.5)
    gate=max(-1.,min(1.,5.*(z._r(sample,model,12)-.70)))
    size=min(3.,math.log1p(n)/2.)
    count=min(12,len(events))*.125
    contrasts=[math.fsum(a*b for a,b in zip(row,model['locator'][1][0],strict=True)) for row in trace]
    avg=xm._mean
    mid=avg(contrasts)
    signal=[min(3.,max(-3.,s-mid)) for s in contrasts]
    total=sum(r[0] for r in trace)/n
    rows=[]
    for ((l,h),) in choices:
        ids=[i for i,(a,b) in enumerate(coords) if l<=a<=h or l<=b<=h]
        lo=ids[0] if ids else 0;end=lo+len(ids)
        q=len(ids)/n;u=(h-l+1)/width
        inside=signal[lo:end] or [0.]
        prev=signal[max(0,lo-3):lo];after=signal[end:end+3]
        il=avg(inside[:3])-avg(prev) if prev else 0.
        ih=avg(inside[-3:])-avg(after) if after else 0.
        other=signal[:lo]+signal[end:]
        jump=avg(inside)-avg(other)
        unk=avg([trace[i][0] for i in ids])
        links=avg([trace[i][7] for i in ids])
        good=sum(max(0,min(b,h)-max(a,l)+1) for a,b in equal)/(h-l+1)
        broad=int(2*(h+1-l)>=width)
        same=(l,h) in atoms
        number=sum(1 for a,b in atoms if a<=h and b>=l)
        features=(q,u,q*q,u*u,lo/n,(n-end)/n,int(lo==0),int(end==n),broad,
                  int(4*(h+1-l)>=width),int(l in first),int(h in last),math.log1p(len(ids)),
                  (l,h) in sentences,same,*(action==((l,h),) for action in points),
                  min(10,number)*.1,good,avg(inside),min(inside),max(inside),jump,
                  il,ih,min(il,ih),max(il,ih),unk,links,unk-total,
                  *(a*t for a in (q,broad,same,jump) for t in (w,gate,size,count,total)))
        rows.append(tuple(map(xm._round,features)))
    assert all(len(r)==52 for r in rows)
    return rows

def _diff(rows):
    return [tuple(x-y for x,y in zip(vec,rows[0],strict=True)) for vec in rows[1:]]

def training(sample,pair,rec,model,op):
    points,choices,cap=_options(sample,pair,rec,model,op)
    if len(choices)==1:return (),()
    assert cap[-1]==len(choices)
    return choices,_diff(_rows(sample,rec,model,points,choices))

def predict_effects(delta,head):
    scale,coefficients=head
    def one(row):
        def dot(v):
            return math.fsum(max(-4.,min(4.,a*s))*k for a,s,k in zip(row,scale,v,strict=True))
        return tuple(dot(w) for w in coefficients)
    return tuple(one(r) for r in delta)

def _change(benefit,n):
    return tuple(round(math.fsum(x*w for x,w in zip(v,COEF[n],strict=True)),12) for v in benefit)

def _first(sample,rec,story,coding,model,op):
    g,w,off,on,possible,ae=z.observed(sample,rec[0],op,model)
    first=z.compute(g,1,w,coding,(),model['xz'][1],possible)
    ge=g+z.e_stats(story,model)[0]
    third=z.compute(ge,3,w,coding,(),model['xz'][3],possible)
    old=first[0]
    xgd=d._take(old,possible,d._value(first,.25,w)[2],2,0)
    all_active=(old,xgd,z.choose(first,d.CONTROL[6]),z.choose(third,d.CONTROL[7]),z._r(sample,model,15)>=.69)
    return all_active,off,ae

def _profile(a,pair,e,story,coding,op,rec,model):
    sample=xm.sample64(a,pair,e,model)
    active,off,ae=_first(sample,rec,story,coding,model,op)
    points,choices,cap=_options(sample,pair,rec,model,op)
    main=points[0]
    legacy=(main if active[0] else off,main if active[0] else (),
            (main if active[0] else ae) if active[1] else (),
            main if active[2] else off,main if active[3] else off,
            points[1] if active[0] else off,points[2] if active[0] else off)
    effects=()
    if len(choices)>1:
        delta=_diff(_rows(sample,rec,model,points,choices))
        def predictions(head):
            values=predict_effects(delta,head)
            return tuple(_change(values,j) for j in range(len(COEF)))
        effects=tuple(predictions(head) for head in model['benefit'])
    return legacy,active,points,choices,cap,effects

def generate64(a,storage,model):
    (blocks,op,rec),(stories,code),doc=storage
    return [_profile(a,pair,e,story,code,op,r,model) for (pair,e),r,story in zip(blocks,rec,stories,strict=True)],op

def _choose(choices,values,stop,margin):
    take=0
    for j in range(1,stop):
        if values[j-1]>margin:
            take=j; margin=values[j-1]
    return choices[take]

def decide_one(profile,recipe):
    g,h,m,u,t=recipe
    legacy,active,points,choices,cap,effects=profile
    if g<0:return legacy[m]
    if not active[g]:return ()
    if h<0:return points[m]
    if cap[m]<2:return choices[0]
    return _choose(choices,effects[h][u],cap[m],TOL[t])

def decide64(profiles,op,recipe):
    out=sum((decide_one(p,recipe) for p in profiles),())
    return xm.sem_apply(out,op)

def _direct(a,pair,e,story,coding,op,rec,model):
    g,h,m,u,t=model['recipe']
    sample=xm.sample64(a,pair,e,model)
    active=_first(sample,rec,story,coding,model,op)[0][g]
    if not active:return ()
    points,choices,cap=_options(sample,pair,rec,model,op)
    if h<0:return points[m]
    if cap[m]<2:return choices[0]
    delta=_diff(_rows(sample,rec,model,points,choices[:cap[m]]))
    vals=_change(predict_effects(delta,model['benefit'][h]),u)
    return _choose(choices,vals,cap[m],TOL[t])

def infer64(doc,answer,model):
    g,h,m,u,t=model['recipe']
    if g<0:
        if m in (0,3,4):return z.infer64(doc,answer,dict(model,recipe=d.CONTROL[(3,None,None,6,7)[m]]))
        if m==1:return d.ga.infer64(doc,answer,dict(model,recipe=(0,12,0,.70,2,3)))
        if m==2:return d.infer64(doc,answer,dict(model,recipe=GATE))
        return b.infer64(doc,answer,dict(model,recipe=B225 if m==5 else B230))
    (blocks,op,records),(stories,coding),text=prep64(doc,answer)
    if op[0]=='clear':return ()
    seq=(_direct(answer,pair,e,story,coding,op,rec,model)
        for (pair,e),rec,story in zip(blocks,records,stories,strict=True))
    return xm.sem_apply(sum(seq,()),op)
