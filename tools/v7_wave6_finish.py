# SPDX-License-Identifier: MIT
"""ONE final wave6 dispatch: independent branches and truthful terminal closure.

New explicit authority, not a rewrite of old202/146+7 or recovery science.
Frozen fit/evaluation/verification/checkpoint readers are reused unchanged.
Legal/self failures remain missing measurements, never artificial negatives.
"""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave6_common as parent, v7_wave6_recovery as recovery
from tools import v7_next_common_wave as c, v7_legal_prepare as a
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import digest, valid_sha
from spanver.v7_budget_selection import bounded_candidates, winner_key
from spanver import v7_self_input_qc as input_qc

PLAN = 'data/v7_wave6_finish_plan.json'
AUTHORITY = 'data/v7_wave6_finish_user_amendment.json'
WORKFLOW = '.github/workflows/v7-wave6-finish.yml'
FIT_WORKFLOW = '.github/workflows/v7-wave6-finish-fit-node.yml'
TITLE = 'V7 wave6 ONE final run / independent legal-self / explicit terminal failures'
TERMINAL_NAME = 'v7-finish-wave6-terminal'
STAGES = ('guard', 'admit', 'legal-source', 'legal-packet', 'self-admit', 'self-label', 'self-packet',
          'fit', 'meta', 'collect', 'successor', 'assemble')
LANES = ('legal', 'gold_repeat_control', 'legal_clean_control', 'self_training')


def validate_registration(plan, *, root=ROOT):
    root = Path(root)
    inherited = a.read(root / recovery.PLAN)
    if sha256(root / recovery.PLAN) != plan['immutable_recovery_plan_sha256']:
        raise ValueError('executed recovery registration remains immutable')
    recovery.validate_registration(inherited, root=root)
    original_pins = {**inherited['files_sha256'], **inherited['recovery_files_sha256']}
    # Every inherited scientific field is retained; only the scoped entry,
    # source inventory and explicitly superseded historical retry label differ.
    changed = {'schema', 'registration', 'workflow', 'run_title', 'files_sha256', 'allowed_self_label_retry_shards',
               'self_students_wait_for_all16_exact_pseudo_shards_and_unchanged_minima',
               'newly_scheduled_encoder_fits_NOT_completed'}
    if any(plan.get(key) != value for key, value in inherited.items() if key not in changed):
        raise ValueError('no source, recipe, confidence, quota, distribution or frozen verification change')
    authority = a.read(root / AUTHORITY)
    if (plan.get('schema') != 'v7-wave6-final-independent-branches-plan-v1'
            or plan.get('registration') != 'v7-wave6-final-independent-branches-001'
            or plan.get('execution_sealed') is not True or plan['workflow'] != WORKFLOW or plan['run_title'] != TITLE
            or sha256(root / AUTHORITY) != plan['finish_authority_sha256']
            or authority['maximum_finishing_scientific_dispatches'] != 1
            or authority['FULL5_wave6_administrative_closure_with_explicit_failed_branches_authorized'] is not True
            or authority['successor_without_renewed_consultations'] is not True
            or plan['input_admissibility_policy'] != input_qc.POLICY
            or any(authority[k] is not False or plan[k] is not False for k in ('VAL_authorized', 'held_authorized'))
            or plan['new_user_command_required_for_VAL'] is not True
            or plan['allowed_self_label_retry_shards'] != []
            or plan['self_stage_is_new_input_admissibility_NOT_old_shard6_retry'] is not True
            or plan['newly_scheduled_encoder_fits_NOT_completed'] != {'legal_and_matched_controls': 60, 'self_training': 20, 'combinations': 0}):
        raise ValueError('exact direct user authority for ONE final independent-branch run required')
    required = {AUTHORITY, WORKFLOW, FIT_WORKFLOW, 'tools/v7_wave6_finish.py', 'tools/v7_wave6_finish_self.py',
        'spanver/v7_self_input_qc.py', 'tools/v7_legal_python_archive.py', 'tools/v7_wave6_finish_successor.py',
        'tests/test_v7_wave6_finish.py', 'tests/test_v7_self_input_qc.py', 'tests/test_v7_legal_python_archive.py',
        'requirements-v7-wave6-finish.txt', 'docs/protocol/v7-wave6-final-independent-branches.md'}
    if not required <= set(plan['finish_files_sha256']) or plan['files_sha256'] != {**original_pins, **plan['finish_files_sha256']}:
        raise ValueError('all219 inherited pins plus complete final adapter/test/workflow inventory required')
    for name, expected in plan['files_sha256'].items():
        if not valid_sha(expected) or sha256(a.regular(root / a.policy.safe_path(name))) != expected:
            raise ValueError('old or final execution source differs: ' + name)
    if set(plan['original_self_failures']) != set(map(str, range(16))):
        raise ValueError('all16 original shard failures must be diagnosed, never blind retried')
    for shard, spec in plan['original_self_failures'].items():
        if spec['artifact']['name'] != 'v7-common-context-self_labels-' + shard:
            raise ValueError('fixed original failed shard diagnostic artifact required')
        c.artifact_identity(spec['artifact'], run_id=plan['parent_run_id'], source_sha=plan['parent_head_sha'])
    parent.validate_closure(inherited, root=root)
    return inherited, authority


