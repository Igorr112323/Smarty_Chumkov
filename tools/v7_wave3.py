# SPDX-License-Identifier: MIT
# Measured V7 wave3, unchanged encoder; existing data/model byte integrity only.
"""Full wave2 numbers -> common20k/3epoch CE -> best gold profile + stronger meta.

Twenty separately retained own-A/inner-A base jobs, max8in parallel. Every
stacking head uses only A-inner-OOF; C alone selects the policy; T only reports.
No code-gate run, source repinning, held read, VAL read or runtime promotion.
"""
import argparse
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
from tools.v7_wave2_recipes import PROFILES
from spanver.v7_inputs import digest,isolate_fit,nested_graph

OUT=ROOT/'out/v7-wave3'
WAVE='wave3-full20k3e-best-profile'
UPDATES=7506
SECTION=1251
WAVE2_RUN=48223495408
STRONGER={'max_iter':240,'max_leaf_nodes':15,'min_samples_leaf':10,'l2_regularization':.5,'learning_rate':.05,
          'early_stopping':False,'random_state':20261203}
ORIGINAL_ARM_SPECS=w.arm_specs


def public(report,name):l.public(report,name)


def download(name,directory,*,run=None):
    directory=Path(directory)
    subprocess.run(['gh','run','download',str(run or os.environ['GITHUB_RUN_ID']),'--name',name,'--dir',str(directory)],check=True)
    return directory


def specs():
    arms=ORIGINAL_ARM_SPECS()
    for objective in ('fpr_budget','max_span_f1'):
        arms['stack_native_stronger_inner_OOF__'+objective]={
            'source':'stack_native_stronger_inner_OOF','geometry':'native','objective':objective,
            'category':'stacking','eligible_for_final_ensemble':objective=='fpr_budget'}
    return arms


def prepare():
    directory=download('v7-wave2-full-report',OUT/'wave2-complete',run=WAVE2_RUN)
    report=l.read(directory/'result.json')
    if not report['all8profiles_full5fold']:
        raise ValueError('wave3 decision requires all8complete5fold wave2 profiles; partial is not a low score')
    candidates=[{'profile':r['profile'],'arm':a,'SpanF1':p['SpanF1'],'tokenFPR':p['tokenFPR'],
                 'metrics':p['metrics'],'specification':p['specification']}
                for r in report['summaries'] for a,p in r['arms'].items()
                if p['specification']['source']!='DL']
    best=max(candidates,key=lambda x:(x['SpanF1'],-x['tokenFPR'],x['profile'],x['arm']))
    # The seven already complete original profiles include measured full OOF
    # SpanF1>.372 (with unrestricted FPR reported separately). Never call these
    # "all<=.372" by silently excluding their maxF1 diagnostic measurements.
    if best['SpanF1']<=.372:
        raise ValueError('these immutable wave2 results do not select the prepared >.372 branch')
    shared=recipe_for('wave2-shared-20k-ce2')
    shared.update(synthetic_epochs=3,measurement_scope=WAVE,pretrain_training_seconds=None)
    gold=recipe_for(best['profile']);gold.update(synthetic_epochs=3,measurement_scope=WAVE)
    plan={'schema':'v7-wave3-decision-v1','wave':WAVE,'provenance':provenance(),
        'wave2_full_report_run':WAVE2_RUN,'wave2_full_report_sha256':sha256(directory/'result.json'),
        'wave2_all8profiles_full5fold':True,'selected_branch':'best_full_arm_gt_0_372',
        'best_wave2_arm_control':best,'best_wave2_budgeted_control':report['best_full_wave_eligible_arm_at_actual_FPR_le_0_40'],
        'selection_rule':'best full SpanF1; unrestricted actual FPR is retained and does NOT waive the contract',
        'selected_parent_profile':best['profile'],'shared_recipe':shared,'gold_recipe':gold,
        'common_synthetic_pairs':20016,'common_synthetic_epochs':3,'common_updates':UPDATES,
        'shared_fit_count':1,'parallel_base_jobs_max':8,'real_base_jobs':20,
        'stronger_native_A_inner_OOF_meta_parameters':STRONGER,
        'architecture_changed':False,'target_SpanF1':.45,'contract':{'SpanF1_min':.5,'tokenFPR_max':.4},
        'VAL_or_held_opened':False,'all_pass':True}
    write_json(OUT/'decision/result.json',plan);public(plan,'wave3-decision')
    return plan


