"""Extend rule53's decisions while retaining its upstream selector and merge convention."""
from . import frame65 as frame
if __package__ and __package__.startswith('spanver'):
    from . import tight65 as sup
else:
    from support import tight65 as sup
core=sup.core
MAIN=((.18,.4,2),(.14,.3,0),(.22,.3,0))
POLICY=('keep','full','wide','topic','trust','strong','local','pivot')
RISK=(0.,.35,.4,.45)
REPAIR=((0.,0),)+tuple((t,s) for t in (.22,.28,.34,.40,.50,.60) for s in range(7))
BASE=(-1,0.,'keep',0.,0)
DEFAULT=(1,0.,'keep',0.,0)
def menu():
    return [BASE,DEFAULT]+[(p,r,q,t,c) for p in range(3) for r in RISK for q in POLICY for t,c in REPAIR]
def restore(raw,a,d,param):
    if param[0]<0:return core.rule53.transform(raw,a,d)
    state=Bridge(raw,a,d)
    return state.output(param)
class Bridge:
    def __init__(self,raw,a,d):
        self.raw=raw;self.a=a;self.d=d
        self.first=frame.distinct(raw,a,d)
        self._score=None;self.baseline={};self.summary=None;self.checks={}
        self._guarded=not raw and bool(frame.ev.NOTICE.search(a) and not frame.ev.TURN.search(a))
    def score(self):
        if self._score is None:self._score=sup.Support(self.a,self.d)
        return self._score
    def peak(self):
        if self.summary is None:
            st=self.score()
            ranks=[(st.wu(text),-l,r) for l,r,text in st.sentences]
            top,nl,r=max(ranks) if ranks else (0.,0,0)
            self.summary=(top,-nl,r,sum(x[0] for x in ranks)/max(1,len(ranks)),len(ranks))
        return self.summary
    def base(self,p):
        if p not in self.baseline:
            v,s,t=MAIN[p]
            result=sup.transform(self.raw,self.a,self.d,(1,v,s,.82,.70,t,'off'),state=self.score() if self.raw else None)
            self.baseline[p]=result
        return self.baseline[p]
    def new_name(self):
        terms={x[0].casefold() for x in frame.TOKEN.finditer(self.d)}
        return any(t[0][0].isupper() and t[0].casefold() not in terms
                   for _,_,s in frame.ev.claims(self.a) for t in list(frame.TOKEN.finditer(s))[1:])
    def missed(self,t,c):
        if not t or self._guarded:return []
        st=self.score()
        if st.wu(self.a)<t:return []
        if c in self.checks:return self.checks[c]
        if c==0:match=True
        elif c==1:match=1<=len(st.sentences)<=2
        elif c==2:match=len(self.a)<=320
        elif c==3:match=len(self.a)>=100
        elif c==4:match=len(st.sentences)>=2
        elif c==5:match=st.absent(self.a,1) or self.new_name()
        elif c==6:match=self.peak()[0]>=.70
        else:raise ValueError('unsupported recovery')
        val=[]
        if match:
            span=core.rule43b.add_side_span(self.a)
            if span:
                if c==5:span['type']='number' if st.absent(self.a,1) else 'entity'
                val=[span]
        self.checks[c]=val
        return val
    def output(self,param):
        p,r,policy,t,c=param
        if p<0:return core.rule53.transform(self.raw,self.a,self.d)
        if self.first is not None:return self.first
        spans=self.base(p)
        if not self.raw:return spans or self.missed(t,c)
        if not spans:return spans
        n=len(self.a)
        length=sum(s['end']-s['start']+1 for s in spans)
        risk=max(float(h['risk']) for h in self.raw)
        wu=self.score().wu(self.a)
        if 2*length>=n and risk<r and wu<.8:return []
        if len(spans)==1 and length==n or policy=='keep':return spans
        if policy=='wide' and length*2<n or policy=='topic' and wu<.55:return spans
        if policy in ('trust','strong') and risk<.55 and (policy=='trust' or wu<.7):return []
        if policy in ('local','pivot'):
            peak,l,h,mean,count=self.peak()
            if not count:return spans
            if policy=='local' or (peak>=.70 and peak-mean>.30):
                return [dict(core.rule44.top_risk_span(spans),start=l,end=h)]
            if peak-mean>.30 or wu<.50:return spans
        return [core.rule44.whole_span_from_product(spans,self.a)]
def grid(raw,a,d,measure):
    import numpy as np
    st=Bridge(raw,a,d)
    v=np.empty((3,4,8,43,25),np.int32)
    ref=measure(st.output(BASE))
    initial=measure(st.output(DEFAULT))
    if st.first is not None:v[:]=initial
    elif raw:
        for i in range(3):
            for j,r in enumerate(RISK):
                for k,p in enumerate(POLICY):v[i,j,k]=measure(st.output((i,r,p,0.,0)))
    else:
        for i in range(3):v[i]=np.array([measure(st.output((i,0.,'keep',t,c)))for t,c in REPAIR],np.int32)
    return np.concatenate([np.array([ref,initial],np.int32),v.reshape(-1,25)])
