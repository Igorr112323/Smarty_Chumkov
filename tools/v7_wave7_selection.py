# SPDX-License-Identifier: MIT
"""WAVE7 targeted selection repair on saved own-A emissions, no encoder replay.

The independent new-input amendments live in v7_wave7_input_repairs. Failures
there cannot transitively suppress actual selection FULL5 or its successor.
Original registrations, readers, checkpoints, candidate generator and evaluator
are immutable. Every real payload access requires this sealed first-attempt CI.
"""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import v7_legal_prepare as a,v7_next_common_wave as c,v7_next_product_sweep as saved
from tools import v7_wave7_error_navigation as audit,v7_parallel_product_sweep as product,v7_wave6_finish as final
from tools.protocol_common import provenance,sha256,write_json,_append_access_record
from tools.auto_v6_evidence import no_plaintext
from spanver import v7_selection_repair as repair
from spanver.v7_inputs import digest,nested_graph,decode_gold,opaque_isolation,valid_sha
from spanver.v7_budget_selection import bounded_candidates,winner_key

PLAN='data/v7_wave7_selection_plan.json'
AUTHORITY='data/v7_wave7_selection_user_amendment.json'
WORKFLOW='.github/workflows/v7-wave7-selection.yml'
FIT_WORKFLOW='.github/workflows/v7-wave7-input-fit-node.yml'
TITLE='V7 WAVE7 targeted ranking-localization and clean gate / original FULL5 / VAL CLOSED'
REGISTRATION='v7-wave7-targeted-selection-repair-001'
OUT=ROOT/'out/v7-wave7-selection'
RESULT_NAME='v7-wave7-targeted-selection-FULL5'
MIXED='mixed-gbm-small-base-boundary'
MATCHED_GBM='historical-rebuilt-risk-native-decoder-only__fpr_budget'
FROZEN_CONTROLS=('frozen-TV0-e6','lexical-native-frozen','matched-rebuilt-GBM-FULL5','GBM-plus-small-fusion-FULL5')
_CACHED={}


def validate(plan,*,root=ROOT):
    root=Path(root);old_audit=a.read(root/audit.PLAN);audit.validate(old_audit,root=root)
    inherited={**old_audit['inherited_files_sha256'],**old_audit['files_sha256']}
    authority=a.read(root/AUTHORITY)
    if (plan.get('schema')!='v7-wave7-targeted-selection-repair-plan-v1' or plan.get('registration')!=REGISTRATION
            or plan.get('execution_sealed') is not True or plan.get('branch')!=a.BRANCH
            or plan.get('workflow')!=WORKFLOW or plan.get('run_title')!=TITLE
            or plan.get('authority_sha256')!=sha256(root/AUTHORITY)
            or plan.get('immutable_audit_plan_sha256')!=sha256(root/audit.PLAN)
            or plan.get('inherited_files_sha256')!=inherited
            or plan.get('configuration')!=repair.CONFIG or plan.get('gate_thresholds')!=list(repair.GATE_THRESHOLDS)
            or plan.get('sources')!=list(repair.SOURCES) or plan.get('FULL5')!=list(range(5))
            or plan.get('original_population')!=[551,213] or plan.get('primary_C_budget')!=.40 or plan.get('actual_tokenFPR_ceiling')!=.40
            or plan.get('sensitivity_C_budgets_NOT_T_fallback')!=[.35,.38]
            or plan.get('frozen_control_order')!=list(FROZEN_CONTROLS)
            or plan.get('historical_GBM_0_372_is_a_different_3_fold_unpaired_reference') is not True
            or plan.get('bootstrap')!={'resamples':20000,'seed':20261203,'unit':'whole source components','registered_primary_paired_contrasts':12,'conditional_NOT_selection_corrected':True}
            or any(plan.get(k) is not True for k in ('automatic_successor_no_consultation','new_direct_user_command_required_for_VAL','raw_payloads_only_native_CI','frozen_evaluator_verification_checkpoint_and_original_source_pins_unchanged'))
            or plan.get('new_selection_head_fits')!={'ranker':5,'clean_answer_gate':5}
            or plan.get('gate_uses_fitted_ranker_outputs') is not False
            or plan.get('no_completed_encoder_lexical_IDF_teacher_or_meta_refits') is not True
            or plan.get('outer_T_error_ids_used_as_same_fold_fit_examples') is not False
            or any(plan.get(k) is not False or authority.get(k) is not False for k in ('VAL_authorized','held_authorized'))
            or authority.get('legal_authenticated_RusLawOD_XML_maximum_bytes')!=256*1024**2
            or authority.get('self_score_QC_chosen')!='whole-row quarantine; no clipping, imputation, normalization or invented teacher scores'
            or authority.get('successor_without_renewed_consultation') is not True):
        raise ValueError('exact new own-A selection scope, immutable predecessors and CLOSED VAL required')
    required={AUTHORITY,WORKFLOW,FIT_WORKFLOW,'spanver/v7_selection_repair.py','tools/v7_selection_fit.py',
        'tools/v7_selection_calibration.py','tools/v7_wave7_selection.py','spanver/v7_self_score_qc.py',
        'tools/v7_wave7_input_repairs.py','tools/v7_wave7_legal_resources.py',
        'tests/test_v7_selection_repair.py','tests/test_v7_wave7_selection.py','tests/test_v7_wave7_selection_integration.py','tests/test_v7_self_score_qc.py',
        'tests/test_v7_wave7_legal_resources.py','tests/test_v7_wave7_input_repairs.py','docs/protocol/v7-wave7-targeted-selection.md',
        'requirements-v7-wave7-selection.txt',audit.PLAN,
        'docs/reports/v7-evidence/wave7-error-navigation/result.json',
        'docs/reports/v7-evidence/wave7-error-navigation/authentication.json'}
    if not required<=set(plan.get('files_sha256',{})) or set(inherited)&set(plan['files_sha256']):
        raise ValueError('complete separate new execution/test/source evidence pins required')
    for name,h in {**inherited,**plan['files_sha256']}.items():
        if not valid_sha(h) or sha256(a.regular(root/a.policy.safe_path(name)))!=h:raise ValueError('immutable or new WAVE7 pin differs: '+name)
    old= a.read(root/final.PLAN);prod=a.read(root/product.PLAN)
    expected={str(i):deepcopy(old['external_artifacts'][f'completed-wave6/{MIXED}/{i}']) for i in range(5)}
    for spec in expected.values():spec['plan_sha256']=sha256(root/'data/v7_wave6_common_plan.json')
    if (plan['saved_mixed_emissions']!=expected or plan['frozen_profiles']!={k:prod['profiles'][k] for k in ('frozen-TV0-e6','lexical-native-frozen')}
            or plan['saved_wave5_closure']!=old['external_artifacts']['wave5_closure']
            or plan['saved_small_refits']!={str(i):old['external_artifacts'][f'small/{i}/refit-A'] for i in range(5)}):
        raise ValueError('exact actually completed own-A emissions and frozen controls required, no source substitution')
    auth=a.read(root/'docs/reports/v7-evidence/wave7-error-navigation/authentication.json')
    if (plan['actual_error_audit_run']!={k:auth['run'][k] for k in ('id','head_sha','run_attempt','path','event','display_title')}
            or auth['run']['id']!=49180295461 or auth['run']['conclusion']!='success'):
        raise ValueError('actual successful saved-error audit required, not a same-fold training list')
    from spanver import v7_self_score_qc as qc
    from tools import v7_wave7_legal_resources as resources
    terminal_auth=a.read(root/'docs/reports/v7-evidence/learning-wave6-final/terminal-authentication.json')
    qc_artifact=next(x for x in terminal_auth['artifacts'] if x['name']=='v7-finish-self-input-QC')
    qc_spec={'run_id':terminal_auth['run']['id'],'head_sha':terminal_auth['run']['head_sha'],
             'plan_sha256':sha256(root/final.PLAN),'artifact':qc_artifact}
    if (plan['self_score_QC']!=qc.POLICY or plan['legal_resource_amendment']!=resources.POLICY
            or plan['saved_final_self_input_QC']!=qc_spec
            or plan['saved_original_self_pool']!=old['adopted_current_artifacts']['v7-common-self-unlabeled-pool']
            or plan['conditional_unstarted_supplemental_fits']!={'legal_and_matched_controls':60,'self_students':20,'completed_fits_replayed':0}
            or plan['supplemental_recipe_sha256']!=digest(old['recipe'])):
        raise ValueError('only explicitly classified score quarantine/scoped legal256MiB with original sources and unchanged supplemental fits')
    if plan['legal_expected_original_volume_sha256']!=a.read(root/'docs/reports/v7-evidence/wave7-error-navigation/result.json')['actual_native_legal_reader_observation']['observed_original_volume_sha256']:
        raise ValueError('same previously observed original legal-volume SHA256 required')
    return old,prod


