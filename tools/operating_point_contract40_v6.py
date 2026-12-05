"""Prospectively separate contract40 TRAIN-calibration search.

Never changes the closed .35 selector. .40 is hard; .35 is ONLY an exact-F1
tie preference. Search is bounded: maximum means maximum measured feasible
cell, NOT an exhaustive mathematical optimum or an honest outer-OOF score.
"""
import copy
import math

from spanver import ensemble

FPR_LIMIT = .40
SOFT_PREFERENCE = .35
PENALTIES = (0., 2.)


def objective(result, penalty=2.):
    raw = result['val'] if 'val' in result else result
    span, token = raw['span_level'], raw['token_level']
    # Neither old F1 nor development outcomes are inputs to this objective.
    return (span['f1'] - penalty * max(0., token['fpr'] - FPR_LIMIT),
            span['f1'], int(token['fpr'] <= SOFT_PREFERENCE),
            span['recall'], span['precision'], -token['fpr'], -span['fp'])


def budget_key(result):
    return objective(result, 0.)


def score_grid(pairs, tables, policy, family=None, cap=None):
    values = sorted({min(1., max(0., r['risk'])) for p in pairs
                     for r in tables[p['pair_id']]['rows']
                     if family is None or r['precision_type'] == family})
    if cap and len(values) > cap:
        values = [values[round(i*(len(values)-1)/(cap-1))] for i in range(cap)]
    # +/- epsilon represents BOTH sides of every retained observed score.
    # nextafter(risk-margin) alone can round back after re-adding margin.
    effective = {0., 1., 1.+1e-10}
    for value in values:
        effective.update((max(0.,value-1e-10), min(1.+1e-10,value+1e-10)))
    if family is not None:
        effective.add(policy['thresholds'][family]+policy['margin'])
    return sorted(x-policy['margin'] for x in effective)


