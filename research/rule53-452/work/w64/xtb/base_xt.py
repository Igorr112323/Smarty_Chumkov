"""Verbatim approved XM and XP fit primitives, detached from previous experiment runners."""
from pathlib import Path
from types import SimpleNamespace
import math,collections
import numpy as np
from scipy.special import expit
from fitA63 import language
from common63 import digest
from xt_portable import xm64,xp64
rt=SimpleNamespace(sample64=xm64.sample64,_eval=xp64._eval)

def baseline(tr,g,prep):
    stream=[];by=[[],[]]
    for i in tr:
        gold=[(u['start'],u['end']) for u in g[i]['spans']]
        for (block,words),events in prep[i][0]:
            for line,(x,y) in zip(block['lm'],block['coords'],strict=True):
                stream.append(line)
                covered=int(any(l<=x<=h or l<=y<=h for l,h in gold))
                by[covered].append(line)
    theta,a=language(stream)
    neg,b=language(by[0]);pos,c=language(by[1])
    assert len(theta)==len(neg)==len(pos)==10
    result=dict(theta=theta,conditional=[neg,pos])
    return result,dict(theta=digest(theta),law=digest(result),estimation=[a,b,c])

def row_targets(g,ids,weights,part,prep,model):
    emitted=[]
    for i in ids:
        row=g[i]
        gold=[(u['start'],u['end']) for u in row['spans']]
        blocks,op=prep[i]
        for pair,events in blocks:
            block,words=pair
            sample=rt.sample64(row['model_output'],pair,events,model)
            state,r,x=sample
            l=state[0][0][2];h=state[0][-1][3]
            local=[(max(l,start),min(h,end)) for start,end in gold if end>=l and start<=h]
            wide=any(2*(v-u+1)>=h-l+1 for u,v in local)
            ntok=sum(any(a<=u<=b or a<=v<=b for a,b in gold) for u,v in block['coords'])
            emitted.append(dict(weight=weights[i]/len(blocks),part=part[i],r=r,x=x,
                            n=len(words),frac=ntok/len(words),minimum=l,maximum=h,gold=local,wide=wide))
    return emitted

PENALTY=3.;SEEDS=[64171,64173]
def features(a):
    data=np.sort(a,axis=0)
    # Interior empirical quantiles rounded to the lower support point.
    cuts=data[[(len(a)-1)*i//8 for i in range(1,8)]]
    tests=[(j,int(v)) for j,col in enumerate(cuts.T) for v in np.unique(col) if v<data[-1,j]]
    table=np.array([a[:,j]<=cut for j,cut in tests],float)
    assert tests==sorted(tests)
    return tests,table
def build(a,ids,base,wt,y,tests,mask,seed):
    rng=np.random.default_rng(seed)
    groups=np.unique(ids)
    assert len(groups)>15
    column=np.array([test[0] for test in tests])
    z=base.copy();n=len(z);forest=[];quality=[]
    for it in range(36):
        p=expit(z)
        use=np.isin(ids,rng.choice(groups,max(1,len(groups)*85//100),replace=False))
        g=wt*(y-p)*use
        h=wt*p*(1.-p)*use
        def quality_one(s,q):return s*s/(q+PENALTY)
        path=np.zeros(n,int);nodes=[]
        for level in (0,1):
            active=rng.choice(a.shape[1],max(1,a.shape[1]//3),replace=False)
            pool=np.flatnonzero(np.isin(column,active))
            if not len(pool):break
            candidates=mask[pool]
            allowed=np.ones(len(pool),bool)
            gain=np.zeros(len(pool))
            for leaf in range(1<<level):
                members=(path==leaf)&use
                matrix=np.column_stack((members,g*members,h*members))
                count,tot,den=matrix.sum(0)
                left,sums,curves=(candidates@matrix).T
                allowed&=(left>=6)&(count-left>=6)
                gain+=quality_one(sums,curves)+quality_one(tot-sums,den-curves)-quality_one(tot,den)
            gain[~allowed]=-np.inf
            best=np.argmax(gain)
            if gain[best]<=0.:break
            q=int(pool[best]);nodes.append(tests[q])
            path=path*2+(mask[q]==0)
        score=[]
        for i in range(1<<len(nodes)):
            m=path==i
            assert sum(m&use)>=6
            score.append(.18*max(-2.,min(2.,float(np.sum(g[m])/(np.sum(h[m])+PENALTY)))))
        forest.append((nodes,score))
        z+=np.array(score)[path]
        quality.append(float(wt@(np.logaddexp(0.,z)-y*z)))
    return forest,z,quality
def gradient(records,ids,name):
    kept=[i for i,t in enumerate(records) if name!='W' or t['gold']]
    rows=[records[i] for i in kept]
    components=np.asarray([ids[i] for i in kept])
    arr=np.asarray([t['x'] for t in rows],dtype=np.int64)
    y=np.asarray([(bool(r['gold']) if name=='E' else r['frac'] if name=='T' else r['wide']) for r in rows],float)
    base=np.clip(9.*(np.asarray([r['r'] for r in rows])-.70)-.55,-3.,3.)
    wt=np.array([r['weight'] for r in rows],float)
    constant=0.
    if name=='T':
        total=wt.sum()
        wt*=np.clip(np.sqrt(np.array([r['n'] for r in rows])/40.),.5,2.)
        wt*=total/wt.sum()
    if name=='W':
        freq=collections.Counter(components)
        wt=np.array([1./freq[i] for i in components],float)
        constant=math.log((1.+wt@y)/(1.+wt@(1.-y)))
        base[:]=constant
    tests,mask=features(arr)
    trees=[];preds=[];loss=[]
    for seed in SEEDS:
        branch,z,term=build(arr,components,base,wt,y,tests,mask,seed)
        trees.extend([(nodes,[x*.5 for x in score]) for nodes,score in branch])
        loss.append(term)
        preds.append(z-base+constant)
    model=constant,trees
    check=np.array([rt._eval(row['x'],model) for row in rows])
    assert np.max(np.abs(check-np.mean(preds,axis=0)))<1e-11
    assert np.isfinite(check).all()
    return model,dict(samples=len(rows),groups=len(set(components.tolist())),positive=float(wt@y),mass=float(wt.sum()),
       splits=len(tests),trees=len(trees),depths=dict(collections.Counter(len(t[0]) for t in trees)),
       initial=float(wt@(np.logaddexp(0.,base)-y*base)),loss=loss,predictions=digest(check.tolist()))

def verify_original(W):
    old_m=(W/'xm'/'fit_xm.py').read_text(encoding='utf8')
    old_p=(W/'xp'/'fitxp.py').read_text(encoding='utf8')
    code=Path(__file__).read_text(encoding='utf8')
    assert old_m[old_m.index('def baseline('):old_m.index('def fit(tr,')].strip() in code
    assert old_p[old_p.index('PENALTY=3.'):old_p.index('def train_xp(')].strip() in code
    assert (W/'xm'/'xm_loss.py').read_bytes()==(W/'xtb'/'xm_loss.py').read_bytes()
