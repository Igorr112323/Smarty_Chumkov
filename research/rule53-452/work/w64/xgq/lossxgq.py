"""XGQ cross-fitted word, edge, class and action regressions."""
import numpy as np
from flow64 import digest,contribution
from lossxgn import utility

def solve(rt,rows,lam):
    if not rows:return None,None
    xx,yy,ww=zip(*rows,strict=True)
    x=np.asarray(xx,dtype=np.float64);y=np.asarray(yy,dtype=np.float64);w=np.asarray(ww,dtype=np.float64)
    assert y.ndim==x.ndim==2 and np.min(w)>0. and len(x)==len(w)==len(y)
    assert np.all(x[:,0]==4096.)
    mu=np.average(x,axis=0,weights=w);mu[0]=0.
    std=np.sqrt(np.average((x-mu)**2,axis=0,weights=w));std[0]=4096.
    scale=1./np.maximum(std,4096*.08)
    v=np.clip((x-mu)*scale,-3.,3.)
    normal=(v.T*w)@v+lam*np.eye(x.shape[1])
    values=np.linalg.solve(normal,(v.T*w)@y)
    pred=v@values
    residue=(v.T*w)@(pred-y)+lam*values
    before=float(np.sum(w@(y*y)))
    after=float(np.sum(w@((pred-y)**2))+lam*np.sum(values*values))
    err=float(np.max(abs(residue)))
    assert np.all(np.isfinite(values)) and err<1.e-7 and after<=before+1.e-8
    head=(mu.tolist(),scale.tolist(),values.T.tolist())
    error=float(np.max(abs(pred-np.asarray([rt.linear(u,head) for u in xx]))))
    assert error<5.1e-11
    return head,dict(n=len(w),d=x.shape[1],out=y.shape[1],mass=float(w.sum()),lambda2=lam,
                     before=before,loss=after,gradient=err,scalar_error=error,coeff=digest(head),examples=digest(rows))

def classes(row,coords):
    refs=row['spans']
    answer=row['model_output'];a=len(answer)-len(answer.lstrip());b=len(answer.rstrip())-1
    if not refs:return 0,None
    if any(2*(min(b,z['end'])-max(a,z['start'])+1)>=b-a+1 for z in refs):return -1,None
    tags=[any(y>=z['start'] and x<=z['end'] for z in refs) for x,y in coords]
    ends=[l!=r for l,r in zip([False]+tags,tags+[False],strict=True)]
    return 1,(tags,ends)

def equalize(rows):
    mass=[sum(v[2] for v in rows if v[1]==(label,)) for label in (-1.,1.)]
    if min(mass)<=0:return []
    return [(x,y,w*sum(mass)/(2.*mass[int(y[0]>0)])) for x,y,w in rows]

