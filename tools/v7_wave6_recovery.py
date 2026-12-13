# SPDX-License-Identifier: MIT
"""User-authorized MISSING-ONLY continuation of wave6, never a new experiment.

Activates only the exact BSD-MD5 metadata adapter. Retries only self-label6,
unchanged, after authenticated read-only traceback diagnosis. No Unicode/input
normalization, dropped rows, relaxed windows, quotas or confidence thresholds.
Old202/146+7 source inventories and every frozen numerical reader stay intact.
"""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave6_common as parent, v7_next_common_wave as c, v7_legal_prepare as a
from tools import v7_common_artifacts as handoff
from tools.protocol_common import sha256, write_json, provenance
from spanver.v7_inputs import digest

PLAN = "data/v7_wave6_recovery_plan.json"
_BASE_CURRENT = parent.ORIGINAL_CURRENT
_BASE_ARTIFACTS = parent.ORIGINAL_ARTIFACTS
_BASE_PROVENANCE = c.provenance_check
_ADOPTED_PROOFS = set()
_CACHE = {}
_ACTIVE = None
_STAGE = None


def validate_registration(plan, *, root=ROOT):
    root = Path(root)
    base = a.read(root / plan['parent_plan_path'])
    if sha256(root / plan['parent_plan_path']) != plan['parent_plan_sha256']:
        raise ValueError('original running202 registration is immutable')
    changed = {'schema', 'registration', 'source_runs', 'external_artifacts', 'mixed_sources'}
    if any(plan.get(k) != v for k, v in base.items() if k not in changed):
        raise ValueError('no scientific recipe, source, quota, drift or verification change authorized')
    authority = a.read(root / plan['recovery_authorization_path'])
    if (sha256(root / plan['recovery_authorization_path']) != plan['recovery_authorization_sha256']
            or plan['schema'] != 'v7-wave6-missing-only-recovery-plan-v1'
            or plan['registration'] != 'v7-wave6-bsd-md5-shard6-recovery-001'
            or authority.get('legal_BSD_MD5_metadata_adapter_activation_authorized') is not True
            or plan['allowed_self_label_retry_shards'] != [6] or authority['targeted_self_label_retry_shards'] != [6]
            or authority['other_self_label_jobs_not_cancelled_or_retried'] is not True
            or any(authority[k] is not False for k in ('VAL_authorized', 'held_authorized'))):
        raise ValueError('exact user-authorized BSD metadata repair and shard6-only retry required')
    required_recovery = {'tools/v7_wave6_recovery.py', 'tools/v7_wave6_legal_metadata.py',
                         '.github/workflows/v7-wave6-recovery.yml', '.github/workflows/v7-wave6-recovery-fit-node.yml',
                         'tests/test_v7_wave6_legal_metadata.py', 'tests/test_v7_wave6_recovery.py',
                         'tests/fixtures/v7-wave6/ruslawod-data.txt', 'tests/fixtures/v7-wave6/ruslawod-md5sum.txt'}
    if not required_recovery <= set(plan['recovery_files_sha256']):
        raise ValueError('complete new recovery execution/test/metadata inventory required')
    original = a.read(root / 'data/v7_learning_wave5_close_plan.json')
    for name, expected in {**base['files_sha256'], **original['files_sha256'],
                           **original['frozen_verification_files_sha256'], **plan['recovery_files_sha256']}.items():
        if sha256(a.regular(root / a.policy.safe_path(name))) != expected:
            raise ValueError('immutable original or registered recovery source changed: ' + name)
    if plan['source_runs'] != {**base['source_runs'], str(plan['parent_run_id']): plan['parent_head_sha']}:
        raise ValueError('only the exact original wave6 may supply adopted completed work')
    for logical, spec in base['external_artifacts'].items():
        if plan['external_artifacts'].get(logical) != spec: raise ValueError('original accepted fitted sources cannot be replaced')
    for key, status in plan['mixed_sources'].items():
        variant, outer = key.split('/'); expected_name = f'v7-common-{variant}-{outer}'
        if status['status'] != 'complete_fold': raise ValueError('all10 already completed mixed folds must be adopted without refit')
        spec = plan['external_artifacts'][status['source']]
        if (spec['run_id'] != plan['parent_run_id'] or spec['head_sha'] != plan['parent_head_sha']
                or spec['artifact']['name'] != expected_name):
            raise ValueError('exact saved mixed fold identity required')
        c.artifact_identity(spec['artifact'], run_id=spec['run_id'], source_sha=spec['head_sha'])
    expected = {'v7-common-self-unlabeled-pool', *{f'v7-common-diagnostics-{i}' for i in range(5)}}
    if set(plan['adopted_current_artifacts']) != expected:
        raise ValueError('adopt exact original pool and all5 completed diagnostic folds, no regenerated inputs')
    for name, spec in plan['adopted_current_artifacts'].items():
        if (spec['run_id'] != plan['parent_run_id'] or spec['head_sha'] != plan['parent_head_sha']
                or spec['plan_sha256'] != plan['parent_plan_sha256'] or spec['artifact']['name'] != name):
            raise ValueError('exact original manifest run/head/plan/name required')
        c.artifact_identity(spec['artifact'], run_id=spec['run_id'], source_sha=spec['head_sha'])
    diagnosis = plan['diagnosis']; report = a.read(root / diagnosis['report_path'])
    if (sha256(root / diagnosis['report_path']) != diagnosis['report_sha256']
            or report['schema'] != 'v7-wave6-readonly-failure-diagnosis-v1' or report['all_pass'] is not True
            or str(report['provenance']['run_id']) != str(diagnosis['run_id'])
            or report['provenance']['sha'] != diagnosis['head_sha'] or report['retry_or_cancel_performed'] is not False
            or report['targets']['shard6']['known_constant_error_message'] != 'unmapped nonspace source characters; no silent truncation/normalization'
            or report['targets']['legal']['known_constant_error_message'] != 'exact unique upstream filename/MD5 metadata required'):
        raise ValueError('actual read-only original traceback diagnosis required BEFORE targeted retry')
    return base, authority