def guard(plan,*,root=ROOT,api=a.gh):
    from tools.v7_wave6_common import context
    context()
    if os.environ.get('SPANVER_WAVE7_SELECTION_PLAN_SHA256')!=sha256(Path(root)/PLAN):raise ValueError('exact committed WAVE7 plan binding required before API or payload IO')
    validate(plan,root=root)
    current=api('actions/runs/'+os.environ['GITHUB_RUN_ID'])
    if (current['path']!=WORKFLOW or current['display_title']!=TITLE or current['head_sha']!=os.environ['GITHUB_SHA']
            or current['head_branch']!=a.BRANCH or current['event']!='workflow_dispatch' or current['run_attempt']!=1):
        raise ValueError('one exact source/first-attempt new WAVE7 workflow required')
    history=api('actions/workflows/'+Path(WORKFLOW).name+'/runs?event=workflow_dispatch&per_page=100')
    own=[r for r in history['workflow_runs'] if r['head_branch']==a.BRANCH and r['display_title']==TITLE]
    if history['total_count']>100 or len(own)!=1 or str(own[0]['id'])!=os.environ['GITHUB_RUN_ID']:raise ValueError('one new WAVE7, no completed-fit or favorable-seed/metric replay')
    prior=api('actions/runs/'+str(plan['actual_error_audit_run']['id']))
    if (any(prior[k]!=v for k,v in plan['actual_error_audit_run'].items()) or prior['status']!='completed'
            or prior['conclusion']!='success' or prior['head_branch']!=a.BRANCH):raise ValueError('actual closed source-bound audit required')


def activate(plan):
    c.PLAN=saved.PLAN=PLAN;c.OUT=saved.OUT=OUT
    c.EXTRA_SOURCES={int(k):v for k,v in a.read(ROOT/final.PLAN)['source_runs'].items()}


def current(plan,name,directory):
    key=(name,str(directory))
    if key not in _CACHED or not _CACHED[key].exists():_CACHED[key]=c.current_artifact(plan,name,directory)
    return _CACHED[key]


