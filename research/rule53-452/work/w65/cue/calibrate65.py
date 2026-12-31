"""Fold-fitted reliability calibration for decisions made after rule53."""
if __package__ and __package__.startswith('spanver'):
    from . import widen65 as wid,cues65 as feat
else:
    from width import widen65 as wid
    from cuefit import cues65 as feat
dual=wid.dual
ev=dual.ev
BASE=(-2,0,0.,2.,0)
PRIOR=(-1,0,0.,2.,0)
LEADER=(0.,.48,0,.60,0)
LOWS=(0.,.20,.26,.32,.38)
HIGHS=(.34,.39,.44,.49,.54,.60)
def menu():
    return [BASE,PRIOR]+[(s,v,lo,hi,t)for s in range(3) for v in range(6)for lo in LOWS for hi in HIGHS for t in range(8)]
class Calibrated(dual.Paired):
    def __init__(self,raw,a,d,fast):
        weights,scales=fast
        super().__init__(raw,a,d,weights)
        if self.stop:return
        self.cueinput=feat.vector(a,d,state=self.pipe.score(),fast=self.features[0])
        first,second=feat.channels(self.cueinput,scales)
        self.scales=(first,second,tuple(.5*(l+r) for l,r in zip(first,second,strict=True)))
        self.utility=tuple(self.grades(cue) for cue in self.scales)
    def grades(self,cue):
        q,h,f,l=cue
        u=self.pipe.score().wu(self.a)
        v=self.v[3];p=self.p
        return (.65*q+.35*v,.50*q+.30*v+.20*f,.40*q+.40*p+.20*u,.50*q+.20*h+.30*v,
                q,.35*q+.20*p+.20*f+.25*v)
    def choice(self,s,t):
        q,h,f,l=self.scales[s]
        if t==6 and not(h>=.65*q and h>=.25):return 1 if f>=.30 else 0
        if t==7 and l>h and self.best[2]>=.18:return 3
        return 2 if (self.w>=.6,h>=.35,h>=.45,(h+f)/2>=.4,(h+f+self.w)/3>=.35,h>=.55*q and h>=.25,
                     h>=.65*q and h>=.25,h>=.4)[t] else 0
    def locate_cue(self,method):
        if method==3:
            a,b,v=self.best
            if self.pred:return [dict(dual.gate.core.rule44.top_risk_span(self.pred),start=a,end=b)]
            return [ev.span(a,b,self.v[3],ev.predict_type(self.a[a:b+1],.2))]
        return wid.region(self,('whole' if method==2 else method))
    def use(self,x):
        s,v,lo,hi,t=x
        if s==-2:return dual.rule.transform(self.raw,self.a,self.d)
        if s==-1:return wid.output(self,LEADER)
        if self.stop:return self.pred
        score=self.utility[s][v]
        if self.pred:
            if score<lo:return []
        elif not self.can or score<hi:return []
        return self.locate_cue(self.choice(s,t))
def restore(raw,a,d,param,*,fast):
    if param[0]==-2:return dual.rule.transform(raw,a,d)
    if param[0]==-1:return wid.restore(raw,a,d,LEADER,fast=fast[0])
    return Calibrated(raw,a,d,fast).use(param)
def grid(raw,a,d,measure,*,fast):
    import numpy as np
    st=Calibrated(raw,a,d,fast)
    ref=measure(st.use(BASE));prior=measure(st.use(PRIOR))
    b=np.empty((3,6,len(LOWS),len(HIGHS),8,25),np.int32)
    if st.stop:b[:]=prior
    elif not st.pred and not st.can:b[:]=measure([])
    else:
        b[:]=measure([])
        choices=np.array([measure(st.locate_cue(i)) for i in range(4)],np.int32)
        for s,grades in enumerate(st.utility):
            valid=choices[[st.choice(s,t)for t in range(8)]]
            for v,score in enumerate(grades):
                if st.pred:b[s,v,np.array(LOWS)<=score]=valid
                else:b[s,v,:,np.array(HIGHS)<=score]=valid
    return np.concatenate((np.array([ref,prior],np.int32),b.reshape(-1,25)))
