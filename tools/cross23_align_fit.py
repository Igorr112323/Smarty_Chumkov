"""Train passage alignment without seeing the output fold, using optional counterfactuals."""
import gzip,json,numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from tools.cross23_meter import rows,cache,OUT,read,store
from tools.cross23_cond_fit import linear
from spanver.cross23_align import describe,predict
def fit(train,weight,records,labels):
    X=np.stack([records[i][0] for i in train])
    y=np.array([labels[i][0] for i in train])
    head=linear(X,np.stack([y!=0,y==2,y==1],axis=1),weight,.008)
    clf=ExtraTreesClassifier(n_estimators=90,max_depth=8,min_samples_leaf=5,max_features=.22,random_state=2351,n_jobs=1)
    clf.fit(X,y,sample_weight=weight)
    trees=[]
    for member in clf.estimators_:
        t=member.tree_
        trees.append([[int(t.feature[k]),float(t.threshold[k]),int(t.children_left[k]),int(t.children_right[k])]
                     if t.children_left[k]>=0 else list(t.value[k,0]/t.value[k,0].sum()) for k in range(t.node_count)])
    def pieces(local):
        parts=[];gold=[];weights=[]
        for i,w in zip(train,weight):
            if local and labels[i][0]!=1:continue
            v=records[i][1]
            parts.append(v)
            gold.append(labels[i][1])
            weights.extend([w*40/len(v)]*len(v))
        return linear(np.vstack(parts),np.concatenate(gold)[:,None],np.array(weights),.00075 if local else .0002)
    words=[pieces(True),pieces(False)]
    return dict(head=head,tree=trees,words=words)
def main():
    ds=rows()+cache('new23')
    records=[];labels=[];book={};splits=read(OUT/'22-split.json')
    for i,r in enumerate(ds):
        a=r['model_output']
        x,v,lr=describe(a,r['document_text'])
        records.append((x,v,lr))
        y=[(s['start'],s['end']) for s in r['spans']]
        cat=int(bool(y))+int(any(2*(h-l+1)>=len(a) for l,h in y))
        label=np.array([any(l<=.5*(a+b)<=h for l,h in y) for a,b in lr])
        labels.append((cat,label))
    print('profiles',len(records),flush=True)
    for name,aux in [('natural',[]),('augmented',list(range(701,len(ds))))]:
        estimates={}
        for k,b in enumerate(splits+[{}]):
            train=list(range(551)) if k==5 else b['train']+b['c']
            if k!=5:assert set(train).isdisjoint(b['t'])
            w=np.array([1.]*len(train)+[.047]*len(aux))
            model=fit(train+aux,w,records,labels)
            print(name,k,flush=True)
            if k==5:book[name]=model;continue
            for i in b['t']+list(range(551,701)):
                estimates[str((k,i))]=predict(records[i],model)
        store('align23-'+name,estimates)
    with gzip.GzipFile('tools/cross23_align.json.gz','wb',mtime=0) as f:f.write(json.dumps(book,separators=(',',':')).encode())
if __name__=='__main__':main()
