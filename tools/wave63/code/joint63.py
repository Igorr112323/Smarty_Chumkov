"""Eight-dimensional contextual token projection with shared answer pooling."""
import math
import lean63 as lean
import residual63 as rs
import resolve63 as res
import density63 as den
import ground63 as base

def sample(a,b,words,events,theta):
    f,ch=lean.data(a,b,words,theta)
    bounds,delta,u,v=f
    support=res.data(events,bounds)
    z=res.modulation(v[0],bounds,u[0],support[0])[3]-delta[4]
    y=u[2]-delta[1]
    ratings=z,y,.5*(z+y)
    local=v[0],v[2],tuple(.5*(x+y) for x,y in zip(v[0],v[2]))
    n=len(words)
    broad=a[bounds[0][2]:bounds[-1][3]+1]
    style=rs.style(broad)
    lm=b['lm']
    d=lm[0][0]
    glob=(1.,min(1.,math.log1p(n)/5.),min(1.,math.log1p(d)/8.),min(1.,len(bounds)/7),
        support[0],float(support[2]),u[0],u[2],min(v[0]),max(v[0]),
        float(style[0]),float(style[1]),float(style[2]),float(style[4]),float(style[5]))
    missing=[0];pairs=[0]
    for row,w in zip(lm,words):
        missing.append(missing[-1]+int(w[3] and not row[5]))
        pairs.append(pairs[-1]+int(bool(row[6])))
    prior=[]
    features=[]
    j=0
    for index,(lo,hi,_,_,blocked) in enumerate(bounds):
        local_risk=v[0][index] if not blocked else 0.
        for i in range(lo,hi):
            H,D,C,S,P=ch[i]
            left,right=b['coords'][i]
            while j<len(events) and events[j][1]<left:j+=1
            tag=events[j][2] if j<len(events) and events[j][0]<=right else ''
            t=lm[i]
            _,_,_,keep,digit,cap=words[i]
            aa,bb=max(0,i-2),min(n,i+3)
            cc,dd=max(0,i-5),min(n,i+6)
            features.append((1.,H,D,C,min(1.,S/14),P,float(bool(t[5])),float(bool(t[6])),float(bool(t[7])),
                float(keep),float(digit),float(cap),float(keep and not t[5]),i/n,(i-lo)/(hi-lo),(hi-lo)/n,
                (missing[bb]-missing[aa])/(bb-aa),(pairs[bb]-pairs[aa])/(bb-aa),
                (missing[dd]-missing[cc])/(dd-cc),(pairs[dd]-pairs[cc])/(dd-cc),
                float(blocked),float(tag=='='),float(tag not in ('','=')),local_risk))
            prior.append(4.*(local_risk-.675)-.25)
    return (bounds,support,ratings,local,features,glob,prior),ch

def dot(x,y):return sum(a*b for a,b in zip(x,y))
def sig(x):return 1./(1.+math.exp(-max(-40.,min(x,40.))))
def predict_token(data,weights,k):
    bounds,support,ratings,local,x,glob,prior=data
    W,gain,shift,output=weights
    h=[[math.tanh(dot(item,row)) for row in W] for item in x]
    n=len(x)
    pooled=tuple(sum(col)/n for col in zip(*h))+tuple(sum(v*v for v in col)/n for col in zip(*h))+tuple(glob)
    answer=sig(dot(pooled,output)+(4.*(ratings[0]-.675)-.25 if k else -.7))
    base_value=dot(pooled,shift)
    token=[sig(base_value+dot(t,gain)+(r if k else -.7)) for t,r in zip(h,prior)]
    return answer,token
def partial(data,model,only=None):
    bounds,m,scores,v=data[:4]
    preds={}
    for k in (range(2) if only is None or only==2 else (only,)):
        preds[k]=predict_token(data,model['nets'][str(k)],k)
    if len(preds)==2:
        a,b=preds[0]
        x,y=preds[1]
        preds[2]=.5*(a+x),[.5*(p+q) for p,q in zip(b,y)]
    fields={}
    for k,(p,s) in preds.items():
        fields[str(k)]=(.55*p+.45*sum(s)/len(s),[sum(s[l:r])/(r-l) for l,r,*_ in bounds])
    return bounds,m,scores,v,fields

def mix(x,y,alpha):return tuple((1.-alpha)*a+alpha*b for a,b in zip(x,y))
def risk(x,p,alpha):return (1.-alpha)*x+alpha*(p+.18)
def decide(values,recipe):
    k,i,alpha,high,delta,low,mode=recipe
    bounds,m,scores,v,branches=values
    p,y=branches[str(k)]
    raw=()
    if risk(scores[i],p,alpha)>=high:
        q=mix(v[i],y,delta)
        raw=base.offsets(bounds,den.options(bounds,q,low)[mode])
    return res.harmonize(raw,m,0)

