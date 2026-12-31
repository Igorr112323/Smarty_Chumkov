"""A contextual vote inside rule53. The initial source-aware check and product selector are unchanged."""
if __package__ and __package__.startswith('spanver'):
    from . import widen65 as wid
else:
    from width import widen65 as wid
dual=wid.dual
ev=wid.ev
BASE=(-3,0.,0,0.,0)
PRIOR=(-2,0.,0,0.,0)
GUIDED=(-1,0.,0,0.,0)
SEED=(0.,.48,0,.60,0)
UPPER=(0.,.26,.30,.34,.38,.40,.44,.50,.60,2.)
FLOOR=(0.,.08,.14,.20,2.)
def menu():
    return [BASE,PRIOR,GUIDED]+[(i,t,j,f,k) for i in range(5)for t in UPPER for j in range(6)for f in FLOOR for k in range(10)]
def context(a,d,model):
    if __package__ and __package__.startswith('spanver'):
        from . import witness65 as w
    else:
        from gview import witness65 as w
    return w.evidence(a,d,model() if callable(model) else model)
def length(x):return sum(s['end']-s['start']+1 for s in x)
class Evidence(dual.Paired):
    def __init__(self,raw,a,d,fast):
        fitted,model=fast
        super().__init__(raw,a,d,fitted)
        self.P=wid.output(self,SEED)
        self.Q=self.P
        self.kind='stop'
        if self.stop or not a.strip() or not d.strip():return
        positions,op,self.contact=context(a,d,model)
        self.u=self.pipe.score().wu(a)
        self.ns=len(self.pipe.score().sentences)
        self.r=max((s['risk'] for s in raw),default=0.)
        self.v3=self.v[3]
        self.risk=max(max((t['risk']for t in self.P),default=0.),self.v3,
                      .5 if self.contact is None else self.contact)
        self.Q=[self.piece(l,h)for l,h in positions]
        self.g=(self.u,self.v3,(self.u+self.v3)/2,.65*self.u+.35*self.r,(self.u+self.p)/2)
        self.operator=op
        if op in ('clear','add'):return
        self.kind=('both' if self.Q else 'left') if self.P else ('right' if self.Q else 'none')
    def piece(self,l,h):
        return ev.span(l,h,self.risk,ev.predict_type(self.a[l:h+1],.2))
    def local(self,j):
        if j==1 and not self.raw:return []
        if j==2 and (not self.raw or self.r>=.70):return []
        if j==3 and self.raw:return dual.rule.merge_adjacent(self.raw,1,None)
        if j==4 and self.best[2]>=.12:return [self.piece(*self.best[:2])]
        if j==5 and not (self.ns==2 or (self.r<.60 and self.ns<=3)):return []
        return self.P
    def agree(self,k):
        x,y=self.P,self.Q
        if k==1 or (k==2 and length(x)<length(y)) or (k==3 and length(x)>length(y)):return x
        if k==4:
            if not any(p['start']<=q['end'] and q['start']<=p['end'] for p in x for q in y):return x
            return y
        if k==0 or len(x)!=1 or len(y)!=1:return y
        l,h=x[0]['start'],x[0]['end'];u,v=y[0]['start'],y[0]['end']
        i,j=max(l,u),min(h,v)
        if i>j:return y
        close=2*(j-i+1)>=min(h-l+1,v-u+1)
        if k==5:return [self.piece(min(l,u),max(h,v))]
        if k==6 and close:return [self.piece(i,j)]
        if (k==7 and self.m>=.50 and close) or (k==8 and self.ns<=2):return [self.piece(0,len(self.a)-1)]
        if k==9:
            i=(l+u)//2;j=(h+v+1)//2
            while i and self.a[i-1].isalnum() and self.a[i].isalnum():i-=1
            while j+1<len(self.a) and self.a[j].isalnum() and self.a[j+1].isalnum():j+=1
            return [self.piece(i,j)]
        return y
    def use(self,param):
        i,t,j,f,k=param
        if i==-3:return dual.rule.transform(self.raw,self.a,self.d)
        if i==-2:return self.P
        if i==-1 or self.kind=='stop':return self.Q
        if self.kind=='both':return self.agree(k)
        if self.kind=='right':return self.Q if self.u>=f else []
        if self.kind=='left' and self.g[i]<t:return self.local(j)
        return []
def restore(raw,a,d,param,*,fast):
    if param[0]==-3:return dual.rule.transform(raw,a,d)
    if param[0]==-2:return wid.restore(raw,a,d,SEED,fast=fast[0])
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in (BASE,PRIOR,GUIDED)],np.int32)
    grid=np.empty((5,len(UPPER),6,len(FLOOR),10,25),np.int32)
    if st.kind in ('none','stop'):grid[:]=prefix[2]
    elif st.kind=='both':
        grid[:]=np.array([measure(st.agree(k))for k in range(10)],np.int32)
    elif st.kind=='right':
        grid[:]=np.where((np.array(FLOOR)<=st.u)[:,None,None],prefix[2],np.array(measure([]),np.int32))
    else:
        options=np.array([measure(st.local(j))for j in range(6)],np.int32)
        sel=np.array(st.g)[:,None]<np.array(UPPER)
        grid[:]=np.where(sel[:,:,None,None,None,None],options[:,None,None,:],np.array(measure([]),np.int32))
    return np.concatenate((prefix,grid.reshape(-1,25)))