def search(val, dev, tables, base, *, cap=32, passes=2, global_cap=96):
    """Multi-start soft walks; full raw best-at-budget and penalty curves.

    Cap is explicit and identical across heads. Full score range, fresh global
    starts and coupled axes replace the old inherited-floor path. A validation
    set this small cannot certify its observed maximum as generalization.
    """
    from tools.campaign_fnfp import Evaluator
    if not val or dev or any(p.get('split') != 'train' for p in val):
        raise ValueError('contract40 policy selection accepts TRAIN calibration only, never VAL/dev')
    evaluator = Evaluator(val, [], tables, base)
    seen, feasible, archive, stages = {}, None, [], []

    def measure(policy, stage):
        nonlocal feasible
        key = repr(sorted((k,repr(v)) for k,v in policy.items()))
        if key not in seen:
            result=evaluator.measure(policy)
            seen[key]=(copy.deepcopy(policy),result)
            raw=result['val'];span,token=raw['span_level'],raw['token_level']
            archive.append({'f1':span['f1'],'recall':span['recall'],'precision':span['precision'],
                            'tp':span['tp'],'fp':span['fp'],'fn':span['fn'],'token_fpr':token['fpr'],
                            'stage':stage})
            if token['fpr'] <= FPR_LIMIT and (feasible is None or budget_key(result)>budget_key(feasible[1])):
                feasible=copy.deepcopy(policy),result
        return seen[key]

    measure(base,'label-independent initialization')
    global_cells=[]
    for cut in score_grid(val,tables,base,cap=global_cap):
        policy=copy.deepcopy(base);policy['thresholds']=dict.fromkeys(ensemble.FAMILIES,cut)
        global_cells.append(measure(policy,'global cut'))
    grids={f:score_grid(val,tables,base,f,cap=cap) for f in ensemble.FAMILIES}
    for penalty in PENALTIES:
        seeds=[measure(base,'seed'),max(global_cells,key=lambda c:objective(c[1],penalty))]
        # Also start from the strongest constrained global point, even if the
        # unconstrained maximum is a different and temporarily over-budget cell.
        constrained=[c for c in global_cells if c[1]['val']['token_level']['fpr']<=FPR_LIMIT]
        if constrained:seeds.append(max(constrained,key=lambda c:budget_key(c[1])))
        unique={repr(c[0]):c for c in seeds}
        for start,(policy,result) in enumerate(unique.values()):
            policy=copy.deepcopy(policy)
            for iteration in range(passes):
                changed=False
                for family in (ensemble.FAMILIES if iteration%2==0 else tuple(reversed(ensemble.FAMILIES))):
                    before=objective(result,penalty);best=(policy,result)
                    for cut in grids[family]:
                        proposal=copy.deepcopy(policy);proposal['thresholds'][family]=cut
                        cell=measure(proposal,'class:'+family)
                        if objective(cell[1],penalty)>objective(best[1],penalty):best=cell
                    policy,result=best
                    changed |= objective(result,penalty)>before
                stages.append({'penalty':penalty,'start':start,'pass':iteration+1,
                               'policy':copy.deepcopy(policy),**result})
                if not changed:break
            # A coupled move can bridge a valley where neither cut alone helps.
            for left,right in (('number','entity'),('contradiction','unsupported_addition')):
                seed=copy.deepcopy(policy);best=(policy,result)
                small={f:score_grid(val,tables,base,f,cap=8)for f in (left,right)}
                for a in small[left]:
                    for b in small[right]:
                        p=copy.deepcopy(seed);p['thresholds'].update({left:a,right:b})
                        cell=measure(p,'coupled:'+left+'+'+right)
                        if objective(cell[1],penalty)>objective(best[1],penalty):best=cell
                policy,result=best
    if feasible is None:raise ValueError('no measured operating point within token FPR budget')
    policy,result=feasible
    # Local two-sided refinement around the observed constrained maximum.
    for family in ensemble.FAMILIES:
        for cut in score_grid(val,tables,policy,family,cap=None):
            p=copy.deepcopy(policy);p['thresholds'][family]=cut
            measure(p,'final budget frontier:'+family)
        policy,result=feasible
    stability=[]
    for delta in (-.02,-.01,-.005,.005,.01,.02):
        p=copy.deepcopy(policy)
        p['thresholds']={f:min(1.,max(-p['margin'],v+delta))for f,v in p['thresholds'].items()}
        _,r=measure(p,'stability neighbourhood')
        stability.append({'all_cuts_delta':delta,**r})
    policy,result=feasible
    # Curves are observations, not independent held or confidence intervals.
    curve=[]
    for budget in (.10,.15,.20,.25,.30,.35,.40,.50,1.):
        cells=[c for c in seen.values()if c[1]['val']['token_level']['fpr']<=budget]
        if cells:
            p,r=max(cells,key=lambda c:budget_key(c[1]))
            curve.append({'token_fpr_budget':budget,'policy':p,**r})
    return policy,result,{'search':'TRAIN-only multistart, two-sided global/type cuts and coupled cuts; NOT exhaustive joint',
        'inherited_floor_used':False,'dev_used_in_objective':False,'final_token_fpr_budget':FPR_LIMIT,
        'soft_FPR_preference':SOFT_PREFERENCE,'preference_only_breaks_exact_F1_ties':True,'soft_penalties_for_search_not_final_rank':list(PENALTIES),'class_breakpoint_cap':cap,'global_breakpoint_cap':global_cap,
        'final_per_type_refinement':'all observed two-sided breakpoints','passes':passes,'unique_cells':len(seen),'stages':stages,'pareto_curve':curve,
        'threshold_stability':stability,'observed_curve':archive,
        'effective_complexity':{'type_cut_parameters':len(ensemble.FAMILIES),'fixed_decoder':base.get('decoder')},
        'VAL_used':False,'legacy_helper_field_val_means_calibration_not_VAL':True,
        'warning':'TRAIN calibration maximum is development-selected; evaluate its frozen policy on disjoint outer OOF. Curves are not independent validation.'}
