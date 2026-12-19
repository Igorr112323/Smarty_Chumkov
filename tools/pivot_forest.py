"""Fold-isolated independent rejection model. Save plain arrays rather than a pickle."""
import json,gzip,numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from tools.pivot_prepare import cache,store,rows,read,OUT
from spanver.pivot_veto import forest,KEYS,vec
def main():
    ds=rows();features=cache('features')
    labeled=[]
    for r in ds:
        s=r['spans'];n=len(r['model_output'])
        labeled.append([int(bool(s)),int(any(2*(x['end']-x['start']+1)>=n for x in s))])
    Y=np.array(labeled,int);X=np.array([vec(x,KEYS) for x,y in features])
    models=[]
    for k,ids in enumerate([z['train'] for z in read(OUT/'22-split.json')]+[list(range(551))]):
        f=ExtraTreesClassifier(n_estimators=128,max_depth=7,min_samples_leaf=6,bootstrap=True,
               max_features=.20,random_state=2203,n_jobs=1).fit(X[ids],Y[ids])
        trees=[]
        for est in f.estimators_:
            t=est.tree_
            trees.append([[int(t.feature[j]),float(t.threshold[j]),int(t.children_left[j]),int(t.children_right[j])]
                          if t.children_left[j]>=0 else [float(b[1]/b.sum()) for b in t.value[j]] for j in range(t.node_count)])
        models.append(trees)
        v=np.asarray([forest(x,trees)[:2] for x in X])
        ref=np.column_stack([p[:,1] for p in f.predict_proba(X)])
        assert np.max(abs(v-ref))<1e-7
        print(k,flush=True)
    for tag in ('c','v','t'):
        store('forest-'+tag,[forest(X[i],models[k]) for k,i,p in cache(tag)])
    with gzip.GzipFile('tools/pivot_forest.json.gz','wb',mtime=0) as f:
        f.write(json.dumps(models[-1],separators=(',',':')).encode())
if __name__=='__main__':main()
