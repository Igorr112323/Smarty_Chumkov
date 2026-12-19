"""Supervised development of a conservative semantic gate on val only."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
from tools.extent_full5 import counts, metrics, p4_iou
from tools.window_study import compact, classifier
from tools.dev_local import learner
from tools.check_ranks import read
from spanver.compact_claims import span

def examples():
    return [r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]+read('val')

def inputs(rows,stage):
    control = json.loads(Path('out/claim-control.json').read_text('utf8'))
    X = np.load('out/extent-design.npy',allow_pickle=False)
    Y = np.load('out/extent-target.npy',allow_pickle=False)
    assert len(Y)==551 and len(X)==len(rows)==701
    semantic = [[] for _ in rows]
    for name in ('whole','parts')[:stage]:
        with Path('out/claim-'+name+'.jsonl').open(encoding='utf8') as f:
            for i,(row,line) in enumerate(zip(rows,f,strict=True)):
                pid,items = json.loads(line)
                assert pid==row['pair_id']
                semantic[i].extend(items)
    return control,X,Y,semantic

def check(rows,outputs):
    totals = np.zeros(11,dtype=int)
    errors = Counter()
    for r,s in zip(rows,outputs,strict=True):
        totals += counts(r,s)
        targets = list(r['spans'])
        for p in s:
            z = [(p4_iou((p['start'],p['end']),(g['start'],g['end'])),-i) for i,g in enumerate(targets)]
            if z and max(z)[0]>=.5:
                del targets[-max(z)[1]]
            else:
                errors['FP_boundary' if r['spans'] else 'FP_clean'] += 1
        for g in targets:
            errors['FN_'+g['type']] += 1
            errors['FN_broad' if 2*(g['end']+1-g['start'])>=len(r['model_output']) else 'FN_local'] += 1
    return dict(**metrics(totals.tolist()),errors=dict(errors))

def gate(pred,p,cut):
    return pred if p>=cut else []

def main(stage):
    rows = examples()
    base,x,y,sem = inputs(rows,stage)
    train,test = np.arange(551),np.arange(551,701)
    val = rows[551:]
    log = {}
    def record(name,preds):
        m = check(val,preds)
        print(name,compact(m),flush=True)
        log[name] = m
    record('D1',base)
    def score(f,X):
        return 1-f.fit(X[train],y).predict_proba(X[test])[:,0]
    p = score(learner(),x)
    def compare(label,v):
        for cut in (.25,.33,.4):
            record(label+str(cut),[gate(s,b,cut) for s,b in zip(base,v)])
    compare('extent',p)
    w = score(classifier('trees',6),x)
    u = score(classifier('linear'),x)
    joint = (p+w+u)/3
    compare('consensus',joint)
    if stage:
        prob = np.asarray([t[0][2:] for t in sem])
        unsupported = 1-prob[test,0]
        for cut in (.5,.85):
            record('nli_only'+str(cut),[[span(0,len(r['model_output'])-1,z)] if z>=cut else [] for r,z in zip(val,unsupported)])
            record('nli_filter'+str(cut),[gate(s,b,cut) for s,b in zip(base,unsupported)])
        compare('additive',.7*p+.3*unsupported)
        xx = np.column_stack([x,prob])
        compare('learned',score(learner(),xx))
        compare('shrink',.5*p+.5*score(classifier('linear'),xx))
    Path('out/claim-study-'+str(stage)+'.json').write_text(json.dumps(log,indent=2)+'\n','utf8')

if __name__=='__main__':
    import sys
    main(int(sys.argv[1]))