def scope(*, root=ROOT, api=a.gh, require_manifest=False):
    parent.context(); root = Path(root); plan = a.read(root / PLAN)
    base, _ = validate_registration(plan, root=root)
    current = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (current['path'] != plan['recovery_workflow'] or current['display_title'] != plan['recovery_title']
            or current['head_sha'] != os.environ['GITHUB_SHA'] or current['head_branch'] != a.BRANCH
            or current['run_attempt'] != 1 or current['event'] != 'workflow_dispatch'):
        raise ValueError('exact registered first-attempt missing-only recovery workflow required')
    history = api('actions/workflows/' + Path(plan['recovery_workflow']).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == a.BRANCH and r['display_title'] == plan['recovery_title']]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('one mechanical continuation only; no favorable scientific rerun')
    source = api('actions/runs/' + str(plan['parent_run_id']))
    if source['head_sha'] != plan['parent_head_sha'] or source['run_attempt'] != 1 or source['head_branch'] != a.BRANCH:
        raise ValueError('exact original parent source required without cancelling its useful jobs')
    for target in a.read(root / 'data/v7_wave6_readonly_trace_plan.json')['targets'].values():
        job = api('actions/jobs/' + str(target['job_id']))
        if job['run_id'] != plan['parent_run_id'] or job['conclusion'] != 'failure' or job['status'] != 'completed':
            raise ValueError('only actual failed legal and shard6 jobs may be retried')
    amendment = a.checked_plan(root=root)
    a.policy.validate_resolution(a.read(root / a.APPROVAL), a.read(root / a.LICENSE_RESOLUTION), a.read(root / a.EXCLUSIONS),
                                 approval_sha256=sha256(root / a.APPROVAL))
    parent.validate_closure(base, root=root)
    if require_manifest:
        from tools.v7_legal_transport import SEAL_SPEC
        seal = a.read(root / SEAL_SPEC['path'])
        if (os.environ.get('GITHUB_JOB') != 'legal_source' or seal['producer_job'] != 'legal_source'
                or seal['schema'] != SEAL_SPEC['schema'] or seal['XML_parsing_started'] is not False
                or seal['common_plan_sha256'] != sha256(root / PLAN) or seal['manifest_path'] != a.SOURCE_MANIFEST
                or seal['volume_count'] != 5):
            raise ValueError('same-job manifest-last source seal before any XML is still mandatory')
        _BASE_PROVENANCE(seal)
        plan = {**plan, 'legal_source_manifest_sha256': seal['manifest_sha256'],
                'runtime_source_seal_sha256': sha256(root / SEAL_SPEC['path'])}
    return amendment, plan


