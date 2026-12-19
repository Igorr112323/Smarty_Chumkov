"""Learn answer state and relative location jointly with grouped probability mass.
Validation only. Each model's inputs for fitting and normalization are restricted to A.
"""
import json
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from spanver.compact_claims import span
from spanver.v7_inputs import nested_graph
from spanver.claim_policy import overlap
from tools.expert_study import prepare,views,overall_inputs,tune,choose,check,summarize

def targets(rows,bundle):
    x,_,b,owner=bundle
    # Four possible states: clean, completeness, other broad, local.
    state=np.zeros((len(rows),4))
    loc=np.zeros(len(x))
    for i,r in enumerate(rows):
        if not r['spans']:
            state[i,0]=1.
            continue
        js=np.flatnonzero(owner==i)
        for g in r['spans']:
            lr=g['start'],g['end']
            weight=1./len(r['spans'])
            if 2*(lr[1]-lr[0]+1)>=len(r['model_output']):
                kind=1 if g.get('type_src','') in ('Partial','Missing','Oversight') else 2
                state[i,kind]+=weight
            else:
                state[i,3]+=weight
                quality=np.array([overlap(b[j],lr) for j in js])
                mass=np.where(quality>=.5,quality**4,0.)
                if mass.sum():
                    loc[js]+=weight*mass/mass.sum()
    return state,loc

class Network(nn.Module):
    def __init__(self,g,h):
        super().__init__()
        def core(n):
            return nn.Sequential(nn.Dropout(.17),nn.Linear(n,32),nn.SiLU(),nn.Dropout(.3))
        self.shared=core(g)
        self.part=core(h)
        self.states=nn.Linear(64,4)
        self.position=nn.Linear(64,1)
        self.binary=nn.Linear(32,1)
    def forward(self,g,x,owner):
        h=self.shared(g)
        p=self.part(x)
        pooled=h.new_zeros(h.shape).index_reduce_(0,owner,p,'amax',include_self=False)
        u=self.states(torch.cat([h,pooled],1))
        l=self.position(torch.cat([p,p*h[owner]],1)).squeeze(1)
        return u,l,self.binary(p).squeeze(1)

def tensor(x):
    return torch.as_tensor(x,dtype=torch.float32)

def fit(A,indices,X,bundle,labels,seeds=range(6)):
    x,y,b,owner=bundle
    s,l=labels
    def subset(indices):
        idx=np.flatnonzero(np.isin(owner,indices))
        lookup={i:k for k,i in enumerate(indices)}
        return idx,torch.tensor([lookup[i] for i in owner[idx]],dtype=torch.long)
    def normalize(x,train):
        vals=x[train]
        return tensor(np.clip((x-vals.mean(0))/np.maximum(1.e-5,vals.std(0)),-4.,4.))
    J,own=subset(A)
    K,oo=subset(indices)
    G,U=normalize(X,A),normalize(x,J)
    g,t,st,lt,yt=G[A],U[J],tensor(s[A]),tensor(l[J]),tensor(y[J])
    result=[]
    for seed in seeds:
        torch.manual_seed(440+seed)
        m=Network(g.shape[1],t.shape[1])
        optim=torch.optim.AdamW(m.parameters(),lr=.007,weight_decay=.06)
        for epoch in range(36):
            optim.zero_grad(set_to_none=True)
            u,w,r=m(g,t,own)
            total=g.new_zeros(len(g)).index_add_(0,own,torch.exp(w))
            logweight=w-torch.log(total[own].clamp(min=1.e-9))
            part=-(lt*logweight).sum()/lt.sum().clamp(min=1.)
            act=F.cross_entropy(u,st)
            token=F.binary_cross_entropy_with_logits(r,yt,pos_weight=tensor(5.))
            loss=act+.32*part+.5*token
            loss.backward()
            optim.step()
        m.eval()
        with torch.no_grad():
            u,w,r=m(G[indices],U[K],oo)
            w=torch.exp(w.clamp(-25.,25.))
            mass=w.new_zeros(len(indices)).index_add_(0,oo,w)
            result.append((u.softmax(1).numpy(),(w/mass[oo]).numpy(),r.sigmoid().numpy()))
    states,loc,hit=[np.asarray(z).mean(0) for z in zip(*result)]
    output={}
    for j,i in enumerate(indices):
        pos=np.flatnonzero(owner[K]==i)
        output[i]=states[j].tolist(),[(b[K[p]],float(loc[p]),float(hit[p])) for p in pos]
    return output

def propose(answer,d,data,approach):
    if d['direct'] is not None:
        return [(s,1.) for s in d['direct']]
    states,parts=data
    clean,miss,other,short=states
    whole=miss+other
    broad=(0,len(answer)-1)
    if approach in ('mix','guard'):
        whole=.55*whole+.30*d['p'][2]+.15*d['q']
        short=.65*short+.35*d['p'][1]
    scored=[]
    for (l,r),p,w in parts:
        value=short*sum(q for lr,q,_ in parts if overlap((l,r),lr)>=.5)
        value+=.15*w
        scored.append((min(1.,value),l,r))
    best=max(scored,default=(0.,0,0))
    if approach=='guard':
        if d['base'] and (best[0]<=whole+.08 or best[0]<.28):
            return [(s,.65*d['q']+.35*(1.-clean)) for s in d['base']]
        if best[0]<.26:
            return []
    if approach=='kinds':
        whole=max(miss,other)+.4*min(miss,other)
    if best[0]>whole:
        w,l,r=best
        return [(span(l,r,w),w)]
    return [(span(*broad,whole),whole)]

def main():
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    labels=targets(rows,bundle)
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        c,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in c+v]
        data=fit(a,ids,X,bundle,labels)
        records={}
        for mode in ('joint','kinds','mix','guard'):
            pr=[propose(rows[i]['model_output'],d,data[i],mode) for i,d in zip(ids,c+v)]
            for cap in (.27,.30):
                cut=tune(rows,ids[:len(c)],pr[:len(c)],cap)
                report=check(rows[551:],[choose(s,cut) for s in pr[len(c):]])
                records[mode+'-'+str(cap)]=dict(cut=cut,result=report)
        log.append(records)
        print(k,flush=True)
    s=summarize(log)
    print(s,flush=True)
    Path('out/decision-joint.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')

if __name__=='__main__':
    main()
