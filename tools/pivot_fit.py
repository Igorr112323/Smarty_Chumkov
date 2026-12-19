"""Fit localized error and global coverage separately on A, plus independent hard facts."""
import numpy as np,json,gzip
from tools.pivot_prepare import rows,cache,read,OUT,store
from spanver.pivot_score import vec,score
from spanver.claim_policy import overlap

COMMON=['bind','phrase','lm']
CONFIG={
    'shape':['shape'],'binding':['bind'],'phrase':['phrase'],'surprise':['lm'],'semantic':['nli'],
    'language':COMMON,'all':COMMON+['shape','nli'],
    'extra':COMMON+['shape','nli'],'numbers':COMMON+['shape','nli'],'identity':COMMON+['shape','nli']}
def fit(X,y,w):
    X=np.asarray(X,float);y=np.asarray(y,float);w=np.asarray(w,float)
    mu=np.average(X,axis=0,weights=w)
    sd=np.maximum(.15,np.sqrt(np.average((X-mu)**2,axis=0,weights=w)))
    Z=np.column_stack([np.ones(len(X)),np.clip((X-mu)/sd,-4.,4.)])
    coef=np.zeros(Z.shape[1])
    coef[0]=np.log((w@y+.5)/(w@(1-y)+.5))
    penalty=np.eye(len(coef))*65.
    penalty[0,0]=.15
    for _ in range(9):
        prob=1./(1.+np.exp(-np.clip(Z@coef,-25,25)))
        H=(Z.T*(prob*(1-prob)*w))@Z+penalty
        update=np.linalg.solve(H,Z.T@(w*(prob-y))+penalty@coef)
        coef-=update
        if abs(update).max()<1e-7:break
    return [coef[0],mu.tolist(),sd.tolist(),coef[1:].tolist()]
def build(ids,samples,features,hard,tag):
    keys=CONFIG[tag]
    local=[g for g in keys if g not in ('shape','nli')] or ['nli']
    W=[];y=[];u=[];S=[];t=[];w=[]
    for i in ids:
        r=samples[i]
        refs=[(s['start'],s['end']) for s in r['spans']]
        n=len(r['model_output'])
        f,parts=features[i]
        W.append(vec(f,keys))
        y.append(int(bool(refs)))
        u.append(int(any(h-l+1>=.5*n for l,h in refs)))
        for l,h,x in parts:
            S.append(vec(x,local))
            pos=any(overlap((l,h),g)>=.5 for g in refs)
            t.append(int(pos));w.append((1.45 if pos else .85)/max(1.,len(parts)**.45))
    for x,b,kind in hard:
        if tag=='extra' or (tag=='numbers' and kind!='entity') or (tag=='identity' and kind=='entity'):
            S.append(vec(x,local));t.append(b);w.append(.095)
    return dict(keys=keys,local=local,any=fit(W,y,np.ones(len(y))),broad=fit(W,u,np.ones(len(u))),claim=fit(S,t,w))
def main():
    features=cache('features');data=rows();hard=cache('hard')
    splits=read(OUT/'22-split.json')
    paths=[cache(tag) for tag in ('c','v','t')]
    for k,r in enumerate(splits):
        assert not (set(r['train'])&set(r['t']+r['c']))
    all_scores={}
    release={}
    for name in CONFIG:
        models=[build(r['train'],data,features,hard,name) for r in splits]
        release[name]=build(list(range(551)),data,features,hard,name)
        for label,instances in zip(('c','v','t'),paths):
            all_scores.setdefault(label,{})[name]=[score(p,*features[i],models[k]) for k,i,p in instances]
        print(name,flush=True)
    for tag,items in all_scores.items():
        store('scores-'+tag,items)
    with gzip.GzipFile('tools/pivot_heads.json.gz','wb',mtime=0) as f:
        f.write(json.dumps(release,separators=(',',':'),allow_nan=False).encode())
if __name__=='__main__':main()
