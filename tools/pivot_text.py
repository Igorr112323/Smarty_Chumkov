import gzip,json
from tools.pivot_prepare import store,read,OUT,rows,cache
from spanver.pivot_frame import DIM,encoded,scores
from sklearn.linear_model import LogisticRegression
from scipy.sparse import csr_matrix
import numpy as np

def main():
    data=rows();xx=[];yy=[];ff=[]
    vectors=[encoded(x['model_output'],x['document_text']) for x in data]
    for i,row in enumerate(vectors):
        for j,v in row.items():
            xx.append(i);yy.append(j);ff.append(v)
    X=csr_matrix((ff,(xx,yy)),shape=(len(data),DIM))
    labels=[]
    for row in data:
        refs=row['spans']
        long=any(2*(r['end']-r['start']+1)>=len(row['model_output']) for r in refs)
        labels.append([bool(refs),long,bool(refs) and not long])
    Y=np.asarray(labels,int)
    folds=[r['train'] for r in read(OUT/'22-split.json')]+[list(range(551))]
    heads=[];est=[]
    for k,ids in enumerate(folds):
        part=[];pred=[]
        for j in range(3):
            clf=LogisticRegression(solver='liblinear',C=1.5,max_iter=250,random_state=22,tol=1e-6)
            clf.fit(X[ids],Y[ids,j])
            part.append([float(clf.intercept_[0]),clf.coef_[0].tolist()])
            pred.append(clf.predict_proba(X)[:,1])
        matrix=np.array([scores(t,part) for t in vectors])
        assert np.max(np.abs(matrix-np.stack(pred,axis=1)))<1e-9
        heads.append(part);est.append(matrix)
        print(k,len(ids),flush=True)
    for tag in ('c','v','t'):
        store('style-'+tag,[est[k][i].tolist() for k,i,p in cache(tag)])
    with gzip.GzipFile('tools/pivot_style.json.gz','wb',mtime=0) as f:
        f.write(json.dumps(heads[-1],separators=(',',':')).encode())
if __name__=='__main__':main()
