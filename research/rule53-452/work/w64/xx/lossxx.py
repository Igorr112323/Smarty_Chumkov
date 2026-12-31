"""XX training only. No dataset loader. All selection sets passed explicitly."""
import collections,math,hashlib
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from flow64 import digest,v7
from common62 import data_keys

def solve(objective,width):
    x0=np.zeros(width)
    trial=.023*np.cos(.77*np.arange(width))
    df=objective(trial)[1]
    err=0.
    for k in (.11,.37,.98,1.57):
        direction=np.sin(k*(.63+np.arange(width)))
        fd=(objective(trial+1.e-6*direction)[0]-objective(trial-1.e-6*direction)[0])/2.e-6
        err=max(err,abs(fd-np.dot(df,direction)))
    assert err<.00002 and np.isfinite(df).all(),err
    fit=minimize(objective,x0,method='L-BFGS-B',jac=True,
        options={'maxiter':500,'maxls':50,'gtol':1.e-8,'ftol':1.e-14})
    assert fit.success and np.isfinite(fit.x).all() and fit.fun<=objective(x0)[0]+1e-9,fit.message
    return fit.x,dict(iterations=int(fit.nit),gradient_test=float(err),gradient=float(np.linalg.norm(fit.jac)),
        loss=float(fit.fun),initial=float(objective(x0)[0]))

def _difference(row,coords,features):
    target=[(s['start'],s['end']) for s in row['spans']]
    labels=np.array([any(x<=a<=y or x<=b<=y for x,y in target) for a,b in coords],dtype=bool)
    assert len(labels)==len(features)
    if labels.all() or not labels.any():return None
    x=np.asarray(features,float)
    positive=x[labels];negative=x[~labels]
    vectors=np.vstack((positive-negative.mean(0),positive.mean(0)-negative))
    weights=np.concatenate([np.full(len(a),.5/len(a)) for a in (positive,negative)])
    assert abs(weights.sum()-1.)<1.e-12
    return vectors,weights

def _packed(pairs):
    assert pairs
    x=np.vstack([row[0][0] for row in pairs])
    w=np.concatenate([item[1]*weight for item,weight in pairs])
    assert x.shape[0]==len(w) and np.isfinite(x).all() and np.isfinite(w).all() and min(w)>0
    return x,w

def _direct_rank(X,w,scale):
    x=X/scale
    def objective(v):
        z=x@v
        return (np.dot(w,np.logaddexp(0.,-z))+np.dot(v,v),x.T@(-w*expit(-z))+2.*v)
    u,log=solve(objective,x.shape[1])
    weights=(u/scale).tolist()
    error=np.max(np.abs(x@u-X@np.asarray(weights)))
    assert error<1.e-9
    log.update(max_error=float(error),parameters=len(u),coefficients=digest(weights),observations=len(w),mass=float(w.sum()))
    return weights,log

def pairwise(core,other):
    x,w=_packed(core)
    scale=np.maximum(.1,np.sqrt(np.average(x*x,axis=0,weights=w)))
    rank0,check0=_direct_rank(x,w,scale)
    if other:
        extra,z=_packed(other)
        z*=.75*w.sum()/z.sum()
        rank1,check1=_direct_rank(np.vstack((x,extra)),np.concatenate([w,z]),scale)
    else:rank1,check1=_direct_rank(x,w,scale)
    return (rank0,rank1),dict(core=len(core),aux=len(other),scale=digest(scale.tolist()),checks=[check0,check1])

def _targets(row,intervals):
    spans=[(s['start'],s['end']) for s in row['spans']]
    assert spans
    y=np.zeros(len(intervals))
    for a,b in spans:
        # Exact equality of rational IoUs, including ties.
        winners=[];num=-1;den=1
        for i,(_,_,l,h) in enumerate(intervals):
            hit=max(0,min(h,b)-max(a,l)+1)
            union=max(h,b)-min(l,a)+1
            if hit*den>num*union:winners=[];num=hit;den=union
            if hit*den==num*union:winners.append(i)
        assert winners and num>0
        y[winners]+=1./(len(winners)*len(spans))
    assert abs(y.sum()-1.)<1.e-10
    return y

def fit_interval(rt,examples):
    weights=np.array([sample[1] for sample in examples],float)
    count=np.array([len(q[0]) for q in examples])
    owner=np.repeat(np.arange(len(count)),count)
    starts=np.cumsum(count)-count
    w=np.repeat(weights/count,count)
    x=np.asarray([row for rows,_,_ in examples for row in rows],float)
    y=np.concatenate([v[2] for v in examples])
    assert np.max(np.abs(np.add.reduceat(y,starts)-1.))<1.e-10
    assert (np.add.reduceat(x[:,0],starts)==1.).all()
    base=(x[:,0]-1.)*np.log(np.maximum(1,count[owner]-1))
    mu=np.average(x,axis=0,weights=w)
    inv=1./np.maximum(.08,np.sqrt(np.average((x-mu)**2,axis=0,weights=w)))
    X=np.clip((x-mu)*inv,-3.,3.)
    heads=[];reports=[]
    for ridge in rt.RIDGE:
        def objective(v):
            z=base+X@v
            shift=np.maximum.reduceat(z,starts)
            e=np.exp(z-shift[owner])
            den=np.add.reduceat(e,starts)
            p=e/den[owner]
            loss=np.dot(weights,shift+np.log(den)-np.add.reduceat(y*z,starts))+.5*ridge*np.dot(v,v)
            grad=X.T@(weights[owner]*(p-y))+ridge*v
            return loss,grad
        beta,log=solve(objective,X.shape[1])
        head=(mu.tolist(),inv.tolist(),beta.tolist())
        direct=np.array([rt._dot(vec,head) for rows,_,_ in examples for vec in rows])
        err=float(np.max(np.abs(direct-X@beta)))
        assert err<1.e-9
        log.update(ridge=ridge,check=err,sha=digest(head))
        reports.append(log);heads.append(head)
    return heads,dict(rows=len(count),elements=len(X),p=X.shape[1],total_mass=float(weights.sum()),details=reports)

