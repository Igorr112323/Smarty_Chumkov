"""Use the separately cross-fitted evidence only for a switchable single error."""
if __package__ and __package__.startswith('spanver'):
    from . import balance65 as prev
    from . import contrast65 as support
else:
    from balance import balance65 as prev
    from credit import contrast65 as support
adv=prev.adv
old=prev.old
BASE=(-4,0,0.,0.,0)
PRIOR=(-3,0,0.,0.,0)
PAIRED=(-2,0,0.,0.,0)
KNOWN=(-1,0,0.,0.,0)
CONTROL=(6,7,.50,0,1,.74)
LOW=(0.,.16,.20,.24,.28,.32,.36,.40)
HIGH=(2.,.70,.64,.60,.56,.52,.48,.44)
def menu():
    return [BASE,PRIOR,PAIRED,KNOWN]+[(i,j,l,h,k)for i in range(5)for j in range(4)for l in LOW for h in HIGH for k in range(8)]
def inspect(st,model):
    if __package__ and __package__.startswith('spanver'):
        from . import xgp64 as rt
    else:
        from xgpcore import xgp64 as rt
    params=model() if callable(model) else model
    a,d=st.a,st.d
    blocks,op,records=rt.z.prep64(d,a)
    if len(blocks)!=1 or op[0] in ('clear','add'):return None
    pair,event=blocks[0]
    sample=rt.xm.sample64(a,pair,event,params)
    g,_,_,on,allowed,_=rt.z.observed(sample,pair[0]['coords'],op,params)
    if not allowed:return None
    xx=rt.z.localize(sample,records[0],params,on)
    if len(xx)!=1:return None
    l,r=map(int,xx[0])
    x=support.vector(a,d,rt.xm.clean_document(d),(l,r),g,st.scores,st.pipe.score())
    return (l,r),tuple(support.posterior(x,params['credit65'],i)for i in range(4))
def criteria(h):
    a,x,w,y,z=h
    return x,.6*x+.25*a+.15*y,.5*max(x,w)+.3*a+.2*max(y,z),.7*a+.3*x
class Evidence(prev.Evidence):
    def __init__(self,raw,a,d,fast):
        super().__init__(raw,a,d,fast)
        self.initial=prev.Evidence.use(self,CONTROL)
        self.on=bool(self.initial)
        self.live=False
        if self.kind=='stop' or (self.kind=='left' and self.on):return
        note=inspect(self,fast[1])
        if note is None:return
        (l,r),heads=note
        assert 0<=l<=r<len(a) and len(heads)==4
        pooled=tuple(sum(t)/4 for t in zip(*heads,strict=True))
        self.heads=tuple(heads)+(pooled,)
        self.criteria=tuple(criteria(h)for h in self.heads)
        self.live=True
        self.fraction=(r-l+1)/len(a)
        self.short=self.candidate(l,r)
        self.long=self.candidate(0,len(a)-1)
    def candidate(self,l,r):
        if adv.coords(self.initial)==((l,r),):return self.initial
        return [self.piece(l,r)]
    def choose(self,i,k):
        a,x,w,y,z=self.heads[i]
        wide,narrow=self.long,self.short
        if k==1:return narrow
        if k==2 and w-x>=.04:return wide
        if k==3 and x-w>=.06:return narrow
        if k==4:return wide if w>x else narrow
        if k==5:
            if w-x>=.02:return wide
            if x-w>=.02:return narrow
        if k in (6,7):
            u=(w-x)+.5*((2*z-.58)-self.fraction*(2*y-.58))
            if k==6:return wide if u>0. else narrow
            if u>=.08:return wide
            if u<=-.08:return narrow
        return self.initial if self.on else narrow
    def use(self,param):
        i,j,l,h,k=param
        if i==-4:return prev.Evidence.use(self,prev.BASE)
        if i==-3:return self.P
        if i==-2:return self.control
        if i==-1 or not self.live:return self.initial
        if self.criteria[i][j]<(l if self.on else h):return []
        return self.choose(i,k)
def restore(raw,a,d,param,*,fast):
    if param[0]<0:
        return prev.restore(raw,a,d,(prev.BASE,prev.PRIOR,prev.PAIRED,CONTROL)[param[0]+4],fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in (BASE,PRIOR,PAIRED,KNOWN)],np.int32)
    grid=np.empty((5,4,len(LOW),len(HIGH),8,25),np.int32)
    if not st.live:grid[:]=prefix[3]
    else:
        span=np.array([[measure(st.choose(i,k))for k in range(8)]for i in range(5)],np.int32)
        limits=np.array(LOW)[:,None] if st.on else np.array(HIGH)[None,:]
        active=np.array(st.criteria)[:,:,None,None]>=limits
        grid[:]=np.where(active[:,:,:,:,None,None],span[:,None,None,None,:,:],np.array(measure([]),np.int32))
    return np.concatenate((prefix,grid.reshape(-1,25)))