def load_gold(plan,*,name='inputs-gold'):
    from tools.v7_train_inputs import GOLD_SOURCE,GOLD_CONTRACT,authenticate_source,_read_gold_bytes
    source=authenticate_source();directory=OUT/name;directory.mkdir(parents=True,exist_ok=False)
    journal=directory/'gold-access.jsonl'
    _append_access_record(journal,{'phase':'artifact_intent_before_download','provenance':provenance(),
        'operation':'user-authorized-WAVE7-new-own-A-selection-heads-original-C-only-calibration-and-T-measurement',
        'source':source,'member':'registry/gold-qc.json','other_TRAIN_members_to_be_parsed':False,
        'VAL_or_held_to_be_opened':False,'encoder_lexical_IDF_teacher_or_old_head_refit':False,'plan_sha256':sha256(ROOT/PLAN)})
    archive=directory/'approved-TRAIN.zip'
    with archive.open('xb') as h:
        os.chmod(archive,0o600);subprocess.run(['gh','api',f"repos/{a.REPOSITORY}/actions/artifacts/{GOLD_SOURCE['artifact_id']}/zip"],stdout=h,check=True,timeout=180)
    if archive.stat().st_size!=GOLD_SOURCE['size_in_bytes'] or 'sha256:'+sha256(archive)!=GOLD_SOURCE['artifact_digest']:raise ValueError('original authenticated TRAIN ZIP only')
    path=directory/'gold-qc.json'
    with zipfile.ZipFile(archive) as packet:
        entries=[e for e in packet.infolist() if e.filename=='registry/gold-qc.json']
        if len(entries)!=1 or entries[0].file_size!=GOLD_CONTRACT['bytes']:raise ValueError('one exact original TRAIN member only')
        with packet.open(entries[0]) as incoming,path.open('xb') as outgoing:
            os.chmod(path,0o600);outgoing.write(incoming.read(GOLD_CONTRACT['bytes']+1))
    archive.unlink()
    raw=_read_gold_bytes(path,journal,source_pins={**plan['inherited_files_sha256'],**plan['files_sha256']},
        reason='Direct WAVE7 command: new own-A ranker/gate on saved excluded emissions; original TRAIN-only FULL5, no completed encoder replay or closed data',
        operation='v7-WAVE7-targeted-selection-own-A-and-frozen-evaluation')
    rows,qc=decode_gold(raw,GOLD_CONTRACT);isolation=opaque_isolation(rows,a.read(ROOT/'data/protected_fingerprints.json'))
    return rows,{'source':source,'contract':GOLD_CONTRACT,'isolation':isolation,'QC':{k:v for k,v in qc.items() if k not in {'examples','repeated_pair_ids'}}}


def retain_access(directory):
    """Native-only durable input/transport intents accompany actual science."""
    directory=Path(directory)
    for name in ('private-access.jsonl','input-access.jsonl','inputs-gold/gold-access.jsonl'):
        source=OUT/name
        if source.is_file():
            target=directory/'access-provenance'/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)


def fold_name(outer):return f'v7-wave7-selection-fold-{outer}'


def fold(plan,outer):
    import numpy as np
    from tools import v7_selection_fit as fitting,v7_selection_calibration as calibration
    from tools.v7_common_collect import audit_fold
    from spanver.v7_stacking import validate_exclusions
    from tools.v7_wave3_budget40 import measure
    if type(outer) is not int or outer not in range(5):raise ValueError('original FULL5 outer required')
    if fold_name(outer) in c.artifacts(os.environ['GITHUB_RUN_ID']):raise ValueError('completed new selection fold must be adopted, never fitted again')
    gold,gold_info=load_gold(plan);chain=nested_graph(gold)['chains'][outer];by_id={r['pair_id']:r for r in gold}
    A=[by_id[i] for i in chain['A_fit_ids']];C=[by_id[i] for i in chain['C_calibration_ids']]
    T=[by_id[i] for i in chain['outer_target_ids']];CT=[by_id[i] for i in chain['refit_A']['predict_ids']]
    source_spec=plan['saved_mixed_emissions'][str(outer)];source=saved.downloaded(source_spec)
    source_report,_,_,_=audit_fold(source,MIXED,outer,gold,run_id=source_spec['run_id'],source_sha=source_spec['head_sha'])
    records=a.read(source/'raw-view-records.json')['small'];inner=[records[f'inner-{i}'] for i in range(3)];refit=records['refit-A']
    exclusion=validate_exclusions(gold,chain,inner,{k:refit[k] for k in ('fit_gold_ids','shared_pretrain_gold_labels_used','scores')})
    if refit['node']!=chain['refit_A'] or any(records[f'inner-{i}']['node']!=chain['inner_OOF'][i] for i in range(3)):raise ValueError('exact original base-excluded own-A inner graph required')
    directory=OUT/'selection-fold';directory.mkdir(parents=True,exist_ok=False)
    matrix,anchors=repair.design(A,inner)
    # Frozen fusion matrix's leading16 columns are the exact lexical+small
    # inputs, not old fitted-meta predictions used in-sample as gate features.
    with np.load(source/'A-inner-matrix.npz',allow_pickle=False) as old:
        if not np.array_equal(old['vectors'][:,:len(repair.FEATURES)],matrix['vectors']) or any(not np.array_equal(old[k],matrix[k]) for k in ('labels','weights','coordinates','pair_offsets')):
            raise ValueError('new own-A raw inputs differ from authenticated saved excluded matrix')
    np.savez_compressed(directory/'A-inner-matrix.npz',**matrix);write_json(directory/'A-pair-order.json',chain['A_fit_ids'])
    write_json(directory/'A-hard-positive-and-competitor-design.json',anchors);write_json(directory/'A-inner-records.json',inner);write_json(directory/'refit-record.json',refit)
    binding={'plan_sha256':sha256(ROOT/PLAN),'outer_fold':outer,'original_graph_sha256':digest(chain),
        'A_pair_order_sha256':digest(chain['A_fit_ids']),'A_matrix_file_sha256':sha256(directory/'A-inner-matrix.npz'),
        'A_anchor_file_sha256':sha256(directory/'A-hard-positive-and-competitor-design.json'),
        'source_artifact_id':source_spec['artifact']['id'],'source_report_sha256':sha256(source/'fold-result.json'),
        'C_or_T_used_for_fit':False,'encoder_updated':False}
    ranker,rank_report=fitting.fit(matrix,anchors,'ranker',directory/'ranker-fit',binding={**binding,'kind':'ranker'},outer=outer)
    gate,gate_report=fitting.fit(matrix,anchors,'gate',directory/'gate-fit',binding={**binding,'kind':'gate'},outer=outer)
    pred_matrix=repair.prediction_design(CT,refit['scores']['encoder'],refit['native_lexical'])
    np.savez_compressed(directory/'C-T-unlabelled-design.npz',**pred_matrix)
    ranked,gated=repair.scored(CT,pred_matrix,ranker,gate)
    frozen,_,control_lineage,control_predictions=saved.fold_inputs(plan['frozen_profiles']['frozen-TV0-e6'][str(outer)],chain,by_id)
    _,_,lexical_lineage,lexical_predictions=saved.fold_inputs(plan['frozen_profiles']['lexical-native-frozen'][str(outer)],chain,by_id)
    scores={'ranker':ranked,'frozen':frozen}
    descriptions,policies,grids=calibration.calibrate(C,scores,gated,chain,directory/'own-C')
    predictions=calibration.predict(T,scores,gated,policies,descriptions)
    for label,predicted in (('frozen-TV0-e6',control_predictions),('lexical-native-frozen',lexical_predictions)):
        predictions[label]=predicted;descriptions[label]={'source':label,'geometry':'native','objective':'fpr_budget','calibration_budget':.40,
            'category':'adopted-frozen-control','eligible_for_final_ensemble':False,'selection_role':'control_only'}
    points=measure(T,predictions,descriptions,directory/'metrics')
    for file,value in (('T-predictions.json',predictions),('C-T-emissions.json',scores),('C-T-gate-probabilities.json',gated),
        ('C-selected-policies.json',policies),('executed-DAG.json',chain)):
        write_json(directory/file,value)
    report={'schema':'v7-wave7-targeted-selection-fold-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),
        'outer_fold':outer,'original_base_exclusion_validation':exclusion,'gold_contract':gold_info['contract'],
        'actual_new_head_fits':{'ranker':rank_report,'gate':gate_report},'arms':points,'C_grid_files':grids,
        'raw_saved_source':{'artifact':source_spec['artifact']['id'],'run_id':source_spec['run_id'],'head_sha':source_spec['head_sha'],
            'original_report_sha256':sha256(source/'fold-result.json'),'original_complete_schedule_audited':source_report['all_pass']},
        'control_lineage':{'frozen-TV0-e6':control_lineage,'lexical-native-frozen':lexical_lineage},
        'gate_inputs_are_base_excluded_A_inner_OOF_NOT_in_sample_meta_scores':True,
        'gate_fitted_ranker_features_or_nested_second_level_OOF_claim':False,
        'outer_T_diagnostic_examples_used_for_fit':False,'new_encoder_lexical_IDF_teacher_or_old_meta_fits':0,
        'VAL_opened':False,'held_opened':False,'all_pass':True}
    write_json(directory/'fold-result.json',report);retain_access(directory);c.seal(plan,directory,fold_name(outer))
    public={k:v for k,v in report.items() if k not in {'actual_new_head_fits','original_base_exclusion_validation'}}
    public['actual_new_head_fits']={k:{field:r[field] for field in ('kind','actual_updates','complete_schedule','initial_tensor_sha256','final_tensor_sha256','last_event_sha256','configuration_sha256','head_file_sha256','positive_anchors','exact_anchors','all_supplied_own_A_rows_retained','portable_score_parity_max_abs')} for k,r in report['actual_new_head_fits'].items()}
    c.publish(public,f'wave7-selection-fold-{outer}')
    return report