def configure(shared=False):
    decision=l.read(download('v7-wave3-decision',OUT/'decision')/'result.json')
    l.OUT=OUT;w.OUT=OUT;l.RECIPE=decision['shared_recipe' if shared else 'gold_recipe']
    l.ITERATION='wave3-shared-20k-ce3' if shared else 'wave3-'+decision['selected_parent_profile'].removeprefix('wave2-')
    w.arm_specs=specs
    return decision


def progress_for(name,section=None):
    def progress(point):
        record={'schema':'v7-wave3-training-progress-v1','wave':WAVE,'provenance':provenance(),
            'iteration':l.ITERATION,'base_node':name,'section':section,'optimizer_updates':point['optimizer_updates'],
            'point':point,'actual_committed_engine_step':True,'quality_result':None,'VAL_or_held_opened':False,'all_pass':True}
        try:public(record,f'wave3-{name}-progress-{point["optimizer_updates"]}')
        except (subprocess.SubprocessError,OSError):pass  # committed training is not reset for telemetry
        print(json.dumps(record),flush=True)
    return progress


def pretrain(section):
    from safetensors.torch import load_file,save_file
    from tools.v7_engineering_pilot import offline
    configure(shared=True)
    directory=OUT/f'shared/section-{section}';directory.mkdir(parents=True)
    previous=download(f'v7-wave3-shared-section-{section-1}',OUT/'parent') if section else None
    parent=l.read(previous/'section-result.json') if previous else None
    gold,gold_info=l.load_gold(OUT/'inputs-gold');synthetic,_=l.load_synthetic(OUT/'generation',download=True,pairs=20016)
    retained,isolation=isolate_fit(gold+synthetic,[r['pair_id'] for r in synthetic],[r['pair_id'] for r in gold])
    model,tokenizer,upstream=l.provision_small();initial=directory/'initial-model.safetensors'
    if previous:
        if sha256(previous/'initial-model.safetensors')!=parent['initial_model_file_sha256']:
            raise ValueError('saved common initialization weight bytes differ')
        shutil.copyfile(previous/'initial-model.safetensors',initial)
        model.load_state_dict(load_file(str(initial),device='cpu'),strict=True)
    else:save_file({n:t.detach().contiguous() for n,t in model.state_dict().items()},str(initial))
    encoded=l.Encoded(retained,tokenizer,directory)
    phases=[{'phase':'synthetic','epochs':3,'members':[{'pair_id':r['pair_id'],'source':'synthetic','weight':1.} for r in retained]}]
    identity={'gold':gold_info,'generation_report_sha256':sha256(ROOT/l.SYNTHETIC_SOURCES[20016]['report']),
              'synthetic_isolation_from_all_gold':isolation,'user_waived_old_research_and_semantic_wait':True}
    resume=None if previous is None else {'fit_report':parent['fit'],'consumed_path':previous/'fit/consumed-ids.json',
                                         'checkpoint_directory':previous/'fit/checkpoint'}
    with offline():
        fit=l.fit(model,encoded,phases,{'name':'synthetic-pretrain','gold_fit_ids':[]},directory/'fit',
            seconds=None,input_identity=identity,checkpoint=True,resume_from=resume,max_new_updates=SECTION,
            progress=progress_for('synthetic-pretrain',section))
    report={'schema':'v7-wave3-pretrain-section-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,
        'section':section,'fit':fit,'initial_model_file_sha256':sha256(initial),'recipe':l.RECIPE,
        'parent_report_sha256':sha256(previous/'section-result.json') if previous else None,
        'VAL_or_held_opened':False,'all_pass':True}
    write_json(directory/'section-result.json',report);public(report,f'wave3-pretrain-section-{section}')
    if section==5:
        # The actual full numerical schedule must finish, not a run-level PASS.
        if (fit['optimizer_updates']!=UPDATES or not fit['complete_schedule'] or
            fit['consumed_unique_synthetic_pairs']!=20016 or fit['committed_counts']['synthetic_pairs']!=60048 or
            fit['committed_counts']['gold_pairs']!=0):raise ValueError('full20kx3 actual updates/presentations required')
        final=OUT/'shared-pretrain';final.mkdir()
        save_file({n:t.detach().contiguous() for n,t in model.state_dict().items()},str(final/'model.safetensors'))
        common={'schema':'v7-wave3-shared-pretrain-v1','wave':WAVE,'provenance':provenance(),
            'fit':fit,'recipe':l.RECIPE,'upstream':upstream,'inputs':identity,
            'shared_fit_count':1,'actual_synthetic_epochs':3,'actual_synthetic_presentations':60048,
            'model_file':{'sha256':sha256(final/'model.safetensors'),'bytes':(final/'model.safetensors').stat().st_size},
            'gold_labels_used_for_synthetic_fit':False,'VAL_or_held_opened':False,'all_pass':True}
        write_json(final/'pretrain.json',common)
        w.output('receipt_sha256',sha256(final/'pretrain.json'))
        public(common,'wave3-shared-pretrain')


