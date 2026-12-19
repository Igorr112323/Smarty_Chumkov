# SPDX-License-Identifier: MIT
"""Separately scoped legal-resource/self-score amendments inside WAVE7.

Selection FULL5 does not depend on these jobs. Only genuinely unstarted legal,
matched controls and self-student fits may run after unchanged admission minima.
No old final/recovery dispatch or completed encoder/teacher fit is replayed.
"""
from collections import Counter
from copy import deepcopy
import gc
import os
from pathlib import Path
import shutil

from tools import v7_legal_prepare as a,v7_next_common_wave as c,v7_next_product_sweep as saved
from tools.protocol_common import provenance,sha256,write_json
from spanver import v7_self_training as pseudo,v7_self_input_qc as input_qc,v7_self_score_qc as score_qc
from spanver.v7_inputs import digest,nested_graph

QC_NAME='v7-wave7-self-input-QC'
_CURRENT=c.current_artifact
_SEAL=c.seal
_CACHED={}


class Failure(ValueError):
    def __init__(self,code):self.reason_code=code;super().__init__(code)


def runtime_plan(plan):
    from tools import v7_wave7_selection as wave,v7_wave6_finish as final
    old=a.read(wave.ROOT/final.PLAN)
    return {**old,'schema':'v7-wave7-new-input-amendment-runtime-plan-v1','registration':wave.REGISTRATION,
        'workflow':wave.WORKFLOW,'run_title':wave.TITLE,'files_sha256':{**plan['inherited_files_sha256'],**plan['files_sha256']},
        'new_input_amendment':{'legal':plan['legal_resource_amendment'],'self':plan['self_score_QC']},
        'VAL_authorized':False,'held_authorized':False}


def cached_current(plan,name,directory):
    key=(name,str(directory))
    if key not in _CACHED or not _CACHED[key].is_dir():_CACHED[key]=_CURRENT(plan,name,directory)
    return _CACHED[key]


def seal(plan,directory,name):
    from tools.v7_wave7_selection import retain_access
    retain_access(directory)
    result=_SEAL(plan,directory,name)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as h:h.write('artifact='+name+'\n')
    return result


def activate(plan):
    from tools import v7_wave7_selection as wave,v7_learning as l,v7_wave5 as w,v7_wave3 as v3
    from tools import v7_legal_transport as transport,v7_wave6_legal_metadata as metadata
    from tools import v7_wave7_legal_resources as resources,v7_legal_python_archive as archive
    c.PLAN=a.COMMON_PLAN=wave.PLAN;c.OUT=wave.OUT
    a.SOURCE_DIRECTORY='out/v7-wave7-selection/legal-source';a.SOURCE_MANIFEST=a.SOURCE_DIRECTORY+'/source-manifest.json'
    a.OUT='out/v7-wave7-selection/legal-catalog'
    transport.SEAL=a.SOURCE_DIRECTORY+'/manifest-seal.json'
    transport.SEAL_SPEC={**transport.SEAL_SPEC,'path':transport.SEAL}
    a.approved_scope=legal_scope;transport.volume_contract=metadata.volume_contract
    def source_job(**kwargs):
        # Source/CD/extraction/output SHA/manifest-last machinery is unchanged.
        return archive._ORIGINAL_JOB(**kwargs,extract=archive.extract,list_archive=lambda path: resources.same_source_listing(path,plan['legal_expected_original_volume_sha256'],c.OUT/'legal-resource-QC'))
    transport.source_job=source_job;c.current_artifact=cached_current;c.seal=seal
    l.OUT=w.OUT=c.OUT;l.RECIPE=runtime_plan(plan)['recipe'];v3.ACTIVE_LANE='gold-e6-tv0'