def audit_selection_fold(plan,path,outer,gold):
    """Independent saved-source/A-head/C-grid/T-decoder audit, with no refit."""
    import numpy as np
    from tools import v7_selection_fit as fitting,v7_selection_calibration as calibration
    from tools.v7_common_collect import audit_fold
    from tools.v7_diagnostics import fast_counts
    from spanver.v7_stacking import validate_exclusions
    from spanver.evaluate import metrics
    path=Path(path);report=a.read(path/'fold-result.json');c.provenance_check(report)
    chain=nested_graph(gold)['chains'][outer];by_id={r['pair_id']:r for r in gold}
    A,C,T=([by_id[i] for i in chain[key]] for key in ('A_fit_ids','C_calibration_ids','outer_target_ids'))
    CT=[by_id[i] for i in chain['refit_A']['predict_ids']]
    spec=plan['saved_mixed_emissions'][str(outer)];source=saved.downloaded(spec)
    original,_,_,_=audit_fold(source,MIXED,outer,gold,run_id=spec['run_id'],source_sha=spec['head_sha'])
    records=a.read(source/'raw-view-records.json')['small'];inner=[records[f'inner-{i}'] for i in range(3)];refit=records['refit-A']
    exclusion=validate_exclusions(gold,chain,inner,{k:refit[k] for k in ('fit_gold_ids','shared_pretrain_gold_labels_used','scores')})
    if (report['schema']!='v7-wave7-targeted-selection-fold-v1' or report['outer_fold']!=outer or report['all_pass'] is not True
            or report['plan_sha256']!=sha256(ROOT/PLAN) or a.read(path/'executed-DAG.json')!=chain
            or a.read(path/'A-inner-records.json')!=inner or a.read(path/'refit-record.json')!=refit
            or report['original_base_exclusion_validation']!=exclusion
            or refit['node']!=chain['refit_A'] or any(inner[i]['node']!=chain['inner_OOF'][i] for i in range(3))
            or report['raw_saved_source']!={'artifact':spec['artifact']['id'],'run_id':spec['run_id'],'head_sha':spec['head_sha'],
                'original_report_sha256':sha256(source/'fold-result.json'),'original_complete_schedule_audited':original['all_pass']}):
        raise ValueError('exact immutable original saved source/own-A exclusions and refit C/T records required')
    matrix,anchors=repair.design(A,inner)
    if a.read(path/'A-pair-order.json')!=chain['A_fit_ids'] or a.read(path/'A-hard-positive-and-competitor-design.json')!=anchors:
        raise ValueError('all original own-A examples/anchors only; no T-error mining')
    with np.load(path/'A-inner-matrix.npz',allow_pickle=False) as packet:
        if set(packet.files)!=set(matrix) or any(not np.array_equal(packet[k],v) for k,v in matrix.items()):raise ValueError('reconstructed new raw own-A matrix differs')
    with np.load(source/'A-inner-matrix.npz',allow_pickle=False) as packet:
        if not np.array_equal(packet['vectors'][:,:len(repair.FEATURES)],matrix['vectors']) or any(not np.array_equal(packet[k],matrix[k]) for k in ('labels','weights','coordinates','pair_offsets')):
            raise ValueError('new features/labels/weights are not the exact saved base-excluded source prefix')
    binding={'plan_sha256':sha256(ROOT/PLAN),'outer_fold':outer,'original_graph_sha256':digest(chain),
        'A_pair_order_sha256':digest(chain['A_fit_ids']),'A_matrix_file_sha256':sha256(path/'A-inner-matrix.npz'),
        'A_anchor_file_sha256':sha256(path/'A-hard-positive-and-competitor-design.json'),
        'source_artifact_id':spec['artifact']['id'],'source_report_sha256':sha256(source/'fold-result.json'),
        'C_or_T_used_for_fit':False,'encoder_updated':False}
    heads={};audits={}
    for kind in ('ranker','gate'):
        fit,events=fitting.audit(path/(kind+'-fit'),binding={**binding,'kind':kind})
        if (fit!=report['actual_new_head_fits'][kind] or fit['configuration_sha256']!=digest(repair.CONFIG)
                or fit['kind']!=kind or len(events)!=repair.CONFIG[kind]['updates']
                or fit['all_supplied_own_A_rows_retained']!=len(A)):
            raise ValueError('actual original own-A head parameters and every committed Adam update required')
        heads[kind]=a.read(path/(kind+'-fit')/'head.json')
        x=matrix['vectors'] if kind=='ranker' else repair.gate_features(matrix)
        _,statistics=repair.standardize(x,matrix['weights'] if kind=='ranker' else None)
        if heads[kind]['standardization']!=statistics:raise ValueError('no C/T or in-sample meta statistics in head features')
        audits[kind]={'actual_updates':len(events),'head_file_sha256':fit['head_file_sha256'],'final_tensor_sha256':fit['final_tensor_sha256'],'last_event_sha256':fit['last_event_sha256']}
    design=repair.prediction_design(CT,refit['scores']['encoder'],refit['native_lexical'])
    with np.load(path/'C-T-unlabelled-design.npz',allow_pickle=False) as packet:
        if set(packet.files)!=set(design) or any(not np.array_equal(packet[k],v) for k,v in design.items()):raise ValueError('C/T unlabelled base feature design differs')
    ranked,gated=repair.scored(CT,design,heads['ranker'],heads['gate'])
    scores=a.read(path/'C-T-emissions.json');gate=a.read(path/'C-T-gate-probabilities.json')
    if (set(scores)!={'ranker','frozen'} or set(scores['ranker'])!=set(ranked) or set(gate)!=set(gated)
            or any(scores['ranker'][pid]['coordinates']!=value['coordinates'] or not np.allclose(scores['ranker'][pid]['probabilities'],value['probabilities'],rtol=0,atol=1e-12) for pid,value in ranked.items())
            or not np.allclose([gate[pid] for pid in gated],list(gated.values()),rtol=0,atol=1e-12)):
        raise ValueError('saved C/T scores are not those of the actual portable committed heads')
    predictions=a.read(path/'T-predictions.json');policies=a.read(path/'C-selected-policies.json');descriptions=calibration.specs()
    original_controls={}
    for name in ('frozen-TV0-e6','lexical-native-frozen'):
        frozen,_,lineage,predicted=saved.fold_inputs(plan['frozen_profiles'][name][str(outer)],chain,by_id)
        if report['control_lineage'][name]!=lineage or predictions.get(name)!=predicted or name=='frozen-TV0-e6' and scores['frozen']!=frozen:
            raise ValueError('adopted frozen control or original C/T emissions differ')
        original_controls[name]=predicted
    grid_audit=calibration.audit(C,scores,gate,chain,path/'own-C',policies,report['C_grid_files'])
    actual=calibration.predict(T,scores,gate,policies,descriptions);actual.update(original_controls)
    if predictions!=actual or set(report['arms'])!=set(actual):raise ValueError('saved own-T decisions must use only actual own-C selected policies')
    if a.read(path/'metrics/row-order.json')!=chain['outer_target_ids']:raise ValueError('all original own-T per-pair seven-count rows required')
    with np.load(path/'metrics/seven-counts.npz',allow_pickle=False) as packet:
        if set(packet.files)!=set(actual):raise ValueError('all primary/sensitivity/diagnostic/control raw matrices required')
        for arm,predicted in actual.items():
            if (set(predicted)!=set(chain['outer_target_ids']) or metrics(T,lambda row:predicted[row['pair_id']])!=report['arms'][arm]['metrics']
                    or not np.array_equal(packet[arm],np.asarray([fast_counts(row,predicted[row['pair_id']]) for row in T],dtype=np.int64))
                    or arm in descriptions and report['arms'][arm]['specification']!=descriptions[arm]):
                raise ValueError('raw original own-T counts/metrics/arm definitions differ')
    return {'schema':'v7-wave7-independent-actual-selection-fold-audit-v1','outer_fold':outer,'source_and_all_original_A_C_T_exclusions_audited':True,
        'all_own_A_matrix_labels_anchors_weights_and_gate_statistics_rebuilt':True,'actual_heads':audits,'C_grid_audit':grid_audit,
        'all_original_T_predictions_and_raw_counts_reconstructed':True,'new_fits_or_threshold_fallbacks':0,'all_pass':True}


