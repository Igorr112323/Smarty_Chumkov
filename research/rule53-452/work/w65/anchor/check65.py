"""Review disagreement about the presence of a defect, keeping the shared decisions."""
if __package__ and __package__.startswith('spanver'):
    from . import confirm65 as prev
else:
    from review import confirm65 as prev
adv=prev.adv
CORE=(0,1,.16,2.,0)
BASE=(-5,0,0)
PRIOR=(-4,0,0)
PAIRED=(-3,0,0)
KNOWN=(-2,0,0)
CHECKED=(-1,0,0)
FIRST=(BASE,PRIOR,PAIRED,KNOWN,CHECKED)
PARENT=(prev.BASE,prev.PRIOR,prev.PAIRED,prev.KNOWN,CORE)
LEFT=((-1,0.),)+tuple((i,t)for i in range(4)for t in (.25,.30,.35))
RIGHT=((-1,0.),)+tuple((i,t)for i in range(4)for t in (.18,.24,.30,.36))
RECOVER=((-1,0.,0),)+tuple((i,t,m)for i in range(5)for t in (.24,.32,.40,.48,.56,.64)for m in range(4))
def menu():
    return list(FIRST)+[(i,j,k)for i in range(len(LEFT))for j in range(len(RIGHT))for k in range(len(RECOVER))]
class Evidence(prev.Evidence):
    def __init__(self,raw,a,d,fast):
        super().__init__(raw,a,d,fast)
        self.accepted=prev.Evidence.use(self,CORE)
        self.branch=-1
        if self.kind not in ('left','right'):return
        peak,l,h,avg,n=self.pipe.peak()
        u,p,r=self.u,self.p,self.r
        q=self.best[2]
        R=self.contact if self.contact is not None else .5
        gap=peak-(avg*n-peak)/(n-1) if n>=2 else 0.
        if self.accepted:
            if self.kind=='left':
                self.grades=(peak,(p+peak)/2,(q+peak)/2,peak+.25*gap)
                self.branch=0
            else:
                self.grades=(u,(u+p)/2,(u+R)/2,(self.v3+R)/2)
                self.branch=1
        elif self.kind=='left' and n and self.can:
            self.grades=(gap,(gap+q)/2,(gap+peak)/2,(gap+r)/2,(gap+self.v3)/2)
            if raw:
                top=max(raw,key=lambda t:t['risk'])
                last=(top['start'],top['end'])
            else:last=(l,h)
            self.repairs=(self.P,[self.piece(*self.best[:2])],[self.piece(l,h)],[self.piece(*last)])
            self.branch=2
    def choose_side(self,idx):
        if self.branch<0 or idx==0:return self.accepted
        if self.branch==2:
            i,t,m=RECOVER[idx]
            return self.repairs[m] if self.grades[i]>=t else []
        i,t=(LEFT if self.branch==0 else RIGHT)[idx]
        return self.accepted if self.grades[i]>=t else []
    def use(self,param):
        if param[0]<0:return prev.Evidence.use(self,PARENT[param[0]+5])
        return self.choose_side(param[self.branch])
def restore(raw,a,d,param,*,fast):
    if param[0]<0:return prev.restore(raw,a,d,PARENT[param[0]+5],fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in FIRST],np.int32)
    dim=[len(LEFT),len(RIGHT),len(RECOVER)]
    out=np.empty((*dim,25),np.int32)
    if st.branch<0:out[:]=prefix[4]
    else:
        shape=[1,1,1,25]
        n=shape[st.branch]=dim[st.branch]
        vals=np.array([measure(st.choose_side(i))for i in range(n)],np.int32)
        out[:]=vals.reshape(shape)
    return np.concatenate((prefix,out.reshape(-1,25)))