def raw(row):return hashlib.sha256(row['document_text'].encode('utf-8')).hexdigest()
class Admission:
    def __init__(self,rt,g,t,groups,keys,prep,weights):
        self.rt=rt;self.g=g;self.groups=groups;self.prep=prep;self.weights=weights
        self.aux=[r for r in t if r['source_dataset']=='rushallu_style_v26_regenerated']
        assert len(g)==551 and len(self.aux)==395 and len(groups)==533
        self.cached={}
        index={r['pair_id']:i for i,r in enumerate(g)}
        self.comp={j:k for k,ix in enumerate(groups) for j in ix}
        self.raws=[raw(r) for r in g]
        line=v7.lineage_index(g+self.aux)
        self.keys=[keys[i]|set(line[r['pair_id']]) for i,r in enumerate(g)]
        doc={}
        for i,h in enumerate(self.raws):
            assert doc.setdefault(h,self.comp[i])==self.comp[i]
        self.links=[]
        for r in self.aux:
            parent=index[r['source_pair']]
            donor=doc[r['donor_document_sha256']]
            assert raw(r)==self.raws[parent] and self.comp[parent]!=donor
            assert r['split']=='train' and len(r['spans'])==1
            k=data_keys(r)|set(line[r['pair_id']])
            assert 'raw:'+r['donor_document_sha256'] in k
            self.links.append((parent,self.comp[parent],donor,k))
    def summary(self,folds):
        return dict(core=len(self.g),components=len(self.groups),aux=len(self.aux),
                    donor_components=len({r[2] for r in self.links}),v19_used=0,
                    links=digest([(i,c,t) for i,c,t,_ in self.links]),schemes=folds,
                    verified_documents=True,source_train_only=True)
    def compatible(self,subset):
        selected=set(subset)
        outside=set(range(len(self.g)))-selected
        comps={self.comp[i] for i in selected}
        assert not comps&{self.comp[j] for j in outside}
        ban=set().union(*(self.keys[i] for i in outside))
        assert not ban & set().union(*(self.keys[i] for i in selected))
        docs={self.raws[i] for i in selected}
        keep=[]
        for j,(parent,src,donor,keys) in enumerate(self.links):
            if parent not in selected or self.aux[j]['donor_document_sha256'] not in docs:continue
            assert src in comps and donor in comps and not keys&ban
            keep.append(j)
        return keep
    def _diff(self,i,aux):
        label=(aux,i)
        if label not in self.cached:
            if not aux:
                row=self.g[i];record=self.prep[i][2][0]
                coords,features=record[:2]
            else:
                row=self.aux[i]
                a=row['model_output'];doc=self.rt.xm.clean_document(row['document_text'])
                assert len(a)<=4096 and len(doc)<=65536
                parts=list(self.rt.xm.lean.prepare(a,doc))
                assert len(parts)==1
                b,words=parts[0]
                coords=b['coords'];features=self.rt.contrasts(words,self.rt._support(doc))
            self.cached[label]=_difference(row,coords,features)
        return self.cached[label]
    def ranks(self,subset):
        allowed=self.compatible(subset)
        positives=[i for i in subset if self.g[i]['spans'] and self._diff(i,False) is not None]
        mixed=[j for j in allowed if self._diff(j,True) is not None]
        base=[(self._diff(i,False),self.weights[i]) for i in positives]
        sc=collections.Counter(self.links[i][1] for i in mixed)
        dc=collections.Counter(self.links[i][2] for i in mixed)
        aux=[(self._diff(i,True),1./math.sqrt(sc[self.links[i][1]]*dc[self.links[i][2]])) for i in mixed]
        ranks,log=pairwise(base,aux)
        log.update(ids=digest(subset),core_n=len(subset),allowed=len(allowed),kept=digest(allowed),mixed=digest(mixed),
                  n_donors=len(dc),n_parents=len(sc),intersection=0,v19_used=0)
        return ranks,log
    def train(self,subset,part):
        base=[[],[]];inner=[];observed=set()
        for k in sorted({part[i] for i in subset}):
            fit=[i for i in subset if part[i]!=k];excluded=[i for i in subset if part[i]==k]
            ranks,log=self.ranks(fit)
            assert not set(excluded)&observed
            observed.update(excluded)
            inner.append(dict(k=k,excluded=digest(excluded),excluded_n=len(excluded),rank=log))
            for i in excluded:
                row=self.g[i]
                if not row['spans']:continue
                record=self.prep[i][2][0]
                y=_targets(row,record[2])
                for a in (0,1):
                    x=self.rt.design(record,ranks[a])
                    base[a].append((x,self.weights[i],y))
        assert observed==set(subset)
        ranks,local=self.ranks(subset)
        data=[];logs=[]
        for rank,rows in zip(ranks,base,strict=True):
            heads,proof=fit_interval(self.rt,rows)
            data.append((rank,heads))
            logs.append(proof)
        return data,dict(inner=inner,ranks=local,interval=logs,models=digest(data))
