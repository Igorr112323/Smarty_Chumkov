"""XGN. Conditional phrase witnesses with separately trained gate and boundary gains."""
import itertools,math
from . import slot64 as slots,xgj64 as parent
z=parent.z;xm=parent.xm;xx=parent.xx;avg=parent.avg
REG=(32.,160.)
STRENGTH=(.35,.80,1.4)
COST=(0.,.12,.30)
GEOMETRY=((False,False,None),(True,False,.05),(True,True,.05),(True,False,.15),(True,True,.15))
PARENT=(1,2,1,1,2,0)
def menu64():
    return ([(-1,k,0,0,0,0,0) for k in range(6)]+
            list(itertools.product(range(2),range(3),range(2),range(3),range(3),range(3),range(5)))+
            [(base,source,reg,0,0,3,kind) for base,source,reg,kind in itertools.product(range(2),range(3),range(2),(2,4))])

def margin(g):return max(-.9,min(.9,3.2*(g-.70)))
def areas(sample,op,h,on,coords,bounds):
    """Keep all protected decisions. All optional proposals pass the same agreement rule."""
    state=sample[0]
    if op[0] in ('clear','add') or state[1][1] or state[1][2] or len(h)>1:return ()
    options=[h] if h else []
    def add(action):
        if not action:return
        p=tuple(xm.proof.agree(action,state[1],state[5],2))
        if len(p)!=1 or p in options:return
        l,r=p[0]
        if l<0 or r<l or not any(l<=i<=r or l<=j<=r for i,j in coords):return
        options.append(p)
    def window(start,stop):add(((coords[start][0],coords[stop-1][1]),))
    window(0,len(coords))
    add(on)
    for spans in bounds:
        for start,stop in spans:window(start,stop)
        for pos in range(len(spans)-1):window(spans[pos][0],spans[pos+1][1])
    m=len(options)-1
    if m>16:
        options=[options[0]]+[options[1+(i*(m-1)+7)//15] for i in range(16)]
    return tuple(options)

def pack(values):return tuple(xm._round(v) for v in values)
def segment(coords,span):
    l,h=span[0]
    hits=[i for i,(x,y) in enumerate(coords) if l<=x<=h or l<=y<=h]
    if not hits:return 0,len(coords)
    return hits[0],hits[-1]+1

def design(sample,pair,rec,op,g,w,on,h,evidence):
    coords,raw=rec[:2]
    bounds,signals=evidence
    choices=areas(sample,op,h,on,coords,bounds)
    if not choices:return None
    n=len(coords);p0,p1=segment(coords,choices[0])
    frac=avg([x[0] for x in raw])
    gate=margin(g)
    root=(p1-p0)/n
    base=(1.,gate,abs(gate),sample[1]-.70,root,w,root-w,p0/n,(n-p1)/n,
          math.log1p(n)/5.,frac,frac<=.25,frac*root,n<=20,n>=60,
          len(bounds[1])==1,math.log1p(len(bounds[0]))*.5,
          *(avg([r[j] for r in raw]) for j in (1,4,5,6,8,12,13)))
    cols=tuple(tuple(row[j] for row in raw) for j in (0,3,7,11))+signals
    assert len(cols)==15 and all(len(c)==n for c in cols)
    avg_cols=[avg(c) for c in cols]
    gate_raw=[]
    for col,m in zip(cols,avg_cols,strict=True):
        top=max(col)
        peak=max(avg(col[a:b]) for a,b in bounds[0])
        gate_raw.extend((m,top,peak-m,m*(1-frac),gate*m))
    gvec=tuple(pack(base+tuple(gate_raw[:5*k])) for k in (4,8,15))
    # First geometry is h, so all comparisons can be represented by differences.
    shape=[]
    for span in choices:
        l,r=segment(coords,span)
        length=(r-l)/n
        terms=[length,length**2,math.sqrt(length),length==1.,length>=.50,l==0,r==n,
               l/n, (n-r)/n,frac*length,gate*length,length*math.log1p(n)/5.,
               r-l<=3,min(1.,(r-l)/10.),l!=0 and r!=n]
        for c,m in zip(cols,avg_cols,strict=True):
            a=avg(c[l:r]);inside=max(c[l:r])
            b=avg((*c[:l],*c[r:])) if r-l<n else a
            terms.extend((a,a-b,a*length,inside,(a-m)*length))
        shape.append(pack(terms))
    deltas=tuple(tuple(tuple(a-b for a,b in zip(vec[:15+5*k],shape[0][:15+5*k],strict=True))
                       for vec in shape[1:]) for k in (4,8,15))
    return choices,gate,gvec,deltas

def predict(x,head):
    mu,scale,coef=head
    score=math.fsum(min(3.,max(-3.,(t-a)*s))*w for t,a,s,w in zip(x,mu,scale,coef,strict=True))
    return round(score,10)

def project(features,model):
    if not features:return None
    choices,r,inputs,dif=features
    alternatives=[]
    for i,x in enumerate(inputs):
        for gate,shape in model['witness'][i]:
            add=predict(x,gate)
            pick=0;best=0.
            for j,delta in enumerate(dif[i],1):
                gain=predict(delta,shape)
                if gain>best:pick=j;best=gain
            alternatives.append((add,best,choices[pick]))
    return choices[0],abs(r),tuple(alternatives)
def prep64(doc,answer):
    block,coding=parent.prep64(doc,answer)
    source=slots.source(xm.clean_document(doc))
    return block,coding,[slots.traces(answer,pair,source) for pair,e in block[0]]
def _profile(answer,pair,events,rec,op,coding,evidence,model):
    old=parent._profile(answer,pair,events,rec,op,coding,model)
    controls,raw,_,_,_,options=old
    ji=parent.decide_one(old,PARENT)
    g,w,_,on,_,_=raw
    h=options[0]
    sample=xm.sample64(answer,pair,events,model)
    view=design(sample,pair,rec,op,g,w,on,h,evidence)
    return controls+(ji,),project(view,model)

def generate64(answer,storage,model):
    (blocks,op,records),code,fields=storage
    return [_profile(answer,p,e,r,op,code,f,model)
            for (p,e),r,f in zip(blocks,records,fields,strict=True)],op

def decide_one(profile,recipe):
    tag,axis,k,a,price,policy,geometry=recipe
    controls,review=profile
    if tag<0:return controls[axis]
    prev=controls[5-tag]
    if review is None or len(prev)>1:return prev
    anchor,r,answers=review
    shift,gain,other=answers[axis*2+k]
    signed=round((r if prev else -r)+STRENGTH[a]*shift,10)
    if prev:
        if policy in (1,2) and signed<-COST[price]:return ()
        if prev!=anchor:return prev
    elif policy not in (0,1) or signed<=COST[price]:return ()
    add,keep,tol=GEOMETRY[geometry]
    if (keep if prev else add) and gain>tol:return other
    return anchor
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    return decide64(*generate64(answer,prep64(doc,answer),model),model['recipe'])
