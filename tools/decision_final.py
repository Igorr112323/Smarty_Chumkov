"""Locked 5-fold evaluation. Only after scoring, compare matched intervals with the old trace."""
from collections import Counter
from pathlib import Path
import json
import numpy as np
from tools.expert_study import (prepare,views,local_probabilities,train,overall_inputs,
                                fit_whole,whole_prob,nested_graph,tune,choose)
from tools.claim_evaluate import counts,metrics,evaluate_one
from tools.decision_trace import assign,coords
from spanver.decision_refine import proposals

def main():
    cfg=json.loads(Path('tools/decision_lock.json').read_text('utf8'))
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    output,seen,folds={},set(),[]
    errors=Counter()
    cand=np.zeros(4,dtype=int)
    outside=0
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        c,t=views(k,'c'),views(k,'t')
        ids=[d['i'] for d in c+t]
        ci,ti=ids[:len(c)],ids[len(c):]
        assert set(a+ids)==set(range(551)) and len(a+ids)==551
        assert set(rows[i]['pair_id'] for i in ci)==set(chain['C_calibration_ids'])
        assert set(rows[i]['pair_id'] for i in ti)==set(chain['outer_target_ids'])
        assert not seen.intersection(ti)
        seen.update(ti)
        models,_=train(bundle,rows,chain)
        loc=local_probabilities(bundle,ids,models)
        p=whole_prob(fit_whole(X,y,a),X[ids])
        pr=[proposals(rows[i]['model_output'],tables[i],d,sem[i],z,loc[i],cfg['mode'])
            for i,d,z in zip(ids,c+t,p,strict=True)]
        cut=max(cfg['floor'],tune(rows,ci,pr[:len(c)],cfg['cap']))
        assert abs(cut-cfg['cuts'][k])<1.e-7,(k,cut)
        total=np.zeros(11,dtype=int)
        for i,choices in zip(ti,pr[len(c):],strict=True):
            pred=choose(choices,cut)
            row=rows[i]
            raw=counts(row,pred)
            total+=raw
            vector,extra,err=evaluate_one(row,pred)
            errors.update(err)
            outside+=extra
            cand+=vector
            matched=sorted(assign(pred,row['spans']))
            assert len(matched)==raw[0]
            output[i]=dict(fold=k,matched=matched,coords=list(map(coords,pred)),counts=raw)
        folds.append(dict(fold=k,A=len(a),C=len(c),T=len(t),cut=cut,counts=total.tolist()))
        print('fold complete',k,flush=True)
    micro=metrics(np.sum([f['counts'] for f in folds],axis=0).tolist())
    assert len(seen)==551 and micro['span']['TP']+micro['span']['FN']==213
    assert errors['FP_boundary']+errors['FP_clean']==micro['span']['FP']
    assert errors['FN_local']+errors['FN_broad']==micro['span']['FN']
    audit=dict(zip(('TP','FP','FN','TN'),cand.tolist()))
    audit.update(FPR=audit['FP']/(audit['FP']+audit['TN']),outside=outside)
    result=dict(config=cfg,micro=micro,candidate_audit_v1=audit,errors=errors,folds=folds,
                order='span TP FP FN, token TP FP FN TN, answer TP FP FN TN')
    dst=Path('out/decision-final.json')
    dst.write_text(json.dumps(result,indent=2)+'\n','utf8')
    print(micro,flush=True)
    # Old trace is used strictly after evaluation for error attribution.
    trace=json.loads(Path('out/decision-trace.json').read_text('utf8'))
    recovered,transitions,perfold=Counter(),Counter(),[Counter() for f in folds]
    for k,i,j,stage,*_ in trace['audit_only']:
        assert output[i]['fold']==k
        ok=j in output[i]['matched']
        tag=('kept' if ok else 'lost') if stage=='accepted' else ('recovered' if ok else 'missed')
        if tag=='recovered':
            recovered[stage]+=1
        transitions[tag]+=1
        perfold[k][tag]+=1
    assert sum(transitions.values())==213 and transitions['kept']+transitions['lost']==63
    assert micro['span']['TP']==transitions['kept']+transitions['recovered']
    result.update(transitions=transitions,recovered_by_stage=recovered,per_fold=perfold)
    dst.write_text(json.dumps(result,indent=2)+'\n','utf8')
    Path('out/decision-output.json').write_text(json.dumps(output,default=int,separators=(',',':'))+'\n','utf8')

if __name__=='__main__':
    main()
