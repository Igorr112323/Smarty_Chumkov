"""Training fragment copied verbatim from XGJ. Import only after initializing local modules."""
import collections,math
from flow64 import digest,contribution,np
from fit_xz import disjoint
import observe as observer
from xgncore import xgj64 as rt

from scipy.optimize import minimize
def precalc(g,prep):
    result=[]
    for entry,(blocks,op) in zip(g,prep,strict=True):
        assert len(blocks)==1
        b,words=blocks[0][0]
        grams=rt.source_codes(entry['document_text'])
        coverage=list(entry['spans'])
        buckets=collections.defaultdict(list);unknown=[]
        for (l,r),word,signal in zip(b['coords'],words,b['lm'],strict=True):
            if signal[5]:continue
            y=int(any(t['start']<=l<=t['end'] or t['start']<=r<=t['end'] for t in coverage))
            unknown.append(y)
            for k in set(rt.codes(word[0])):buckets[k].append(y)
        values={k:rt.avg(t) for k,t in buckets.items()}
        result.append((grams,values,rt.avg(unknown) if unknown else None))
    return result

def frequencies(keyset,groups,observations):
    by=collections.defaultdict(list)
    for i in keyset:by[groups[i]].append(i)
    docs=collections.Counter()
    presence=collections.Counter()
    gold=collections.Counter()
    overall=[]
    for indices in by.values():
        unique=set();summary=collections.defaultdict(list);baseline=[]
        for i in indices:
            keys,values,ratio=observations[i]
            unique.update(keys)
            for k,v in values.items():summary[k].append(v)
            if ratio is not None:baseline.append(ratio)
        if baseline:overall.append(rt.avg(baseline))
        docs.update(unique)
        for k,seq in summary.items():
            presence[k]+=1;gold[k]+=rt.avg(seq)
    M=len(by);r=rt.avg(overall)
    first=[];second=[]
    for k in range(rt.BINS):
        den=presence[k]
        first.append(round(31*min(1.,-math.log((docs[k]+1.)/(M+1.))/5.)))
        second.append(round(64*(gold[k]-den*r)/(den+8.)) if den>=5 else 0)
    assert all(0<=x<=31 for x in first) and all(-64<=x<=64 for x in second)
    assert all(presence[k]>=5 or not v for k,v in enumerate(second))
    tables=(first,second)
    return tables,dict(inside=digest(keyset),n=len(keyset),components=M,present=len(docs),
         observed=len(presence),scored=sum(h>=5 for h in presence.values()),r=r,
         lexical=len(overall),table=digest(tables),nonzero=sum(bool(x) for x in second))

def logistic(x,y,w,base):
    from scipy.special import expit
    def objective(h):
        logit=base+x@h
        v=w@(np.logaddexp(logit,0.)-y*logit)+rt.REG*.5*(h@h)
        grad=x.T@(w*(expit(logit)-y))+rt.REG*h
        return float(v),grad
    start=np.zeros(x.shape[1])
    h=minimize(objective,start,jac=True,method='L-BFGS-B',options=dict(maxiter=400,ftol=1.e-12,gtol=1.e-7,maxls=40))
    loss,grad=objective(h.x)
    assert np.isfinite(h.x).all() and h.success and np.max(abs(grad))<.002 and loss<=objective(start)[0]+1.e-10
    return h.x,dict(iterations=int(h.nit),maxgrad=float(np.max(abs(grad))),loss=loss,before=objective(start)[0])

def train_heads(rows):
    g,y,n,w,z=zip(*rows,strict=True)
    q=np.asarray(g,dtype=float)
    n=np.asarray(n,dtype=float)
    w=np.asarray(w,dtype=float)
    total=w.sum()
    assert abs(round(total)-total)<1.e-8
    ys=np.asarray(y,dtype=float)
    assert ys.shape==(len(rows),3) and np.max(ys)<=1. and np.min(ys)>=0.
    assert np.all(ys[:,2]<=ys[:,0])
    heads=[];evidence=[]
    for axis,width in enumerate([16,16,32]):
        x=np.asarray([p[axis] for p in z],dtype=float)
        assert x.shape==(len(rows),width)
        m=np.average(x,axis=0,weights=w)
        scale=1./np.maximum(40.96,np.sqrt(np.average((x-m)**2,axis=0,weights=w)))
        design=np.clip((x-m)*scale,-3,3)
        qs=np.rint(1048576.*scale).astype(np.int64).tolist()
        qm=np.rint(m).astype(np.int64).tolist()
        packed=[];proof=[]
        compact=np.clip((x-np.asarray(qm))*np.asarray(qs)/1048576.,-3,3)
        for j in range(3):
            wt=w*np.clip(np.sqrt(n/40.),.6,1.75) if j==1 else w
            wt=wt*(total/wt.sum())
            base=np.clip(9.*(q-.70)-(1. if j==2 else .55),-3,3)
            coeff,obs=logistic(design,ys[:,j],wt,base)
            small=np.rint(4096.*coeff).astype(np.int64)
            obs['round_logit_max']=float(np.max(abs(design@coeff-compact@small/4096.)))
            packed.append(small.tolist())
            proof.append(obs)
        head=(qm,qs,packed)
        for a,(e,t,j) in zip(x.tolist(),compact@np.asarray(packed).T/4096.,strict=True):
            correct=np.clip(np.array([e,.5*(e+t),.5*(e+j),(e+t+j)/3.,min(0.,(e+t+j)/3.)])/9.,-.16,.16)
            assert np.max(abs(correct-np.array(rt.estimate(a,head))))<1e-11
        heads.append(head);evidence.append(proof)
    return heads,evidence

OBS=None
class Capture:
    def __init__(self,idx,part,g,weights,ids,keys):
        self.idx=idx;self.g=g;self.weights=weights;self.seen=set()
        self.parts=part;self.tables={};self.rows=[];self.log=[]
        for k in sorted({part[i] for i in idx}):
            inside=[i for i in idx if part[i]!=k]
            outside=[i for i in idx if part[i]==k]
            disjoint(inside,outside,ids,keys)
            self.tables[k],evidence=frequencies(inside,ids,OBS)
            self.log.append(dict(evidence,excluded=digest(outside),k=k,overlap=0))
        self.tables_full,self.audit=frequencies(idx,ids,OBS)
    def __call__(self,i,sample,pair,rec,model,op):
        assert i in self.idx and i not in self.seen
        self.seen.add(i)
        row=self.g[i]
        g,w,off,on,possible,ae=rt.z.observed(sample,pair[0]['coords'],op,model)
        main=rt.z.localize(sample,rec,model,on)
        a=contribution(row,rt.xm.sem_apply(main,op))
        n=sum(a[12:16]);assert n==len(pair[1])
        y=(int(bool(row['spans'])),float(a[12]+a[14])/n,int(a[8]>0))
        features,values=rt.inputs(sample,pair,self.tables[self.parts[i]],g)
        self.rows.append((g,y,int(n),self.weights[i],features))
    def learn(self):
        assert sorted(self.idx)==sorted(self.seen) and len(self.idx)==len(self.rows)
        heads,report=train_heads(self.rows)
        return dict(tables=self.tables_full,letters=heads),dict(source=observer.equivalent(),
             parts=self.log,rows=len(self.rows),features=digest(self.rows),training=report,tables=self.audit)