class Capture:
    def __init__(self,rt,idx,part,g,weights,groups,keys,marks):
        self.rt=rt;self.part=part;self.idx=idx;self.allowed=set(idx);self.g=g
        self.groups=groups;self.keys=keys;self.weights=weights;self.marks=marks
        self.static={};self.obs={};self.true={}
    def __call__(self,i,sample,pair,rec,model,op):
        rt=self.rt
        assert i in self.allowed and i not in self.static and not set(model)&{'xz','letters','witness','partial'}
        g,w,_,on,_,_=rt.z.observed(sample,pair[0]['coords'],op,model)
        h=rt.z.localize(sample,rec,model,on)
        f=rt.fields(self.g[i]['model_output'],pair,rec,self.marks[i][0][0])
        self.static[i]=f
        self.true[i]=classes(self.g[i],rec[0])
        self.obs[i]=rt.observe(sample,rec,op,g,w,h,f)
    def verify(self,inside,outside):
        assert set(inside)<=self.allowed and set(outside)<=self.allowed and not set(inside)&set(outside)
        assert not {self.groups[i] for i in inside}&{self.groups[i] for i in outside}
        assert not {k for i in inside for k in self.keys[i]}&{k for i in outside for k in self.keys[i]}
    def fit_pair(self,subset):
        rt=self.rt
        inputs=[[],[]];used=[0,0];yes=[0,0];mass=[0.,0.];n=0
        for i in subset:
            cls,labels=self.true[i]
            if cls!=1:continue
            n+=1
            for k,tags in enumerate(labels):
                entries=self.static[i][k]
                assert len(tags)==len(entries)
                pos=sum(tags);neg=len(tags)-pos
                if not min(pos,neg):continue
                for label,x in zip(tags,entries,strict=True):
                    inputs[k].append((x,(1.,) if label else (-1.,),self.weights[i]/(2.*(pos if label else neg))))
                used[k]+=1;yes[k]+=pos;mass[k]+=self.weights[i]
        heads=[];proof=[]
        for k,part in enumerate(inputs):
            assert abs(sum(t[2] for t in part)-mass[k])<1.e-7
            assert abs(sum(t[2]*t[1][0] for t in part))<1.e-7
            head,log=solve(rt,part,rt.RIDGE[0])
            heads.append(head);proof.append(log)
        return tuple(heads),dict(indices=digest(subset),n=len(subset),components=len({self.groups[i] for i in subset}),
                 local=n,used=used,excluded=[n-u for u in used],positive=yes,parameters=proof)
    def committee(self,idx,excluded):
        self.verify(idx,excluded)
        groups=sorted({self.groups[i] for i in idx})
        order={g:q%3 for q,g in enumerate(groups)}
        heads=[];checks=[]
        for k in (-1,0,1,2):
            take=[i for i in idx if order[self.groups[i]]!=k]
            skip=[i for i in idx if order[self.groups[i]]==k]
            self.verify(take,excluded+skip)
            h,note=self.fit_pair(take)
            heads.append(h);checks.append(dict(note,removed=digest(skip),skipped=len(skip),jackknife=k))
        assert sum(t['skipped'] for t in checks)==len(idx)
        return tuple(heads),dict(inside=digest(idx),excluded=digest(excluded),sizes=[len(idx),len(excluded)],
                     assigned=digest(list(order.items())),committee=checks,parameters=digest(heads),intersections=0)
    def learn(self):
        rt=self.rt
        assert set(self.static)==set(self.true)==set(self.obs)==self.allowed
        inner=[];seen=set()
        tasks=[[] for _ in rt.SHAPES]
        evidence=[]
        for block in sorted({self.part[i] for i in self.idx}):
            subset=[i for i in self.idx if self.part[i]!=block]
            excluded=[i for i in self.idx if self.part[i]==block]
            committee,proof=self.committee(subset,excluded)
            inner.append(dict(proof,part=block))
            for i in excluded:
                assert i not in seen;seen.add(i)
                obs=self.obs[i];options=rt.design(obs,committee)
                evidence.append((i,options))
                if obs is None:continue
                h=obs[-1]
                hu=utility(contribution(self.g[i],h)) if h else 0.
                for key,entry in enumerate(options):
                    if entry is None:continue
                    span,k,x=entry
                    aj=utility(contribution(self.g[i],span))
                    tasks[key].append((x,self.true[i][0],(aj,hu),self.weights[i],k))
        assert seen==self.allowed
        checks=[];heads=[]
        for rows in tasks:
            labeled=equalize([(x,(float(role),),w) for x,role,_,w,_ in rows if role])
            utilities=[(x,u,w) for x,_,u,w,_ in rows]
            rolehead,classification=solve(rt,labeled,rt.RIDGE[1])
            actionhead,actions=solve(rt,utilities,rt.RIDGE[2])
            heads.append((rolehead,actionhead) if rolehead is not None and actionhead is not None else None)
            counts=[[sum(r[1]==kind and r[-1]==v for r in rows) for v in range(4)] for kind in (-1,0,1)]
            checks.append(dict(n=len(rows),groups=counts,role=classification,action=actions,enabled=heads[-1] is not None))
        full,proof=self.committee(self.idx,[])
        out=(full,tuple(heads))
        return out,dict(blocks=inner,full=proof,fit=digest(out),observations=digest(evidence),
            eligible=sum(q is not None for q in self.obs.values()),seen=len(seen),policies=checks,
            classes=[sum(self.true[i][0]==r for i in self.idx) for r in (-1,0,1)])