def adopted_controls(plan,gold):
    from spanver.evaluate import metrics
    source=saved.downloaded(plan['saved_wave5_closure']);old=a.read(ROOT/final.PLAN);receipt=old['wave5_closure']
    if sha256(source/'result.json')!=receipt['collector_artifact_result_sha256'] or a.read(source/'result.json')!=a.read(ROOT/receipt['report_path']):raise ValueError('exact actual native FULL5 wave5 closure required')
    report=a.read(source/'result.json');c.provenance_check(report,run_id=plan['saved_wave5_closure']['run_id'],source_sha=plan['saved_wave5_closure']['head_sha'])
    points=next(s for s in report['summaries'] if s['lane']=='gbm-small')['arms'];raw=a.read(source/'gbm-small/predictions.json')
    mapping={'matched-rebuilt-GBM-FULL5':MATCHED_GBM,'GBM-plus-small-fusion-FULL5':'gbm-small__fpr_budget'}
    predictions={};aggregate={}
    for name,arm in mapping.items():
        if set(raw[arm])!={r['pair_id'] for r in gold} or metrics(gold,lambda r:raw[arm][r['pair_id']])!=points[arm]['metrics']:raise ValueError('exact adopted matched FULL5 predictions/counts, never the nonpaired historical ~.372')
        predictions[name]=raw[arm];aggregate[name]=deepcopy(points[arm])
        aggregate[name]['specification']={**aggregate[name]['specification'],'category':'adopted-frozen-control','eligible_for_final_ensemble':False,'selection_role':'control_only'}
    return predictions,aggregate,report['historical_GBM_reference'],{'artifact_id':plan['saved_wave5_closure']['artifact']['id'],'native_result_sha256':sha256(source/'result.json'),'raw_predictions_file_sha256':sha256(source/'gbm-small/predictions.json')}