def scope(*, root=ROOT, api=a.gh, require_manifest=False):
    parent.context(); root = Path(root); plan = a.read(root / PLAN)
    if os.environ.get('SPANVER_FINISH_PLAN_SHA256') != sha256(root / PLAN):
        raise ValueError('actual first-attempt final plan binding required before any payload IO')
    _, authority = validate_registration(plan, root=root)
    current = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (current['path'] != WORKFLOW or current['display_title'] != TITLE or current['head_sha'] != os.environ['GITHUB_SHA']
            or current['head_branch'] != a.BRANCH or current['run_attempt'] != 1 or current['event'] != 'workflow_dispatch'):
        raise ValueError('exact final-dispatch source/head/attempt/workflow required')
    history = api('actions/workflows/' + Path(WORKFLOW).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == a.BRANCH and r['display_title'] == TITLE]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('ONE finishing dispatch; no favorable failed-branch or metric retry')
    for run_id, expected in [(plan['parent_run_id'], plan['parent_head_sha']),
                              (plan['terminal_recovery_run_id'], plan['terminal_recovery_head_sha'])]:
        previous = api('actions/runs/' + str(run_id))
        if (previous['head_sha'] != expected or previous['head_branch'] != a.BRANCH
                or previous['run_attempt'] != 1 or previous['status'] != 'completed'):
            raise ValueError('exact terminal original/recovery sources required; no useful job cancellation')
    a.policy.validate_resolution(a.read(root / a.APPROVAL), a.read(root / a.LICENSE_RESOLUTION), a.read(root / a.EXCLUSIONS),
        approval_sha256=sha256(root / a.APPROVAL))
    if require_manifest:
        from tools.v7_legal_transport import SEAL_SPEC
        seal = a.read(root / SEAL_SPEC['path'])
        if (os.environ.get('GITHUB_JOB') != 'legal_source' or seal['producer_job'] != 'legal_source'
                or seal['schema'] != SEAL_SPEC['schema'] or seal['XML_parsing_started'] is not False
                or seal['common_plan_sha256'] != sha256(root / PLAN) or seal['manifest_path'] != a.SOURCE_MANIFEST
                or seal['volume_count'] != 5 or not valid_sha(seal['manifest_sha256'])):
            raise ValueError('same-job original-volume SHA manifest must still be sealed before XML parsing')
        recovery._BASE_PROVENANCE(seal)
        plan = {**plan, 'legal_source_manifest_sha256': seal['manifest_sha256'],
                'runtime_source_seal_sha256': sha256(root / SEAL_SPEC['path'])}
    return a.checked_plan(root=root), plan


def activate(plan):
    recovery.activate(plan)
    c.PLAN = a.COMMON_PLAN = PLAN
    a.approved_scope = scope
    from tools import v7_legal_transport as transport, v7_legal_python_archive as alternative
    transport.source_job = alternative.source_job
    from tools import v7_wave6_readonly_trace as safe
    safe.SOURCES = (*safe.SOURCES, 'tools/v7_wave6_finish.py', 'tools/v7_wave6_finish_self.py',
        'tools/v7_wave6_finish_successor.py', 'tools/v7_legal_python_archive.py', 'spanver/v7_self_input_qc.py',
        'tools/v7_common_collect.py', 'tools/v7_common_science.py')


