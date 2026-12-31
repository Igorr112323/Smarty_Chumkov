"""Keep original scope when there is inadequate support for shortening it."""
if __package__ and __package__.startswith('spanver'):
    from . import move65 as last
else:
    from shift import move65 as last
prev=last.prev
geom=last.geom
adv=last.adv
CONTROL=(0,4,2,.03,3)
FIRST=tuple((j,0,0.,0)for j in range(-6,0))
BASE,PRIOR,PAIRED,KNOWN,CHECKED,MOVED=FIRST
PARENT=last.FIRST+(CONTROL,)
MARGIN=(-1.,-.10,-.05,-.025,0.,.025,.05,.075,.10,.15)
CUT=((-1,0.),)+tuple((i,t)for i in range(6)for t in (.45,.50,.55,.60,.70,.80))
def menu():
    return list(FIRST)+[(i,k,t,s)for i in range(4)for k in range(6)for t in MARGIN for s in range(len(CUT))]
def vector(head,i):
    j,f,c=head[i]
    return (j,f,c,j+.25*c,j+.25*f,j+.2*f+.15*c)
def gains(head,before,after):
    return tuple(x-y for x,y in zip(vector(head,after),vector(head,before),strict=True))
class Evidence(last.Evidence):
    def geometry(self,raw,a,d,fast):
        prev.Evidence.__init__(self,raw,a,d,fast)
        self.chosen=prev.Evidence.use(self,last.CORE)
        self.may=False
        if not self.live or len(self.chosen)!=1:return
        pos=adv.coords(self.chosen)[0]
        whole=(0,len(a)-1)
        if pos!=whole and pos!=adv.coords(self.short)[0]:return
        spans,results=last.indicators(self,fast[1])
        if len(spans)<2:return
        self.may=True
        self.options=tuple(self.chosen if s==pos else [self.piece(*s)]for s in spans)
        self.current=spans.index(pos)
        self.feasible=tuple(tuple(i for i,mask in enumerate(col)if mask)for col in
                         zip(*(last.eligible(p,pos,whole)for p in spans),strict=True))
        self.regime=(True,pos==whole,pos!=whole,self.ns>=3)
        mean=tuple(tuple((u+v)/2 for u,v in zip(x,y,strict=True))for x,y in zip(*results,strict=True))
        self.values=tuple(tuple(zip(*(last.effects(z)for z in head),strict=True))for head in (*results,mean))
        self.mem={}
        self.rows65=results
    def __init__(self,raw,a,d,fast):
        self.geometry(raw,a,d,fast)
        self.shifted=last.Evidence.use(self,CONTROL)
        xy=adv.coords(self.chosen);uv=adv.coords(self.shifted)
        self.changed=xy!=uv
        if not self.changed:return
        if len(xy)!=1 or len(uv)!=1 or not self.may:raise ValueError('proposal')
        (x,),(y,)=xy,uv
        best=next(i for i,item in enumerate(self.options)if adv.coords(item)==uv)
        j,k=(gains(head,self.current,best) for head in self.rows65)
        both=tuple(zip(j,k,strict=True))
        self.support65=(k,tuple((u+v)/2 for u,v in both),tuple(min(u,v)for u,v in both),j)
        self.risk65=(self.w/max(.0001,self.p),self.m,self.pipe.peak()[0],self.heads[-1][2],
                     self.heads[-1][4],1.-geom.common(x,y)/geom.length(x))
    def permit(self,s):
        if s==0:return True
        i,t=CUT[s]
        return self.risk65[i]<t
    def use(self,param):
        i,j,t,s=param
        if i<0:return last.Evidence.use(self,PARENT[i+6])
        if not self.changed:return self.shifted
        if self.support65[i][j]>=t and self.permit(s):return self.shifted
        return self.chosen
def restore(raw,a,d,param,*,fast):
    if param[0]<0:return last.restore(raw,a,d,PARENT[param[0]+6],fast=fast)
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast,prepared=None):
    import numpy as np
    st=prepared or Evidence(raw,a,d,fast)
    prefix=np.array([measure(st.use(p))for p in FIRST],np.int32)
    if not np.array_equal(prefix[4,16:20],prefix[5,16:20]):raise ValueError('answer')
    out=np.empty((4,6,len(MARGIN),len(CUT),25),np.int32)
    if not st.changed:out[:]=prefix[5]
    else:
        first=np.array(st.support65)[:,:,None]>=np.array(MARGIN)
        second=np.array([st.permit(s)for s in range(len(CUT))])
        out[:]=np.where((first[:,:,:,None]&second)[:,:,:,:,None],prefix[5],prefix[4])
    return np.concatenate((prefix,out.reshape(-1,25)))
