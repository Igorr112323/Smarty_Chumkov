"""Extra checks already computed by the neighbour-aware witness. No external input."""
import math
if __package__ and __package__.startswith('spanver'):
    from . import pair65 as old
else:
    from pair import pair65 as old
PARAM=(4,.4,5,.08,0)
def profiles(a,d,model):
    if __package__ and __package__.startswith('spanver'):
        from . import witness65 as w
    else:
        from gview import witness65 as w
    params=model() if callable(model) else model
    assert tuple(params['recipe'])==w.RECIPE
    rt=w.rt
    archive,op=rt.generate64(a,rt.prep64(d,a),params)
    def predict(recipe):
        x=rt.decide64(archive,op,recipe)
        return tuple((int(l),int(h))for l,h in x)
    result=predict(w.RECIPE)
    conf=None
    signals=()
    votes=()
    alt=()
    original=()
    if op[0] not in ('clear','add'):
        votes=tuple(predict((-1,i,0,0,0,0,0,0))for i in range(6))
        alt=(result,)*3
    if len(archive)==1:
        records,extra=archive[0]
        if extra and len(records[5])<=1:
            base,r,changes,other=extra
            def signal(row):
                eta=round((r if records[5] else -r)+rt.ALPHA[1]*row[0],10)
                return .5+.5*math.tanh(eta)
            signals=tuple(signal(t) for t in changes)
            assert len(signals)==6
            conf=signals[1]
            def apply(p):
                return tuple((int(l),int(h))for l,h in rt.xm.sem_apply(p,op))
            original=apply(base)
            if votes and result and rt.decide_one(archive[0],w.RECIPE)==base:
                alt=tuple(apply(p)for p in other)
                assert len(alt)==3
                assert alt[0]==predict(w.RECIPE[:-1]+(1,))
    return result,op[0],conf,votes,signals,alt,original
def coords(intervals):
    return tuple((t['start'],t['end'])for t in intervals)
def hit(x,y):
    return any(3*max(0,min(h,v)-max(l,u)+1)>=h-l+v-u+2 for l,h in x for u,v in y)
class Panel(old.Evidence):
    def __init__(self,raw,a,d,fast):
        fitted,model=fast
        old.dual.Paired.__init__(self,raw,a,d,fitted)
        self.P=old.wid.output(self,old.SEED)
        self.Q=self.P
        self.kind='stop'
        self.contact=None
        self.votes=()
        self.signals=()
        self.alt=()
        self.original=()
        self.operator=None
        if self.stop or not a.strip() or not d.strip():
            self.control=self.P
            return
        positions,op,self.contact,self.votes,self.signals,self.alt,self.original=profiles(a,d,model)
        self.u=self.pipe.score().wu(a)
        self.ns=len(self.pipe.score().sentences)
        self.r=max((s['risk'] for s in raw),default=0.)
        self.v3=self.v[3]
        self.risk=max(max((t['risk']for t in self.P),default=0.),self.v3,
                      .5 if self.contact is None else self.contact)
        self.Q=[self.piece(l,h)for l,h in positions]
        self.g=(self.u,self.v3,(self.u+self.v3)/2,.65*self.u+.35*self.r,(self.u+self.p)/2)
        self.operator=op
        if op not in ('clear','add'):
            self.kind=('both' if self.Q else 'left') if self.P else ('right' if self.Q else 'none')
        self.control=old.Evidence.use(self,PARAM)
        self.support=sum(map(bool,self.votes))
        self.aligned=sum(hit(x,coords(self.control))for x in self.votes)
        self.projects=sum(hit(x,coords(self.control))for x in self.alt)
    def project(self,intervals):
        return [self.piece(l,h)for l,h in intervals]
