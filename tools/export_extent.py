"""Export the train-only three-class head. Cache must match a fresh extraction."""
from pathlib import Path
import json
import numpy as np
from spanver.model_features import weights_sha
from spanver.measurement import measure
from spanver.module import verify
from tools.check_ranks import read
from tools.dev_contrast import WEIGHTS
from tools.dev_local import learner
from tools.extent_predict import DEFAULT, probability, design, apply_gate

def pack(model):
    rounds=[]
    for stage in model._predictors:
        trees=[]
        for predictor in stage:
            nodes=[]
            for row in predictor.nodes:
                nodes.append([float(row['value'])] if row['is_leaf'] else
                             [int(row['feature_idx']),float(row['num_threshold']),int(row['left']),int(row['right'])])
            trees.append(nodes)
        rounds.append(trees)
    return dict(schema='extent-attention-1',encoder=weights_sha(WEIGHTS),width=model.n_features_in_,
                cut=.25,base=model._baseline_prediction.flatten().tolist(),rounds=rounds)

def main():
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    tables=[json.loads(s) for s in Path('out/layers.jsonl').read_text('utf8').splitlines()]
    x=np.asarray([design(r['model_output'],r['document_text'],table)
                  for r,table in zip(train+val,tables,strict=True)])
    y=[2 if any(2*(s['end']-s['start']+1)>=len(r['model_output']) for s in r['spans']) else int(bool(r['spans'])) for r in train]
    clf=learner().fit(x[:len(y)],y)
    head=pack(clf)
    raw=json.dumps(head,allow_nan=False,separators=(',',':'))+'\n'
    head=json.loads(raw)
    ps=np.array([probability(a,head) for a in x])
    diff=float(np.max(abs(clf.predict_proba(x)-ps)))
    assert diff<1e-12
    DEFAULT.write_text(raw,'utf8',newline='\n')
    pred=[apply_gate(verify(r['model_output'],r['document_text']),p,head['cut'])['spans']
          for r,p in zip(val,ps[len(y):],strict=True)]
    print(diff,measure(val,pred),flush=True)
    np.save('out/extent-design.npy',x,allow_pickle=False)
    np.save('out/extent-target.npy',np.asarray(y),allow_pickle=False)

if __name__=='__main__':
    main()
