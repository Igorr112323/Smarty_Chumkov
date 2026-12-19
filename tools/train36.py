"""Strict grouped clean-veto training and train-only hard negative mining."""
from tools.features36 import *
from spanver.support_windows import _HEADER
from tools.base35 import read,box
from tools.experiment35 import splitval
from sklearn.metrics import roc_auc_score
from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupKFold
from sklearn.metrics.pairwise import cosine_similarity
from scipy.sparse import hstack
from spanver.measurement import match
from time import perf_counter

def matrix(rows):
    # Store per-document n-grams only. Corpus-level statistics are fit within each split.
    def counts(t):
        norm=' '+re.sub(r'\s+',' ',_HEADER.sub('',t).casefold())+' '
        return Counter(norm[i:i+4]for i in range(len(norm)-3))
    return [(counts(x['document_text']),counts(x['model_output'])) for x in rows]

def language(pairs,train,used):
    # Background is built without answers. Leave one's own document out of its background.
    cnt=Counter()
    for i in train:cnt.update(pairs[i][0])
    total=sum(cnt.values())
    ans=[]
    for i in used:
        d,a=pairs[i]
        di=sum(d.values())
        own=int(i in train)
        weighted=[]
        for s,v in a.items():
            prob=(cnt.get(s,0)-own*d.get(s,0)+.25)/(total-own*di+.25*len(cnt))
            prior=-math.log(prob)
            after=-math.log(.55*prob+.45*d.get(s,0)/max(di,1))
            weighted.append([prior,after,prior-after,float(s in d),float(s not in cnt or cnt[s]<=own*d.get(s,0)),v])
        q=np.array(weighted or [[0]*6],dtype=float)
        feat=[*q.mean(axis=0),*q.std(axis=0),*np.quantile(q[:,:3],[.1,.5,.9],axis=0).ravel()]
        for z in (q[:,0]>10,q[:,0]>12,q[:,0]>14,q[:,0]>15):
            feat.extend([sum(z),np.mean(q[z,3]) if z.any() else 0.,sum(q[z,3])])
        ans.append(feat)
    return np.array(ans)

def fit(X,y,idx,dest,seed,w=None,nt=125):
    weights=w[idx] if w is not None else None
    extra=ExtraTreesRegressor(n_estimators=nt,random_state=seed,max_depth=8,min_samples_leaf=5,max_features=.28,n_jobs=1)
    rf=RandomForestRegressor(n_estimators=nt//2,random_state=seed+247,max_depth=8,min_samples_leaf=5,max_features=.28,n_jobs=1)
    return sum(coef*reg.fit(X[idx],y[idx],sample_weight=weights).predict(X[dest]) for coef,reg in ((.65,extra),(.35,rf)))

def diagnosis(rows,reference,g,features):
    p=read('out/series35/locked.json')['pooled-t']['outputs'][0]
    result={}
    for label in ['FP_clean','TP','FP_other','FN_only']:
        ids=[]
        for i,boxes in enumerate(p):
            kind=('FP_clean' if not reference[i] else 'TP' if match(boxes,reference[i]) else 'FP_other') if boxes else ('FN_only' if reference[i] else 'TN')
            if kind==label:ids.append(i)
        result[label]=dict(n=len(ids),**{k:float(np.mean(v[ids]))for k,v in features.items()})
        print(label,result[label],flush=True)
    dump(OUT/'profile.json',result)

def main():
    start=perf_counter()
    r,v,f,sets,study,sem=loadset()
    halves=splitval(r,v)
    rows=r+v
    gold=[[box(t) for t in x['spans']] for x in rows]
    base=np.load(CACHE/'signals.npz')
    x,n,key=base['support'],base['nli'],list(base['keys'])
    selected=['coverage','local','copied','g2','new_digits','new_names','number_weak','entity_weak','miss_top','free_run','support']
    fields={k:x[:,key.index(k)]for k in selected}
    fields['nli']=np.array([t[0][2]for t in sem])
    fields['length']=n[:,0]
    diagnosis(r,gold,x,fields)
    pairs=matrix(rows)
    print('ngrams',perf_counter()-start,flush=True)
    y=np.array([[float(bool(g)),float((0,len(x['model_output'])-1)in g),sum(b-a+1 for a,b in g)/len(x['model_output'])]
                for x,g in zip(rows,gold)])
    trainlen=len(r)
    val=np.arange(trainlen,len(rows))
    archive={}
    report={}
    for fold in range(5):
        idx=np.array([i for i,k in enumerate(f)if k not in {fold,(fold+1)%5}])
        dest=np.array([i for i in range(len(rows))if i not in idx])
        assert all(study[0][fold][i] is None for i in idx)
        split=np.array(f)[idx]
        seed=3600+fold
        lang=language(pairs,set(idx),range(len(rows)))
        cases=np.column_stack([x,n,lang])
        # Two-fold inner training within the three permitted folds. Excluded groups never mined.
        score=np.zeros(len(rows))
        for j in sorted(set(split)):
            dev=idx[split==j]
            prior=idx[split!=j]
            inner=fit(np.column_stack([x,n]),y,prior,dev,seed+37,nt=72)
            score[dev]=inner[:,0]
        negatives=idx[y[idx,0]==0]
        cutoff=float(np.quantile(score[negatives],.68))
        hard=negatives[score[negatives]>=cutoff]
        w=np.ones(len(rows))
        w[hard]=1.85
        # Independent views share only labels and split, no prediction or gold information.
        matrices=[x,n,lang,cases,cases]
        preds=[fit(t,y,idx,dest,seed+23*j,w if j==4 else None) for j,t in enumerate(matrices)]
        rec=np.full((len(rows),len(matrices),3),np.nan)
        rec[dest]=np.stack(preds,axis=1)
        archive[str(fold)]=rec
        report[str(fold)]=dict(train=len(idx),excluded=len(dest)-len(val),negative=len(negatives),mined=len(hard),
            cut=cutoff,validation_auc=[round(float(roc_auc_score(y[val,0],rec[val,j,0])),5)for j in range(len(matrices))])
        print(fold,report[str(fold)],round(perf_counter()-start,1),flush=True)
    np.savez(CACHE/'heads.npz',**archive)
    dump(OUT/'train.json',report)
if __name__=='__main__':main()