def legal_scope(*,root=a.ROOT,api=a.gh,require_manifest=False):
    from tools import v7_wave7_selection as wave,v7_legal_transport as transport
    plan=a.read(Path(root)/wave.PLAN);wave.guard(plan,root=root,api=api)
    a.context();approval=a.read(Path(root)/a.APPROVAL)
    a.policy.validate_resolution(approval,a.read(Path(root)/a.LICENSE_RESOLUTION),a.read(Path(root)/a.EXCLUSIONS),approval_sha256=sha256(Path(root)/a.APPROVAL))
    runtime=runtime_plan(plan)
    if require_manifest:
        receipt=a.read(Path(root)/transport.SEAL)
        if (os.environ.get('GITHUB_JOB')!='legal_source' or receipt['producer_job']!='legal_source'
                or receipt['common_plan_sha256']!=sha256(Path(root)/wave.PLAN)
                or receipt['manifest_path']!=a.SOURCE_MANIFEST or receipt['XML_parsing_started'] is not False
                or receipt['volume_count']!=5):raise Failure('LEGAL_EXACT_NEW_RUN_SOURCE_SEAL_REQUIRED')
        c.provenance_check(receipt)
        runtime.update(legal_source_manifest_sha256=receipt['manifest_sha256'],runtime_source_seal_sha256=sha256(Path(root)/transport.SEAL))
    return a.checked_plan(root=root),runtime


def legal_source(plan,runtime):
    from tools.v7_wave7_legal_resources import resources
    os.environ['SPANVER_V7_NEXT_COMMON_STAGE']='legal-source'
    try:
        with resources(c.OUT/'legal-resource-QC',plan['legal_expected_original_volume_sha256']):c.source(runtime)
    except BaseException as error:
        # Exact trace/offending private member and which guard are preserved;
        # remaining source failures are terminal, not permission to loosen more.
        raise Failure('LEGAL_256MiB_SAME_SOURCE_REPAIR_TERMINAL_TECHNICAL_FAIL') from error


def self_admit(plan,runtime):
    from tools import v7_wave7_selection as wave,v7_wave6_self as old
    source=saved.downloaded(plan['saved_final_self_input_QC']);proof=a.read(source/'result.json')
    c.provenance_check(proof,run_id=plan['saved_final_self_input_QC']['run_id'],source_sha=plan['saved_final_self_input_QC']['head_sha'])
    if proof['policy']!=input_qc.POLICY or [proof[k] for k in ('original_isolated_rows','eligible_rows','quarantined_rows')]!=[2605,2604,1]:raise Failure('SELF_EXACT_PREVIOUS_NATIVE_COVERAGE_QC_REQUIRED')
    for name,spec in proof['files'].items():
        if sha256(source/a.policy.safe_path(name))!=spec['sha256']:raise Failure('SELF_AUTHENTICATED_INPUT_QC_BYTES_DIFFER')
    pool=saved.downloaded(plan['saved_original_self_pool']);pool_proof=a.read(pool/'result.json')
    c.provenance_check(pool_proof,run_id=plan['saved_original_self_pool']['run_id'],source_sha=plan['saved_original_self_pool']['head_sha'])
    whole=c.read_jsonl(pool/'unlabeled.jsonl');decisions=c.read_jsonl(source/'input-admissibility-decisions.jsonl')
    eligible=a.read(source/'eligible-input-ids.json')
    if (sha256(pool/'unlabeled.jsonl')!=pool_proof['pool_file_sha256'] or digest(whole)!=proof['original_pool_sha256']
            or digest(decisions)!=proof['complete_decision_journal_sha256'] or len(decisions)!=len(whole)
            or [d['input_id'] for d in decisions]!=[r['pair_id'] for r in whole]
            or eligible!=[d['input_id'] for d in decisions if d['decision']!=input_qc.CLASS]
            or any(d['input_sha256']!=digest(row) for row,d in zip(whole,decisions))
            or digest([r for r in whole if r['pair_id'] in set(eligible)])!=proof['eligible_unchanged_rows_sha256']):raise Failure('SELF_COMPLETE_IMMUTABLE_POOL_AND_ALL2605_DECISIONS_REQUIRED')
    directory=c.OUT/'self-input-QC';directory.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(pool/'unlabeled.jsonl',directory/'unlabeled.jsonl')
    for name in ('input-admissibility-decisions.jsonl','eligible-input-ids.json'):shutil.copyfile(source/name,directory/name)
    report={'schema':'v7-wave7-adopted-coverage-QC-new-score-QC-admission-v1','provenance':provenance(),
        'original_pool_sha256':proof['original_pool_sha256'],'original_rows':2605,'eligible_unchanged_rows':2604,'coverage_quarantined_rows':1,
        'coverage_policy':input_qc.POLICY,'new_score_QC_policy':score_qc.POLICY,
        'old15_compound_score_guards_are_NOT_assumed_NaN':True,'original16_failure_diagnosis':proof['original_shard_failures'],
        'coverage_QC_adopted_without_retokenization':True,'original_pool_regenerated':False,
        'minimum_eligible_unlabeled_pool':pseudo.CONFIG['minimum_isolated_unlabeled_pool'],
        'new_teacher_fits':0,'new_student_fits':0,'new_inference_in_admission':0,'VAL_opened':False,'held_opened':False,
        'files':{f.name:{'sha256':sha256(f),'bytes':f.stat().st_size} for f in directory.iterdir() if f.is_file()},'all_pass':True}
    write_json(directory/'result.json',report);c.seal(runtime,directory,QC_NAME);c.publish({k:v for k,v in report.items() if k!='files'},'wave7-self-input-admission')
    return report


