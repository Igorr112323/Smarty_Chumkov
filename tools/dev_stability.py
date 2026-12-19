"""Five train-only groups to test classification and robustness of the extent model."""
import json
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupKFold
from tools.check_ranks import read
from tools.dev_local import learner
from tools.independent_audit import norm,digest
from spanver.module import verify
from spanver.measurement import scores, measure

def run():
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    groups=np.asarray([digest(norm(r['document_text'])) for r in train])
    x=np.load('out/extent-design.npy',allow_pickle=False)
    y=np.load('out/extent-target.npy',allow_pickle=False)
    assert len(y)==len(train) and len(x)==len(train)+len(val)
    preds=[verify(r['model_output'],r['document_text'])['spans'] for r in val]
    mats=[]
    cv=np.zeros((len(train),3))
    for fit,dev in GroupKFold(n_splits=5).split(x[:len(y)],y,groups):
        assert not set(groups[fit]) & set(groups[dev])
        clf=learner().fit(x[fit],y[fit])
        cv[dev]=clf.predict_proba(x[dev])
        mats.append(clf.predict_proba(x[len(y):]))
    full=learner().fit(x[:len(y)],y).predict_proba(x[len(y):])
    out={'train_gate_group_cv':{},'val':{}}
    for cut in [.15,.2,.25,.3,.35]:
        pred=cv[:,1:].sum(axis=1)>=cut
        actual=y>0
        out['train_gate_group_cv'][str(cut)]=scores(*[int(t.sum()) for t in (pred&actual,pred&~actual,~pred&actual,~pred&~actual)])
    for name,pr in [('full',full),('average',np.mean(mats,0)),('median',np.median(mats,0)),('blend',(np.mean(mats,0)+full)/2)]:
        for cut in [.15,.2,.25,.3,.35]:
            filtered=[s if p[1]+p[2]>=cut else [] for p,s in zip(pr,preds)]
            z=measure(val,filtered)
            out['val'][name+str(cut)]=z
            print(name,cut,z['span']['tp'],z['span']['fp'],round(z['span']['f1'],4),flush=True)
    Path('out/stability.json').write_text(json.dumps(out,indent=1)+'\n','utf8',newline='\n')

if __name__=='__main__':
    run()
