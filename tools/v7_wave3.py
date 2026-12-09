# SPDX-License-Identifier: MIT
# Measured V7 wave3. No encoder architecture, verification gates or source pins.
"""Staged contributions: gold e6/e8/e10 + merge -> TV0 -> depth -> stronger meta.

Cheap comparisons reuse the existing common20k2epoch weights and completed e6
bases. A positive literal ANY-arm>.372 decision adds ONE shared third synthetic
pass, not another copy of the first two passes. The added phase explicitly uses
fresh AdamW/scheduler; it is NOT a claim of one uninterrupted3epoch schedule.
Every arm has its own complete5fold OOF, actual FPR and seven-count matrices.
All base/IDF/meta fits exclude C/T; stronger meta uses saved A-inner-OOF only.
"""
import argparse
from collections import defaultdict
from copy import deepcopy
import gc
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import v7_learning as l, v7_wave2 as w
from tools.protocol_common import provenance,sha256,write_json
from tools.v7_learning_recipes import recipe_for
from spanver.v7_inputs import digest,isolate_fit,nested_graph

OUT=ROOT/'out/v7-wave3'
WAVE='wave3-staged-gold-merge-TV-depth-meta'
WAVE2_RUN=48223495408
WAVE2_INITIALIZER_RUN=47914936641
PARENT_UPDATES=5004
ADDITIONAL_UPDATES=2502
SECTION=1251
STRONGER={'max_iter':240,'max_leaf_nodes':15,'min_samples_leaf':10,'l2_regularization':.5,'learning_rate':.05,
          'early_stopping':False,'random_state':20261203}
ORIGINAL_ARM_SPECS=w.arm_specs
ORIGINAL_REPLAY=w.replay_for
CHEAP_LANES=('gold-e6','gold-e8','gold-e10')
TV_LANES=('gold-e6-tv0',)
DEPTH_LANES=('pretrain3-best',)
ALL_LANES=CHEAP_LANES+TV_LANES+DEPTH_LANES
STRONG=False
ACTIVE_LANE=None


def public(report,name):l.public(report,name)


def download(name,directory,*,run=None):
    directory=Path(directory)
    subprocess.run(['gh','run','download',str(run or os.environ['GITHUB_RUN_ID']),'--name',name,'--dir',str(directory)],check=True)
    return directory


def specs():
    arms=ORIGINAL_ARM_SPECS()
    sources=['stack_token_inner_OOF','stack_native_inner_OOF_GBM']
    if STRONG:
        for objective in ('fpr_budget','max_span_f1'):
            arms['stack_native_stronger_inner_OOF__'+objective]={
                'source':'stack_native_stronger_inner_OOF','geometry':'native','objective':objective,
                'category':'stacking','eligible_for_final_ensemble':objective=='fpr_budget'}
        sources.append('stack_native_stronger_inner_OOF')
    for source in sources:
        for family in ('no_unit_merge','clause_scale_merge'):
            for objective in ('fpr_budget','max_span_f1'):
                arm=dict(arms[source+'__'+objective]);arm['decoder_family']=family
                arms[source+'__'+family+'__'+objective]=arm
    for arm,spec in arms.items():
        spec['base_arm']=arm;spec['calibration_budget']=.40 if spec['objective']=='fpr_budget' else None
    return arms


