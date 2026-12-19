"""One locked outer pass. The external val search has no access to this report."""
from collections import Counter
from pathlib import Path
import json
import numpy as np
from tools.window_data import data
from tools.claim_fit import folds
from tools.extent_full5 import counts, metrics, p4_iou
from tools.dev_local import learner
from spanver.claim_decision import raw_table, vote, blend, decide
from spanver.protocol_candidates import candidate_spans
from spanver.aligned_facts import align_facts

def evaluate_one(row,pred):
    gold = [(g['start'],g['end']) for g in row['spans']]
    coords = [(z['start'],z['end']) for z in pred]
    candidates = {(l,r) for l,r,s in candidate_spans(row['model_output'])}
    chosen = set(coords)
    assert len(chosen)==len(coords)
    vector = np.zeros(4,dtype=int)
    for c in candidates:
        hit = any(p4_iou(g,c)>=.5 for g in gold)
        vector[(0 if c in chosen else 2)+(0 if hit else 1)]+=1
    errors = Counter()
    left = list(enumerate(gold))
    for c in coords:
        best = max(((p4_iou(c,g),-j) for j,(_,g) in enumerate(left)),default=(0,0))
        if best[0]>=.5:
            del left[-best[1]]
        else:
            errors['FP_boundary' if gold else 'FP_clean']+=1
    for j,(l,r) in left:
        errors['FN_'+row['spans'][j]['type']]+=1
        errors['FN_broad' if 2*(r-l+1)>=len(row['model_output']) else 'FN_local']+=1
        errors['FN_available' if any(p4_iou((l,r),c)>=.5 for c in candidates) else 'FN_absent']+=1
    return vector,len(chosen-candidates),errors

def predict(row,models,p,policy):
    a,d = row['model_output'],row['document_text']
    exact = align_facts(a,d)
    if exact is not None:
        return exact,1.
    raw = raw_table(a,d,models[0])
    table = blend(a,raw,*vote(a,d,raw,models))
    return decide(a,table,p,policy)

def select(rows,indices,scores,start,target_rate,answer_cap):
    # Calibrate upwards on C only. No scan for the maximal F1 of a test fold.
    cut = start
    for v in sorted({start}|{float(np.nextafter(float(q),1.)) for s,q in scores if s and start<=q<1.}):
        total = np.sum([counts(rows[i],s if q>=v else [])
                        for i,(s,q) in zip(indices,scores,strict=True)],axis=0).tolist()
        if total[4]<=target_rate*(total[4]+total[6]) and total[8]<=answer_cap*(total[8]+total[10]):
            cut = v
            break
    else:
        raise ValueError('C has no feasible cutoff')
    return cut,total

def models_for(k,a,aux,rows,recipe):
    names = {'d1':['d1'],'mean':['d1','bag'],'reweighted':['bag']}[recipe]
    models = []
    for name in names:
        record = json.loads(Path(f'out/claim-{name}-{k}.json').read_text('utf8'))
        assert record['training']==[rows[i]['pair_id'] for i in a+aux]
        models.extend([record['state']] if name=='d1' else record['states'])
    return models

def main():
    protocol = json.loads(Path('tools/claim_lock.json').read_text('utf8'))
    out = Path('out/claim-outer.json')
    if out.exists():
        raise FileExistsError(out)
    rows = data()
    X = np.load('out/extent-design.npy',allow_pickle=False,mmap_mode='r')[:551]
    y = np.load('out/extent-target.npy',allow_pickle=False)
    seen,report,breakdown = set(),[],Counter()
    nc = np.zeros(4,dtype=int)
    outside = 0
    for k,a,c,t,aux in folds(rows):
        models = models_for(k,a,aux,rows,protocol['recipe'])
        clf = learner().fit(X[a],y[a])
        def calls(ids):
            for j,p in zip(ids,clf.predict_proba(X[ids]),strict=True):
                yield predict(rows[j],models,p,protocol['policy'])
        cal = list(calls(c))
        cut,cal_counts = select(rows,c,cal,protocol['floor'],protocol['target'],protocol['answer'])
        assert not seen.intersection(t)
        seen.update(t)
        total = np.zeros(11,dtype=int)
        for i,(proposal,q) in zip(t,calls(t),strict=True):
            pred = proposal if q>=cut else []
            total += counts(rows[i],pred)
            vector,extra,err = evaluate_one(rows[i],pred)
            nc += vector
            outside += extra
            breakdown.update(err)
        report.append(dict(fold=k,human_A=len(a),auxiliary_A=len(aux),C=len(c),T=len(t),
                           cut=cut,calibration_counts=cal_counts,counts=total.tolist()))
        print('completed fold',k,flush=True)
    result = metrics(np.sum([item['counts'] for item in report],axis=0).tolist())
    assert len(seen)==551 and result['span']['TP']+result['span']['FN']==213
    assert breakdown['FP_boundary']+breakdown['FP_clean']==result['span']['FP']
    assert breakdown['FN_local']+breakdown['FN_broad']==result['span']['FN']
    cand = dict(zip(['TP','FP','FN','TN'],nc.tolist()))
    cand.update(FPR=cand['FP']/(cand['FP']+cand['TN']),outside=outside)
    summary = dict(protocol=protocol,scope='TRAIN only; P11 ordered greedy, IoU>=.5, inclusive; one prediction per T',
                   order='Span TP FP FN, token TP FP FN TN, answer TP FP FN TN',
                   folds=report,micro=result,candidate_audit_v1=cand,errors=breakdown)
    out.write_text(json.dumps(summary,indent=2)+'\n','utf8')
    print(result,flush=True)

if __name__=='__main__':
    main()