def verdict(points,*,complete):
    summaries=[{'lane':'targeted-selection','complete_five_fold_OOF':complete,'arms':points}]
    candidates=bounded_candidates(summaries);best=max(candidates,key=winner_key,default=None)
    passed=bool(complete and best and best['SpanF1']>.372 and best['tokenFPR']<=.40)
    return {'complete_selection_FULL5':complete,'best_eligible_new_arm':best,'strictly_above_0_372_at_actual_FPR_le_0_40':passed,
        'next_step':'ASSEMBLE_SAVED_COMPLETE_WINNER__VAL_PENDING_NEW_COMMAND' if passed else 'ACTUAL_ERROR_ANALYSIS_AND_NEXT_NEW_LEVERS__NO_RENEWED_CONSULTATION' if complete else 'INCOMPLETE_SELECTION__NO_QUALITY_VERDICT_OR_RESTART',
        'VAL_authorized':False,'held_authorized':False,'VAL_opened':False,'held_opened':False,'new_direct_command_required_for_VAL':True}


def collect(plan):
    import numpy as np
    from tools import v7_selection_fit as fitting,v7_selection_calibration as calibration
    from tools.v7_wave3_budget40 import measure
    from tools.bootstrap_v6 import paired_summary,holm
    from spanver.evaluate import metrics
    gold,gold_info=load_gold(plan);graph=nested_graph(gold);merged={};policies={};sources=[];folds=[];coordinates={};head_files={};independent_audits={}
    expected=calibration.specs();directory=OUT/'selection-FULL5';directory.mkdir(parents=True,exist_ok=False)
    available=c.artifacts(os.environ['GITHUB_RUN_ID'])
    for outer in range(5):
        if fold_name(outer) not in available:continue
        path=current(plan,fold_name(outer),OUT/'collected'/str(outer));report=a.read(path/'fold-result.json');c.provenance_check(report)
        chain=graph['chains'][outer]
        if (report['schema']!='v7-wave7-targeted-selection-fold-v1' or report['outer_fold']!=outer or not report['all_pass']
                or report['plan_sha256']!=sha256(ROOT/PLAN) or a.read(path/'executed-DAG.json')!=chain):raise ValueError('actual unique raw-complete original selection fold required')
        independent_audits[str(outer)]=audit_selection_fold(plan,path,outer,gold)
        heads=directory/'fitted-heads'/str(outer);heads.mkdir(parents=True,exist_ok=False)
        head_files[str(outer)]={}
        for kind in ('ranker','gate'):
            shutil.copyfile(path/(kind+'-fit')/'head.json',heads/(kind+'-head.json'));head_files[str(outer)][kind]=sha256(heads/(kind+'-head.json'))
        own=a.read(path/'T-predictions.json');own_specs={arm:p['specification'] for arm,p in report['arms'].items()}
        if not set(expected)<=set(own) or any(own_specs[k]!=v for k,v in expected.items()):raise ValueError('same fixed arms for every original fold required')
        for arm,predicted in own.items():
            if set(predicted)!=set(chain['outer_target_ids']) or set(merged.setdefault(arm,{}))&set(predicted):raise ValueError('exact disjoint original FULL5 targets required')
            merged[arm].update(predicted)
            rows=[r for r in gold if r['pair_id'] in predicted]
            if metrics(rows,lambda r:predicted[r['pair_id']])!=report['arms'][arm]['metrics']:raise ValueError('actual frozen evaluator fold parity required')
        expected=own_specs
        rows=[r for r in gold if r['pair_id'] in set(chain['outer_target_ids'])]
        refit=a.read(path/'refit-record.json')
        coordinates.update({r['pair_id']:refit['native_lexical'][r['pair_id']]['coordinates'] for r in rows})
        policies[str(outer)]=a.read(path/'C-selected-policies.json');folds.append(outer)
        sources.append({'outer_fold':outer,'native_fold_artifact_id':available[fold_name(outer)]['id'],'fold_report_sha256':sha256(path/'fold-result.json'),
            'ranker_final_tensor_sha256':report['actual_new_head_fits']['ranker']['final_tensor_sha256'],'gate_final_tensor_sha256':report['actual_new_head_fits']['gate']['final_tensor_sha256']})
    complete=folds==list(range(5)) and bool(merged) and all(len(p)==551 for p in merged.values()) and sum(len(r['spans']) for r in gold)==213
    if not complete:
        result={'schema':'v7-wave7-targeted-selection-FULL5-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),**verdict({},complete=False),
            'completed_folds':folds,'all_pass':False,'partial_quality_NOT_a_final_negative':True}
        write_json(directory/'result.json',result);retain_access(directory);c.seal(plan,directory,RESULT_NAME);c.publish(result,'wave7-selection-incomplete')
        raise ValueError('selection FULL5 incomplete; preserve all completed heads, never refit them')
    controls,adopted,reference,control_lineage=adopted_controls(plan,gold);merged.update(controls)
    for name,point in adopted.items():expected[name]=point['specification']
    points=measure(gold,merged,expected,directory/'metrics',bootstrap=True)
    for name,point in adopted.items():
        if points[name]['metrics']!=point['metrics']:raise ValueError('adopted control aggregate must remain unchanged')
        points[name]['original_control_aggregate_adopted']=point
    with np.load(directory/'metrics/seven-counts.npz',allow_pickle=False) as packet:counts={k:packet[k] for k in packet.files}
    with np.load(directory/'metrics/bootstrap-weights.npz',allow_pickle=False) as packet:draws=packet['weights']
    groups=a.read(directory/'metrics/row-order.json')['source_components'];grouped={k:np.asarray([v[g].sum(axis=0) for g in groups]) for k,v in counts.items()}
    primary=[arm for arm,spec in expected.items() if spec['eligible_for_final_ensemble'] and spec['calibration_budget']==.40]
    contrasts={};pvalues={};family_size=len(primary)*len(FROZEN_CONTROLS)
    for arm in primary:
        for control in FROZEN_CONTROLS:
            name=arm+'__minus__'+control;contrasts[name]=paired_summary(grouped[arm],grouped[control],draws,family_size=family_size)
            pvalues[name]=contrasts[name]['SpanF1']['centered_bootstrap_p_two_sided']
    adjusted=holm(pvalues)
    for name,value in adjusted.items():contrasts[name]['SpanF1']['Holm_p_across_registered_primary_contrasts']=value
    decision=verdict(points,complete=True);errors={}
    for arm in primary:
        summary,journal=audit.detailed_decomposition(gold,merged[arm],coordinates);errors[arm]=summary
        write_json(directory/'native-errors'/(arm+'.json'),journal)
    best=decision['best_eligible_new_arm']
    next_analysis=None
    if not decision['strictly_above_0_372_at_actual_FPR_le_0_40']:
        from tools.v7_wave6_finish_successor import choose_levers
        diagnosed=best['arm'] if best else max(primary,key=lambda arm:(points[arm]['SpanF1'],-points[arm]['tokenFPR'],arm))
        next_analysis={'diagnosed_arm':diagnosed,'actual_errors':errors[diagnosed],**choose_levers(errors[diagnosed]['counts']),
            'completed_objectives_are_not_refit_automatically':True,'next_unfitted_research_hypotheses':['own-A exclusive-gold candidate assignment / structured set loss rather than independent overlapping positives','new input-only candidate boundary lattice only if measured missing support warrants it'],
            'hypotheses_not_completed_new_fits_or_causal_proof':True}
        write_json(directory/'NEXT-ACTUAL-ERROR-ANALYSIS.json',next_analysis)
    write_json(directory/'OOF-predictions.json',merged);write_json(directory/'C-selected-policies-by-fold.json',policies)
    result={'schema':'v7-wave7-targeted-selection-FULL5-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),**decision,
        'completed_folds':folds,'OOF_pairs':551,'OOF_gold_spans':213,'original_gold_contract':gold_info['contract'],'arms':points,
        'conditional_paired_contrasts':contrasts,'bootstrap':{'resamples':20000,'seed':20261203,'unit':'whole source components','conditional_NOT_selection_corrected':True},
        'historical_GBM_reference_DIFFERENT_3_FOLD_NOT_PAIRED':reference,'matched_GBM_FULL5_is_NOT_historical_0_372':True,
        'actual_new_head_fits':{'ranker':5,'clean_answer_gate':5},'actual_head_optimizer_updates':{'ranker':5*repair.CONFIG['ranker']['updates'],'gate':5*repair.CONFIG['gate']['updates']},
        'completed_encoder_lexical_IDF_teacher_or_old_meta_fits_replayed':0,'raw_sources':sources,'fitted_head_sha256_by_fold':head_files,
        'independent_actual_source_A_heads_C_grid_T_count_audits':independent_audits,
        'frozen_control_native_lineage':control_lineage,'primary_error_decomposition':errors,'automatic_next_analysis':next_analysis,
        'supplemental_input_repair_branch_quality_is_separate_and_may_be_missing':True,
        'human_augmentation_or_legal_review_completed':False,'human_annotation_ceiling':None,'all_pass':True,
        'PASS_means':'actual source-bound complete selection FULL5, not a positive quality result or VAL permission'}
    if decision['strictly_above_0_372_at_actual_FPR_le_0_40']:
        write_json(directory/'BEST-CONFIGURATION-VAL-PENDING.json',{'schema':'v7-wave7-selection-frozen-winner-v1','provenance':provenance(),
            'winner':best,'policies':{fold:values[best['arm']] for fold,values in policies.items()},'head_sha256_by_fold':head_files,
            'configuration':repair.CONFIG,'plan_sha256':sha256(ROOT/PLAN),'VAL_authorized':False,'held_authorized':False,
            'routing':'original measured five-way source-component allocation; no new production route validated, no all551 refit',
            'original_outer_partition_sha256':digest(graph['outer_assignment']),'actual_parameter_assembly_is_next_job':True})
    write_json(directory/'result.json',result);(directory/'RESULTS.md').write_text(table(result),encoding='utf-8')
    retain_access(directory);c.seal(plan,directory,RESULT_NAME);c.publish(result,'wave7-selection-actual-FULL5-verdict')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as h:h.write('assemble='+str(decision['strictly_above_0_372_at_actual_FPR_le_0_40']).lower()+'\n')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as h:h.write(table(result))
    return result


