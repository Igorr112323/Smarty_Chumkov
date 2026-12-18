"""Study conditional unsupported extent on development inputs only."""
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from tools.window_data import data, isolation
from tools.extent_full5 import counts, metrics, p4_iou

def load():
    rows = data()
    X, L, owners, coords, Y, Z = [],[],[],[],[],[]
    for i,(row,line) in enumerate(zip(rows, Path('out/windows.jsonl').open(encoding='utf8'), strict=True)):
        pid, group, local = json.loads(line)
        assert row['pair_id']==pid
        gold = [(s['start'],s['end']) for s in row['spans']]
        full = (0,len(row['model_output'])-1)
        X.append(group)
        b = any(p4_iou(full,s)>=.5 for s in gold)
        Y.append(2 if b else int(bool(gold)))
        for lr,v in local:
            owners.append(i)
            coords.append(lr)
            L.append(v)
            Z.append(int(not b and any(p4_iou(lr,s)>=.5 for s in gold)))
    return rows,np.asarray(X),np.asarray(Y),np.asarray(L),np.asarray(Z),np.asarray(owners),coords

def classifier(name,leaf=4,seed=117812):
    if name=='trees':
        return ExtraTreesClassifier(n_estimators=180,min_samples_leaf=leaf, max_features=.23,
                                    random_state=seed,n_jobs=2,max_depth=13)
    if name=='boost':
        return HistGradientBoostingClassifier(max_iter=65,max_leaf_nodes=8,min_samples_leaf=leaf*3,
                    l2_regularization=3,learning_rate=.065,random_state=seed,early_stopping=False)
    if name=='linear':
        return make_pipeline(StandardScaler(), LogisticRegression(C=.015,max_iter=1000,random_state=seed))
    raise ValueError(name)

def predict(f,x,y,tr,te,w=None):
    if w is not None:
        f.fit(x[tr],y[tr],sample_weight=w)
    else:
        f.fit(x[tr],y[tr])
    return f.predict_proba(x[te])

def table(rows, test, probs, local, owners, coords):
    result = []
    for j,i in enumerate(test):
        answer = rows[i]['model_output']
        full = [dict(start=0,end=len(answer)-1)]
        idx = np.flatnonzero(owners==i)
        best, score = [], 0
        if len(idx):
            k = idx[np.argmax(local[idx])]
            score = local[k]
            best = [dict(start=coords[k][0],end=coords[k][1])]
        result.append((probs[j,2],probs[j,1],score,*[counts(rows[i],z) for z in ([],full,best)]))
    return result

def summarize(t,cut,loc,ratio=1.):
    b,l,v,e,f,h = (np.array(a) for a in zip(*t))
    # Keep the whole answer unless a more specific claim has greater support for error.
    use_l = (v>=loc)&((b<cut)|(v>ratio*b))
    a = np.where(use_l[:,None],h,np.where((b>=cut)[:,None],f,e))
    return metrics(a.sum(axis=0).tolist())

def compact(report):
    s,t,a = (report[k] for k in ('span','token','answer'))
    return '%.4f %.4f %d/%d/%d ans %.3f/%.3f'%(s['F1'],t['FPR'],s['TP'],s['FP'],s['FN'],a['F1'],a['FPR'])

def evaluate(t,name,log):
    for cut,loc in [(.25,2.),(.32,2.),(.25,.22),(.32,.18),(.4,.23)]:
        m = summarize(t,cut,loc)
        log[f'{name}_{cut}_{loc}'] = m
        print(name,cut,loc,compact(m),flush=True)

def main():
    rows,X,Y,L,Z,O,B = load()
    keys = isolation(rows)
    test = np.arange(551,701)
    forbidden = set().union(*(keys[i] for i in test))
    tr = np.array([i for i,k in enumerate(keys) if not k&forbidden])
    assert len(tr)==2584
    log = {}
    for extra in (False,True):
        ix = tr if extra else tr[tr<551]
        tind = np.flatnonzero(np.isin(O,ix))
        vind = np.flatnonzero(np.isin(O,test))
        tw = np.where(ix<551,1.,.1)
        vw = np.where(O[tind]<551,1.,.20)
        for method in ('trees','boost'):
            prob = predict(classifier(method),X,Y,ix,test,tw)
            local = np.zeros(len(O))
            local[vind] = predict(classifier(method,6),L,Z,tind,vind,vw)[:,1]
            t = table(rows,test,prob,local,O,B)
            name = method+str(len(ix))
            evaluate(t,name,log)
            Path('out/'+name+'.json').write_text(json.dumps(t),'utf8')
            Path('out/windows-study.json').write_text(json.dumps(log,indent=2),'utf8')
    print('finished')

if __name__=='__main__':
    main()
