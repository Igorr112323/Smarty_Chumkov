"""Reconcile whole-response evidence with the local selector in rule53."""
from . import dual65 as dual
ev=dual.ev
BASE=(-1.,2.,0,0.,0)
PRIOR=(-2.,2.,0,0.,0)
LEADER=(3,0.,.48,'policy')
LOW=(0.,.22,.28,.34,.40)
HIGH=(.42,.46,.48,.50,.54,.58,.64)
CUT=((.20,.25,.30,.35,.40,.45,.50,.60,.70),(.35,.40,.45,.50,.55,.60,.65,.70,.80))
def thresholds(j):return CUT[int(j not in (0,2))]
def grades(st):
    u=st.pipe.score().wu(st.a)
    p,w,m=st.p,st.w,st.m
    return w,w/p,m,(m+u)/2,.4*p+.4*m+.2*u,min(w/p,u)
def region(st,mode):
    if mode=='whole':return st.locate('entire',3)
    if mode==2 and st.pred:return st.pred
    first=st.locate('policy',3)
    if mode!=1:return first
    l,r=first[0]['start'],first[0]['end']
    hits=[x for x in ev.claims(st.a) if l<=x[1] and x[0]<=r]
    if not hits:return first
    i=min(l,hits[0][0]);j=max(r,hits[-1][1])
    span=dict(first[0],start=i,end=j)
    if not st.pred:span['type']=ev.predict_type(st.a[i:j+1],.2)
    return [span]
def output(st,param):
    low,high,j,x,k=param
    if low==-1:return st.output(dual.BASE)
    if low==-2:return st.output(LEADER)
    if st.stop:return st.pred
    if st.pred:
        if st.v[3]<low:return []
    elif not st.can or st.v[3]<high:return []
    return region(st,'whole' if grades(st)[j]>=x else k)
def restore(raw,a,d,param,*,fast):
    if param[0]==-1:return dual.rule.transform(raw,a,d)
    return output(dual.Paired(raw,a,d,fast),param)
