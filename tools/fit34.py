"""Five grouped out-of-fold fits. No labels, IDs or question text at inference."""
import argparse
import json
import zlib
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from spanver.evidence34 import shape, forest
from spanver.measurement import hit
from tools.replay34 import development


def labels(row, interval=None):
    n = len(row['model_output'])
    gold = [(s['start'],s['end']) for s in row['spans']]
    if interval is not None:
        return [float(any(hit(interval,g) for g in gold if g != (0,n-1)))]
    return [float(bool(gold)),float((0,n-1) in gold),sum(b-a+1 for a,b in gold)/n]


def build(rows, mode):
    sem = [None]*len(rows)
    if mode == 'ground':
        pairs = [json.loads(line) for part in ('train','val')
                 for line in Path(f'out/ground-{part}.jsonl').read_text('utf8').splitlines()]
        if [k for k,_ in pairs] != [r['pair_id'] for r in rows]:
            raise ValueError('Run tools.ground_features on the pinned development split')
        sem = [{(a,b):v for a,b,v in s} for _,s in pairs]
    return [shape(r['model_output'], r['document_text'], s) for r,s in zip(rows,sem,strict=True)]


def export(reg):
    out = []
    for est in reg.estimators_:
        t = est.tree_
        tree = []
        for i, key in enumerate(t.feature):
            if key < 0:
                tree.append([-1]+[round(float(j),6) for j in t.value[i,:,0]])
            else:
                assert int(t.children_left[i]) == i+1
                tree.append([int(key),round(float(t.threshold[i]),8),int(t.children_right[i])])
        out.append(tree)
    return out


def fit(rows, features, ids, seed=341):
    def train(X, y, number, leaves, minimum):
        reg = ExtraTreesRegressor(n_estimators=number, min_samples_leaf=minimum, max_depth=leaves,
                                  random_state=seed, max_features=.27, n_jobs=2)
        return export(reg.fit(X,np.array(y).squeeze()))
    X = [features[i][0] for i in ids]
    y = [labels(rows[i]) for i in ids]
    u, v = [], []
    for i in ids:
        for a,b,x in features[i][1]:
            u.append(x)
            v.append(labels(rows[i], (a,b)))
    return {'schema':'evidence-34', 'global':train(X,y,128,9,5), 'local':train(u,v,72,8,8)}


def predict(model, inputs):
    group, items = inputs
    return forest(model['global'],group), [(a,b,forest(model['local'],z)[0]) for a,b,z in items]


def main(mode):
    gold, val, folds = development()
    rows = gold+val
    features = build(rows,mode)
    print('features',mode,len(features),flush=True)
    records = []
    for k in range(5):
        train = [i for i,f in enumerate(folds) if f not in (k,(k+1)%5)]
        model = fit(rows,features,train)
        records.append([predict(model,x) if i not in train else None for i,x in enumerate(features)])
    model = fit(rows,features,range(len(gold)))
    records.append([None]*len(gold)+[predict(model,x) for x in features[len(gold):]])
    Path(f'out/{mode}-34.json').write_text(json.dumps(records),'utf8')
    blob = zlib.compress(json.dumps(model,separators=(',',':')).encode(),9)
    Path(f'out/{mode}-34.zlib').write_bytes(blob)
    print(mode,'model',len(blob),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=('compact','ground'))
    main(parser.parse_args().mode)
