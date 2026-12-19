"""Training signals come from fresh predictions for held-out *inner A* documents."""
from collections import Counter
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from spanver.cause_rank import coords,overlap
from spanver.v7_inputs import nested_graph
from tools.decision_trace import assign
from tools.cause_features import data,prepare_all,source
from pathlib import Path
import json

def fit_head(x,y,w=None,c=.014):
    x=np.asarray(x,dtype=float)
    m=StandardScaler().fit(x)
    ly=np.array(y,dtype=int)
    if len(set(ly))<2:
        raise ValueError('missing positive or negative class')
    clf=LogisticRegression(C=c,solver='lbfgs',max_iter=500).fit(m.transform(x),ly,sample_weight=w)
    return dict(mu=m.mean_.tolist(),sd=m.scale_.tolist(),w=clf.coef_[0].tolist(),b=float(clf.intercept_[0]))

def fit(groups,rows):
    # Neither the historical misses nor T predictions are inputs.
    x,y,w,weak,positive,dif,query,omission,classes,base_x,base_y=[],[],[],[],[],[],[],[],[],[],[]
    diag=Counter()
    for i,g in groups.items():
        gold=rows[i]['spans']
        omitted=any(z.get('type_src') in ('Missing','Partial') for z in gold)
        overs=any(z.get('type_src')=='Oversight' for z in gold)
        query.append(g['traps']+g['signals'])
        omission.append(int(omitted or overs))
        classes.append(int(bool(gold)))
        diag['pairs']+=1
        diag['omitted']+=int(omitted)
        diag['oversight']+=int(overs)
        base=g['base']
        base_x.append(g['signals']+g['traps'])
        base_y.append(int(bool(assign(base,gold))))
        items=g['items']
        if not items:
            continue
        hits=[[overlap(it['lr'],coords(z))>=.5 for z in gold] for it in items]
        indices=[j for j,h in enumerate(hits) if any(h)]
        wrong=[j for j,h in enumerate(hits) if not any(h)]
        eligible={m for j,it in enumerate(items) if it['stage']=='eligible'
                  for m,hit in enumerate(hits[j]) if hit}
        weak_only={m for j,it in enumerate(items) if it['stage']=='weak'
                   for m,hit in enumerate(hits[j]) if hit and m not in eligible}
        diag['weak_gold']+=len(weak_only)
        diag['gold']+=len(gold)
        emitted={coords(s) for s in base}
        rivals=sorted(wrong,key=lambda j:(tuple(items[j]['lr']) in emitted,items[j]['risk']),reverse=True)
        for j,it in enumerate(items):
            is_true=j in indices
            hard=is_true and it['stage']=='weak' and any(hits[j][m] for m in weak_only)
            weight=(3. if hard else 1.35) if is_true else (2. if tuple(it['lr']) in emitted else 1.)
            x.append(it['x'])
            y.append(int(is_true))
            w.append(weight)
            if it['stage']=='weak':
                weak.append(len(y)-1)
                positive.append(int(is_true))
            if is_true and rivals:
                for k in rivals[:3 if hard else 1]:
                    dif.append(np.subtract(it['x'],items[k]['x']))
                    diag['vs_accepted_fp']+=int(tuple(items[k]['lr']) in emitted)
                    diag['weak_duels']+=int(hard)
    x=np.array(x,float)
    diff=np.asarray(dif)
    diag.update(weak_candidates=len(weak),weak_correct=sum(positive),contrasts=len(dif))
    return dict(candidate=fit_head(x,y,np.asarray(w),.009),
                weak=fit_head(x[weak],positive,c=.007),
                contrast=fit_head(np.concatenate((diff,-diff)),np.repeat([1,0],len(diff)),c=.003),
                omit=fit_head(query,omission,c=.02),active=fit_head(query,classes,c=.02),
                correct=fit_head(base_x,base_y,c=.02),diagnostics=diag)

def main():
    import sys,time
    raw=data()
    rows=raw[0]
    if '--full' in sys.argv:
        jobs=[('full',set(range(551)))]
    else:
        jobs=[]
        for chain in nested_graph(rows[:551])['chains']:
            a=set(chain['A_fit_ids'])
            jobs.append((chain['outer_fold'],{i for i,r in enumerate(rows[:551]) if r['pair_id'] in a}))
    for k,valid in jobs:
        if '--wait' in sys.argv:
            while not Path(f'out/cause-{k}-2.json').exists():
                time.sleep(3)
        records=source(k)
        groups=prepare_all(raw,records)
        assert set(groups)==valid
        heads=fit(groups,rows)
        Path(f'out/cause-heads-{k}.json').write_text(json.dumps(heads,separators=(',',':')),'utf8')
        print('heads ready',k,heads['diagnostics'],flush=True)
if __name__=='__main__':
    main()