def table(result):
    lines=['# WAVE7 — targeted selection repair, actual original FULL5','',
        'No completed encoder/lexical/IDF/teacher/meta retraining. Native candidates and evaluator unchanged. VAL/held CLOSED.','',
        '|Primary C.40 arm/control|SpanF1|actual tokenFPR|TP/FP/FN|Eligibility|','|---|---:|---:|---|---|']
    for arm,point in result.get('arms',{}).items():
        spec=point['specification']
        if spec['calibration_budget']!=.40:continue
        s=point['metrics']['span_level'];status='control only' if not spec['eligible_for_final_ensemble'] else 'bounded' if point['tokenFPR']<=.40 else 'INELIGIBLE FPR'
        lines.append(f"|{arm}|{point['SpanF1']:.9f}|{point['tokenFPR']:.9f}|{s['tp']}/{s['fp']}/{s['fn']}|{status}|")
    ref=result.get('historical_GBM_reference_DIFFERENT_3_FOLD_NOT_PAIRED')
    if ref:lines.append(f"|Historical GBM, DIFFERENT 3-fold, NOT PAIRED|{ref['SpanF1']:.9f}|{ref['tokenFPR']:.9f}|reference|not a FULL5 control|")
    lines+=['',result['next_step'],'','The .35/.38 sensitivity and unrestricted rows remain in raw JSON; neither can rescue a primary policy that overshoots actual tokenFPR.40.',
        'All matrices, own-A positive/competitor designs, gate input vectors, optimizer packets, policies, emissions, predictions and exact error examples stay native CI-only.',
        'Intervals are conditional on frozen fitted heads/C-policies and observed TRAIN; not selection corrected or blind confirmation.',
        'Legal/self new-input repair outcomes are separate; failures have null quality, not fabricated weak-model scores.',
        '**Even an eligible winner does not authorize VAL: a NEW direct user command is mandatory. Held CLOSED.**']
    return '\n'.join(lines)+'\n'


