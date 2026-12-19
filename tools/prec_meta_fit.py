"""Cross-fit a small classifier on A-only inner predictions. Every outer held-back fold stays unseen."""
import argparse,json,math,time
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier
from tools.prec_study import features,views,folds,data,caches,BASE,read,save
from tools.train_detector_ranker import export
from tools.decision_bench import scores
from spanver.prec_meta import matrix,evaluate
from spanver.claim_policy import overlap

def logistic(X,y,w,c=.004):
    std=StandardScaler().fit(X)
    model=LogisticRegression(C=c,max_iter=500,solver='lbfgs').fit(std.transform(X),y,sample_weight=w)
    return dict(mu=std.mean_.tolist(),w=(model.coef_[0]/std.scale_).tolist(),b=float(model.intercept_[0]))

def train(X,Y,W):
    t=HistGradientBoostingClassifier(max_iter=55,max_leaf_nodes=6,max_bins=32,min_samples_leaf=15,
          learning_rate=.09,early_stopping=False,l2_regularization=4.,random_state=20).fit(X,Y[:,0],sample_weight=W)
    weights=export(t)
    weights['n_features']=X.shape[1]
    return dict(linear=logistic(X,Y[:,0],W),tree=weights,purity=logistic(X,Y[:,1],W,.002),
                broad=logistic(X,Y[:,2],W,.002))

def cache(rows):
    x=features('main')
    tables=caches(rows)
    sem=scores(rows[:551],'train')+scores(rows[551:701],'val')
    nli=[json.loads(s) for s in (BASE/'prec-nli.jsonl').read_text('utf8').splitlines()]
    lex={}
    assert len(nli)==701
    for i,r in enumerate(rows[:701]):
        ix=np.where(x['idx']==i)[0]
        assert nli[i][0]==x['ids'][i]==r['pair_id']
        lex[i]=list(zip(map(tuple,x['coords'][ix].tolist()),x['x'][ix].tolist()))
        assert len(nli[i][1])==len(lex[i])
    def build(d,bilingual):
        i=d['i']
        r=rows[i]
        Z=matrix(r['model_output'],tables[i],d,sem[i],lex[i],nli[i][1] if bilingual else [None]*len(lex[i]))
        return Z,lex[i]
    return build

def fit(rows,ds,build,use_nli):
    z=[]; y=[]; weights=[]
    for d in ds:
        i=d['i']
        r=rows[i]
        a=r['model_output']
        features,lex=build(d,use_nli)
        gold=[(s['start'],s['end']) for s in r['spans']]
        broad=any(2*(b-l+1)>=len(a) for l,b in gold)
        for vec,(lr,_) in zip(features,lex,strict=True):
            quality=max((overlap(lr,t) for t in gold),default=0.)
            coverage=sum(max(0,min(lr[1],h)-max(lr[0],l)+1) for l,h in gold)/(lr[1]-lr[0]+1)
            pos=quality>=.5
            y.append([int(pos),int(coverage>=.70),int(broad)])
            weights.append((2.35 if pos else 1.)/math.sqrt(len(features)))
            z.append(vec)
    return train(np.asarray(z),np.asarray(y),np.asarray(weights))

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--release',action='store_true')
    arg.add_argument('--wait',action='store_true')
    p=arg.parse_args()
    rows=data()
    if p.wait:
        path=BASE/'prec-nli.jsonl'
        for _ in range(200):
            if path.exists() and len(path.read_text('utf8').splitlines())==701:
                break
            time.sleep(3)
    build=cache(rows)
    allrows={}
    for k,a,c,t,aux in folds(rows):
        inner=[v for j in range(3) for v in read(BASE/f'cause-{k}-{j}.json')]
        assert sorted(v['i'] for v in inner)==sorted(a)
        for d in inner:
            allrows.setdefault(d['i'],d)
        if p.release:
            continue
        for use in (0,1):
            models=fit(rows,inner,build,use)
            pred={}
            for part in ('c','v','t'):
                target=views(k,part)
                assert set(a).isdisjoint(r['i'] for r in target)
                for view in target:
                    pred[view['i']]=[evaluate(x,models) for x in build(view,use)[0]]
            save(BASE/f'prec-meta-{k}-{use}.json',pred,True)
            print(k,use,len(pred),flush=True)
    if p.release:
        assert set(allrows)==set(range(551))
        for use in (0,1):
            models=fit(rows,[allrows[i] for i in range(551)],build,use)
            save(Path(f'tools/prec-meta-{use}.json'),models,True)
if __name__=='__main__':
    main()
