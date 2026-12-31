"""An existing style score checked only between clear positive and clear negative rule53 decisions."""
if __package__ and __package__.startswith('spanver'):
    from . import widen65 as wid
else:
    from width import widen65 as wid
ev=wid.ev
dual=wid.dual
BASE=(-2,0.,2.,0)
PRIOR=(-1,0.,2.,0)
LEAD=(0.,.48,0,.60,0)
LOW=(0.,.20,.25,.30,.35,.40,.45)
HIGH=(.32,.36,.40,.44,.48,.52,.56,.60,2.)
def menu():
    return [BASE,PRIOR]+[(i,lo,hi,k)for i in range(4)for lo in LOW for hi in HIGH for k in range(8)]
def group(a,d,st=None):
    from spanver.fresh_ranker import Context
    from spanver.module import lexical_session
    with lexical_session():
        state=st or dual.gate.sup.Support(a,d)
        u=state.wu(a)
        nums=dual.gate.core.rule43b.numbers(d)
        scored=[dual.gate.core.rule47.sentence_score(state.score,d,t,nums) for _,_,t in state.sentences]
        base,_=ev.shape(a,d)
        whole=Context(a,d).vector(a,0,len(a)-1)[0]
        return list(base)+list(whole)+[u,len(scored),max(scored,default=0)],ev.style(a)
def style(a,d,st,coeff):
    from spanver.local_ranker import logistic
    vec,words=group(a,d,st)
    vec.extend(float(t in words) for t in coeff['vocab'])
    assert len(vec)==len(coeff['params']['w'])
    return logistic(vec,coeff['params'],len(vec))
class Evidence(dual.Paired):
    def __init__(self,raw,a,d,fast):
        fitted,coeff=fast
        super().__init__(raw,a,d,fitted)
        self.control=wid.output(self,LEAD)
        if self.stop:return
        u=self.v[3]
        if self.control and u>=.70 or not self.control and u<.10:
            self.stop=True
            return
        t=style(a,d,self.pipe.score(),coeff)
        self.signal=(.50*u+.50*t,.30*u+.70*t,.70*u+.30*t,.40*self.p+.20*self.m+.40*t)
        w=self.w;m=self.m
        self.ranges=[('whole' if condition else 0) for condition in (w>=.6,w>=.45,m>=.45,(t+w)/2>=.5,(t+m+w)/3>=.45,
                       t>=.65 and w>=.30,t>=.75 or w>=.60)]
        self.ranges.append(1 if t>=.60 and m>=.30 else self.ranges[0])
    def use(self,param):
        i,lo,hi,k=param
        if i==-2:return dual.rule.transform(self.raw,self.a,self.d)
        if i==-1 or self.stop:return self.control
        if self.control:
            if self.signal[i]<lo:return []
        elif not self.can or self.signal[i]<hi:return []
        return wid.region(self,self.ranges[k])
def restore(raw,a,d,param,*,fast):
    if param[0]==-2:return dual.rule.transform(raw,a,d)
    if param[0]==-1:return wid.restore(raw,a,d,LEAD,fast=fast[0])
    return Evidence(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast):
    import numpy as np
    st=Evidence(raw,a,d,fast)
    baseline=measure(st.use(BASE));prior=measure(st.control)
    v=np.empty((4,len(LOW),len(HIGH),8,25),np.int32)
    if st.stop:v[:]=prior
    elif not st.control and not st.can:v[:]=measure([])
    else:
        v[:]=measure([])
        entries={s:measure(wid.region(st,s)) for s in set(st.ranges)}
        strength=np.array([entries[s]for s in st.ranges],np.int32)
        for i,g in enumerate(st.signal):
            if st.control:v[i,np.array(LOW)<=g]=strength
            else:v[i,:,np.array(HIGH)<=g]=strength
    return np.concatenate((np.array([baseline,prior],np.int32),v.reshape(-1,25)))