def admit(plan):
    source = c.external(plan, 'wave5_closure', c.OUT / 'actual-wave5-closure')
    closure = plan['wave5_closure']
    if (sha256(source / 'result.json') != closure['collector_artifact_result_sha256']
            or a.read(source / 'result.json') != a.read(ROOT / closure['report_path'])
            or a.read(source / 'VERDICT.json') != a.read(ROOT / closure['verdict_path'])):
        raise ValueError('original native FULL5 closure/table/verdict bytes still required')
    c.prepare(plan)  # Checks all10 actual saved heads; no new fit.
    result = {'schema': 'v7-wave6-final-independent-admission-v1', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'old_execution_and_verification_pins_unchanged': True,
        'original_mixed_folds_adopted': 10, 'original_diagnostic_folds_adopted': 5,
        'legal_self_dependencies_independent': True, 'terminal_failed_branches_permitted_NOT_negative_metrics': True,
        'no_blind_shard_retry': True, 'new_fits_in_admission': 0, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(c.OUT / 'finish-public/admission.json', result); c.publish(result, 'finish-admission')
    return result


def terminal_result(raw, failures):
    """Administrative closure may include FAIL; accepted model rows still need FULL5."""
    summaries = {s['lane']: s for s in raw['summaries']}
    mixed = {'mixed-gbm-small-base-boundary', 'mixed-gbm-base-boundary'}
    if (raw['diagnostic_completed_folds'] != list(range(5))
            or raw['annotation_consistency_diagnostic']['original_gold_spans_retained'] != 213
            or any(lane not in summaries or not summaries[lane]['complete_five_fold_OOF']
                   or summaries[lane]['completed_folds'] != list(range(5))
                   or summaries[lane]['OOF_pairs'] != 551 or summaries[lane]['OOF_spans'] != 213 for lane in mixed)):
        raise ValueError('accepted actual FULL5 mixed arms and separate FULL5 proxy must remain present')
    branches, accepted = {}, [s for s in raw['summaries'] if s['complete_five_fold_OOF']]
    for branch, lanes in [('legal', LANES[:3]), ('self_training', ('self_training',))]:
        complete = all(summaries[l]['complete_five_fold_OOF'] and summaries[l]['completed_folds'] == list(range(5))
            and summaries[l]['OOF_pairs'] == 551 and summaries[l]['OOF_spans'] == 213
            and raw['actual_completed_encoder_fits'][l] == 20 for l in lanes)
        if branch == 'legal': complete = complete and len(raw['actual_legal_control_matching']) == 20
        reasons = [f for f in failures if f['stage'].startswith('legal' if branch == 'legal' else 'self') or f.get('lane') in lanes]
        if not complete and not reasons:
            reasons = [{'stage': branch, 'reason_code': 'MISSING_OR_UNAUDITED_FULL5_RAW_FITS_OR_FOLDS',
                        'raw_missing_entries': [v for v in raw['missing'] if any('/'+l+'/' in v for l in lanes)]}]
        branches[branch] = {'status': 'COMPLETE_FULL5' if complete else 'FAILED',
            'failure_kind': None if complete else 'TECHNICAL_FAIL' if branch == 'legal' and any(f['stage'] == 'legal-source' for f in reasons) else 'QC_OR_EXECUTION_FAIL',
            'lanes': list(lanes), 'failure_reasons': reasons,
            'completed_raw_audited_fits': {l: raw['actual_completed_encoder_fits'][l] for l in lanes},
            'failed_or_missing_lane_metrics': None,
            'failure_is_NOT_a_negative_quality_measurement': not complete}
        if not complete:
            accepted = [s for s in accepted if s['lane'] not in lanes]
    best = max(bounded_candidates(accepted), key=winner_key, default=None)
    passed = bool(best and best['SpanF1'] > .372 and best['tokenFPR'] <= .40)
    next_step = 'ASSEMBLE_EXISTING_COMPLETE_ELIGIBLE_WINNER__VAL_REQUIRES_NEW_COMMAND' if passed else 'START_NEXT_LEVERS_FROM_ACTUAL_ERROR_ANALYSIS__NO_RENEWED_CONSULTATION'
    verdict = ('WAVE6 CLOSED; accepted FULL5 only; ' + '; '.join(k+'='+v['status'] for k, v in branches.items())
        + f"; best eligible={best['SpanF1'] if best else None}@{best['tokenFPR'] if best else None}; {next_step}; VAL/held CLOSED.")
    return {'schema': 'v7-wave6-final-truthful-terminal-verdict-v1', 'provenance': provenance(),
        'wave6_closed': True, 'complete_wave6': raw['complete_wave6'], 'all_scientific_branches_complete': raw['complete_wave6'],
        'closure_with_explicit_failed_branches_by_new_direct_user_command': True, 'branches': branches,
        'accepted_FULL5_summaries': accepted, 'partial_or_failed_models_are_NOT_accepted_negative_rows': True,
        'frozen_controls': raw['frozen_controls'], 'historical_GBM_reference': raw['historical_GBM_reference'],
        'automated_gold_consistency_proxy_SEPARATE_NOT_model_arm': raw['annotation_consistency_diagnostic'],
        'human_human_agreement': None, 'proven_annotation_ceiling': None,
        'best_eligible_arm': best, 'strictly_above_0_372': passed, 'next_step': next_step,
        'one_line_verdict': verdict, 'raw_missing_entries_retained': raw['missing'],
        'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False,
        'new_direct_user_command_required_for_VAL': True, 'all_pass': True,
        'PASS_means': 'truthful source-bound terminal accounting, NOT all experiments successful'}


def failure_reports(plan):
    reports = []
    for name, artifact in c.artifacts(os.environ['GITHUB_RUN_ID']).items():
        if not name.startswith('v7-finish-status-'): continue
        path = c.fetch(artifact, c.OUT / 'terminal-stage-status' / name,
            run_id=os.environ['GITHUB_RUN_ID'], source_sha=os.environ['GITHUB_SHA'])
        files = list(path.rglob('context.json'))
        if len(files) != 1: raise ValueError('one exact aggregate failure context per status artifact required')
        report = a.read(files[0]); c.provenance_check(report)
        if report['schema'] != 'v7-wave6-final-stage-failure-v1' or report['plan_sha256'] != sha256(ROOT / PLAN):
            raise ValueError('actual same-run failed stage context required, not an inferred missing metric')
        reports.append(report)
    return reports


def table(report):
    lines = ['# WAVE6 — terminal accounting after ONE final independent-branch run', '',
        report['one_line_verdict'], '',
        '**Closure is administrative; each accepted model below is actual FULL5. Failed branches have no invented metrics.**', '',
        '|Arm, primary C.40|SpanF1|actual tokenFPR|TP / FP / FN|Status|', '|---|---:|---:|---|---|']
    for label, point in report['frozen_controls'].items():
        m = point['metrics']['span_level']
        lines.append(f"|{label}|{point['SpanF1']:.9f}|{point['tokenFPR']:.9f}|{m['tp']} / {m['fp']} / {m['fn']}|original frozen FULL5|")
    for summary in report['accepted_FULL5_summaries']:
        for name, point in summary['arms'].items():
            spec = point['specification']
            if spec['calibration_budget'] != .40 or spec['objective'] != 'fpr_budget': continue
            m = point['metrics']['span_level']
            lines.append(f"|{name}|{point['SpanF1']:.9f}|{point['tokenFPR']:.9f}|{m['tp']} / {m['fp']} / {m['fn']}|FULL5{' INELIGIBLE FPR' if point['tokenFPR'] > .40 else ''}|")
    for name, branch in report['branches'].items():
        if branch['status'] == 'FAILED':
            lines.append(f"|{name}|—|—|—|FAILED {branch['failure_kind']}; not a measured negative|")
    diag = report['automated_gold_consistency_proxy_SEPARATE_NOT_model_arm']
    lines += ['', '## Separate automated gold-consistency proxy — not human agreement or ceiling', '',
        '|Comparison|Span IoU≥.5 F1|Token kappa|', '|---|---:|---:|']
    for name in ('gold_vs_rule', 'gold_vs_frozen_model', 'gold_vs_paraphrased_document_model', 'frozen_model_vs_paraphrase_model'):
        d = diag[name]; lines.append(f"|{name}|{d['span_IoU_0_5_F1']:.9f}|{d['token_Cohen_kappa_automated_views_only']}|")
    lines += ['', '## Branch failure reasons', '```json', __import__('json').dumps(report['branches'], ensure_ascii=False, indent=2), '```', '',
        'Native raw collector retains all missing entries, partial journals/matrices and separate .35/.38 sensitivities/unrestricted rows. Missing legal/self quality is unknown, not zero.',
        'Human augmentation/legal review: not performed. Verbatim quotation is not free paraphrase.',
        '**VAL requires a new direct command after complete eligible SpanF1>.372@actual tokenFPR≤.40. Held stays closed.**']
    return '\n'.join(lines)+'\n'


def collect(plan):
    from tools.v7_common_collect import collect as frozen_collect
    try:
        raw = frozen_collect(plan)
    except ValueError:
        path = c.OUT / 'OOF/result.json'
        if not path.is_file(): raise
        raw = a.read(path)
        if raw['complete_wave6'] is not False or raw['all_pass'] is not False: raise
    result = terminal_result(raw, failure_reports(plan))
    directory = c.OUT / 'finish-terminal'; directory.mkdir(parents=True, exist_ok=False)
    result['native_raw_collector_result_sha256'] = sha256(c.OUT / 'OOF/result.json')
    result['native_raw_fit_audits_sha256'] = sha256(c.OUT / 'OOF/actual-raw-fit-audits.json')
    result['plan_sha256'] = sha256(ROOT / PLAN)
    write_json(directory / 'result.json', result); write_json(directory / 'VERDICT.json', result)
    (directory / 'RESULTS.md').write_text(table(result), encoding='utf-8')
    from tools.v7_wave6_finish_successor import freeze_winner
    if result['strictly_above_0_372']: freeze_winner(plan, result, directory)
    c.seal(plan, directory, TERMINAL_NAME); c.publish(result, 'finish-terminal-wave6-verdict')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as handle:
            handle.write('assemble='+str(result['strictly_above_0_372']).lower()+'\n')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as handle: handle.write(table(result))
    return result


def run(args, plan):
    if args.stage == 'admit': return admit(plan)
    if args.stage == 'legal-source': return c.source(plan)
    if args.stage == 'legal-packet': return c.packet(plan, args.outer, args.node)
    if args.stage in ('self-admit', 'self-label'):
        from tools import v7_wave6_finish_self as s
        return s.input_admission(plan) if args.stage == 'self-admit' else s.label_shard(plan, args.shard)
    if args.stage == 'self-packet':
        from tools.v7_wave6_self import packet
        return packet(plan, args.outer, args.node)
    if args.stage in ('fit', 'meta'):
        from tools.v7_common_science import fit_node, legal_meta
        if args.stage == 'meta': return legal_meta(plan, args.lane, args.outer)
        result = fit_node(plan, args.lane, args.outer, args.node, args.section)
        parent.emit_complete(result['complete_schedule']); return result
    if args.stage == 'collect': return collect(plan)
    from tools import v7_wave6_finish_successor as successor
    return successor.assemble(plan, args.outer) if args.stage == 'assemble' else successor.error_navigation(plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=STAGES)
    parser.add_argument('--outer', type=int, choices=range(5)); parser.add_argument('--node', choices=c.NODES)
    parser.add_argument('--lane', choices=LANES); parser.add_argument('--section', type=int, choices=range(c.SECTIONS))
    parser.add_argument('--shard', type=int, choices=range(16))
    args = parser.parse_args()
    os.environ['SPANVER_V7_NEXT_COMMON_STAGE'] = args.stage if args.stage.startswith('legal-') else 'prepare'
    _, plan = scope(); activate(plan)
    if args.stage == 'guard': return
    try:
        return run(args, plan)
    except Exception as error:
        from tools.v7_wave6_readonly_trace import safe_trace
        directory = c.OUT / 'local-failure'; directory.mkdir(parents=True, exist_ok=True)
        raw = traceback.format_exc().encode(); (directory / 'traceback.txt').write_bytes(raw)
        reason = getattr(error, 'reason_code', 'FINAL_STAGE_FAILED__SEE_EXACT_NATIVE_DIAGNOSIS')
        report = {'schema': 'v7-wave6-final-stage-failure-v1', 'provenance': provenance(),
            'plan_sha256': sha256(ROOT / PLAN), 'stage': args.stage, 'lane': args.lane, 'outer': args.outer,
            'node': args.node, 'section': args.section, 'shard': args.shard, 'reason_code': reason,
            **safe_trace(raw), 'exception_class': type(error).__name__,
            'failed_branch_metrics_are_missing_NOT_zero': True,
            'VAL_opened': False, 'held_opened': False, 'all_pass': False}
        write_json(directory / 'context.json', report); c.publish(report, 'finish-stage-failure')
        raise


if __name__ == '__main__': main()
