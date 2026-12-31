"""Use the fold's already-fitted fast head to confirm or recover rule53 decisions."""
if __package__ and __package__.startswith('spanver'):
    from . import gate65b as gate
else:
    from bridge import gate65b as gate
ev=gate.frame.ev
rule=gate.core.rule53
BASE=(-2,0.,2.,'keep')
PRIOR=(-1,0.,2.,'keep')
BRIDGE=(0,0.,'keep',.40,2)
LOW=(0.,.16,.20,.24,.28,.32,.36,.40)
HIGH=(.36,.42,.48,.54,.60,.70,2.)
POLICY=('keep','entire','short','ratio','mass','best','select','hull','policy','hybrid','contact')
def menu():
    return [BASE,PRIOR]+[(j,lo,hi,q) for j in range(5) for lo in LOW for hi in HIGH for q in POLICY]
def evidence(a,d):
    return ev.fast_features(a,d)
def skip(a,d):
    return len(a)>3500 or len(d)>24000 or ev.dense(a,d)
class Paired:
    def __init__(self,raw,a,d,fast,attach=True):
        self.raw=raw;self.a=a;self.d=d
        self.pipe=gate.Bridge(raw,a,d)
        self.pred=self.pipe.output(BRIDGE)
        self.stop=self.pipe.first is not None or skip(a,d)
        if not attach or self.stop:return
        if fast is None:raise ValueError('fold or full parameters required')
        self.features=evidence(a,d)
        self.scores=ev.fast_scores(self.features,fast)
        (self.p,self.w,self.m),self.items=self.scores
        self.best=max(self.items,key=lambda z:z[-1],default=(0,len(a)-1,0.))
        st=self.pipe.score()
        u=st.wu(a)
        self.can=u>=.14 and not (ev.NOTICE.search(a) and not ev.TURN.search(a))
        top=max(self.pipe.peak()[0],u)
        p,w,m=self.p,self.w,self.m
        r=max((x['risk'] for x in raw),default=0.)
        self.v=(.60*p+.20*w+.20*m,p,.55*p+.25*m+.20*u,.50*p+.25*w+.25*top,.60*p+.20*u+.20*r)
    def pick(self,q):
        n=len(self.a)
        l,r,v=self.best
        entire=(0,n-1)
        if q=='keep':return None
        if q=='entire':return entire
        if q=='short':return entire if n<=320 else None
        if q=='ratio':return entire if self.w>=.5*self.p else None
        if q=='mass':return entire if self.m>=.30 else None
        if q=='best':return (l,r) if self.w<.50*self.p and v>=.16 else entire
        if q=='select':return (l,r) if self.w<.65*self.p and v>=.20 else None
        if q=='hull':
            if self.w<.60*self.p and v>=.18:
                hits=[(b,e) for b,e,val in self.items if val>=.60*v]
                return hits[0][0],hits[-1][1]
            return entire
        if q in ('policy','hybrid'):
            if q=='hybrid' and self.w>=.5*self.p:return entire
            s=ev.decode(self.a,self.d,self.scores,0.,'adaptive' if q=='policy' else 'hybrid',True)[0]
            return s['start'],s['end']
        if q=='contact':
            if self.w>=.5*self.p:return entire
            if not self.pred:return l,r
            hits=[x for x in self.pred if l<=x['end'] and x['start']<=r]
            if not hits:return None
            return min([l]+[x['start'] for x in hits]),max([r]+[x['end'] for x in hits])
        raise ValueError('policy')
    def locate(self,q,j):
        span=self.pick(q)
        if span is None:
            if self.pred:return self.pred
            span=(0,len(self.a)-1)
        i,k=span
        if self.pred:
            rec=dict(gate.core.rule44.top_risk_span(self.pred),start=i,end=k)
        else:rec=ev.span(i,k,self.v[j],ev.predict_type(self.a[i:k+1],.2))
        return rule.merge_adjacent([rec],1,None)
    def output(self,x):
        j,lo,hi,q=x
        if j==-2:return rule.transform(self.raw,self.a,self.d)
        if j==-1 or self.stop:return self.pred
        if self.pred:
            if self.v[j]<lo:return []
        elif not self.can or self.v[j]<hi:return []
        return self.locate(q,j)
def restore(raw,a,d,param,*,fast):
    if param[0]==-2:return rule.transform(raw,a,d)
    if param[0]==-1:return gate.restore(raw,a,d,BRIDGE)
    return Paired(raw,a,d,fast).output(param)
def grid(raw,a,d,measure,*,fast):
    import numpy as np
    st=Paired(raw,a,d,fast)
    b=np.empty((5,len(LOW),len(HIGH),len(POLICY),25),np.int32)
    ref=measure(st.output(BASE));prior=measure(st.pred)
    if st.stop:b[:]=prior
    elif not st.pred and not st.can:b[:]=measure([])
    else:
        b[:]=measure([])
        for j,c in enumerate(st.v):
            good=np.array([measure(st.locate(q,j)) for q in POLICY],np.int32)
            if st.pred:b[j,np.array(LOW)<=c]=good
            else:b[j,:,np.array(HIGH)<=c]=good
    return np.concatenate([np.array([ref,prior],np.int32),b.reshape(-1,25)])
