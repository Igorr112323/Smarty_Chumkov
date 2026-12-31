"""XGJ-799 only, explicitly skipping all inactive heads and alternate actions."""
import math
from spanver import xgj64 as j
z=j.z
def correction(x,h):
    mu,scale,coeff=h
    assert len(coeff)==2
    v=tuple(max(-3.,min(3.,(a-b)*s/1048576.)) for a,b,s in zip(x,mu,scale,strict=True))
    e,t=(math.fsum(q*r for q,r in zip(v,w,strict=True))/4096. for w in coeff)
    return e,t,min(.16,max(-.16,.5*(e+t)/9.))
def active(gnew,g,w,possible,coding,head):
    if not possible:return gnew>=.70
    side=g>=.70
    s=-1 if side else 1
    values=z.vector(1,coding,(),gnew,w)
    offset=z._offset(values,s,head)
    p=1./(1.+math.exp(-z.mf.clip(math.log(13./27.)+9.*(gnew-.70),6.)))
    prior=(s*(2.*p-.65),s*(p-1.),0.,0.,0.)
    a,b,c,d,e=(s*(v+.25*y) for v,y in zip(prior,offset,strict=True))
    value=a+.1*b+.1*c+.2*d+.1*e
    return value>=-.08 if side else value>0.
def predict(model,sample,pair,rec,op,code):
    assert model['recipe']==[1,2,1,1,2,0]
    g,w,off,on,possible,ae=z.observed(sample,pair[0]['coords'],op,model)
    x=j.inputs(sample,pair,model['tables'],g)[0][2]
    a,b,shift=correction(x,model['letters'])
    gnew=g+.5*shift
    keep=active(gnew,g,w,possible,code,model['xz'][1])
    span=() if not keep else ae if g<.70 else z.localize(sample,rec,model,on)
    return span,(a,b,g,gnew,shift,keep,possible)
def infer64(doc,answer,model):
    (blocks,op,records),code=j.prep64(doc,answer)
    seq=(predict(model,j.xm.sample64(answer,pair,e,model),pair,r,op,code)[0]
         for (pair,e),r in zip(blocks,records,strict=True))
    return j.xm.sem_apply(sum(seq,()),op)