def eligible_shard(runtime,shard):
    from tools.v7_wave6_finish_self import shard_for
    from tools.v7_wave6_self import SHARDS
    if type(shard) is not int or shard not in range(SHARDS):raise ValueError('same fixed16 original shard membership required')
    path=c.current_artifact(runtime,QC_NAME,c.OUT/'self-QC-input');report=a.read(path/'result.json');c.provenance_check(report)
    if not report['all_pass'] or report['new_score_QC_policy']!=score_qc.POLICY:raise Failure('SELF_NEW_INPUT_QC_NOT_AUTHENTICATED')
    for name,spec in report['files'].items():
        if sha256(path/a.policy.safe_path(name))!=spec['sha256']:raise Failure('SELF_QC_POOL_OR_DECISIONS_CHANGED')
    whole=c.read_jsonl(path/'unlabeled.jsonl');decisions={d['input_id']:d for d in c.read_jsonl(path/'input-admissibility-decisions.jsonl')}
    eligible=a.read(path/'eligible-input-ids.json')
    if digest(whole)!=report['original_pool_sha256'] or len(whole)!=2605 or set(decisions)!={r['pair_id'] for r in whole}:raise Failure('SELF_ALL_ORIGINAL_ROWS_REQUIRED')
    parents=[r for r in whole if shard_for(r['pair_id'])==shard]
    return parents,[r for r in parents if r['pair_id'] in set(eligible)],decisions,report