def open_registered_parent(source, destination, *, spec, name):
    """Cross-run adapter, NOT a rebind of the old reader/provenance/manifest.

    Authenticate the original exact registered run/head/plan/name and every
    unchanged file using frozen hashing/readers. Do not spoof CI environment,
    rewrite provenance, relax a check, or restage the payload as newly fitted.
    """
    expected = handoff.binding(spec['run_id'], spec['head_sha'], spec['plan_sha256'], name)
    source, destination = handoff._destination(source, destination)
    receipt = a.read(handoff.regular(source / handoff.MANIFEST))
    if (set(receipt) != {'schema', 'binding', 'files', 'content_sha256', 'transport'}
            or receipt['schema'] != handoff.SCHEMA or receipt['binding'] != expected
            or receipt['transport'] != handoff.CONTRACT or receipt['content_sha256'] != digest(receipt['files'])
            or handoff._files(source, skip_manifest=True) != receipt['files']):
        raise ValueError('exact unchanged registered parent handoff and all raw file bytes required')
    destination.mkdir(parents=True, exist_ok=False)
    for file in receipt['files']:
        target = destination / a.policy.safe_path(file); target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(handoff.regular(source / file), target); os.chmod(target, 0o600)
    if handoff._files(destination) != receipt['files']: raise ValueError('parent payload changed while adopting')
    if 'result.json' in receipt['files']:
        proof = a.read(destination / 'result.json')
        _BASE_PROVENANCE(proof, run_id=spec['run_id'], source_sha=spec['head_sha'])
        _ADOPTED_PROOFS.add(digest(proof))
    c.journal('unchanged_original_parent_artifact_adopted_NOT_refitted', original_binding=expected,
              original_artifact_id=spec['artifact']['id'], original_content_sha256=receipt['content_sha256'])
    return destination


def artifacts(run):
    values = _BASE_ARTIFACTS(run)
    if _ACTIVE is not None and str(run) == os.environ.get('GITHUB_RUN_ID'):
        adopted = {name: spec['artifact'] for name, spec in _ACTIVE['adopted_current_artifacts'].items()}
        if set(values) & set(adopted): raise ValueError('adopted completed artifact may not be regenerated or overwritten')
        return {**values, **adopted}
    return values


def current_artifact(plan, name, directory):
    key = (name, str(directory))
    if key in _CACHE and _CACHE[key].is_dir(): return _CACHE[key]
    if name not in plan['adopted_current_artifacts']:
        result = _BASE_CURRENT(plan, name, directory)
    else:
        spec = plan['adopted_current_artifacts'][name]
        actual = a.gh('actions/artifacts/' + str(spec['artifact']['id']))
        path = c.fetch(actual, c.OUT / 'parent-downloads' / name, run_id=spec['run_id'], source_sha=spec['head_sha'], registered=spec['artifact'])
        result = open_registered_parent(path, directory, spec=spec, name=name); shutil.rmtree(path)
    _CACHE[key] = Path(result); return Path(result)


def provenance_check(value, *, run_id=None, source_sha=None):
    if run_id is not None or source_sha is not None:
        return _BASE_PROVENANCE(value, run_id=run_id, source_sha=source_sha)
    if digest(value) in _ADOPTED_PROOFS:
        return _BASE_PROVENANCE(value, run_id=_ACTIVE['parent_run_id'], source_sha=_ACTIVE['parent_head_sha'])
    return _BASE_PROVENANCE(value)


