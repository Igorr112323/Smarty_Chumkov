# SPDX-License-Identifier: MIT
# Original explicit failed-prefix continuation authority; LICENSE-V7.
"""A NEW execution revision, NOT a restart/rerun of failed47789657418.

Section0's committed1251 steps/model/AdamW/scheduler/RNG/cursor/ledger/history
are immutable parents. Common-pretrain DATA, numerical recipe, train engine,
labels/windows and step/optimizer/scheduler AST cannot change. Gold-only style,
decoder, evidence and no-step handoff/orchestration changes are separately
source-pinned, and are NOT falsely attributed to the original failed source.
All campaign IO remains manual CI only. No model architecture changes.
"""
import ast
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import subprocess
from spanver.v7_inputs import digest,strict_json
from tools.protocol_common import sha256,write_json,_append_access_record,provenance

ROOT=Path(__file__).resolve().parent.parent
PLAN='data/v7_learning_wave2_004_plan.json'
PREFIX='data/v7_learning_wave2_001_prefix_receipt.json'
DIAGNOSIS='data/v7_learning_wave2_001_handoff_diagnostic_receipt.json'
ZERO_IO_FAILURE='data/v7_learning_wave2_002_zero_IO_failure_receipt.json'
PRE_RESTORE_FAILURE='data/v7_learning_wave2_003_pre_restore_failure_receipt.json'
REVISION='wave2-domain-001-recovery-003'
BRANCH='arena/a09b0669-smarty-chumkov'
PARENT_RUN=47789657418
PARENT_SOURCE='f10d5c12bdd82c9bc0de9fb0f1ca3296bc16c37d'
# Changes in THESE files can affect gold-only processing or the externally
# checked no-step adapter, not common-pretrain numerical dependencies.
GOLD_OR_ORCHESTRATION={
    'tools/v7_wave2.py','tools/v7_runtime_continuation.py','tools/v7_diagnostics.py',
    'spanver/v7_goldstyle.py','spanver/v7_decoding.py','spanver/v7_candidate_stacking.py',
    '.github/workflows/v7-wave2.yml','.github/workflows/v7-pilot-log-diagnostic.yml','LICENSE-V7',
}


def active():return os.environ.get('SPANVER_V7_WAVE2_REVISION')==REVISION


def _dump(node):return ast.dump(node,annotate_fields=True,include_attributes=False)


