"""Extend an isolated high-risk segment to include relevant adjacent sentences."""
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
ALPHA=(0.,.4,.6,.8,1.,1.2)
GAP=(0.,.015,.03,.05,.08,.12)
def menu():
    return list(FIRST)+[(i,j,g,b,t)for i in range(4)for j in range(2)for g in range(3)for b in ALPHA for t in GAP]
def scores(h):
    j,f,c=h
    return (j,j+.25*f,j+.25*c,j+.5*f+.25*c)
def advantages(heads,source,index):
    left,right=[tuple(s-t for s,t in zip(scores(h[index]),scores(h[source]),strict=True))for h in heads]
    return tuple((min(a,b),.5*(a+b))for a,b in zip(left,right,strict=True))
def new_support(span,origin,rows,n):
    x,y=span
    if x>origin[0] or y<origin[1] or span==origin:return None
    outside=[];inside=[]
    for a,b,u in rows:
        if b<origin[0] or a>origin[1]:
            if a<=y and x<=b:outside.append(u)
        else:inside.append(u)
    if not outside or not inside:return None
    return (True,len(outside)==1,x==0 or y==n-1),min(outside),sum(inside)/len(inside)
class Evidence(fixbound.Evidence):
    def __init__(self,raw,a,d,fast):
        super().__init__(raw,a,d,fast)
        self.keep65=fixbound.Evidence.use(self,SCOPE)
        self.expand65=[];self.cache65={}
        coords=fixbound.adv.coords
        if not self.may or self.ns<2 or coords(self.keep65)!=coords(self.chosen) or coords(self.chosen)!=coords(self.short):return
        old,=coords(self.chosen)
        if old==(0,len(a)-1):return
        view=self.pipe.score()
        rows=[(x,y,view.wu(t))for x,y,t in view.sentences if x<=y and t.strip()]
        for j,entry in enumerate(self.options):
            span,=coords(entry)
            gate=new_support(span,old,rows,len(a))
            if gate is None:continue
            segment=dict(entry[0])
            for k in ('risk','confidence'):
                if k in self.keep65[0]:segment[k]=self.keep65[0][k]
            self.expand65.append((*gate,advantages(self.rows65,self.current,j),[segment]))
    def rank65(self,i,j,g,b):
        key=i,j,g,b
        if key not in self.cache65:
            best=(-10.,self.keep65)
            for gate,u,v,grades,reply in self.expand65:
                value=grades[i][j]
                if gate[g] and u>=b*v and value>best[0]:best=value,reply
            self.cache65[key]=best
        return self.cache65[key]
    def use(self,param):
        i,j,g,b,t=param
        if i<0:return fixbound.Evidence.use(self,PARENT[i+7])
        if not self.expand65:return self.keep65
        gain,reply=self.rank65(i,j,g,b)
        return reply if gain>t else self.keep65
def restore(raw,a,d,param,*,fast):
    if param[0]<0:return fixbound.restore(raw,a,d,PARENT[param[0]+7],fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in FIRST],np.int32)
    out=np.empty((4,2,3,len(ALPHA),len(GAP),25),np.int32)
    if not st.expand65:out[:]=prefix[-1]
    else:
        allopts=[st.rank65(i,j,g,b)for i in range(4)for j in range(2)for g in range(3)for b in ALPHA]
        scores=np.array([x for x,y in allopts])[:,None]
        values=np.array([measure(y)for x,y in allopts],np.int32)
        out[:]=np.where((scores>np.array(GAP))[:,:,None],values[:,None,:],prefix[-1]).reshape(out.shape)
    if not np.all(out[...,16:20]==prefix[-1,16:20]):raise ValueError('unexpected change of answer')
    return np.concatenate((prefix,out.reshape(-1,25)))
