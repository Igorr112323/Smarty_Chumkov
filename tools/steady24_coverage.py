from spanver.steady24_coverage import topics,target,evaluate
from tools.steady24_fit import logistic,rows,read,OUT,store
import numpy as np,json,gzip
from sklearn.ensemble import ExtraTreesRegressor
def fit(X,Y):
    lr=logistic(X,Y,np.ones(len(Y)),320.)
    ensemble=ExtraTreesRegressor(n_estimators=128,random_state=240112,max_depth=9,min_samples_leaf=6,max_features=.18,n_jobs=1)
    ensemble.fit(X,Y)
    trees=[]
    for member in ensemble.estimators_:
        t=member.tree_
        trees.append([[int(t.feature[j]),float(t.threshold[j]),int(t.children_left[j]),int(t.children_right[j])]
           if t.children_left[j]>=0 else t.value[j,:,0].tolist() for j in range(t.node_count)])
    return dict(linear=lr,trees=trees)
def main():
    data=rows()
    X=np.stack([topics(r['model_output'],r['document_text']) for r in data])
    Y=np.array([target(r) for r in data[:551]],float);pred={}
    for k,block in enumerate(read(OUT/'22-split.json')+[None]):
        ids=block['train']+block['c'] if block else list(range(551))
        if block:assert not set(ids)&set(block['t'])
        model=fit(X[ids],Y[ids]);print(k,len(ids),flush=True)
        if not block:
            with gzip.GzipFile('tools/steady24_coverage.json.gz','wb',mtime=0) as f:
                f.write(json.dumps(model,separators=(',',':')).encode())
        else:
            for i in block['t']+list(range(551,701)):pred[str((k,i))]=evaluate(X[i],model)
    store('24-coverage',pred)
if __name__=='__main__':main()