def self_label(plan,runtime,shard):
    import torch
    from safetensors.torch import load_file
    from tools import v7_learning as l,v7_wave5 as w,v7_wave6_self as old
    from tools.v7_engineering_pilot import configure_cpu,offline
    parents,rows,input_decisions,qc=eligible_shard(runtime,shard);configure_cpu(runtime['recipe']['CPU'])
    directory=c.OUT/'self-labels';directory.mkdir(parents=True,exist_ok=False)
    raw={};identities={}
    for slot,teacher in zip(('small','base'),pseudo.CONFIG['teachers']):
        source=c.external(runtime,'initializer' if slot=='small' else 'base_initializer',c.OUT/(slot+'-teacher-source'))
        pre=a.read(source/'pretrain.json')
        if (not pre['fit']['complete_schedule'] or pre['fit']['optimizer_updates']!=5004 or pre['fit']['committed_counts']['gold_pairs']!=0
                or sha256(source/'model.safetensors')!=pre['model_file']['sha256']):raise Failure('SELF_EXACT_COMPLETED_SYNTHETIC_ONLY_TEACHERS_REQUIRED')
        model,tokenizer,_=w.provision(slot);model.load_state_dict(load_file(str(source/'model.safetensors'),device='cpu'),strict=True)
        if l.tensor_sha(model.state_dict())!=pre['fit']['final_model_sha256']:raise Failure('SELF_TEACHER_PARAMETERS_CHANGED')
        encoded=l.Encoded(rows,tokenizer,directory/(teacher+'-inputs'))
        with offline(),torch.inference_mode():values=l.infer(model,encoded,rows) if rows else {}
        if set(values)!={r['pair_id'] for r in rows}:raise Failure('SELF_COMPLETE_TEACHER_ROW_MEMBERSHIP_REQUIRED')
        # Preserve literal float NaN/inf in a native binary packet BEFORE QC;
        # strict JSON would itself raise and hide the actual diagnosed cause.
        with (directory/(teacher+'-literal-raw-scores.pt')).open('xb') as h:
            torch.save(values,h);h.flush();os.fsync(h.fileno())
        raw[teacher]=values;identities[teacher]={'model_file':pre['model_file'],'model_state_sha256':pre['fit']['final_model_sha256'],
            'gold_presentations':0,'new_teacher_optimizer_updates':0,'raw_literal_score_file_sha256':sha256(directory/(teacher+'-literal-raw-scores.pt'))}
        del model,tokenizer,encoded;gc.collect();shutil.rmtree(source)
    admitted=[];decisions=[];counts=Counter();class_rows=Counter();occurrences=Counter();teacher_rows=Counter();examples=[];example_classes=Counter();fatal=0;score_quarantined=0;score_valid=0
    by_id={r['pair_id']:r for r in parents}
    for row in parents:
        pid=row['pair_id'];child=None;diagnosis=None
        if input_decisions[pid]['decision']==input_qc.CLASS:reason=input_qc.CLASS
        else:
            own={teacher:raw[teacher][pid] for teacher in pseudo.CONFIG['teachers']}
            diagnosis=score_qc.row_decision(row,own,pseudo.CONFIG['teachers']);reason=diagnosis['decision']
            for teacher,value in diagnosis['teachers'].items():
                for cls,n in value['class_counts'].items():occurrences[teacher+'/'+cls]+=n;teacher_rows[teacher+'/'+cls]+=1
            names={cls for value in diagnosis['teachers'].values() for cls in value['class_counts']};class_rows.update(names)
            if diagnosis['fatal']:fatal+=1
            elif diagnosis['quarantine']:score_quarantined+=1
            else:
                score_valid+=1
                # Unchanged original confidence/mask/label checks remain final.
                child,reason=pseudo.confidence_label(row,own)
            if names and any(example_classes[name]<3 for name in names):
                examples.append({'original_row':by_id[pid],'diagnosis':diagnosis,'literal_raw_teacher_score_files':{teacher:teacher+'-literal-raw-scores.pt' for teacher in raw}})
                example_classes.update(names)
        counts[reason]+=1
        decisions.append({'input_id':pid,'input_sha256':digest(row),'decision':reason,'pseudo_id':child['pair_id'] if child else None,'score_diagnosis':diagnosis})
        if child:admitted.append(child)
    c.write_jsonl(directory/'source-parents.jsonl',parents);c.write_jsonl(directory/'pseudo.jsonl',admitted)
    write_json(directory/'admission-decisions.json',decisions);c.write_jsonl(directory/'native-only-score-QC-examples.jsonl',examples)
    report={'schema':'v7-wave7-actual-pseudo-label-and-classified-score-QC-shard-v1','provenance':provenance(),'shard':shard,'shards':old.SHARDS,
        'input_pool_sha256':qc['original_pool_sha256'],'input_rows':len(parents),'teacher_eligible_rows':len(rows),
        'explicit_input_QC_exclusions':len(parents)-len(rows),'score_QC_whole_row_quarantines':score_quarantined,'fatal_unapproved_score_rows':fatal,
        'valid_complete_finite_teacher_rows':score_valid,'score_QC_policy':score_qc.POLICY,'score_QC_class_row_counts':dict(class_rows),
        'score_QC_teacher_class_row_counts':dict(teacher_rows),'score_QC_teacher_class_occurrence_counts':dict(occurrences),
        'admitted_before_own_A_drift_control':len(admitted),'decision_counts':dict(counts),'teachers':identities,
        'recipe_sha256':digest(pseudo.CONFIG),'threshold_or_teacher_tuning':False,'warnings':[old.WARNING],
        'new_teacher_or_student_fits':0,'human_labels_created':0,'VAL_opened':False,'held_opened':False,
        'files':{f.name:{'sha256':sha256(f),'bytes':f.stat().st_size} for f in directory.iterdir() if f.is_file()},'all_pass':fatal==0}
    write_json(directory/'result.json',report);c.seal(runtime,directory,old.label_name(shard));c.publish({k:v for k,v in report.items() if k!='files'},f'wave7-self-score-QC-and-labels-{shard}')
    if fatal:raise Failure('SELF_FATAL_SCORE_CLASS_NOT_IN_USER_NONFINITE_TRUNCATED_QUARANTINE_SCOPE')
    return report


