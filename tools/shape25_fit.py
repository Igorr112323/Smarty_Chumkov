"""Fit shape probability regressors inside each allowed training partition."""
from tools.steady24_fit import rows,read,read_features,OUT,store
from tools.pivot_prepare import dump
from tools.window_data import isolation
from spanver.shape25_surface import features,windows,kernel_input,predict,overlap
from sklearn.ensemble import ExtraTreesRegressor
import numpy as np
import gzip,json,re,sys
def target(r):
    a=r['model_output'];g=[(s['start'],s['end']) for s in r['spans']]
    coords=windows(a)
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    def covered(x,s):return s[0]<=x[0]<=s[1] or s[0]<=x[1]<=s[1]
    gold={t for t in words if any(covered(t,s) for s in g)}
    y=[float(bool(g)),len(gold)/max(1,len(words))]
    for x in coords:
        live={z for z in words if covered(z,x)}
        y.extend([float(any(overlap(x,s)>=.50 for s in g)),len(gold&live)/max(1,len(live))])
    return y
def fit(ds,F,ix):
    X=[v[ix] for v in F]
    Y=np.asarray([target(ds[i]) for i in ix])
    model=dict(scales=[[v.mean(0).tolist(),np.maximum(.035,v.std(0)).tolist()] for v in X])
    z=kernel_input(X,model);mu=Y.mean(0);K=z@z.T
    coef=z.T@np.linalg.solve(K+1.65*np.eye(len(K)),Y-mu)
    model.update(coef=coef.tolist(),mean=mu.tolist())
    trees=ExtraTreesRegressor(n_estimators=192,min_samples_leaf=5,max_depth=10,
                 max_features=.095,random_state=25001,n_jobs=1)
    trees.fit(np.concatenate(X[:3],axis=1),Y)
    model['forest']=[]
    for member in trees.estimators_:
        t=member.tree_
        model['forest'].append([[int(t.feature[j]),float(t.threshold[j]),int(t.children_left[j]),
             int(t.children_right[j])] if t.children_left[j]>=0 else t.value[j,:,0].tolist() for j in range(t.node_count)])
    return model
def main():
    data=rows();keys=list(map(set,isolation(data)))
    for key,r in zip(keys,data,strict=True):
        for block in re.split(r'(?m)^##\s*\d+\s*$',r['document_text']):
            s=' '.join(block.lower().split())
            if len(s)>24:key.add('content:'+s)
    forbidden=set().union(*keys[:551])
    extra=[i for i in range(551,len(data)) if not keys[i]&forbidden]
    F=[features(r['model_output'],r['document_text'],rec) for r,rec in
          zip(data,read_features('24-contrast.npz'),strict=True)]
    F=list(map(np.stack,zip(*F)))
    assert all(np.isfinite(q).all() for q in F)
    report=dict(extra=len(extra),excluded=150-len(extra),dimensions=[q.shape[1] for q in F],models=[])
    print('independent val',len(extra),report['dimensions'],flush=True)
    records={}
    for k,row in enumerate(read(OUT/'22-split.json')):
        allowed=row['train']+row['c'];test=row['t']
        assert set(allowed).isdisjoint(test) and sorted(allowed+test)==list(range(551))
        for tag,index,out in [('dev',allowed,range(551,701)),('outer',allowed+extra,test)]:
            blocked=set().union(*(keys[j] for j in out))
            assert all(not keys[i]&blocked for i in index)
            m=fit(data,F,index)
            for i in out:records[str((k,i))]=predict([z[i] for z in F],m)
            report['models'].append(dict(k=k,role=tag,n=len(index),targets=len(out)))
        print('fold',k,len(records),flush=True)
    assert len(records)==1301
    store('25-shape',records)
    model=fit(data,F,list(range(551))+extra)
    with gzip.GzipFile('tools/shape25_full.json.gz','wb',mtime=0) as f:
        f.write(json.dumps(model,separators=(',',':'),allow_nan=False).encode())
    dump(OUT/'25-data.json',report)
if __name__=='__main__':main()