def seal(plan, directory, name):
    if _STAGE == 'adopted-audit' and name == 'v7-common-wave6-OOF': name = 'v7-common-wave6-adopted-only-OOF'
    return parent.seal(plan, directory, name)


def activate(plan):
    global _ACTIVE
    _ACTIVE = plan
    parent.activate(plan)
    c.PLAN = a.COMMON_PLAN = PLAN
    a.approved_scope = scope
    c.current_artifact = current_artifact; c.artifacts = artifacts
    c.provenance_check = provenance_check; c.seal = seal
    # Explicit authorized activation ONLY in this new recovery process.
    # Neither the executed transport module bytes nor the old registration change.
    from tools import v7_legal_transport as transport, v7_wave6_legal_metadata as repair
    transport.volume_contract = repair.volume_contract


def admit(plan):
    path = c.external(plan, 'wave5_closure', c.OUT / 'actual-wave5-closure')
    closure = plan['wave5_closure']
    if (sha256(path / 'result.json') != closure['collector_artifact_result_sha256']
            or a.read(path / 'result.json') != a.read(ROOT / closure['report_path'])
            or a.read(path / 'VERDICT.json') != a.read(ROOT / closure['verdict_path'])):
        raise ValueError('native original wave5 closure remains structurally and byte authenticated')
    # Checks all10 saved mixed heads/matrices WITHOUT fitting them again.
    c.prepare(plan)
    report = {'schema':'v7-wave6-missing-only-recovery-admission-v1','provenance':provenance(),
        'parent_run_id':plan['parent_run_id'],'plan_sha256':sha256(ROOT / PLAN),
        'legal_BSD_metadata_adapter_active':True,'other_data_sources_or_minima_changed':False,
        'self_label_retry_shards':[6],'original_pool_rows':2605,'other_self_label_jobs_untouched':True,
        'completed_mixed_folds_adopted':10,'completed_diagnostic_folds_adopted':5,
        'new_encoder_or_meta_fits_in_admission':0,'VAL_opened':False,'held_opened':False,'all_pass':True}
    write_json(c.OUT / 'recovery-public/admission.json',report);c.publish(report,'wave6-missing-only-admission')