def shared_model():
    path=download('v7-wave3-shared-pretrain',OUT/'pretrain')
    report=w.pinned_file(path,'pretrain.json',os.environ['SPANVER_V7_PRETRAIN_RECEIPT_SHA256'])
    if sha256(path/'model.safetensors')!=report['model_file']['sha256']:
        raise ValueError('common pretrain model weight bytes differ')
    return report


def base(fold,node_name):
    decision=configure();pre=shared_model()
    gold,_=l.load_gold(OUT/'inputs-gold');synthetic,_=l.load_synthetic(OUT/'generation',download=True,pairs=20016)
    retained,_=isolate_fit(gold+synthetic,[r['pair_id'] for r in synthetic],[r['pair_id'] for r in gold])
    chain=nested_graph(gold)['chains'][fold];inner=None if node_name=='refit-A' else int(node_name[-1])
    node=chain['refit_A'] if inner is None else chain['inner_OOF'][inner]
    fitting,_=isolate_fit(gold,node['fit_gold_ids'],node['excluded_gold_ids'])
    style=None
    if l.RECIPE['goldstyle']:
        _,audit=w.replay_for(gold,retained,fitting,node['excluded_gold_ids'])
        style={'style_views':[{'outer_fold':fold,'inner_fold':inner,'fit_A_pairs':len(fitting),'style_audit_sha256':digest(audit)}]}
    unused,tokenizer,_=l.provision_small();del unused;gc.collect()
    numerical_fit=l.fit
    def measured_fit(*args,**kwargs):
        kwargs['progress']=progress_for(f'outer-{fold}-{node_name}')
        return numerical_fit(*args,**kwargs)
    l.fit=measured_fit
    directory=OUT/f'bases/{fold}/{node_name}'
    record,summary=w.fit_base(gold,retained,chain,node,pre,tokenizer,directory,inner=inner,style_admission=style)
    write_json(directory/'base-result.json',{'record':record,'summary':summary})
    public({'schema':'v7-wave3-base-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,
        'outer_fold':fold,'base_node':node_name,'summary':summary,'selected_parent_profile':decision['selected_parent_profile'],
        'pretrain_model_file':pre['model_file'],'VAL_or_held_opened':False,'all_pass':True},f'wave3-base-{fold}-{node_name}')