def self_packet(runtime,outer,node):
    from tools import v7_wave6_self as old
    valid=0
    for shard in range(old.SHARDS):
        path=c.current_artifact(runtime,old.label_name(shard),c.OUT/'self-label-inputs'/str(shard));report=a.read(path/'result.json');c.provenance_check(report)
        if not report['all_pass'] or report['score_QC_policy']!=score_qc.POLICY:raise Failure('SELF_ALL16_CLASSIFIED_SHARDS_REQUIRED')
        valid+=report['valid_complete_finite_teacher_rows']
    if valid<pseudo.CONFIG['minimum_isolated_unlabeled_pool']:raise Failure('SELF_VALID_SCORED_POOL_BELOW_UNCHANGED_2048_MINIMUM')
    return old.packet(runtime,outer,node)


def collect(plan,runtime):
    import numpy as np
    from tools import v7_wave7_selection as wave,v7_common_collect as audit,v7_wave3_budget40 as budget
    from spanver.v7_budget_selection import bounded_candidates,winner_key
    gold,_=wave.load_gold(plan);graph=nested_graph(gold);available=c.artifacts(os.environ['GITHUB_RUN_ID'])
    directory=c.OUT/'input-repair-terminal';directory.mkdir(parents=True,exist_ok=False)
    audits={};summaries=[];failures=[];sources=[];partial={};matching={};errors={}
    for name,artifact in available.items():
        if not name.startswith('v7-wave7-status-'):continue
        path=c.fetch(artifact,c.OUT/'technical-status-input'/name,run_id=os.environ['GITHUB_RUN_ID'],source_sha=os.environ['GITHUB_SHA'])
        candidates=list(path.rglob('context.json'))
        if len(candidates)!=1:raise ValueError('one exact actual same-run failed-stage context required')
        record=a.read(candidates[0]);c.provenance_check(record)
        if record['plan_sha256']!=sha256(wave.ROOT/wave.PLAN):raise ValueError('same amended input run required')
        failures.append(record)
    for lane in ('legal','gold_repeat_control','legal_clean_control','self_training'):
        audits[lane]={};partial[lane]={};merged={};descriptions={};completed=[];coordinates={}
        for outer in range(5):
            for node in c.NODES:
                indices=[i for i in range(c.SECTIONS) if c.fit_name(lane,outer,node,i) in available]
                if not indices:continue
                if indices!=list(range(indices[-1]+1)):raise ValueError('every committed supplemental section prefix required, never restart a missing prefix')
                fitted=c.current_artifact(runtime,c.fit_name(lane,outer,node,indices[-1]),c.OUT/'technical-fit-input'/lane/str(outer)/node)
                stage=a.read(fitted/'stage-result.json');c.provenance_check(stage)
                if stage['complete_schedule']:
                    _,proof=audit.audit_own_fit(runtime,fitted,lane,outer,node,gold=gold);audits[lane][f'{outer}/{node}']=proof
                else:
                    from tools import v7_wave5_finish as raw
                    fit,journal=raw.fit_journal(fitted);raw.checkpoint_files(fitted,fit)
                    if fit!=stage['fit'] or stage['lane']!=lane or stage['outer']!=outer or stage['name']!=node or fit['complete_schedule']:
                        raise ValueError('partial supplemental fit must retain its actual committed raw journal/state')
                    partial[lane][f'{outer}/{node}']={'actual_committed_updates':fit['optimizer_updates'],'last_section':indices[-1],
                        'raw_journal_sha256':journal['journal_sha256'],'fit_file_sha256':sha256(fitted/'fit/fit.json'),'NOT_a_completed_fit':True}
                shutil.rmtree(fitted)
            name=c.meta_name(lane,outer)
            if name not in available:continue
            path=c.current_artifact(runtime,name,c.OUT/'technical-meta-input'/lane/str(outer))
            report,own,specs,_=audit.audit_fold(path,lane,outer,gold)
            if any(f'{outer}/{node}' not in audits[lane] for node in c.NODES):raise ValueError('a completed supplemental meta fold needs all four actual raw-audited encoder fits')
            if descriptions and descriptions!=specs:raise ValueError('same primary/sensitivity/diagnostic definitions across all supplemental folds')
            refit=a.read(path/'refit-record.json')
            coordinates.update({pid:refit['native_lexical'][pid]['coordinates'] for pid in graph['chains'][outer]['outer_target_ids']})
            for arm,values in own.items():
                if set(values)!=set(graph['chains'][outer]['outer_target_ids']) or set(merged.setdefault(arm,{}))&set(values):raise ValueError('actual disjoint original supplemental targets required')
                merged[arm].update(values)
            descriptions=specs;completed.append(outer)
            sources.append({'lane':lane,'outer_fold':outer,'artifact_id':available[name]['id'],'fold_report_sha256':sha256(path/'fold-result.json')})
        full=completed==list(range(5)) and len(audits[lane])==20
        points=budget.measure(gold,merged,descriptions,directory/lane/'metrics',bootstrap=True) if full else {}
        write_json(directory/lane/'predictions.json',merged)
        if full:
            for arm,spec in descriptions.items():
                if spec['objective']!='fpr_budget' or spec['calibration_budget']!=.40:continue
                summary,journal=wave.audit.detailed_decomposition(gold,merged[arm],coordinates);errors[arm]=summary
                if [summary['counts'][key] for key in ('TP','FP','FN')]!=[points[arm]['metrics']['span_level'][key] for key in ('tp','fp','fn')]:raise ValueError('supplemental actual error decomposition must reproduce frozen FULL5 metrics')
                write_json(directory/lane/'native-errors'/(arm+'.json'),journal)
        summaries.append({'lane':lane,'completed_folds':completed,'complete_five_fold_OOF':full,'OOF_pairs':551 if full else sum(len(graph['chains'][i]['outer_target_ids']) for i in completed),
            'OOF_spans':213 if full else None,'arms':points})
    from spanver import v7_common_schedule as slots
    for outer in range(5):
        for node in c.NODES:
            key=f'{outer}/{node}'
            if all(key in audits[lane] for lane in slots.LANES):
                matching[key]=slots.validate_actual_matching({lane:audits[lane][key]['actual_complete_fit'] for lane in slots.LANES})
    branches={}
    for branch,lanes in (('legal',('legal','gold_repeat_control','legal_clean_control')),('self_training',('self_training',))):
        full=all(s['complete_five_fold_OOF'] for s in summaries if s['lane'] in lanes) and (branch!='legal' or len(matching)==20)
        branch_best=max(bounded_candidates([s for s in summaries if s['lane'] in lanes and full]),key=winner_key,default=None)
        quality_pass=bool(branch_best and branch_best['SpanF1']>.372 and branch_best['tokenFPR']<=.40)
        branches[branch]={'status':'COMPLETE_FULL5' if full else 'FAILED','quality':{s['lane']:s['arms'] for s in summaries if s['lane'] in lanes} if full else None,
            'quality_verdict':'PASS_ELIGIBLE_GT_0_372' if quality_pass else 'FAIL_MEASURED_CONFIGURATION' if full else None,
            'failure_kind':None if full else 'TECHNICAL_FAIL' if branch=='legal' and any(f['stage']=='legal-source' for f in failures) else 'QC_FEASIBILITY_OR_EXECUTION_FAIL',
            'actual_raw_audited_completed_encoder_fits':{lane:len(audits[lane]) for lane in lanes},
            'failure_is_NOT_a_measured_weak_model':not full}
    eligible_summaries=[s for s in summaries if (branches['legal']['status']=='COMPLETE_FULL5' if s['lane'] in slots.LANES else branches['self_training']['status']=='COMPLETE_FULL5')]
    best=max(bounded_candidates(eligible_summaries),key=winner_key,default=None);passed=bool(best and best['SpanF1']>.372 and best['tokenFPR']<=.40)
    report={'schema':'v7-wave7-independent-input-amendments-terminal-v1','provenance':provenance(),'plan_sha256':sha256(wave.ROOT/wave.PLAN),
        'branches':branches,'summaries':summaries,'actual_failed_stage_contexts':failures,'source_artifacts':sources,
        'actual_legal_control_matching':matching,'committed_unfinished_fit_prefixes_NOT_completed_fits':partial,
        'actual_FULL5_primary_error_decomposition':errors,
        'accepted_wave6_terminal_NOT_rewritten':True,'new_legal_resource_amendment':plan['legal_resource_amendment'],'new_self_score_QC':score_qc.POLICY,
        'selection_FULL5_runs_and_continues_independently':True,'best_eligible_supplemental_arm':best,'eligible_above_0_372':passed,
        'human_review_completed':False,'VAL_authorized':False,'VAL_opened':False,'held_authorized':False,'held_opened':False,
        'successor_without_renewed_consultation':True,'next_step':'FREEZE_EXISTING_COMPLETE_SUPPLEMENTAL_PARAMETERS_VAL_PENDING' if passed else 'ACTUAL_FAILURE_AND_ERROR_ANALYSIS_NO_BLIND_RETRY',
        'all_pass':True,'PASS_means':'truthful separate terminal accounting; failed branches have null quality, NOT all science complete'}
    write_json(directory/'actual-raw-fit-audits.json',audits);write_json(directory/'result.json',report)
    if passed:
        bundle=directory/'assembled-winner';bundle.mkdir()
        for outer in range(5):
            node='refit-A';lane=best['lane'];fit=audit.completed_fit(runtime,lane,outer,node,c.OUT/'supplement-assembly-fit')
            target=bundle/str(outer);target.mkdir();shutil.copyfile(fit/'refit-model.safetensors',target/'model.safetensors')
            meta=c.current_artifact(runtime,c.meta_name(lane,outer),c.OUT/'technical-meta-input'/lane/str(outer))
            shutil.copyfile(meta/'head.json',target/'head.json');write_json(target/'policy.json',a.read(meta/'C-selected-policies.json')[best['arm']])
            small=c.external(runtime,f'small/{outer}/refit-A',c.OUT/'supplement-assembly-lexical');shutil.copytree(small/'lexical',target/'lexical');shutil.rmtree(small);shutil.rmtree(fit)
        write_json(bundle/'VAL-CLOSED.json',{'winner':best,'VAL_authorized':False,'held_authorized':False,'new_optimizer_updates':0,'human_review_completed':False})
    c.seal(runtime,directory,'v7-wave7-input-repairs-terminal');c.publish(report,'wave7-input-repairs-truthful-terminal')
    return report


def run(args,plan):
    from tools import v7_common_science as science
    activate(plan);runtime=runtime_plan(plan)
    os.environ['SPANVER_V7_NEXT_COMMON_STAGE']='legal-source' if args.stage=='legal-source' else 'prepare'
    if args.stage=='legal-source':return legal_source(plan,runtime)
    if args.stage=='legal-packet':return c.packet(runtime,args.outer,args.node)
    if args.stage=='self-admit':return self_admit(plan,runtime)
    if args.stage=='self-label':return self_label(plan,runtime,args.shard)
    if args.stage=='self-packet':return self_packet(runtime,args.outer,args.node)
    if args.stage=='supplement-fit':
        report=science.fit_node(runtime,args.lane,args.outer,args.node,args.section)
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as h:h.write('complete='+str(report['complete_schedule']).lower()+'\n')
        return report
    if args.stage=='supplement-meta':return science.legal_meta(runtime,args.lane,args.outer)
    if args.stage=='supplement-collect':return collect(plan,runtime)
    raise ValueError('no other supplemental operation or VAL path')