def presentation(report, directory):
    from tools.v7_common_collect import result_table
    lines=[result_table(report)]
    diag=report.get('annotation_consistency_diagnostic')
    if diag:
        lines += ['\n## Gold-consistency — отдельная строка результата (автоматический proxy)',
          '|Сопоставление|Span F1 IoU≥.5|Token agreement|Token Cohen κ|', '|---|---:|---:|---:|']
        for name in ('gold_vs_rule','gold_vs_frozen_model','gold_vs_paraphrased_document_model','frozen_model_vs_paraphrase_model'):
            item=diag[name]; kappa=item['token_Cohen_kappa_automated_views_only']
            lines.append(f"|{name}|{item['span_IoU_0_5_F1']:.6f}|{item['token_observed_agreement']:.6f}|{kappa if kappa is not None else 'undefined'}|")
        lines += [f"Paraphrase changed/unchanged: {diag['paraphrase_changed_pairs']}/{diag['paraphrase_unchanged_pairs']}; исходных gold-spans сохранено {diag['original_gold_spans_retained']}.",
                  '**Это proxy согласованности, НЕ human-human agreement, НЕ доказанный потолок и НЕ основание исправлять gold. Независимых human reviews: 0.**']
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    (directory/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    write_json(directory/'annotation-consistency.json',diag)
    return directory


def collect(plan, *, adopted_only=False):
    from tools.v7_common_collect import collect as frozen_collect
    try:
        report=frozen_collect(plan)
    except ValueError:
        path=c.OUT/'OOF/result.json'
        if not path.is_file():raise
        report=a.read(path)
        if report['complete_wave6'] is not False or report['all_pass'] is not False:raise
        presentation(report,c.OUT/'recovery-public')
        if not adopted_only:raise
        if (report['diagnostic_completed_folds']!=list(range(5))
                or report['annotation_consistency_diagnostic']['original_gold_spans_retained']!=213
                or report['annotation_consistency_diagnostic']['gold_vs_frozen_model']['pairs']!=551):
            raise ValueError('saved diagnostics require complete original FULL5/551/213 raw coverage')
        mixed=[s for s in report['summaries'] if s['lane'].startswith('mixed-')]
        if len(mixed)!=2 or any(not s['complete_five_fold_OOF'] for s in mixed):
            raise ValueError('both saved mixed variants require original FULL5 raw matrices/predictions')
        evidence={'schema':'v7-wave6-adopted-FULL5-diagnostics-and-combinations-v1','provenance':provenance(),
          'parent_run_id':plan['parent_run_id'],'complete_wave6':False,'mixed_summaries':mixed,
          'annotation_consistency_diagnostic':report['annotation_consistency_diagnostic'],
          'diagnostic_completed_folds':report['diagnostic_completed_folds'],
          'new_encoder_meta_or_diagnostic_fits':0,'models_or_generators_replayed':False,
          'automated_proxy_NOT_human_agreement':True,'VAL_opened':False,'held_opened':False,'all_pass':True}
        write_json(c.OUT/'recovery-public/adopted-audit.json',evidence);c.publish(evidence,'wave6-adopted-readonly-FULL5')
        return evidence
    presentation(report,c.OUT/'recovery-public');return report


def main():
    global _STAGE
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',required=True,choices=('guard','admit','legal-source','legal-packet','fit','meta','self-label','adopted-audit','collect'))
    parser.add_argument('--outer',type=int,choices=range(5));parser.add_argument('--node',choices=c.NODES)
    parser.add_argument('--lane',choices=parent.LANES);parser.add_argument('--section',type=int,choices=range(c.SECTIONS))
    parser.add_argument('--shard',type=int,choices=[6])
    args=parser.parse_args();_STAGE=args.stage
    os.environ['SPANVER_V7_NEXT_COMMON_STAGE']=args.stage if args.stage.startswith('legal-') else 'prepare'
    _,plan=scope();activate(plan)
    if args.stage=='guard':return
    try:
        if args.stage=='admit':return admit(plan)
        if args.stage=='legal-source':return c.source(plan)
        if args.stage=='legal-packet':return c.packet(plan,args.outer,args.node)
        if args.stage=='fit':
            if args.lane=='self_training':raise ValueError('no self student until all16 unchanged pseudo shards pass; only shard6 retry authorized here')
            from tools.v7_common_science import fit_node
            result=fit_node(plan,args.lane,args.outer,args.node,args.section);parent.emit_complete(result['complete_schedule']);return result
        if args.stage=='meta':
            from tools.v7_common_science import legal_meta
            return legal_meta(plan,args.lane,args.outer)
        if args.stage=='self-label':
            if args.shard!=6 or os.environ.get('GITHUB_JOB')!='self_label6':raise ValueError('only failed shard6 may be retried, other jobs untouched')
            from tools.v7_wave6_self import label_shard
            return label_shard(plan,6)
        return collect(plan,adopted_only=args.stage=='adopted-audit')
    except BaseException as error:
        from tools.v7_wave6_readonly_trace import safe_trace
        directory=c.OUT/'local-failure';directory.mkdir(parents=True,exist_ok=True)
        trace=traceback.format_exc().encode();(directory/'traceback.txt').write_bytes(trace)
        report={'schema':'v7-wave6-missing-only-recovery-stage-failure-v1','provenance':provenance(),
          'stage':args.stage,'shard':args.shard,'lane':args.lane,'outer':args.outer,'node':args.node,'section':args.section,
          **safe_trace(trace),'original_parent_run_id':plan['parent_run_id'],'finished_fits_must_be_adopted':True,
          'original_data_and_all_minima_unchanged':True,'frozen_windows_and_QC_not_relaxed':True,
          'all_pass':False,'VAL_opened':False,'held_opened':False}
        write_json(directory/'context.json',report);c.publish(report,'wave6-missing-only-stage-failure');raise


if __name__=='__main__':main()
