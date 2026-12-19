"""Target IoU and normalized character overlap jointly. A-only fitting, fold indexed scoring."""
from tools.pivot_prepare import cache,store,rows,read,OUT
from spanver.pivot_target import grid,vector,predict_features,overlap
from sklearn.ensemble import ExtraTreesRegressor
import gzip,json,numpy as np
def main(rotated=False):
    with gzip.open('tools/pivot_lm.json.gz','rt',encoding='utf8') as f:lm=json.load(f)
    samples=rows();features=cache('features');split=read(OUT/'22-split.json')
    x=[];idx=[];w=[];bounds=[]
    for i,r in enumerate(samples):
        a=r['model_output']
        chunk=list(vector(a,r['document_text'],features[i][1],lm))
        ids=[]
        for lr,t in chunk:
            ids.append(len(x));x.append(t);idx.append((i,lr))
            w.append(1/max(len(chunk),1)**.7)
        bounds.append(ids)
    X=np.asarray(x,dtype=np.float32);w=np.asarray(w)
    print(X.shape,flush=True)
    scores={}
    for k,ids in enumerate([s['train'] for s in split] + ([] if rotated else [list(range(551))])):
        sel=[];Y=[]
        for i in ids:
            a=samples[i]['model_output']
            g=[(s['start'],s['end']) for s in samples[i]['spans']]
            for j in bounds[i]:
                l,h=idx[j][1];sel.append(j)
                hit=any(overlap((l,h),v)>=.5 for v in g)
                mass=sum(max(0,min(h,v)-max(l,u)+1) for u,v in g)
                Y.append([float(hit),mass/len(a),mass/(h-l+1)])
        tree=ExtraTreesRegressor(n_estimators=96,min_samples_leaf=12,max_depth=10,
              max_features=.32,bootstrap=True,random_state=2204,n_jobs=2)
        tree.fit(X[sel],np.asarray(Y),sample_weight=w[sel])
        out=[]
        for f in tree.estimators_:
            t=f.tree_
            out.append([[int(t.feature[j]),float(t.threshold[j]),int(t.children_left[j]),int(t.children_right[j])]
                  if t.children_left[j]>=0 else t.value[j].reshape(-1).tolist() for j in range(t.node_count)])
        tree.n_jobs=1
        values=tree.predict(X)
        for j in range(0,len(X),25):
            assert np.allclose(values[j],np.mean([predict_features(X[j],a) for a in out],axis=0))
        print(k,len(sel),flush=True)
        if k==5:
            with gzip.GzipFile('tools/pivot_target.json.gz','wb',mtime=0) as f:
                f.write(json.dumps(out,separators=(',',':')).encode())
        else:
            for i in (split[k]['c'] if rotated else split[k]['t']+list(range(551,len(samples)))):
                scores[k,i]=[[idx[j][1],list(map(float,values[j]))] for j in bounds[i]]
    for tag in (('c',) if rotated else ('v','t')):
        store('target-'+tag,[scores[k,i] for k,i,p in cache(tag)])
if __name__=='__main__':main()
