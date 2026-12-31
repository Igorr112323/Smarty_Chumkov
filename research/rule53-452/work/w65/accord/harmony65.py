"""Corroborate an uncertain decision with two scopes and four cross-fitted heads."""
if __package__ and __package__.startswith('spanver'):
    from . import spancheck65 as fixbound
else:
    from shield import spancheck65 as fixbound
prev=fixbound.prev
last=fixbound.last
CONTROL=fixbound.CONTROL
SCOPE=(3,4,.05,18)
FIRST=tuple((j,0,0.,0.,0)for j in range(-7,0))
BASE,PRIOR,PAIRED,KNOWN,CHECKED,MOVED,GUARDED=FIRST
PARENT=fixbound.FIRST+(SCOPE,)
LOW=(0.,.16,.20,.24,.28,.32,.36)
HIGH=(2.,.74,.68,.62,.56,.50,.44)
def menu():
    return list(FIRST)+[(i,j,l,h,r)for i in range(4)for j in range(3)for l in LOW for h in HIGH for r in range(3)]
def four(a,h,f):
    return h,.6*h+.25*a+.15*f,.5*h+.5*a,.4*h+.3*a+.3*f
def grades(heads,full):
    values=[four(a,w if full else x,z if full else y)for a,x,w,y,z in heads]
    if len(values)!=4:raise ValueError('heads')
    return tuple((sum(v)/4,max(v),min(v))for v in zip(*values,strict=True))
class Evidence(fixbound.Evidence):
    def __init__(self,raw,a,d,fast):
        super().__init__(raw,a,d,fast)
        self.keep65=fixbound.Evidence.use(self,SCOPE)
        if not self.live:return
        self.test65=(True,self.fraction<1.,self.pipe.peak()[-1]>=2)
        left,right=(grades(self.heads[:4],x)for x in (False,True))
        self.proposals=tuple(tuple((l,self.short)if l>=r else (r,self.long)
                                   for l,r in zip(a,b,strict=True))for a,b in zip(left,right,strict=True))
    def use(self,param):
        i,j,l,h,r=param
        if i<0:return fixbound.Evidence.use(self,PARENT[i+7])
        if not self.live or not self.test65[r]:return self.keep65
        value,proposed=self.proposals[i][j]
        if self.keep65:return [] if value<l else self.keep65
        return proposed if value>=h else self.keep65
def restore(raw,a,d,param,*,fast):
    if param[0]<0:return fixbound.restore(raw,a,d,PARENT[param[0]+7],fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in FIRST],np.int32)
    out=np.empty((4,3,len(LOW),len(HIGH),3,25),np.int32)
    if not st.live:out[:]=prefix[-1]
    else:
        vals=np.array([[x for x,y in row]for row in st.proposals])
        answers=np.array([[measure([] if st.keep65 else y)for x,y in row]for row in st.proposals],np.int32)
        change=(vals[:,:,None,None]<np.array(LOW)[:,None] if st.keep65 else vals[:,:,None,None]>=np.array(HIGH)[None,:])
        out[:]=np.where((change[:,:,:,:,None]&np.array(st.test65))[:,:,:,:,:,None],answers[:,:,None,None,None,:],prefix[-1])
    return np.concatenate((prefix,out.reshape(-1,25)))