def assemble(plan,outer):
    """Real saved model/lexical/head/policy bundle; no fitting or closed IO."""
    import torch
    from safetensors.torch import load_file
    from tools import v7_learning as l
    path=current(plan,RESULT_NAME,OUT/'assembly-selection-verdict');freeze=a.read(path/'BEST-CONFIGURATION-VAL-PENDING.json')
    result=a.read(path/'result.json');c.provenance_check(result);c.provenance_check(freeze)
    if (not result['complete_selection_FULL5'] or not result['strictly_above_0_372_at_actual_FPR_le_0_40']
            or freeze['winner']!=result['best_eligible_new_arm'] or freeze['VAL_authorized'] or freeze['held_authorized']
            or freeze['plan_sha256']!=sha256(ROOT/PLAN)):raise ValueError('actual original FULL5 eligible frozen winner; no VAL authority')
    spec=plan['saved_small_refits'][str(outer)];source=saved.downloaded(spec);base=a.read(source/'base-result.json');fitted=a.read(source/'fit/fit.json')
    if (not fitted['complete_schedule'] or sha256(source/'fit/fit.json')!=base['summary']['fit_file_sha256']
            or l.tensor_sha(load_file(str(source/'refit-model.safetensors'),device='cpu'))!=fitted['final_model_sha256']):raise ValueError('actual original saved encoder weights required; never regenerate a missing model')
    directory=OUT/'assembled'/str(outer);directory.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(source/'refit-model.safetensors',directory/'model.safetensors');shutil.copytree(source/'lexical',directory/'lexical')
    shutil.copytree(path/'fitted-heads'/str(outer),directory/'selection-heads')
    if {kind:sha256(directory/'selection-heads'/(kind+'-head.json')) for kind in ('ranker','gate')}!=freeze['head_sha256_by_fold'][str(outer)]:
        raise ValueError('actual saved winner head parameters must match frozen FULL5 hashes')
    if freeze['winner']['specification']['source']=='frozen-plus-clean-gate':
        frozen=saved.downloaded(plan['frozen_profiles']['frozen-TV0-e6'][str(outer)]['emissions_artifact'])
        shutil.copyfile(frozen/'stronger-native-head.json',directory/'frozen-native-head.json')
    write_json(directory/'policy.json',freeze['policies'][str(outer)]);write_json(directory/'configuration.json',repair.CONFIG)
    report={'schema':'v7-wave7-actual-saved-parameters-assembled-VAL-CLOSED-v1','provenance':provenance(),'outer_fold':outer,
        'winner_arm':freeze['winner']['arm'],'encoder_source_artifact_id':spec['artifact']['id'],'encoder_tensor_sha256':fitted['final_model_sha256'],
        'selection_head_sha256':freeze['head_sha256_by_fold'][str(outer)],'new_optimizer_updates':0,'VAL_opened':False,'held_opened':False,
        'VAL_authorized':False,'held_authorized':False,'source_model_and_lexical_parameters_actually_copied':True,'all_pass':True}
    write_json(directory/'assembly.json',report);retain_access(directory);c.seal(plan,directory,f'v7-wave7-assembled-fold-{outer}');c.publish(report,f'wave7-actual-assembly-{outer}')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',required=True,choices=('guard','fold','collect','assemble','legal-source','legal-packet','self-admit','self-label','self-packet','supplement-fit','supplement-meta','supplement-collect'))
    parser.add_argument('--outer',type=int,choices=range(5));parser.add_argument('--node',choices=c.NODES)
    parser.add_argument('--lane',choices=final.LANES);parser.add_argument('--section',type=int,choices=range(c.SECTIONS));parser.add_argument('--shard',type=int,choices=range(16))
    args=parser.parse_args();plan=a.read(ROOT/PLAN);guard(plan);activate(plan)
    if args.stage=='guard':return
    try:
        if args.stage=='fold':return fold(plan,args.outer)
        if args.stage=='collect':return collect(plan)
        if args.stage=='assemble':return assemble(plan,args.outer)
        from tools import v7_wave7_input_repairs as inputs
        return inputs.run(args,plan)
    except BaseException as error:
        directory=OUT/'failure';directory.mkdir(parents=True,exist_ok=True)
        raw=traceback.format_exc().encode();(directory/'traceback.txt').write_bytes(raw)
        report={'schema':'v7-wave7-selection-or-input-stage-failure-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),
            'stage':args.stage,'outer_fold':args.outer,'node':args.node,'lane':args.lane,'section':args.section,'shard':args.shard,
            'exception_class':type(error).__name__,'reason_code':getattr(error,'reason_code','WAVE7_STAGE_FAILED__EXACT_NATIVE_CONTEXT_RETAINED'),
            'traceback_sha256':sha256(directory/'traceback.txt'),'unknown_exception_message_published':False,
            'failed_quality':None,'VAL_opened':False,'held_opened':False,'all_pass':False}
        write_json(directory/'context.json',report);retain_access(directory);c.publish(report,'wave7-stage-failure')
        raise SystemExit('WAVE7 stage failed; exact context/traceback retained only in native CI artifacts. No blind retry.') from None


if __name__=='__main__':main()
