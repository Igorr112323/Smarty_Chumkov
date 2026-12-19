"""Evaluate one locked policy on each outer document. Attribute old errors strictly afterwards."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import numpy as np
from tools.cause_features import data,prepare_all,views,nested_graph,source
from tools.cause_dev import load_views,threshold,fit,score,coords,assign,changes,counts,metrics
from tools.recovery_study import choose,tune
from tools.claim_evaluate import evaluate_one
from spanver.cause_choose import decode,overlap
from spanver.cause_rescue import rescue
from spanver.cause_compete import compete
from spanver.cause_gain import predict_gain,choose_gain

def evaluate(raw,cfg):
    rows=raw[0]
    detail,folds,seen={},[],set()
    cand=np.zeros(4,dtype=int)
    outside=0
    errors=Counter()
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        cal=load_views(k,'c')
        actual=prepare_all(raw,views(k,'t'))
        assert {rows[i]['pair_id'] for i in actual}==set(chain['outer_target_ids'])
        assert {rows[i]['pair_id'] for i in cal}==set(chain['C_calibration_ids'])
        assert not seen.intersection(actual)
        seen.update(actual)
        h=fit(cal,rows) if cfg['family']=='pilot' else json.loads(Path(f'out/cause-heads-{k}.json').read_text('utf8'))
        base_cut=threshold(cal,rows)
        t=base_cut
        if cfg['family']=='gain':
            heads=json.loads(Path(f'out/cause-gain-{k}.json').read_text('utf8'))
            for g in cal.values():
                score(g,h)
                predict_gain(g,heads)
            proposals=[choose_gain(g,cfg['mode']) for g in cal.values()]
            t=max(cfg['floor'],tune(rows,list(cal),proposals,.29,.35))
        if cfg['family']=='compete':
            for g in cal.values():
                score(g,h)
            proposals=[compete(g,cfg['mode']) for g in cal.values()]
            t=tune(rows,list(cal),proposals,cfg['cap'],.35)
        assert abs(t-cfg['cuts'][k])<1.e-7
        total=np.zeros(11,dtype=int)
        prior=np.zeros(11,dtype=int)
        delta=np.zeros(4,dtype=int)
        for i,g in actual.items():
            r=rows[i]
            score(g,h)
            before=decode(g,base_cut,{})
            if cfg['family'] in ('compete','gain'):
                if cfg['family']=='gain':
                    predict_gain(g,heads)
                    options=choose_gain(g,cfg['mode'])
                else:
                    options=compete(g,cfg['mode'])
                pred=choose(options,t)
                history=[('initial',before),('competition',[z for z,v in options]),('budget',pred)]
            else:
                pred,history=rescue(g,t,cfg['rule'],True)
            assert all(0<=z['start']<=z['end']<len(r['model_output']) for z in pred)
            raw_i=counts(r,pred)
            raw_old=counts(r,before)
            total+=raw_i
            prior+=raw_old
            delta+=changes(r['spans'],before,pred)
            vec,extra,err=evaluate_one(r,pred)
            cand+=vec
            outside+=extra
            errors.update(err)
            trace=[(tag,sorted(assign(p,r['spans']))) for tag,p in history]
            assert len(trace[-1][1])==raw_i[0]
            detail[i]=dict(fold=k,before=raw_old,raw=raw_i,coords=list(map(coords,pred)),trace=trace)
        folds.append(dict(fold=k,A=len(chain['A_fit_ids']),C=len(cal),T=len(actual),
                       cut=t,before=prior.tolist(),raw=total.tolist(),delta=delta.tolist()))
        print('complete',k,len(actual),flush=True)
    assert seen==set(range(551))
    micro=metrics(np.sum([f['raw'] for f in folds],axis=0).tolist())
    assert micro['span']['TP']+micro['span']['FN']==213
    assert errors['FP_clean']+errors['FP_boundary']==micro['span']['FP']
    assert errors['FN_local']+errors['FN_broad']==micro['span']['FN']
    audit=dict(zip(['TP','FP','FN','TN'],cand.tolist()))
    audit.update(outside=outside,FPR=audit['FP']/(audit['FP']+audit['TN']))
    return dict(config=cfg,folds=folds,micro=micro,candidate_audit_v1=audit,errors=errors,
                delta=np.sum([f['delta'] for f in folds],axis=0).tolist(),
                order='span TP FP FN, token TP FP FN TN, answer TP FP FN TN',
                delta_order='TP recovered, TP lost, FP added, FP removed'),detail

def audit(records,rows,summary):
    old=json.loads(Path('out/claim-outer.json').read_text('utf8'))
    for f,r in zip(summary['folds'],old['folds'],strict=True):
        assert f['before']==r['counts']
    history=json.loads(Path('out/decision-trace.json').read_text('utf8'))['audit_only']
    prior=json.loads(Path('out/decision-output.json').read_text('utf8'))
    cohort=defaultdict(Counter)
    last=Counter()
    subtype=defaultdict(Counter)
    matched=Counter()
    route=Counter()
    cases=[]
    for k,i,j,cause,*_ in history:
        rec=records[i]
        path=rec['trace']
        assert rec['fold']==k and (j in path[0][1])==(cause=='accepted')
        success=j in path[-1][1]
        typ=rows[i]['spans'][j].get('type_src','other')
        subtype[typ]['total']+=1
        subtype[typ]['TP']+=int(success)
        subtype[typ]['before']+=int(cause=='accepted')
        cohort[cause]['total']+=1
        cohort[cause]['TP']+=int(success)
        cohort[cause]['FN']+=int(not success)
        state=cause
        for (tag,left),(stage,right) in zip(path,path[1:]):
            if j in left and j not in right:
                state='lost_at_'+stage
            if j not in left and j in right:
                state='recovered_at_'+stage
        if not success:
            last[state]+=1
        elif cause!='accepted':
            matched[state]+=1
        cases.append([k,i,j,cause,state,success])
    for i,rec in records.items():
        old_tp,old_fp,old_fn=prior[str(i)]['counts'][:3]
        tp,fp,fn=rec['raw'][:3]
        ng=tp+fn
        route['old_correctable']+=min(old_fp,old_fn)
        route['same_count_corrections']+=int(tp+fp==old_tp+old_fp)*max(0,tp-old_tp)
        route['same_count_losses']+=int(tp+fp==old_tp+old_fp)*max(0,old_tp-tp)
        route['new_oracle']+=min(ng,tp+fp)
        route['new_correctable']+=min(fp,fn)
        route['new_no_output']+=int(tp+fp==0)*fn
        route['new_too_few']+=int(tp+fp>0)*max(0,ng-tp-fp)
        route['predicted']+=tp+fp
        route['TP']+=tp
    route['required']=int(np.ceil((213+route['predicted'])/4))
    route['gap']=route['required']-route['TP']
    route['F1_ceiling_fixed_slots']=2*route['new_oracle']/(213+route['predicted'])
    assert route['old_correctable']==52
    assert sum(last.values())==summary['micro']['span']['FN']
    assert sum(matched.values())==summary['delta'][0]
    assert route['new_no_output']+route['new_too_few']+route['new_correctable']==sum(last.values())
    summary.update(cohort=cohort,residual=last,regained=matched,by_type=subtype,route=route)
    return cases

def training_overlap(raw):
    # Only after the locked evaluation. How many former misses reappeared in OTHER fits?
    history=json.loads(Path('out/decision-trace.json').read_text('utf8'))['audit_only']
    cohort={(i,j):k for k,i,j,stage,*_ in history if stage=='risk'}
    exposure=Counter()
    same=Counter()
    for k in range(5):
        source_records={d['i']:d for d in source(k)}
        wanted={i for i,j in cohort if i in source_records}
        groups=prepare_all(raw,[source_records[i] for i in sorted(wanted)])
        for (i,j),home in cohort.items():
            if i not in groups:
                continue
            assert k!=home
            exposure[i,j]+=1
            gold=coords(raw[0][i]['spans'][j])
            stages={z['stage'] for z in groups[i]['items'] if overlap(z['lr'],gold)>=.5}
            same[i,j]+=int('weak' in stages and 'eligible' not in stages)
    assert len(exposure)==81 and set(exposure.values())=={3}
    return dict(original=len(cohort),other_A_appearances=sum(exposure.values()),
          still_weak=sum(same.values()),by_repetitions=Counter(same.values()))

def main():
    cfg=json.loads(Path('tools/cause_lock.json').read_text('utf8'))
    raw=data()
    summary,records=evaluate(raw,cfg)
    dst=Path('out/cause-final.json')
    dst.write_text(json.dumps(summary,indent=1)+'\n','utf8')
    cases=audit(records,raw[0],summary)
    summary['training_overlap']=training_overlap(raw)
    dst.write_text(json.dumps(summary,indent=1)+'\n','utf8')
    for name,content in [('cause-rows',records),('cause-changes',cases)]:
        Path('out/'+name+'.json').write_text(json.dumps(content,separators=(',',':'))+'\n','utf8')
    print(summary['micro'],flush=True)
if __name__=='__main__':
    main()