def fold_measure(fold):
    import numpy as np
    from spanver.v7_stacking import validate_exclusions,fit_meta,apply_meta
    from spanver import v7_candidate_stacking as native
    decision=configure();gold,gold_info=l.load_gold(OUT/'inputs-gold');chain=nested_graph(gold)['chains'][fold]
    directory=OUT/f'folds/{fold}';directory.mkdir(parents=True)
    bases={}
    for name in ('refit-A','inner-0','inner-1','inner-2'):
        own=download(f'v7-wave3-base-{fold}-{name}',OUT/f'bases/{fold}/{name}')
        bases[name]=l.read(own/'base-result.json')
    refit=bases['refit-A']['record'];records=[bases[f'inner-{i}']['record'] for i in range(3)]
    valid=validate_exclusions(gold,chain,records,{k:v for k,v in refit.items() if k in ('fit_gold_ids','shared_pretrain_gold_labels_used','scores')})
    by_id={r['pair_id']:r for r in gold};fitting=[by_id[i] for i in chain['A_fit_ids']]
    calibration=[by_id[i] for i in chain['C_calibration_ids']];targets=[by_id[i] for i in chain['outer_target_ids']]
    predict_rows=[by_id[i] for i in chain['refit_A']['predict_ids']]
    head,matrix=fit_meta(fitting,records);write_json(directory/'token-meta-head.json',head)
    np.savez_compressed(directory/'A-inner-OOF-token-meta-matrix.npz',**matrix)
    sources={'stack_token_inner_OOF':apply_meta(refit['scores']['encoder'],refit['scores']['lexical'],head),
             'lexical_native_only':refit['native_lexical']}
    for include_DL,name in ((True,'stack_native_inner_OOF_GBM'),(False,'stack_native_lexical_geometry_no_DL'),(True,'stack_native_stronger_inner_OOF')):
        original=native.PARAMETERS
        try:
            if name=='stack_native_stronger_inner_OOF':native.PARAMETERS=STRONGER
            head,matrix=native.fit_meta(fitting,records,include_DL=include_DL)
            write_json(directory/(name+'-meta-head.json'),head)
            np.savez_compressed(directory/(name+'-A-inner-meta-matrix.npz'),**matrix)
            sources[name]=native.apply_meta(predict_rows,refit['scores']['encoder'],refit['native_lexical'],head)
        finally:native.PARAMETERS=original
    for spec in specs().values():
        source=spec['source']
        if source in sources:continue
        weight=spec['lexical_weight']
        sources[source]={pid:{'offsets':score['offsets'],'probabilities':[(1-weight)*a+weight*b for a,b in
            zip(score['probabilities'],refit['scores']['lexical'][pid]['probabilities'])]} for pid,score in refit['scores']['encoder'].items()}
    measured=w.calibrate_and_measure(fitting,calibration,targets,sources,refit['scores']['encoder'],directory)
    write_json(directory/'executed-DAG.json',chain)
    report={'schema':'v7-wave3-gold-fold-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,'outer_fold':fold,
        'selected_parent_profile':decision['selected_parent_profile'],'gold_source':gold_info,
        'roles':{'A':len(fitting),'C':len(calibration),'T':len(targets)},'actual_base_counts':{k:v['summary'] for k,v in bases.items()},
        'graph_validation':valid,'meta_only_A_inner_OOF':True,'arms':measured['arms'],
        'fragmentation_diagnostics':measured['fragmentation_diagnostics'],
        'architecture_changed':False,'VAL_or_held_opened':False,'all_pass':True}
    write_json(directory/'fold-result.json',report);public(report,f'wave3-outer-{fold}')