def prepare():
    directory=download('v7-wave2-full-report',OUT/'wave2-complete',run=WAVE2_RUN)
    report=l.read(directory/'result.json')
    if not report['all8profiles_full5fold']:
        raise ValueError('wave3 decision requires all8complete5fold wave2 profiles; partial is not a low score')
    candidates=[{'profile':r['profile'],'arm':a,'SpanF1':p['SpanF1'],'tokenFPR':p['tokenFPR'],
                 'metrics':p['metrics'],'specification':p['specification']}
                for r in report['summaries'] for a,p in r['arms'].items() if p['specification']['source']!='DL']
    any_best=max(candidates,key=lambda x:(x['SpanF1'],-x['tokenFPR'],x['profile'],x['arm']))
    working=report['best_full_wave_eligible_arm_at_actual_FPR_le_0_40']
    positive=any_best['SpanF1']>.372
    core=recipe_for(working['profile'])
    lanes={}
    for epochs in (6,8,10):
        recipe=deepcopy(core);recipe.update(gold_replay_epochs=epochs,measurement_scope=WAVE,calibration_tokenFPR_budget=.40)
        lanes[f'gold-e{epochs}']={'recipe':recipe,'initializer':'wave2-common20k2e','replay':'original-goldstyle',
            'reuses_completed_bases':epochs==6,'scientific_change':f'gold epochs={epochs}; weight/loss/replay/init fixed'}
    lanes['gold-e6-tv0']={**deepcopy(lanes['gold-e6']),'replay':'own-A-exact-matched-bin-counts',
        'reuses_completed_bases':False,'scientific_change':'TV0 replay-pair allocation; epochs6 and weight/loss/init unchanged'}
    depth_recipe=recipe_for(any_best['profile']);depth_recipe.update(synthetic_epochs=3,measurement_scope=WAVE,calibration_tokenFPR_budget=.40)
    lanes['pretrain3-best']={'recipe':depth_recipe,'initializer':'wave3-common20k2plus1e','replay':'original-goldstyle',
        'reuses_completed_bases':False,'scientific_change':'only shared synthetic depth2->3 passes; same best-ANY wave2 gold recipe'}
    shared=recipe_for('wave2-shared-20k-ce2');shared.update(synthetic_epochs=1,measurement_scope=WAVE)
    plan={'schema':'v7-wave3-decision-v1','wave':WAVE,'provenance':provenance(),
        'wave2_full_report_run':WAVE2_RUN,'wave2_full_report_sha256':sha256(directory/'result.json'),
        'wave2_all8profiles_full5fold':True,'selected_branch':'any_full_arm_gt_0_372' if positive else 'all_full_arms_le_0_372',
        'positive_branch':positive,'best_wave2_any_arm_control':any_best,'best_wave2_budgeted_control':working,
        'wave2_entry_rule_historical':'ANY full wave2 arm>.372 selected this accepted wave3 composition, not quality success',
        'selection_rule':'Full wave3 SpanF1 at actual tokenFPR<=.40 only; C-budget.40 and equal-F1 preference.38; never unrestricted for VAL/wave4',
        'selected_parent_profile':working['profile'],'depth_parent_profile':any_best['profile'],
        'lanes':lanes,'shared_recipe':shared,'parallel_base_jobs_max':10,
        'ordered_stages':['gold e6/e8/e10 and separate decoder families','TV0 replay at e6','common additional third synthetic pass if ANY>.372','stronger A-inner-OOF meta on frozen base emissions'],
        'pretrain_reference':{'run':WAVE2_INITIALIZER_RUN,'artifact':'v7-wave2-shared-pretrain','actual_updates':5004,'actual_epochs':2,'actual_presentations':40032},
        'new_common_pretrain_artifacts':1 if positive else 0,'new_common_synthetic_updates':2502 if positive else 0,
        'positive_branch_cumulative_epochs':3 if positive else 2,
        'positive_branch_additional_phase_has_fresh_optimizer_and_scheduler':positive,
        'uninterrupted_original3epoch_schedule_claimed':False,'first_two_synthetic_passes_repeated':False,
        'stronger_native_A_inner_OOF_meta_parameters':STRONGER,
        'architecture_changed':False,'target_SpanF1':.45,'contract':{'SpanF1_min':.5,'tokenFPR_max':.4},
        'VAL_or_held_opened':False,'all_pass':True}
    write_json(OUT/'decision/result.json',plan);public(plan,'wave3-decision')
    w.output('positive_branch','true' if positive else 'false')
    w.output('meta_lanes',json.dumps(list(ALL_LANES if positive else CHEAP_LANES+TV_LANES)))
    return plan


def configure(lane=None,*,shared=False,strong=False):
    global ACTIVE_LANE,STRONG
    decision=l.read(download('v7-wave3-decision',OUT/'decision')/'result.json')
    ACTIVE_LANE=lane;STRONG=strong
    l.OUT=OUT;w.OUT=OUT
    l.RECIPE=decision['shared_recipe'] if shared else decision['lanes'][lane]['recipe'] if lane else recipe_for(decision['selected_parent_profile'])
    l.ITERATION='wave3-'+('common-third-pass' if shared else lane or 'collection')
    w.arm_specs=specs;w.replay_for=replay_for
    return decision


