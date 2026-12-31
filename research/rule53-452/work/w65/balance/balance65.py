"""Separate corroboration over sentences from the scope of a local decision."""
if __package__ and __package__.startswith('spanver'):
    from . import panel65 as adv
else:
    from advice import panel65 as adv
old=adv.old
BASE=(-3,0,0.,0,0,0.)
PRIOR=(-2,0,0.,0,0,0.)
PAIRED=(-1,0,0.,0,0,0.)
LIMIT=(.25,.35,.45,.50,.55,.60,.65,.70)
EXTEND=((.70,.75,.80,.85,.90),(.66,.70,.74,.78,.82))
def checks():
    return [(0,0,0.)]+[(n,j,t)for n in (0,3,4,5,6,7)for j in range(8)for t in LIMIT]
def scopes():
    return [(0,0,0.)]+[(n,j,t)for n in (4,5,0)for j in (0,1)for t in EXTEND[j]]
def menu():
    return [BASE,PRIOR,PAIRED]+[(*left,*right)for left in checks()for right in scopes()]
class Evidence(adv.Panel):
    def __init__(self,raw,a,d,fast):
        super().__init__(raw,a,d,fast)
        self.active=bool(self.control) and self.kind in ('both','right')
        if self.active:
            peak,_,_,avg,_=self.pipe.peak()
            c=self.contact if self.contact is not None else .5
            h=sum(self.signals)/len(self.signals) if self.signals else c
            self.grade=(c,self.v3,self.p,avg,self.u,(avg+c)/2,h,(self.r+self.p)/2)
            self.spread=(peak,(peak+h)/2)
            self.eligible=self.kind=='both' and len(self.Q)==1
    def allow(self,n,j,t):
        return t==0. or self.ns<n or self.grade[j]>=t
    def stretch(self,n,j,t):
        return t>0. and self.eligible and (not n or self.ns<=n) and self.spread[j]>=t
    def use(self,param):
        n,j,t,m,k,e=param
        if n==-3:return old.Evidence.use(self,old.BASE)
        if n==-2:return self.P
        if n==-1 or not self.active:return self.control
        if not self.allow(n,j,t):return []
        if self.stretch(m,k,e):return [self.piece(0,len(self.a)-1)]
        return self.control
def restore(raw,a,d,param,*,fast):
    if param==BASE:return old.restore(raw,a,d,old.BASE,fast=fast)
    if param==PRIOR:return old.restore(raw,a,d,old.PRIOR,fast=fast)
    if param==PAIRED:return old.restore(raw,a,d,adv.PARAM,fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(row))for row in (BASE,PRIOR,PAIRED)],np.int32)
    gates=checks();ranges=scopes()
    grid=np.empty((len(gates),len(ranges),25),np.int32)
    if not st.active:grid[:]=prefix[2]
    else:
        admit=np.array([st.allow(*v)for v in gates])
        extend=np.array([st.stretch(*v)for v in ranges])
        whole=measure([st.piece(0,len(a)-1)]) if extend.any() else prefix[2]
        choices=np.where(extend[:,None],np.array(whole,np.int32),prefix[2])
        grid[:]=np.where(admit[:,None,None],choices,np.array(measure([]),np.int32))
    return np.concatenate((prefix,grid.reshape(-1,25)))