def collect():
    from tools.v7_diagnostics import summarize,historical_reference
    decision=configure();gold,_=l.load_gold(OUT/'inputs-gold');predictions={a:{} for a in specs()};folds=[]
    directory=OUT/'OOF';directory.mkdir(parents=True)
    available={a['name'] for a in l.gh(f"actions/runs/{os.environ['GITHUB_RUN_ID']}/artifacts?per_page=100")['artifacts']}
    for fold in range(5):
        if f'v7-wave3-outer-{fold}' not in available:continue
        path=download(f'v7-wave3-outer-{fold}',OUT/f'folds/{fold}')
        if not (path/'fold-result.json').is_file():continue
        report=l.read(path/'fold-result.json');folds.append(report)
        values=l.read(path/'T-predictions.json')
        for arm in predictions:predictions[arm].update(values[arm])
    evaluated=[r for r in gold if r['pair_id'] in predictions[next(iter(predictions))]]
    if not evaluated:raise ValueError('no completed measured wave3 fold; no replacement score')
    complete=len(evaluated)==551 and len(folds)==5
    arms=summarize(evaluated,predictions,directory/'metrics')
    for arm,point in arms.items():point['specification']=specs()[arm]
    eligible=[(a,p) for a,p in arms.items() if specs()[a]['eligible_for_final_ensemble'] and p['tokenFPR']<=.4]
    winner=max(eligible,key=lambda x:(x[1]['SpanF1'],-x[1]['tokenFPR']))
    report={'schema':'v7-wave3-OOF-v1','wave':WAVE,'provenance':provenance(),'iteration':l.ITERATION,
        'complete_five_fold_OOF':complete,'OOF_pairs':len(evaluated),'OOF_spans':sum(len(r['spans']) for r in evaluated),
        'arms':arms,'best_wave2_arm_control':decision['best_wave2_arm_control'],
        'best_wave2_budgeted_control':decision['best_wave2_budgeted_control'],'GBM_historical_reference':historical_reference(),
        'winner_budgeted_arm':winner[0],'winner_budgeted_SpanF1':winner[1]['SpanF1'],'winner_budgeted_tokenFPR':winner[1]['tokenFPR'],
        'winner_gt_0_372':complete and winner[1]['SpanF1']>.372,'VAL_eligible_only_if_gt_0_372':complete and winner[1]['SpanF1']>.372,
        'VAL_or_held_opened':False,'architecture_changed':False,'all_pass':True}
    write_json(directory/'OOF-predictions.json',predictions);write_json(directory/'result.json',report)
    lines=['# V7 — волна3: '+('полные OOF' if complete else 'ЧАСТИЧНЫЕ OOF, не итог волны'),'','|Arm|SpanF1|actual tokenFPR|Span TP–FP–FN|','|---|---:|---:|---|']
    control=decision['best_wave2_arm_control'];m=control['metrics']['span_level']
    lines.append(f"|Лучший arm волны2 / {control['profile']} / {control['arm']}|{control['SpanF1']:.6f}|{control['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    ref=report['GBM_historical_reference'];lines.append(f"|Исторический GBM anchor|{ref['SpanF1']:.6f}|{ref['tokenFPR']:.6f}|"+'–'.join(map(str,ref['span_TP_FP_FN']))+'|')
    for arm,p in arms.items():
        m=p['metrics']['span_level'];lines.append(f"|{arm}|{p['SpanF1']:.6f}|{p['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    (directory/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    public(report,'wave3-complete-OOF')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=('prepare','pretrain','base','fold','collect'),required=True)
    parser.add_argument('--section',type=int,choices=range(6));parser.add_argument('--fold',type=int,choices=range(5))
    parser.add_argument('--node',choices=('refit-A','inner-0','inner-1','inner-2'))
    args=parser.parse_args();l.OUT=OUT
    try:
        if args.stage=='prepare':return prepare()
        if args.stage=='pretrain':return pretrain(args.section)
        if args.stage=='base':return base(args.fold,args.node)
        if args.stage=='fold':return fold_measure(args.fold)
        return collect()
    except BaseException as error:
        path=OUT/'failure';path.mkdir(parents=True,exist_ok=True)
        raw=traceback.format_exc();(path/'traceback.txt').write_text(raw)
        report={'schema':'v7-wave3-failure-v1','provenance':provenance(),'stage':args.stage,'section':args.section,'outer_fold':args.fold,
            'base_node':args.node,'error_type':type(error).__name__,'trace_sha256':hashlib.sha256(raw.encode()).hexdigest(),
            'quality_result':None,'VAL_or_held_opened':False,'all_pass':False}
        write_json(path/'result.json',report)
        try:public(report,'wave3-failure')
        except Exception:pass
        raise


if __name__=='__main__':main()
