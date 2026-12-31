"""Adjust a single accepted interval, never the answer decision."""
if __package__ and __package__.startswith('spanver'):
    from . import confirm65 as prev,borders65 as geom
else:
    from review import confirm65 as prev
    from ridge import borders65 as geom
adv=prev.adv
CORE=(0,1,.16,2.,0)
PARENT=(prev.BASE,prev.PRIOR,prev.PAIRED,prev.KNOWN,CORE)
FIRST=tuple((j,0,0,0.,0)for j in range(-5,0))
BASE,PRIOR,PAIRED,KNOWN,CHECKED=FIRST
MARGINS=(0.,.015,.03,.05,.08,.12,.18,.25)
def menu():
    return list(FIRST)+[(i,j,k,t,v)for i in range(3)for j in range(7)for k in range(5)for t in MARGINS for v in range(4)]
def indicators(st,model):
    if __package__ and __package__.startswith('spanver'):
        from . import xgp64 as rt
    else:
        from xgpcore import xgp64 as rt
    params=model() if callable(model)else model
    blocks,op,records=rt.z.prep64(st.d,st.a)
    pair,event=blocks[0]
    sample=rt.xm.sample64(st.a,pair,event,params)
    g,_,_,on,allowed,_=rt.z.observed(sample,pair[0]['coords'],op,params)
    control=rt.z.localize(sample,records[0],params,on)
    if not allowed or len(blocks)!=1 or control!=adv.coords(st.short):raise ValueError('non-identical input')
    spans,x=geom.describe(st.a,control[0],g,st.scores,st.pipe.score(),records[0],params,rt.z.xx)
    return spans,geom.infer(x,params['ridge65'])
def effects(row):
    j,f,c=row
    return (j,j+.1*f,j+.25*f,j+.5*f,j+.25*c,j+.25*f+.15*c,j+.5*f+.25*c)
def eligible(p,q,whole):
    a=geom.length(p);b=geom.length(q)
    return (True,3*geom.common(p,q)>=a+b,a<=b,a>=b,p[0]==q[0] or p[1]==q[1] or p==whole)
class Evidence(prev.Evidence):
    def __init__(self,raw,a,d,fast):
        super().__init__(raw,a,d,fast)
        self.chosen=prev.Evidence.use(self,CORE)
        self.may=False
        if not self.live or len(self.chosen)!=1:return
        pos=adv.coords(self.chosen)[0]
        whole=(0,len(a)-1)
        if pos!=whole and pos!=adv.coords(self.short)[0]:return
        spans,results=indicators(self,fast[1])
        if len(spans)<2:return
        self.may=True
        self.options=tuple(self.chosen if s==pos else [self.piece(*s)]for s in spans)
        self.current=spans.index(pos)
        self.feasible=tuple(tuple(i for i,mask in enumerate(col)if mask)for col in
                         zip(*(eligible(p,pos,whole)for p in spans),strict=True))
        self.regime=(True,pos==whole,pos!=whole,self.ns>=3)
        mean=tuple(tuple((u+v)/2 for u,v in zip(x,y,strict=True))for x,y in zip(*results,strict=True))
        self.values=tuple(tuple(zip(*(effects(z)for z in head),strict=True))for head in (*results,mean))
        self.mem={}
    def leading(self,i,j,k):
        key=(i,j,k)
        if key not in self.mem:
            u=self.values[i][j]
            m=max(self.feasible[k],key=u.__getitem__)
            self.mem[key]=(self.options[m],u[m]-u[self.current])
        return self.mem[key]
    def use(self,param):
        i,j,k,t,v=param
        if i<0:return prev.Evidence.use(self,PARENT[i+5])
        if not self.may or not self.regime[v]:return self.chosen
        answer,gain=self.leading(i,j,k)
        return answer if gain>t else self.chosen
def restore(raw,a,d,param,*,fast):
    if param[0]<0:return prev.restore(raw,a,d,PARENT[param[0]+5],fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in FIRST],np.int32)
    out=np.empty((3,7,5,len(MARGINS),4,25),np.int32)
    if not st.may:out[:]=prefix[4]
    else:
        data=[st.leading(i,j,k)for i in range(3)for j in range(7)for k in range(5)]
        gains=np.array([g for _,g in data])[:,None,None]
        replace=(gains>np.array(MARGINS)[None,:,None])&np.array(st.regime)[None,None,:]
        counts=np.array([measure(v)for v,_ in data],np.int32)
        out[:]=np.where(replace[:,:,:,None],counts[:,None,None,:],prefix[4]).reshape(out.shape)
    if not np.all(out[...,16:20]==prefix[4,16:20]):raise ValueError('answer changed')
    return np.concatenate((prefix,out.reshape(-1,25)))
