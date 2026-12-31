"""Use the pre-existing answer forest to verify extent and alert confidence."""
if __package__ and __package__.startswith('spanver'):
    from . import style65 as sty,answer65 as forest
else:
    from style import style65 as sty
    from afit import answer65 as forest
wid=sty.wid
dual=wid.dual
ev=wid.ev
group=sty.group
BASE=(-2,0.,2.,0,0)
PRIOR=(-1,0.,2.,0,0)
STYLE=(3,0.,.56,0)
LOW=(0.,.22,.26,.30,.34,.38,.42,.46,.50)
HIGH=(.36,.40,.44,.48,.52,.56,.60,2.)
def menu():
    return [BASE,PRIOR]+[(i,x,y,j,k)for i in range(5)for x in LOW for y in HIGH for j in range(12)for k in range(3)]
class Evidence(dual.Paired):
    def __init__(self,raw,a,d,fast):
        fitted,coeff,model=fast
        super().__init__(raw,a,d,fitted)
        self.control=wid.output(self,sty.LEAD)
        if self.stop:return
        v=self.v[3]
        if not self.control and (v<.1 or not self.can):
            self.stop=True
            return
        vec,words=group(a,d,self.pipe.score())
        if not self.control:
            from spanver.local_ranker import logistic
            inp=vec+[float(t in words) for t in coeff['vocab']]
            t=logistic(inp,coeff['params'],len(inp))
            if .40*self.p+.20*self.m+.40*t>=.56:
                self.control=wid.region(self,'whole' if self.w>=.6 else 0)
        x,y,z=forest.estimate(model,vec)
        self.risk=(x,y,z)
        r=max((row['risk'] for row in raw),default=0.)
        self.signal=(x,.5*x+.5*self.p,.5*x+.5*v,.5*x+.25*self.p+.25*r,.6*x+.2*y+.2*r)
        self.wide=(False,y>=.40,y>=.50,y>=.60,z>=.35,z>=.45,z>=.55,z>=.65,z>=.75*x,
                   (y+self.m)/2>=.40,(y+self.m)/2>=.50,(z+self.w)/2>=.40)
        self.prefer_unit=z<.5*x and y<.40 and self.best[2]>=.18
    def region(self,k):
        if k=='whole':return wid.region(self,'whole')
        L=wid.region(self,'whole' if self.w>=.6 else 0)
        if not k or not self.prefer_unit:return L
        i,j,_=self.best
        if k==2:
            spans=[s for s in ev.claims(self.a) if i<=s[1] and s[0]<=j]
            if spans:i,j=min(i,spans[0][0]),max(j,spans[-1][1])
        out=dict(L[0],start=i,end=j)
        if not self.pred:out['type']=ev.predict_type(self.a[i:j+1],.2)
        return [out]
    def use(self,param):
        i,x,y,j,k=param
        if i==-2:return dual.rule.transform(self.raw,self.a,self.d)
        if i==-1 or self.stop:return self.control
        if self.signal[i]<(x if self.control else y):return []
        return self.region('whole' if self.wide[j] else k)
def restore(raw,a,d,param,*,fast):
    if param[0]==-2:return dual.rule.transform(raw,a,d)
    if param[0]==-1:return sty.restore(raw,a,d,STYLE,fast=fast[:2])
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast):
    import numpy as np
    st=Evidence(raw,a,d,fast)
    basement=measure(st.use(BASE));old=measure(st.control)
    v=np.empty((5,len(LOW),len(HIGH),12,3,25),np.int32)
    if st.stop:v[:]=old
    else:
        v[:]=measure([])
        can=np.array([measure(st.region(k)) for k in range(3)],np.int32)
        whole=np.array(measure(st.region('whole')),np.int32)
        table=np.where(np.asarray(st.wide)[:,None,None],whole,can)
        for i,x in enumerate(st.signal):
            if st.control:v[i,np.array(LOW)<=x]=table
            else:v[i,:,np.array(HIGH)<=x]=table
    return np.concatenate((np.array([basement,old],np.int32),v.reshape(-1,25)))