def numerical_module_ast(raw,*,new):
    """Erase ONLY inventory metadata and the exact new resume-admission shim.

    Full remaining module AST must equal the pinned original. In particular all
    schedule/class weighting/optimizer/scheduler/step/save/ledger/report code is
    compared, not merely a hand-picked line that happens to contain loss().
    Any other change inside or outside the resume block fails closed.
    """
    tree=ast.parse(raw);fit=None
    for function in tree.body:
        if not isinstance(function,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        if function.name=='source_inventory':function.body=[ast.Pass()]
        if function.name=='fit':fit=function
    if fit is None:raise ValueError('one original fit function required')
    if new:
        names=[a.arg for a in fit.args.kwonlyargs]
        if names.count('source_transition')!=1:raise ValueError('one explicit continuation-only kwarg required')
        index=names.index('source_transition')
        if _dump(fit.args.kw_defaults[index])!=_dump(ast.Constant(None)):raise ValueError('source compatibility is NEVER implicit')
        del fit.args.kwonlyargs[index];del fit.args.kw_defaults[index]
        guards=[n for n in fit.body if isinstance(n,ast.If) and _dump(n.test)==_dump(ast.parse('resume_from is not None',mode='eval').body)]
        if len(guards)!=1:raise ValueError('one original resume guard required')
        block=guards[0];removed=[]
        for statement in block.body:
            if isinstance(statement,ast.ImportFrom) and statement.module=='tools.v7_runtime_continuation' and [a.name for a in statement.names]==['validate_binding_transition']:
                removed.append(statement)
            if isinstance(statement,ast.Expr) and _dump(statement.value)==_dump(ast.parse('validate_binding_transition(parent_report["binding"],binding,source_transition)',mode='eval').body):
                removed.append(statement)
            if isinstance(statement,ast.If) and _dump(statement.test)==_dump(ast.parse('parent_report["schedule"] != schedule',mode='eval').body):
                statement.test=ast.parse('parent_report["binding"] != binding or parent_report["schedule"] != schedule',mode='eval').body
        if len(removed)!=2:raise ValueError('only the reviewed two-statement source-admission shim may be erased')
        block.body=[n for n in block.body if n not in removed]
        calls=[n for n in ast.walk(block) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='resume_runtime']
        if len(calls)!=1:raise ValueError('exactly one no-step runtime resume call required')
        keywords=[k for k in calls[0].keywords if k.arg=='source_transition']
        if len(keywords)!=1 or _dump(keywords[0].value)!=_dump(ast.Name('source_transition',ast.Load())):
            raise ValueError('only the explicit source proof can enter the no-step adapter')
        calls[0].keywords.remove(keywords[0])
    return _dump(tree),_dump(fit)


def compatibility_proof(parent_inventory,current_inventory,old_learning_source,new_learning_source):
    old_ast,old_fit=numerical_module_ast(old_learning_source,new=False)
    new_ast,new_fit=numerical_module_ast(new_learning_source,new=True)
    if old_ast!=new_ast or old_fit!=new_fit:raise ValueError('common-pretrain numerical module/fit AST changed; continuation forbidden')
    changed={name:{'parent':value,'child':current_inventory.get(name)} for name,value in parent_inventory.items()
             if value!=current_inventory.get(name)}
    for name,change in changed.items():
        if name=='tools/v7_learning.py':continue # exact numerical AST proof above
        if name in GOLD_OR_ORCHESTRATION or name.startswith('tests/'):continue
        raise ValueError('a common-pretrain numerical/input/recipe dependency changed: '+name)
    if any(change['child'] is None for change in changed.values()):raise ValueError('no dropped original source pins')
    return {'schema':'v7-common-pretrain-source-compatibility-proof-v1',
        'parent_source_inventory_sha256':digest(parent_inventory),'child_source_inventory_sha256':digest(current_inventory),
        'changed_files':changed,'added_files':{k:v for k,v in current_inventory.items() if k not in parent_inventory},
        'unchanged_shared_numerical_module_AST_sha256':hashlib.sha256(old_ast.encode()).hexdigest(),
        'unchanged_fit_numerical_AST_sha256':hashlib.sha256(old_fit.encode()).hexdigest(),
        'unchanged_original_file_pins':{k:v for k,v in parent_inventory.items() if k not in changed},
        'AST_masks':'source inventory body + exactly reviewed optional resume-proof admission shim; ALL other AST compared',
        'optimizer_scheduler_loss_labels_windows_or_schedule_changed':False,
        'gold_only_changes_apply_to_old_failed_source_claimed':False}


def source_matched_code_gate(history,current):
    """A separate successful full-dependency code-only run BEFORE campaign IO.

    Require this exact revision/source, not the old204-test run. Metadata is
    from the authenticated workflow API; the entire workflow is source-pinned.
    """
    matches=[r for r in history['workflow_runs'] if r['head_branch']==BRANCH
        and r['head_sha']==current['head_sha'] and r['display_title']=='V7 learning / test / small-ce-001']
    if (history['total_count']>100 or len(matches)!=1 or matches[0]['status']!='completed'
            or matches[0]['conclusion']!='success' or matches[0]['run_attempt']!=1
            or matches[0]['event']!='workflow_dispatch'
            or matches[0]['path']!='.github/workflows/v7-pilot-log-diagnostic.yml'
            or matches[0]['updated_at']>current['created_at']):
        raise ValueError('one successful same-source full-dependency code-only gate must finish BEFORE recovery dispatch')
    return {k:matches[0][k] for k in ('id','head_sha','run_attempt','status','conclusion','updated_at','html_url')}


def ci_scope(l,current_inventory):
    from tools.protocol_common import require_acceptance
    if (not active() or os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch'
            or os.environ.get('GITHUB_REPOSITORY')!='Igorr112323/Smarty_Chumkov' or os.environ.get('GITHUB_RUN_ATTEMPT')!='1'
            or os.environ.get('GITHUB_REF')!='refs/heads/'+BRANCH or not os.environ.get('GITHUB_SHA')
            or os.environ.get('SPANVER_SOURCE_SHA')!=os.environ.get('GITHUB_SHA') or not os.environ.get('GITHUB_RUN_ID')):
        raise ValueError('first-attempt explicit recovery CI before any campaign IO required')
    require_acceptance('Continue SAME V7 shared fit from committed1251, new pre-gold style/decoder revision; no prefix restart, VAL or held')
    current=l.gh('actions/runs/'+os.environ['GITHUB_RUN_ID'])
    title='V7 learning / wave2-recovery-003 / wave2-domain-001'
    history=l.gh('actions/workflows/v7-pilot-log-diagnostic.yml/runs?event=workflow_dispatch&per_page=100')
    own=[r for r in history['workflow_runs'] if r['head_branch']==BRANCH and r['display_title']==title]
    if (history['total_count']>100 or len(own)!=1 or own[0]['id']!=current['id'] or current['display_title']!=title
            or current['path']!='.github/workflows/v7-pilot-log-diagnostic.yml' or current['head_sha']!=os.environ['GITHUB_SHA']
            or current['run_attempt']!=1 or current['event']!='workflow_dispatch'):
        raise ValueError('one explicit recovery dispatch only; never restart or rerun original training')
    code_gate=source_matched_code_gate(history,current)
    plan=l.read(ROOT/PLAN)
    if (plan['schema']!='v7-wave2-explicit-recovery-and-goldstyle-plan-v1' or plan['revision']!=REVISION
            or plan['code_sha256']!={k:v for k,v in current_inventory.items() if k!=PLAN}
            or plan['prefix_receipt_sha256']!=sha256(ROOT/PREFIX) or plan['diagnostic_receipt_sha256']!=sha256(ROOT/DIAGNOSIS)
            or plan['prior_zero_IO_failure_receipt_sha256']!=sha256(ROOT/ZERO_IO_FAILURE)
            or plan['prior_pre_restore_failure_receipt_sha256']!=sha256(ROOT/PRE_RESTORE_FAILURE)
            or plan['start_optimizer_update']!=1251 or plan['remaining_optimizer_updates']!=3753
            or plan['required_separate_code_gate']!='same-source test/small-ce-001 success before recovery dispatch'
            or plan['required_style_preflight_views_before_resumed_updates']!=20
            or plan['repeat_section0_allowed'] or plan['optimizer_restart_allowed']
            or plan['VAL_or_held_authorized'] or plan['runtime_promotion_authorized']):
        raise ValueError('exact new source-pinned recovery/style plan required')
    previous=l.read(ROOT/ZERO_IO_FAILURE);prior=l.gh('actions/runs/'+str(previous['run']['id']))
    prior_jobs=l.gh('actions/runs/'+str(previous['run']['id'])+'/jobs?per_page=100')
    downstream=[j for j in prior_jobs['jobs'] if j['name'].startswith('wave2_recovery / ') and 'Authored regression' not in j['name']]
    if (prior['id']!=47870977648 or prior['head_sha']!=previous['run']['head_sha'] or prior['status']!='completed'
            or prior['conclusion']!='failure' or prior['run_attempt']!=1 or len(downstream)!=8
            or any(j['conclusion']!='skipped' for j in downstream)
            or previous['new_campaign_optimizer_updates']!=0 or previous['checkpoint_restore_started']
            or sha256(ROOT/previous['report']['path'])!=previous['report']['sha256']):
        raise ValueError('previous recovery must be a retained CODE-ONLY failure with every campaign job skipped; no numerical prefix retry')
    stopped=l.read(ROOT/PRE_RESTORE_FAILURE);stopped_run=l.gh('actions/runs/'+str(stopped['run']['id']))
    stopped_report=l.read(ROOT/stopped['report']['path'])
    if (stopped_run['id']!=47872663364 or stopped_run['head_sha']!=stopped['run']['head_sha']
            or stopped_run['conclusion']!='failure' or stopped_run['status']!='completed' or stopped_run['run_attempt']!=1
            or sha256(ROOT/stopped['report']['path'])!=stopped['report']['sha256']
            or stopped['new_campaign_optimizer_updates']!=0 or stopped['checkpoint_restore_started']
            or stopped_report['safe_trace']['known_constant_error_message']!='original saved section report differs from authenticated public bytes'):
        raise ValueError('retained exact pre-restore report-representation failure required; no already-consumed prefix retry')
    diagnostic=l.read(ROOT/DIAGNOSIS);run=l.gh('actions/runs/'+str(diagnostic['run']['id']))
    if (run['head_sha']!=diagnostic['run']['head_sha'] or run['status']!='completed' or run['conclusion']!='success'
            or run['run_attempt']!=1 or sha256(ROOT/diagnostic['report']['path'])!=diagnostic['report']['sha256']):
        raise ValueError('completed exact no-fit handoff diagnosis required before recovery')
    return {**current,'separate_source_matched_code_gate':code_gate}


def verify_original_report_representation(raw,public):
    """Caller authenticates the WHOLE original ZIP SHA/size before this parse.

    Public transport canonicalizes/sorts JSON keys, while original artifact
    files preserve insertion order. Never compare a reserialization byte SHA
    to the original file SHA. Require exact typed canonical JSON content; the
    archive authenticates original member bytes. Tensor/ledger/initialization
    and fit-file SHA checks below remain byte-exact against literal pins.
    """
    parsed=strict_json(raw)
    if digest(parsed)!=digest(public):
        raise ValueError('original authenticated archive report CONTENT differs from authenticated public report')
    return {'schema':'v7-original-report-serialization-equivalence-v1',
        'original_artifact_member_sha256':hashlib.sha256(raw).hexdigest(),
        'canonical_typed_content_sha256':digest(public),
        'original_member_bytes_authenticated_by_exact_outer_archive_SHA':True,
        'typed_content_equal':True,'public_reserialization_byte_SHA_used_as_original_member_pin':False}


def admit_original_prefix(l,directory,current_inventory):
    """Only the one known committed section0, not failed scratch or any prefix."""
    from tools.v7_wave2_handoff_diagnostic import fetch_archive,extract_one
    receipt=l.read(ROOT/PREFIX);run=l.gh('actions/runs/'+str(PARENT_RUN));directory=Path(directory)
    if (run['head_sha']!=PARENT_SOURCE or run['status']!='completed' or run['conclusion']!='failure' or run['run_attempt']!=1
            or receipt['optimizer_updates']!=1251 or receipt['gold_fits_started'] or receipt['completed_section_job']['conclusion']!='success'):
        raise ValueError('original failed run and successful committed1251 parent only')
    job=l.gh('actions/jobs/'+str(receipt['completed_section_job']['id']))
    if job['run_id']!=PARENT_RUN or job['conclusion']!='success':raise ValueError('successful original section0 job required')
    public=l.read(ROOT/receipt['prefix_report_path'])
    if sha256(ROOT/receipt['prefix_report_path'])!=receipt['prefix_report_sha256']:raise ValueError('externally authenticated original aggregate bytes required')
    original=public['source_sha256']
    old=subprocess.check_output(['git','show',PARENT_SOURCE+':tools/v7_learning.py'],cwd=ROOT).decode('utf-8')
    if hashlib.sha256(old.encode()).hexdigest()!=original['tools/v7_learning.py']:raise ValueError('exact original numerical source bytes required')
    proof=compatibility_proof(original,current_inventory,old,(ROOT/'tools/v7_learning.py').read_text())
    if proof['parent_source_inventory_sha256']!=public['fit']['binding']['source_inventory_sha256']:
        raise ValueError('original inventory differs from committed checkpoint binding')
    _append_access_record(l.OUT/'input-access.jsonl',{'phase':'intent_before_explicit_original_prefix_download',**provenance(),
        'run_id':PARENT_RUN,'artifact_id':receipt['prefix_artifact']['id'],'next_batch':1251,
        'source_compatibility_proof_sha256':digest(proof),'VAL_or_held_to_be_opened':False})
    archive=fetch_archive(receipt['prefix_artifact'],directory/'transport');directory.mkdir(parents=True,exist_ok=True)
    members={'section-result.json':2_000_000,'fit/fit.json':1_000_000,'fit/consumed-ids.json':4_000_000,
        'fit/checkpoint/manifest.json':32768,'fit/checkpoint/state.pt':4_000_000_000,'initial-model.safetensors':1_000_000_000}
    for name,limit in members.items():
        target=directory/name;target.parent.mkdir(parents=True,exist_ok=True);extract_one(archive,name,target,limit=limit)
    representation=verify_original_report_representation((directory/'section-result.json').read_bytes(),public)
    write_json(directory/'original-report-representation.json',representation)
    if (sha256(directory/'fit/fit.json')!=public['fit_file_sha256'] or l.read(directory/'fit/fit.json')!=public['fit']
            or sha256(directory/'initial-model.safetensors')!=public['initial_model_file_sha256']
            or sha256(directory/'fit/consumed-ids.json')!=public['fit']['consumed_file_sha256']
            or sha256(directory/'fit/checkpoint/manifest.json')!=public['fit']['checkpoint']['manifest_sha256']
            or sha256(directory/'fit/checkpoint/state.pt')!=public['fit']['checkpoint']['manifest']['state_file']['sha256']):
        raise ValueError('every exact checkpoint/initialization/ledger hash before any restore required')
    write_json(directory/'source-compatibility-proof.json',proof)
    transition={'schema':'v7-explicit-unchanged-pretrain-source-transition-v1',
        'parent_source_inventory_sha256':proof['parent_source_inventory_sha256'],
        'child_source_inventory_sha256':proof['child_source_inventory_sha256'],
        'unchanged_fit_numerical_AST_sha256':proof['unchanged_fit_numerical_AST_sha256'],
        'source_compatibility_proof_sha256':digest(proof),'parent_run_id':PARENT_RUN,
        'parent_source_sha':PARENT_SOURCE,'child_run_id':os.environ['GITHUB_RUN_ID'],
        'child_source_sha':os.environ['GITHUB_SHA'],'start_optimizer_update':1251,'new_execution_revision':REVISION,
        'original_report_representation':representation}
    return public,{k:receipt['prefix_artifact'][k] for k in ('id','name','digest','size_in_bytes','created_at','workflow_run')},transition,proof