def progress_for(name,section=None):
    def progress(point):
        record={'schema':'v7-wave3-training-progress-v1','wave':WAVE,'provenance':provenance(),
            'iteration':l.ITERATION,'lane':ACTIVE_LANE,'base_node':name,'section':section,
            'optimizer_updates':point['optimizer_updates'],'point':point,
            'actual_committed_engine_step':True,'quality_result':None,'VAL_or_held_opened':False,'all_pass':True}
        if section is not None:record['cumulative_synthetic_updates']=PARENT_UPDATES+point['optimizer_updates']
        try:public(record,f'wave3-{l.ITERATION}-{name}-progress-{point["optimizer_updates"]}')
        except (subprocess.SubprocessError,OSError):pass
        print(json.dumps(record),flush=True)
    return progress


def tv0_replay_pairs(retained,fitting):
    """Keep120rows/60opposite-context pairs; exactly one donor cycle per own A.

    More multi-error pairs supply enough positive slots for exact integer bins.
    This CHANGES the error-arm/world mixture, recorded as a generator arm, not
    a pure causal length-only ablation. Short controls remain separate (~5%).
    """
    from spanver.v7_goldstyle import style_profile
    population=len(style_profile(fitting)['examples'])
    target=next(n for n in range(60,181) if n-max(1,n//20)==population)
    grouped=defaultdict(list)
    for row in retained:grouped[(row['source_group'],row['provenance']['arm'])].append(row)
    buckets=defaultdict(list)
    for key,rows in sorted(grouped.items(),key=lambda kv:digest(['wave3-TV0',l.SEED,kv[0]])):
        cost=len(rows[0]['provenance']['mutations'])
        buckets[(cost,rows[0]['provenance']['arm'])].append(rows)
    extra=target-60;n3,n2=divmod(extra,2);n1=60-n3-n2
    chosen=buckets[(3,'multi_error')][:n3]+buckets[(2,'multi_error')][:n2]
    singles=('number','entity','contradiction','omission','invention')
    for i in range(n1):chosen.append(buckets[(1,singles[i%5])][i//5])
    replay=[r for pair in chosen for r in sorted(pair,key=lambda r:r['provenance']['variant'])]
    return replay,{'original_replay_rows':120,'selected_replay_rows':len(replay),'opposite_context_pairs':len(chosen),
        'target_matched_slots':population,'target_all_slots_including_short_controls':target,
        'multi_error_pairs_3slots':n3,'multi_error_pairs_2slots':n2,'single_error_pairs':n1,
        'complete_worlds_instead_of_pairs_claimed':False,'arm_world_mixture_changed':True,
        'pure_length_only_causal_ablation_claimed':False}


def replay_for(gold,retained,fitting,excluded):
    if ACTIVE_LANE!='gold-e6-tv0':return ORIGINAL_REPLAY(gold,retained,fitting,excluded)
    from spanver.v7_goldstyle import adapt_replay
    from tools.data_quality import inspect_strict
    selected,selection=tv0_replay_pairs(retained,fitting)
    replay,audit=adapt_replay(selected,fitting,admitted_gold=gold,excluded_ids=excluded)
    qc=inspect_strict(replay)
    if not qc['ok']:raise ValueError('TV0 replay failed existing coordinate/TRAIN QC')
    audit['strict_coordinate_QC']={k:v for k,v in qc.items() if k not in {'examples','repeated_pair_ids'}}
    audit['TV0_pair_allocation']=selection
    return replay,audit


def shared_model(decision,lane):
    if decision['lanes'][lane]['initializer']=='wave2-common20k2e':
        path=download('v7-wave2-shared-pretrain',OUT/'pretrain',run=WAVE2_INITIALIZER_RUN)
        receipt=l.read(path/'shared-receipt.json')
        report=w.pinned_file(path,'pretrain.json',receipt['pretrain_report_sha256'])
    else:
        path=download('v7-wave3-shared-pretrain',OUT/'pretrain')
        report=w.pinned_file(path,'pretrain.json',os.environ['SPANVER_V7_PRETRAIN_RECEIPT_SHA256'])
    if sha256(path/'model.safetensors')!=report['model_file']['sha256']:
        raise ValueError('common pretrain model weight bytes differ')
    return report


def pretrain(section):
    from safetensors.torch import load_file,save_file
    from tools.v7_engineering_pilot import offline
    decision=configure(shared=True)
    directory=OUT/f'shared/section-{section}';directory.mkdir(parents=True)
    previous=download(f'v7-wave3-shared-section-{section-1}',OUT/'parent') if section else None
    parent=l.read(previous/'section-result.json') if previous else None
    reference=download('v7-wave2-shared-pretrain',OUT/'reference2e',run=WAVE2_INITIALIZER_RUN)
    old_receipt=l.read(reference/'shared-receipt.json');old=w.pinned_file(reference,'pretrain.json',old_receipt['pretrain_report_sha256'])
    if sha256(reference/'model.safetensors')!=old['model_file']['sha256']:raise ValueError('parent2epoch weight bytes differ')
    gold,gold_info=l.load_gold(OUT/'inputs-gold');synthetic,_=l.load_synthetic(OUT/'generation',download=True,pairs=20016)
    retained,isolation=isolate_fit(gold+synthetic,[r['pair_id'] for r in synthetic],[r['pair_id'] for r in gold])
    model,tokenizer,upstream=l.provision_small();initial=directory/'initial-model.safetensors'
    source=previous/'initial-model.safetensors' if previous else reference/'model.safetensors'
    expected=parent['initial_model_file_sha256'] if parent else old['model_file']['sha256']
    if sha256(source)!=expected:raise ValueError('saved common initialization weight bytes differ')
    shutil.copyfile(source,initial);model.load_state_dict(load_file(str(initial),device='cpu'),strict=True)
    encoded=l.Encoded(retained,tokenizer,directory)
    phases=[{'phase':'additional_synthetic_epoch3','epochs':1,'members':[{'pair_id':r['pair_id'],'source':'synthetic','weight':1.} for r in retained]}]
    identity={'gold':gold_info,'generation_report_sha256':sha256(ROOT/l.SYNTHETIC_SOURCES[20016]['report']),
        'synthetic_isolation_from_all_gold':isolation,'parent20k2e_model_file':old['model_file']}
    resume=None if previous is None else {'fit_report':parent['fit'],'consumed_path':previous/'fit/consumed-ids.json','checkpoint_directory':previous/'fit/checkpoint'}
    with offline():
        fit=l.fit(model,encoded,phases,{'name':'synthetic-pretrain','gold_fit_ids':[]},directory/'fit',seconds=None,
            input_identity=identity,checkpoint=True,resume_from=resume,max_new_updates=SECTION,progress=progress_for('synthetic-third-pass',section))
    report={'schema':'v7-wave3-pretrain-section-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,
        'section':section,'fit':fit,'initial_model_file_sha256':sha256(initial),'recipe':l.RECIPE,
        'cumulative_synthetic_updates':PARENT_UPDATES+fit['optimizer_updates'],
        'parent2epoch_model_file':old['model_file'],'first_two_passes_repeated':False,
        'additional_phase_started_with_fresh_AdamW_scheduler':True,'VAL_or_held_opened':False,'all_pass':True}
    write_json(directory/'section-result.json',report);public(report,f'wave3-pretrain-section-{section}')
    if section==1:
        if not fit['complete_schedule'] or fit['optimizer_updates']!=2502 or fit['committed_counts']['synthetic_pairs']!=20016:
            raise ValueError('whole additional20016-pair pass required; never call a prefix epoch3')
        final=OUT/'shared-pretrain';final.mkdir()
        save_file({n:t.detach().contiguous() for n,t in model.state_dict().items()},str(final/'model.safetensors'))
        common={**report,'schema':'v7-wave3-shared-pretrain-v1','upstream':upstream,'inputs':identity,
            'model_file':{'sha256':sha256(final/'model.safetensors'),'bytes':(final/'model.safetensors').stat().st_size},
            'actual_cumulative_synthetic_epochs':3,'actual_cumulative_presentations':60048,'actual_cumulative_updates':7506,
            'new_common_artifacts':1,'new_synthetic_updates':2502,'gold_labels_used_for_synthetic_fit':False}
        write_json(final/'pretrain.json',common);w.output('receipt_sha256',sha256(final/'pretrain.json'));public(common,'wave3-shared-pretrain')


def base(lane,fold,node_name):
    decision=configure(lane);pre=shared_model(decision,lane)
    gold,_=l.load_gold(OUT/'inputs-gold');synthetic,_=l.load_synthetic(OUT/'generation',download=True,pairs=20016)
    retained,_=isolate_fit(gold+synthetic,[r['pair_id'] for r in synthetic],[r['pair_id'] for r in gold])
    chain=nested_graph(gold)['chains'][fold];inner=None if node_name=='refit-A' else int(node_name[-1])
    node=chain['refit_A'] if inner is None else chain['inner_OOF'][inner];fitting,_=isolate_fit(gold,node['fit_gold_ids'],node['excluded_gold_ids'])
    style=None
    if l.RECIPE['goldstyle']:
        _,audit=replay_for(gold,retained,fitting,node['excluded_gold_ids'])
        style={'style_views':[{'outer_fold':fold,'inner_fold':inner,'fit_A_pairs':len(fitting),'style_audit_sha256':digest(audit)}]}
    unused,tokenizer,_=l.provision_small();del unused;gc.collect()
    numerical_fit=l.fit
    def measured_fit(*args,**kwargs):kwargs['progress']=progress_for(f'outer-{fold}-{node_name}');return numerical_fit(*args,**kwargs)
    l.fit=measured_fit
    directory=OUT/f'bases/{lane}/{fold}/{node_name}'
    record,summary=w.fit_base(gold,retained,chain,node,pre,tokenizer,directory,inner=inner,style_admission=style)
    write_json(directory/'base-result.json',{'record':record,'summary':summary})
    public({'schema':'v7-wave3-base-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,'lane':lane,
        'outer_fold':fold,'base_node':node_name,'summary':summary,'pretrain_model_file':pre['model_file'],
        'VAL_or_held_opened':False,'all_pass':True},f'wave3-base-{lane}-{fold}-{node_name}')


def legacy_fold(fold):
    run=WAVE2_RUN if fold==1 else WAVE2_INITIALIZER_RUN
    return download(f'v7-wave2-wave2-ce-w2-e6-goldstyle-outer-{fold}',OUT/f'legacy/{fold}',run=run)


def load_bases(lane,fold):
    result={}
    if lane=='gold-e6':
        path=legacy_fold(fold);summary=l.read(path/'fold-result.json')
        for i,name in enumerate(('refit-A','inner-0','inner-1','inner-2')):
            result[name]={'record':l.read(path/name/'base-emissions-and-membership.json'),
                          'summary':summary['refit_actual_counts'] if i==0 else summary['inner_actual_counts'][i-1]}
    else:
        for name in ('refit-A','inner-0','inner-1','inner-2'):
            path=download(f'v7-wave3-{lane}-base-{fold}-{name}',OUT/f'bases/{lane}/{fold}/{name}')
            result[name]=l.read(path/'base-result.json')
    return result


def calibrate(fitting,calibration,targets,sources,encoder_geometry,directory):
    from spanver.evaluate import metrics
    from spanver import v7_candidate_stacking as native
    from spanver.v7_decoding import goldstyle_decoder_grid,DECODER_GRID,BASE_DECODER,decode_policy
    from tools.v7_diagnostics import choose,length_histograms
    configs,style=goldstyle_decoder_grid(fitting);native_configs,nstyle=native.goldstyle_decoder_grid(fitting)
    short=(dict(BASE_DECODER),{**BASE_DECODER,'pooling':'word_mean'})
    clause=[c for c in configs if c.get('merge_scope')=='clause']
    nf={'joint':None,'short_error_control':tuple(c for c in native.CONFIGS if c['min_span_tokens']==1),
        'no_unit_merge':native.CONFIGS,'clause_scale_merge':tuple(c for c in native_configs if c.get('unit_decoder',{}).get('merge_scope')=='clause')}
    tf={'joint':None,'short_error_control':short,'no_unit_merge':DECODER_GRID,'clause_scale_merge':clause}
    policies={};predictions={};raw={};arms={}
    for source,scored in sources.items():
        geometry=next(s['geometry'] for s in specs().values() if s['source']==source)
        policies[source]=(choose(calibration,scored,directory/'calibration',source,configs=configs,families=tf) if geometry=='token' else
                          w.native_choose(calibration,scored,directory/'calibration'/source,configs=native_configs,families=nf))
    # New wave3 evaluation budget. Historical wave2 defaults stay immutable;
    # native_choose above only materialises its already-frozen C grid/counts.
    import numpy as np
    from spanver.v7_budget_selection import select_policy
    for source in sources:
        geometry=next(s['geometry'] for s in specs().values() if s['source']==source)
        root=directory/'calibration'
        counts_file=root/(source+'-C-counts.npz') if geometry=='token' else root/source/'C-counts.npz'
        grid_file=root/(source+'-C-grid.json') if geometry=='token' else root/source/'C-grid.json'
        with np.load(counts_file,allow_pickle=False) as packet:totals=packet['counts'].sum(axis=1)
        candidates=l.read(grid_file)
        policies[source]={family:{objective:select_policy(candidates,totals,geometry=geometry,family=family,budget=budget)
            for objective,budget in (('fpr_budget',.40),('max_span_f1',None))}
            for family in (tf if geometry=='token' else nf)}
    for arm,spec in specs().items():
        source=spec['source'];policy=policies[source][spec.get('decoder_family','joint')][spec['objective']]
        control=policies[source]['short_error_control'][spec['objective']]
        decoder=decode_policy if spec['geometry']=='token' else native.decode_policy
        predictions[arm]={r['pair_id']:decoder(r['model_output'],sources[source][r['pair_id']],policy) for r in targets}
        raw[arm]={r['pair_id']:decoder(r['model_output'],sources[source][r['pair_id']],control) for r in targets}
        arms[arm]={'specification':spec,'policy':policy,'outer_metrics':metrics(targets,lambda r:predictions[arm][r['pair_id']])}
    write_json(directory/'T-predictions.json',predictions);write_json(directory/'T-raw-short-error-controls.json',raw)
    write_json(directory/'C-T-all-arm-emissions.json',sources)
    return arms,{'token':style,'native':nstyle}


def fold_measure(lane,fold,phase):
    import numpy as np
    from spanver.v7_stacking import validate_exclusions,fit_meta,apply_meta
    from spanver import v7_candidate_stacking as native
    decision=configure(lane,strong=phase=='meta');gold,gold_info=l.load_gold(OUT/'inputs-gold');chain=nested_graph(gold)['chains'][fold]
    directory=OUT/f'folds/{phase}/{lane}/{fold}';directory.mkdir(parents=True)
    bases=load_bases(lane,fold);refit=bases['refit-A']['record'];records=[bases[f'inner-{i}']['record'] for i in range(3)]
    valid=validate_exclusions(gold,chain,records,{k:v for k,v in refit.items() if k in ('fit_gold_ids','shared_pretrain_gold_labels_used','scores')})
    by_id={r['pair_id']:r for r in gold};fitting=[by_id[i] for i in chain['A_fit_ids']]
    calibration=[by_id[i] for i in chain['C_calibration_ids']];targets=[by_id[i] for i in chain['outer_target_ids']]
    predict_rows=[by_id[i] for i in chain['refit_A']['predict_ids']]
    if phase=='meta':
        ordinary='tv' if lane=='gold-e6-tv0' else 'depth' if lane=='pretrain3-best' else 'cheap'
        path=download(f'v7-wave3-{ordinary}-{lane}-outer-{fold}',OUT/f'ordinary/{lane}/{fold}')
        sources=l.read(path/'C-T-all-arm-emissions.json')
    elif lane=='gold-e6':sources=l.read(OUT/f'legacy/{fold}/C-T-all-arm-emissions.json')
    else:
        head,matrix=fit_meta(fitting,records);write_json(directory/'token-meta-head.json',head)
        np.savez_compressed(directory/'A-inner-OOF-token-meta-matrix.npz',**matrix)
        sources={'stack_token_inner_OOF':apply_meta(refit['scores']['encoder'],refit['scores']['lexical'],head),'lexical_native_only':refit['native_lexical']}
        for include_DL,name in ((True,'stack_native_inner_OOF_GBM'),(False,'stack_native_lexical_geometry_no_DL')):
            head,matrix=native.fit_meta(fitting,records,include_DL=include_DL)
            write_json(directory/(name+'-head.json'),head);np.savez_compressed(directory/(name+'-A-inner-matrix.npz'),**matrix)
            sources[name]=native.apply_meta(predict_rows,refit['scores']['encoder'],refit['native_lexical'],head)
    if phase=='meta':
        original=native.PARAMETERS
        try:
            native.PARAMETERS=STRONGER;head,matrix=native.fit_meta(fitting,records,include_DL=True)
            write_json(directory/'stronger-native-head.json',head);np.savez_compressed(directory/'stronger-A-inner-meta-matrix.npz',**matrix)
            sources['stack_native_stronger_inner_OOF']=native.apply_meta(predict_rows,refit['scores']['encoder'],refit['native_lexical'],head)
        finally:native.PARAMETERS=original
    for spec in specs().values():
        source=spec['source']
        if source in sources:continue
        weight=spec['lexical_weight'];sources[source]={pid:{'offsets':score['offsets'],'probabilities':[(1-weight)*a+weight*b for a,b in
            zip(score['probabilities'],refit['scores']['lexical'][pid]['probabilities'])]} for pid,score in refit['scores']['encoder'].items()}
    arms,decoder_style=calibrate(fitting,calibration,targets,sources,refit['scores']['encoder'],directory)
    write_json(directory/'executed-DAG.json',chain)
    report={'schema':'v7-wave3-gold-fold-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,'lane':lane,'phase':phase,'outer_fold':fold,
        'roles':{'A':len(fitting),'C':len(calibration),'T':len(targets)},'actual_base_counts':{k:v['summary'] for k,v in bases.items()},
        'graph_validation':valid,'meta_only_A_inner_OOF':True,'arms':arms,'decoder_A_style':decoder_style,
        'initializer':decision['lanes'][lane]['initializer'],'new_encoder_updates_in_this_measurement':0,
        'architecture_changed':False,'VAL_or_held_opened':False,'all_pass':True}
    write_json(directory/'fold-result.json',report);public(report,f'wave3-{phase}-{lane}-outer-{fold}')


def current_artifacts():
    result=[];page=1
    while True:
        batch=l.gh(f"actions/runs/{os.environ['GITHUB_RUN_ID']}/artifacts?per_page=100&page={page}")['artifacts']
        result.extend(batch)
        if len(batch)<100:return result
        page+=1


def collect(phase):
    from tools.v7_diagnostics import summarize,historical_reference
    decision=configure(strong=phase=='meta');gold,_=l.load_gold(OUT/'inputs-gold')
    lanes=CHEAP_LANES if phase=='cheap' else TV_LANES if phase=='tv' else DEPTH_LANES if phase=='depth' else ALL_LANES
    available={a['name'] for a in current_artifacts()}
    lanes=tuple(lane for lane in lanes if lane!='pretrain3-best' or decision['positive_branch'])
    summaries=[];anchor=historical_reference()
    for lane in lanes:
        if lane=='pretrain3-best' and not decision['positive_branch']:continue
        predictions={a:{} for a in specs()};folds=[];directory=OUT/f'OOF/{phase}/{lane}';directory.mkdir(parents=True)
        for fold in range(5):
            name=f'v7-wave3-{phase}-{lane}-outer-{fold}'
            if name not in available:continue
            path=download(name,OUT/f'folds/{phase}/{lane}/{fold}')
            if not (path/'fold-result.json').is_file():continue
            folds.append(l.read(path/'fold-result.json'));values=l.read(path/'T-predictions.json')
            for arm in predictions:predictions[arm].update(values[arm])
        evaluated=[r for r in gold if r['pair_id'] in predictions[next(iter(predictions))]]
        if not evaluated:continue
        arms=summarize(evaluated,predictions,directory/'metrics')
        for arm,point in arms.items():point['specification']=specs()[arm]
        report={'schema':'v7-wave3-OOF-v1','wave':WAVE,'provenance':provenance(),'lane':lane,'phase':phase,
            'complete_five_fold_OOF':len(evaluated)==551 and len(folds)==5,'OOF_pairs':len(evaluated),'OOF_spans':sum(len(r['spans']) for r in evaluated),
            'arms':arms,'best_wave2_any_arm_control':decision['best_wave2_any_arm_control'],'best_wave2_budgeted_control':decision['best_wave2_budgeted_control'],
            'GBM_historical_reference':anchor,'initializer':decision['lanes'][lane]['initializer'],
            'gold_recipe':decision['lanes'][lane]['recipe'],'VAL_or_held_opened':False,'architecture_changed':False,'all_pass':True}
        write_json(directory/'OOF-predictions.json',predictions);write_json(directory/'result.json',report)
        summaries.append(report);public(report,f'wave3-{phase}-{lane}-OOF')
    lines=['# V7 — волна3: отдельные вклады / '+phase,'','|Профиль / scope|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---|---:|---:|---|']
    control=decision['best_wave2_budgeted_control'];m=control['span_counts']
    lines.append(f"|Лучший рабочий arm волны2|{control['arm']}|{control['SpanF1']:.6f}|{control['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    control=decision['best_wave2_any_arm_control'];m=control['metrics']['span_level']
    lines.append(f"|Лучший ANY arm волны2 / unrestricted|{control['arm']}|{control['SpanF1']:.6f}|{control['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    lines.append(f"|GBM anchor|historical stack_gbm|{anchor['SpanF1']:.6f}|{anchor['tokenFPR']:.6f}|"+'–'.join(map(str,anchor['span_TP_FP_FN']))+'|')
    for report in summaries:
        for arm,p in report['arms'].items():
            m=p['metrics']['span_level'];scope='FULL5' if report['complete_five_fold_OOF'] else 'PARTIAL'
            lines.append(f"|{report['lane']} / {scope}|{arm}|{p['SpanF1']:.6f}|{p['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    root=OUT/f'OOF/{phase}';root.mkdir(parents=True,exist_ok=True);(root/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    from spanver.v7_budget_selection import bounded_candidates,winner_key
    eligible=bounded_candidates(summaries);best=max(eligible,key=winner_key) if eligible else None
    write_json(root/'all-lanes.json',{'phase':phase,'summaries':summaries,
        'primary_calibration_budget':.40,'best_bounded_arm':best,'main_metric':'full OOF SpanF1 at actual tokenFPR<=.40',
        'unrestricted_is_diagnostic_only':True,
        'all_available_lanes_complete':len(summaries)==len(lanes) and all(r['complete_five_fold_OOF'] for r in summaries)})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=('prepare','pretrain','base','fold','collect'),required=True)
    parser.add_argument('--section',type=int,choices=range(2));parser.add_argument('--fold',type=int,choices=range(5))
    parser.add_argument('--lane',choices=ALL_LANES);parser.add_argument('--phase',choices=('cheap','tv','depth','meta'))
    parser.add_argument('--node',choices=('refit-A','inner-0','inner-1','inner-2'))
    args=parser.parse_args();l.OUT=OUT
    try:
        if args.stage=='prepare':return prepare()
        if args.stage=='pretrain':return pretrain(args.section)
        if args.stage=='base':return base(args.lane,args.fold,args.node)
        if args.stage=='fold':return fold_measure(args.lane,args.fold,args.phase)
        return collect(args.phase)
    except BaseException as error:
        path=OUT/'failure';path.mkdir(parents=True,exist_ok=True);raw=traceback.format_exc();(path/'traceback.txt').write_text(raw)
        report={'schema':'v7-wave3-failure-v1','provenance':provenance(),'stage':args.stage,'section':args.section,'outer_fold':args.fold,
            'base_node':args.node,'lane':args.lane,'phase':args.phase,'error_type':type(error).__name__,'trace_sha256':hashlib.sha256(raw.encode()).hexdigest(),
            'quality_result':None,'VAL_or_held_opened':False,'all_pass':False}
        write_json(path/'result.json',report)
        try:public(report,'wave3-failure')
        except Exception:pass
        raise


if __name__=='__main__':main()
