# SPDX-License-Identifier: MIT
"""Close wave5 once: explicit834 crash recovery; reuse every completed fit.

No numerical engine, checkpoint reader, evaluator or A/C/T change. The lost
835..1222 branch remains evidence; its388 updates are explicitly replayed once,
not counted twice in the5004-update schedule and never selected by a score.
Start/end outer4 is ALREADY complete in48669322585 and is not evaluated again.
VAL and held are not entry points of this continuation.
"""
import argparse
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave5 as w, v7_wave5_finish as prior
from tools import v7_learning as l
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import digest, nested_graph
from spanver import v7_system_fusion as fusion
from spanver.v7_budget_selection import bounded_candidates, winner_key

REGISTRATION = 'data/v7_learning_wave5_close_plan.json'
ORIGINAL = 48482146980
CACHED = 48669322585
CACHED_SHA = 'dc16471e9898b6fd94efb2226b82c14d93e24424'
START_UPDATE = 834
ABANDONED_UPDATE = 1222
REPEATED_UPDATES = 388
SECTION_UPDATES = 278  # Same5004 schedule, shorter durable sections than the timed-out417.
SECTIONS = tuple(range(3, 18))  # 834 +15*278 =5004.
NEW_LANES = ('base', 'aug', 'repeat')
MISSING_VARIANTS = ('base', 'gbm-small-base', 'gold-augmentation', 'gold-repeat-control')
ORIGINAL_DOWNLOAD = w.download
ORIGINAL_INVENTORY = w.inventory
ORIGINAL_ARM_SPECS = w.arm_specs
ORIGINAL_LOAD_RECORDS = w.load_records


def registration():
    return l.read(ROOT/REGISTRATION)


def activate():
    w.REGISTRATION = REGISTRATION
    w.SOURCE_SHAS.update({ORIGINAL: prior.PARENT_SHA, CACHED: CACHED_SHA})
    w.download = download
    w.public = public
    w.arm_specs = arm_specs
    w.load_records = load_records


def public(report, name):
    if report.get('schema') == 'v7-wave5-training-committed-v1' and report.get('lane') == 'base-shared':
        report = {**report, 'crash_recovery': recovery_disclosure(report['optimizer_updates'])}
    return prior.public(report, name)


def recovery_disclosure(cursor):
    if type(cursor) is not int or not START_UPDATE <= cursor <= 5004:
        raise ValueError('exact logical crash-recovery cursor required')
    return {'reason': '388 updates repeated after checkpoint rollback, crash-recovery; NOT cherry-picking',
        'checkpoint_rollback_from_actual_update': ABANDONED_UPDATE, 'restored_checkpoint_update': START_UPDATE,
        'abandoned_committed_update_interval': [835, 1222], 'authorized_repeated_updates': REPEATED_UPDATES,
        'repeated_updates_actually_recommitted_so_far': min(cursor-START_UPDATE, REPEATED_UPDATES),
        'new_commits_since_restored_checkpoint': cursor-START_UPDATE, 'logical_schedule_cursor': cursor,
        'physical_optimizer_commits_including_abandoned_branch': ABANDONED_UPDATE+cursor-START_UPDATE,
        'logical_target_updates': 5004, 'selection_by_metric_or_seed_retry': False,
        'abandoned_raw_journal_sha256': 'b5075df36b13d34dd0f81495219feba0722aa460674e66774b97f4c324fcdfd6'}


def artifact_source(name, *, current, available, cached, original):
    """Explicit priority, never substitute a failed original endpoint for its completion."""
    if name in available: return current, name
    if name == 'v7-wave5-base-shared-2': return ORIGINAL, 'v7-wave5-base-shared-1'
    if name in cached: return CACHED, name
    if name in original: return ORIGINAL, name
    raise ValueError('missing immutable work is not permission to replay a completed fit: '+name)


def download(name, directory, *, run=None):
    p = registration(); current = int(os.environ['GITHUB_RUN_ID'])
    originals = l.read(ROOT/'data/v7_learning_wave5_finish_plan.json')['parent_artifacts']
    cached = p['cached_artifacts']
    if run is None:
        if current not in w._INVENTORIES: w._INVENTORIES[current] = w.b.artifacts(current)
        run, name = artifact_source(name, current=current, available=w._INVENTORIES[current], cached=cached, original=originals)
    run = int(run)
    if run in (ORIGINAL, CACHED):
        expected = (originals if run == ORIGINAL else cached)[name]
        if run not in w._INVENTORIES: w._INVENTORIES[run] = w.b.artifacts(run)
        actual = w._INVENTORIES[run][name]
        if any(actual[key] != expected[key] for key in ('id', 'digest', 'size_in_bytes')):
            raise ValueError('exact registered original/cached artifact ID digest and size required')
    return ORIGINAL_DOWNLOAD(name, directory, run=run)


def original_numerical_inventory():
    """Keep the existing stream's binding, not a false new execution provenance.

    Every bound scientific byte remains identical. ONLY the launcher is new;
    the actual execution SHA and this adapter are separately bound by the
    current registration, provenance and crash-recovery sidecar. No numerical
    source-inventory wildcard, binding rewrite or frozen-reader edit is used.
    """
    p = registration(); inventory = p['original_pretrain_numerical_inventory']
    for name, expected in inventory.items():
        if name != '.github/workflows/v7-pilot-log-diagnostic.yml' and sha256(ROOT/name) != expected:
            raise ValueError('original common-pretrain numerical source changed: '+name)
    if digest(inventory) != p['original_pretrain_numerical_inventory_digest']:
        raise ValueError('immutable original numerical-inventory digest required')
    return inventory


@contextmanager
def common_schedule():
    """Section boundaries are persistence only; membership,5004 steps/LR are unchanged."""
    old = w.BASE_SECTION_UPDATES, w.BASE_SECTIONS, w.inventory
    w.BASE_SECTION_UPDATES, w.BASE_SECTIONS, w.inventory = SECTION_UPDATES, 18, original_numerical_inventory
    try: yield
    finally: w.BASE_SECTION_UPDATES, w.BASE_SECTIONS, w.inventory = old


@contextmanager
def recovery_journal(section):
    """Durable explicit fork/replay disclosure IN the actual raw fit journal.

    Only extra non-optimizer evidence events are appended. The frozen engine's
    batch bodies, hashes, optimizer/LR/RNG and checkpoint state are untouched.
    """
    original_append = l.append_fit_event
    target = w.OUT/f'base-shared/{section}/fit/fit-journal.jsonl'
    started = False
    def append(path, event):
        nonlocal started
        if Path(path) == target and not started:
            original_append(path, {'phase': 'explicit_user_authorized_checkpoint_crash_recovery',
                'created_utc': provenance()['created_utc'], 'section': section,
                'recovery': recovery_disclosure(section*SECTION_UPDATES),
                'reason': 'checkpoint rollback crash-recovery, NOT repeated runs for a favorable number'})
            started = True
        original_append(path, event)
        if (Path(path) == target and event.get('phase') == 'batch_committed'
                and event['committed_counts']['optimizer_updates'] == ABANDONED_UPDATE):
            original_append(path, {'phase': 'crash_recovery_388_repeated_updates_completed',
                'created_utc': provenance()['created_utc'],
                'fact': '388 updates repeated because checkpoint rollback, crash-recovery',
                'recovery': recovery_disclosure(ABANDONED_UPDATE)})
    l.append_fit_event = append
    try: yield
    finally: l.append_fit_event = original_append


def prepare():
    p = w.ci_scope()
    if (p['crash_recovery'] != {'authorized': True, 'checkpoint_update': 834,
            'abandoned_actual_update': 1222, 'repeated_updates': 388, 'target_update': 5004}
            or p['max_new_scientific_dispatches'] != 2 or p['favorable_retries_authorized']
            or p['VAL_authorized'] or p['held_authorized']):
        raise ValueError('exact user-authorized crash recovery only, never favorable retry or VAL')
    for run_id, expected in ((ORIGINAL, prior.PARENT_SHA), (CACHED, CACHED_SHA)):
        run = l.gh(f'actions/runs/{run_id}')
        if (run['id'] != run_id or run['head_sha'] != expected or run['status'] != 'completed'
                or run['conclusion'] != 'failure' or run['event'] != 'workflow_dispatch'
                or run['run_attempt'] != 1 or run['head_branch'] != p['branch']):
            raise ValueError('exact terminal original and completed-cache sources required')
    history = l.gh('actions/workflows/v7-pilot-log-diagnostic.yml/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == p['branch']
           and r['display_title'] == 'V7 learning / wave5-close / wave2-domain-001']
    if (len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']
            or own[0]['head_sha'] != os.environ['GITHUB_SHA'] or own[0]['run_attempt'] != 1):
        raise ValueError('one explicit closing dispatch; second requires authenticating all work of the first')
    original = l.read(download('v7-wave5-plan', w.OUT/'original-plan', run=ORIGINAL)/'result.json')
    if original['registration']['files_sha256'] != p['original_executed_registration_inventory']:
        raise ValueError('exact original executed registration required, not arbitrary replacement hashes')
    previous_recipe = l.RECIPE
    try:
        # The accepted TV0/e6 base recipe inherits the four completed-diagnosis
        # hashes from wave2. They belong to the ACTUAL fit inventory in addition
        # to the132 prepare-registration pins. Preserve all136, not just132.
        l.RECIPE = original['recipes']['base']
        actual_original_inventory = {**l.source_inventory(), **original['registration']['files_sha256']}
    finally:
        l.RECIPE = previous_recipe
    if actual_original_inventory != original_numerical_inventory():
        raise ValueError('exact recipe-dependent original numerical inventory required before checkpoint recovery')
    cached = l.read(download('v7-wave5-plan', w.OUT/'cached-plan', run=CACHED)/'result.json')
    raw_audit = l.read(ROOT/'docs/reports/v7-evidence/learning-wave5-finish/dc16471-actual-journal-audit.json')
    if (cached['audit'] != raw_audit or cached['provenance']['sha'] != CACHED_SHA
            or int(cached['provenance']['run_id']) != CACHED
            or len(raw_audit['historical']) != 20 or len(raw_audit['boundary']) != 20
            or len(raw_audit['meta_fits']) != 10 or not raw_audit['all_pass']
            or raw_audit['interrupted_base']['journal']['last_update'] != 1222
            or raw_audit['interrupted_base']['last_verified_checkpoint_update'] != 834):
        raise ValueError('reuse actual raw-journal/model/matrix audit, not job/DAG statuses')
    for name in p['cached_artifacts']:
        if any(name.startswith(f'v7-wave5-{lane}-base-') for lane in NEW_LANES):
            raise ValueError('a completed new-lane fit exists: explicitly adopt it, never train it again')
    plan = {**original, 'schema': 'v7-wave5-close-executed-plan-v1', 'provenance': provenance(),
        'registration': p, 'audit': raw_audit, 'source_run_id': ORIGINAL, 'cached_run_id': CACHED,
        'crash_recovery': recovery_disclosure(834), 'base_common_continuation_sections': list(SECTIONS),
        'base_common_section_updates': SECTION_UPDATES, 'one_unchanged5004_optimizer_LR_schedule': True,
        'start_end_FULL5_already_complete': True, 'start_end_repeated_fit_or_eval': False,
        'historical_or_small_or_boundary_repeated_fits': 0,
        'new_missing_encoder_fits': {lane: 20 for lane in NEW_LANES},
        'new_missing_meta_fits': {variant: 5 for variant in MISSING_VARIANTS},
        'augmentation_policy': 'reuse all1653candidates from all8shards; strict QC; fill ONLY rejected variant slots to3; no silent relabel/repair',
        'augmentation_final_eligibility': 'EXPERIMENTAL only with mandatory HUMAN_REVIEW_NOT_PERFORMED warning, per explicit user instruction',
        'VAL_by_new_user_command_only': True, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(w.OUT/'plan/result.json', plan)
    public({'schema': 'v7-wave5-close-plan-v1', 'provenance': provenance(),
        'source_run_id': ORIGINAL, 'cached_run_id': CACHED, 'actual_raw_audit_reused': True,
        'historical_nodes': 20, 'boundary_nodes': 20, 'saved_meta_fits': 10,
        'already_FULL5': ['gbm-small', 'start-end'], 'missing_FULL5': list(MISSING_VARIANTS),
        'crash_recovery': recovery_disclosure(834), 'base_sections': list(SECTIONS),
        'new_encoder_fits': 60, 'new_meta_fits': 20, 'held_opened': False, 'VAL_opened': False,
        'completed_training_or_endpoint_evaluation_repeated': 0, 'all_pass': True}, 'close-plan')


def audit_fit(directory, *, prefix_directory=None):
    fitted, proof = prior.fit_journal(directory)
    evidence = {'schema': 'v7-wave5-close-actual-fit-journal-audit-v1', 'provenance': provenance(),
        'fit_file_sha256': sha256(directory/'fit/fit.json'), 'actual_section_journal': proof,
        'binding': fitted['binding'], 'schedule': fitted['schedule'], 'complete_schedule': fitted['complete_schedule'],
        'optimizer_updates': fitted['optimizer_updates'], 'checkpoint': fitted['checkpoint'],
        'VAL_opened': False, 'held_opened': False}
    if fitted['checkpoint'] is not None: prior.checkpoint_files(directory, fitted)
    if prefix_directory is not None:
        parent, left = prior.fit_journal(prefix_directory)
        prior.checkpoint_files(prefix_directory, parent)
        prior.link_journals(left, proof, checkpoint=parent['checkpoint'])
        if fitted['binding'] != parent['binding'] or fitted['schedule'] != parent['schedule']:
            raise ValueError('unchanged complete schedule and binding across durable sections required')
        evidence['actual_prefix_journal'] = left
        evidence['prefix_checkpoint'] = parent['checkpoint']
        evidence['prefix_fit_file_sha256'] = sha256(prefix_directory/'fit/fit.json')
    write_json(directory/'actual-journal-audit.json', evidence)
    return evidence


def base_pretrain(section):
    if section not in SECTIONS: raise ValueError('only834 through5004 crash-recovery sections may run')
    w.ci_scope()
    current = w.b.artifacts(os.environ['GITHUB_RUN_ID'])
    if f'v7-wave5-base-shared-{section}' in current:
        raise ValueError('this common section already has an artifact; adopt it instead of repeating it')
    write_json(w.OUT/'crash-recovery'/f'section-{section}-intent.json', {
        'provenance': provenance(), 'phase': 'before_any_recovery_optimizer_update',
        'section': section, 'restored_cursor': section*SECTION_UPDATES,
        'recovery': recovery_disclosure(section*SECTION_UPDATES),
        'numerical_source_inventory_reused_from_original_stream': original_numerical_inventory(),
        'actual_execution_source_inventory': ORIGINAL_INVENTORY()})
    with common_schedule(), recovery_journal(section): w.base_pretrain(section)
    path = w.OUT/f'base-shared/{section}'
    evidence = audit_fit(path, prefix_directory=w.OUT/'parent-shared')
    if (evidence['actual_section_journal']['start_update'] != section*SECTION_UPDATES
            or evidence['optimizer_updates'] != (section+1)*SECTION_UPDATES):
        raise ValueError('exact crash-recovery section cursor required')
    journal_events = [json.loads(line) for line in (path/'fit/fit-journal.jsonl').read_text().splitlines()]
    notices = [event for event in journal_events if event['phase'] == 'explicit_user_authorized_checkpoint_crash_recovery']
    completed = [event for event in journal_events if event['phase'] == 'crash_recovery_388_repeated_updates_completed']
    expected_completed = int(section*SECTION_UPDATES < ABANDONED_UPDATE <= (section+1)*SECTION_UPDATES)
    if (len(notices) != 1 or notices[0]['recovery'] != recovery_disclosure(section*SECTION_UPDATES)
            or len(completed) != expected_completed
            or completed and completed[0]['recovery'] != recovery_disclosure(ABANDONED_UPDATE)):
        raise ValueError('explicit388update crash-recovery disclosure must be in the ACTUAL durable fit journal')
    evidence['crash_recovery'] = recovery_disclosure(evidence['optimizer_updates'])
    evidence['crash_recovery_notices_verified_inside_raw_journal'] = True
    evidence['repeated388completion_notice_in_this_section'] = bool(completed)
    evidence['numerical_inventory_sha256'] = digest(original_numerical_inventory())
    evidence['current_execution_source_sha'] = os.environ['GITHUB_SHA']
    write_json(path/'actual-journal-audit.json', evidence)
    if section == SECTIONS[-1]:
        pre = l.read(w.OUT/'base-common/pretrain.json')
        pre['crash_recovery'] = evidence['crash_recovery']
        pre['actual_last_section_journal_audit_sha256'] = sha256(path/'actual-journal-audit.json')
        pre['one_optimizer_LR_schedule_not_restarted'] = True
        write_json(w.OUT/'base-common/pretrain.json', pre)
    public({'schema': 'v7-wave5-close-base-section-v1', 'provenance': provenance(),
        'section': section, 'actual_journal_audit': evidence,
        'raw_journal_and_manifest_last_state_bytes_verified': True,
        'logical_full5004_complete': evidence['complete_schedule'],
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}, f'close-base-section-{section}')


def base(lane, outer, node, section):
    if lane not in NEW_LANES or section not in (0, 1): raise ValueError('only missing new-lane own-A fits')
    w.ci_scope(); current = w.b.artifacts(os.environ['GITHUB_RUN_ID'])
    name = f'v7-wave5-{lane}-base-{outer}-{node}'+('-prefix' if section == 0 else '')
    if name in current: raise ValueError('existing fit artifact cannot be replayed for a better number')
    w.base(lane, outer, node, section)
    path = w.OUT/f'bases/{lane}/{outer}/{node}/section-{section}'
    evidence = audit_fit(path, prefix_directory=w.OUT/'parent-base' if section else None)
    if section:
        fitted = l.read(path/'fit/fit.json')
        if (not fitted['complete_schedule'] or fitted['completed_epochs_by_phase'] != {'high_weight_gold_with_synthetic_replay': 6}):
            raise ValueError('actual six own-A epochs must finish before any full-fit assertion')
        packet = l.read(path/'base-result.json')
        packet['summary']['raw_actual_journal_audit_sha256'] = sha256(path/'actual-journal-audit.json')
        write_json(path/'base-result.json', packet)
    public({'schema': 'v7-wave5-close-own-A-journals-v1', 'provenance': provenance(),
        'lane': lane, 'outer_fold': outer, 'base_node': node, 'section': section,
        'actual_journal_audit': evidence, 'new_lexical_or_IDF_fits': 0,
        'complete_six_epoch_fit': bool(section and evidence['complete_schedule']),
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}, f'close-journal-{lane}-{outer}-{node}-{section}')


def load_records(view, outer):
    records = ORIGINAL_LOAD_RECORDS(view, outer)
    if view not in NEW_LANES: return records
    for node in w.NODES:
        path = w.OUT/f'records/{view}/{outer}/{node}'
        packet = l.read(path/'base-result.json'); audit = l.read(path/'actual-journal-audit.json')
        fitted, raw = prior.fit_journal(path)
        if (packet['summary']['raw_actual_journal_audit_sha256'] != sha256(path/'actual-journal-audit.json')
                or audit['fit_file_sha256'] != sha256(path/'fit/fit.json')
                or audit['actual_section_journal'] != raw or not audit['complete_schedule']
                or audit['provenance']['sha'] != os.environ['GITHUB_SHA']
                or audit['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']):
            raise ValueError('new own-A emissions require actual raw journal audits, not job success')
        prior.link_journals(audit['actual_prefix_journal'], raw, checkpoint=audit['prefix_checkpoint'])
        membership = l.read(path/'fit/membership.json')
        if (digest(membership['node']) != fitted['binding']['graph_node_sha256']
                or digest(membership['phases']) != fitted['binding']['fit_membership_sha256']
                or {m['pair_id'] for phase in membership['phases'] for m in phase['members'] if m['source'] == 'gold'}
                    != set(records[node]['node']['fit_gold_ids'])):
            raise ValueError('actual own-A fit membership and exclusions must bind saved emissions')
    return records


def arm_specs(variant):
    specs = ORIGINAL_ARM_SPECS(variant)
    if variant == 'gold-augmentation':
        # Explicit latest user grant: experimental configuration ONLY with the
        # absence of human review visible, never fabricated semantic approval.
        for spec in specs.values():
            spec.update(experimental_arm=True, human_review_pending=True,
                mandatory_configuration_warning='HUMAN_REVIEW_NOT_PERFORMED__EXPERIMENTAL_AUGMENTATION',
                eligible_for_final_ensemble=spec['objective'] == 'fpr_budget')
    return specs


def fold(variant, outer):
    if variant not in (*MISSING_VARIANTS, *fusion.MIXED_VARIANTS):
        raise ValueError('completed historical fusion and endpoint folds must never run again')
    w.ci_scope()
    if f'v7-wave5-{variant}-outer-{outer}' in w.b.artifacts(os.environ['GITHUB_RUN_ID']):
        raise ValueError('completed meta fit/evaluation exists; no score retry')
    return w.fold(variant, outer)


def check_fold(path, variant, outer, source, graph):
    report = l.read(path/'fold-result.json'); fit = report['actual_meta_fit']
    expected_sha = w.SOURCE_SHAS[source] if source != int(os.environ['GITHUB_RUN_ID']) else os.environ['GITHUB_SHA']
    if (not report['all_pass'] or report['lane'] != variant or report['outer_fold'] != outer
            or report['provenance']['sha'] != expected_sha or int(report['provenance']['run_id']) != source
            or l.read(path/'executed-DAG.json') != graph['chains'][outer]
            or sha256(path/'head.json') != fit['head_sha256'] or sha256(path/'A-inner-matrix.npz') != fit['matrix_sha256']
            or l.read(path/'actual-meta-fit.json') != fit or fit['phase'] != 'actual_meta_fit_completed'
            or fit['iterations_completed'] != 240 or fit['C_or_T_used_for_fit']):
        raise ValueError('exact own-A240iteration head/raw matrix and C/T policy/predictions required')
    if variant in ('gbm-small', 'start-end'):
        prior.verify_meta(path, variant=variant, outer=outer,
            registration=l.read(ROOT/'data/v7_learning_wave5_finish_plan.json'))
    elif fit['provenance']['sha'] != expected_sha or int(fit['provenance']['run_id']) != source:
        raise ValueError('new meta witness must have exact closing-dispatch provenance')
    return report


def closing_decision(summaries, *, base_complete):
    expected = set(fusion.VARIANTS)
    complete = bool(base_complete and {s['lane'] for s in summaries} == expected
                    and len(summaries) == len(expected) and all(s['complete_five_fold_OOF'] for s in summaries))
    eligible = bounded_candidates(summaries)
    best = max(eligible, key=winner_key) if eligible else None
    passed = bool(complete and best and best['SpanF1'] > .372 and best['tokenFPR'] <= .40)
    return {'complete': complete, 'best': best, 'passed_strict_anchor': passed,
        'next_step': 'assemble_frozen_best_configuration_VAL_PENDING_NEW_COMMAND' if passed else
                     'wave6_remaining_predeclared_combinations_no_encoder_refit' if complete else 'blocked_incomplete',
        'run_mixed': complete and not passed, 'VAL_authorized': False, 'held_authorized': False}


def primary(summary):
    return next((p for p in summary['arms'].values() if p['specification']['source'] == summary['lane']
                 and p['specification']['objective'] == 'fpr_budget'
                 and p['specification']['calibration_budget'] == .40), None)


def write_results(directory, report):
    lines = ['# V7 — '+('волна6: оставшиеся комбинации, без encoder refit' if report.get('scope') == 'mixed' else 'волна5: фактические FULL5 результаты'), '',
        'Основной критерий: SpanF1 при **actual tokenFPR≤0.40**, primary C-budget0.40. Чувствительности и unrestricted не участвуют в T-отборе.', '',
        '|Arm / статус|SpanF1|actual tokenFPR|Span TP / FP / FN|', '|---|---:|---:|---|']
    old = report['historical_GBM_reference']; tp, fp, fn = old['span_TP_FP_FN']
    lines.append(f"|GBM historical / другой3fold procedure, не paired|{old['SpanF1']:.6f}|{old['tokenFPR']:.6f}|{tp} / {fp} / {fn}|")
    seen = set()
    for summary in report['summaries']:
        for arm, p in summary['arms'].items():
            spec = p['specification']
            if spec['calibration_budget'] != .40 or spec['objective'] != 'fpr_budget' or arm in seen: continue
            seen.add(arm); status = 'FULL5' if summary['complete_five_fold_OOF'] else 'PARTIAL'
            if summary['lane'] == 'gold-augmentation': status += '; EXPERIMENTAL, HUMAN REVIEW NOT PERFORMED'
            if p['tokenFPR'] > .40: status += '; FPR OVERSHOOT — INELIGIBLE'
            s = p['metrics']['span_level']
            lines.append(f"|{arm} / {status}|{p['SpanF1']:.6f}|{p['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|")
    best = report['best_bounded_arm']
    lines += ['', f"Полная волна5: {report['complete_wave5']}. Факт crash-recovery: 388 updates835–1222 повторены после отката к checkpoint834; не cherry-picking."]
    if best:
        lines += ['', f"Лучший допустимый arm: {best['arm']}, SpanF1={best['SpanF1']:.6f}@actualFPR={best['tokenFPR']:.6f}; >0.372: {best['SpanF1']>.372}; >0.45: {best['SpanF1']>.45}.", '',
            '## Чувствительности того же arm (не fallback)', '|C-budget / objective|SpanF1|actual tokenFPR|Span TP / FP / FN|', '|---|---:|---:|---|']
        summary = next(s for s in report['summaries'] if s['lane'] == best['lane'])
        for p in summary['arms'].values():
            spec = p['specification']
            if spec['source'] != best['lane']: continue
            s = p['metrics']['span_level']; label = str(spec['calibration_budget']) if spec['calibration_budget'] is not None else 'unrestricted / отдельно'
            lines.append(f"|{label}|{p['SpanF1']:.6f}|{p['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|")
    lines += ['', f"Следующий шаг: {report['next_step']}. VAL требует новой команды пользователя; VAL/held не открыты.",
        'Сырые A-inner матрицы, журналы, checkpoint и C/T-emissions сохранены в исходных CI artifacts. Ручная проверка аугментации не выполнена.']
    (directory/'RESULTS.md').write_text('\n'.join(lines)+'\n')


def collect(*, mixed=False):
    w.ci_scope(); plan = w.plan_source()
    gold, _ = l.load_gold(w.OUT/'inputs-gold'); graph = nested_graph(gold)
    previous_path = download('v7-wave5-finish-OOF', w.OUT/'previous-OOF', run=CACHED)
    previous = l.read(previous_path/'result.json')
    if digest(previous) != registration()['cached_final_OOF_digest']:
        raise ValueError('exact already completed FULL5 parent metrics required')
    previous_summaries = {s['lane']: s for s in previous['summaries']}
    variants = fusion.MIXED_VARIANTS if mixed else fusion.VARIANTS
    current = w.b.artifacts(os.environ['GITHUB_RUN_ID']); summaries = []; missing = []; policies = {}; heads = {}
    for variant in variants:
        predictions = {}; specs = {}; folds = []; policies[variant] = {}; heads[variant] = {}
        for outer in range(5):
            name = f'v7-wave5-{variant}-outer-{outer}'
            try:
                source, actual_name = artifact_source(name, current=int(os.environ['GITHUB_RUN_ID']),
                    available=current, cached=registration()['cached_artifacts'],
                    original=l.read(ROOT/'data/v7_learning_wave5_finish_plan.json')['parent_artifacts'])
            except ValueError:
                missing.append(name); continue
            path = download(actual_name, w.OUT/f'collected/{variant}/{outer}', run=source)
            if not (path/'fold-result.json').is_file(): missing.append(name+'/fold-result.json'); continue
            report = check_fold(path, variant, outer, source, graph)
            own_specs = {a: p['specification'] for a, p in report['arms'].items()}
            if specs and own_specs != specs: raise ValueError('same arm specifications across all5folds required')
            specs = own_specs; own = l.read(path/'T-predictions.json')
            if set(own) != set(specs): raise ValueError('every arm and frozen control needs its exact predictions')
            for arm, values in own.items():
                merged = predictions.setdefault(arm, {})
                if set(values) != set(graph['chains'][outer]['outer_target_ids']) or set(merged) & set(values):
                    raise ValueError('one exact own-T prediction per original pair; no fold substitution')
                merged.update(values)
            folds.append(outer)
            policies[variant][str(outer)] = l.read(path/'C-selected-policies.json')
            heads[variant][str(outer)] = report['actual_meta_fit']['head_sha256']
        rows = [r for r in gold if predictions and r['pair_id'] in next(iter(predictions.values()))]
        reused = variant in ('gbm-small', 'start-end')
        if reused:
            old = previous_summaries[variant]
            if folds != old['completed_folds'] or len(rows) != old['OOF_pairs'] or not old['complete_five_fold_OOF']:
                raise ValueError('already complete FULL5 lanes must stay complete without fit/eval/metric replay')
            points = old['arms']
            old_predictions = l.read(previous_path/variant/'predictions.json')
            if old_predictions != predictions: raise ValueError('completed own-T predictions must be byte-equivalent after parsing')
        else:
            points = w.b.measure(rows, predictions, specs, w.OUT/f'OOF/{variant}/metrics', bootstrap=True) if rows else {}
        write_json(w.OUT/f'OOF/{variant}/predictions.json', predictions)
        summaries.append({'lane': variant, 'complete_five_fold_OOF': folds == list(range(5)) and len(rows) == 551
            and sum(len(r['spans']) for r in rows) == 213, 'completed_folds': folds,
            'completed_fit_eval_and_metrics_reused_without_recomputation': reused,
            'human_review_pending': variant == 'gold-augmentation', 'OOF_pairs': len(rows),
            'OOF_spans': sum(len(r['spans']) for r in rows), 'arms': points})
    base_path = download('v7-wave5-base-common', w.OUT/'verified-base-common') if 'v7-wave5-base-common' in current else None
    base = l.read(base_path/'pretrain.json') if base_path else None
    base_complete = bool(base and base['fit']['complete_schedule'] and base['fit']['optimizer_updates'] == 5004
        and base['fit']['committed_counts']['synthetic_pairs'] == 40032
        and base['fit']['committed_counts']['gold_pairs'] == 0
        and sha256(base_path/'model.safetensors') == base['model_file']['sha256']
        and base['crash_recovery'] == recovery_disclosure(5004))
    selected = closing_decision(summaries, base_complete=base_complete) if not mixed else None
    if mixed:
        wave5 = l.read(download('v7-wave5-close-OOF', w.OUT/'closed-wave5')/'result.json')
        if (not wave5['complete_wave5'] or wave5['provenance']['sha'] != os.environ['GITHUB_SHA']
                or wave5['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']):
            raise ValueError('complete actual wave5 result required before conditional wave6')
        full = len(summaries) == len(fusion.MIXED_VARIANTS) and all(s['complete_five_fold_OOF'] for s in summaries) and base_complete
        eligible = bounded_candidates(summaries); best = max(eligible, key=winner_key) if eligible else None
        selected = {'complete': full, 'best': best, 'run_mixed': False,
            'passed_strict_anchor': bool(full and best and best['SpanF1'] > .372),
            'next_step': 'assemble_frozen_best_configuration_VAL_PENDING_NEW_COMMAND' if full and best and best['SpanF1'] > .372
                         else 'wave6_complete__next_hypothesis_requires_new_analysis' if full else 'blocked_incomplete'}
    best = selected['best']
    report = {'schema': 'v7-wave5-close-OOF-v1' if not mixed else 'v7-wave6-reused-encoder-combinations-OOF-v1',
        'provenance': provenance(), 'summaries': summaries, 'missing': missing,
        'scope': 'mixed' if mixed else 'wave5',
        'complete_wave5': selected['complete'] if not mixed else wave5['complete_wave5'],
        'complete_mixed_wave6': selected['complete'] if mixed else False,
        'base_full5004_complete': base_complete, 'crash_recovery': recovery_disclosure(5004) if base_complete else None,
        'best_bounded_arm': best, 'passed_strict_anchor': selected['passed_strict_anchor'],
        'next_step': selected['next_step'], 'historical_GBM_reference': plan['historical_GBM_reference'],
        'previous_TV0_e6_stronger': plan['controls'], 'historical_reference_is_NOT_paired': True,
        'main_metric': 'FULL5 SpanF1 at ACTUAL tokenFPR<=.40, primary Cbudget.40 ONLY',
        'sensitivity_budgets_not_T_selected_fallback': [.35, .38],
        'augmentation_human_review_completed': False, 'augmentation_experimental_warning_mandatory': True,
        'completed_historical_small_boundary_encoder_or_meta_fits_repeated': 0,
        'new_user_command_required_for_VAL': True, 'VAL_authorized': False, 'VAL_opened': False, 'held_opened': False,
        'all_pass': selected['complete'], 'PASS_means': 'all required raw-bound FULL5 lanes and actual5004 initializer completed'}
    if not mixed:
        by_lane = {s['lane']: s for s in summaries}; left, right = primary(by_lane['gold-augmentation']), primary(by_lane['gold-repeat-control'])
        report['augmentation_vs_schedule_matched_control'] = {
            'both_FULL5': by_lane['gold-augmentation']['complete_five_fold_OOF'] and by_lane['gold-repeat-control']['complete_five_fold_OOF'],
            'delta_SpanF1': left['SpanF1']-right['SpanF1'] if left and right else None,
            'actual_FPR_augmented': left['tokenFPR'] if left else None, 'actual_FPR_repeat_control': right['tokenFPR'] if right else None,
            'same_parent_alias_schedule_weights_seed_initializer': True, 'human_review_completed': False}
    directory = w.OUT/('OOF-mixed' if mixed else 'OOF'); directory.mkdir(parents=True, exist_ok=True)
    write_json(directory/'result.json', report); write_results(directory, report)
    if selected['complete'] and selected['passed_strict_anchor']:
        spec = fusion.ALL_VARIANTS[best['lane']]
        freeze = {'schema': 'v7-wave5-best-configuration-VAL-PENDING-USER-COMMAND-v1', 'provenance': provenance(),
            'source_run_id': int(os.environ['GITHUB_RUN_ID']), 'complete_wave5': True,
            'winner': best, 'meta_head_sha256_by_fold': heads[best['lane']],
            'policies': {fold: values[best['arm']] for fold, values in policies[best['lane']].items()},
            'recipes': plan['recipes'], 'views': spec['views'], 'historical_system': spec['system'],
            'augmentation_human_review_completed': False if best['lane'] == 'gold-augmentation' else None,
            'warnings': ['HUMAN_REVIEW_NOT_PERFORMED__EXPERIMENTAL_AUGMENTATION'] if best['lane'] == 'gold-augmentation' else [],
            'threshold_passed_NOT_permission_to_open_VAL': True,
            'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False,
            'routing': 'sha256(document_text) modulo5; frozen own-A configuration per document; no full551 refit'}
        write_json(directory/'BEST-CONFIGURATION-VAL-PENDING.json', freeze)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as handle: handle.write((directory/'RESULTS.md').read_text())
    w.v3.w.output('run_mixed', 'true' if selected['run_mixed'] else 'false')
    w.v3.w.output('assemble', 'true' if selected['complete'] and selected['passed_strict_anchor'] else 'false')
    public(report, 'close-OOF-mixed' if mixed else 'close-OOF-wave5')
    if not selected['complete']: raise ValueError('wave5 not complete; partial table must not trigger a next wave or VAL')


def assemble(outer, scope):
    """Actually bundle the chosen fitted weights/heads/IDF/policy; NEVER read VAL."""
    import gc
    import torch
    from safetensors.torch import load_file
    from spanver.exact_forests import compile_forest
    from tools.v7_engineering_pilot import configure_cpu
    w.ci_scope(); plan = w.plan_source()
    artifact = 'v7-wave6-mixed-OOF' if scope == 'mixed' else 'v7-wave5-close-OOF'
    frozen_path = download(artifact, w.OUT/'assembly-freeze')
    freeze = l.read(frozen_path/'BEST-CONFIGURATION-VAL-PENDING.json'); best = freeze['winner']
    if (freeze['provenance']['sha'] != os.environ['GITHUB_SHA']
            or freeze['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']
            or not freeze['complete_wave5'] or best['SpanF1'] <= .372 or best['tokenFPR'] > .40
            or best['specification']['objective'] != 'fpr_budget'
            or best['specification']['calibration_budget'] != .40
            or freeze['VAL_authorized'] or freeze['VAL_opened'] or freeze['held_authorized']):
        raise ValueError('exact FULL5 primary bounded winner; assembly gives no VAL permission')
    variant = best['lane']; spec = fusion.ALL_VARIANTS[variant]
    directory = w.OUT/f'assembled/{outer}'; directory.mkdir(parents=True)
    policy = freeze['policies'][str(outer)]
    meta = download(f'v7-wave5-{variant}-outer-{outer}', w.OUT/'assembly-meta')
    head = l.read(meta/'head.json')
    if (sha256(meta/'head.json') != freeze['meta_head_sha256_by_fold'][str(outer)]
            or head['variant'] != variant or head['C_or_T_used_for_fit']
            or not head['meta_fitted_on_A_inner_OOF_only'] or policy['calibration_budget'] != .40
            or policy['family'] != 'no_unit_merge'):
        raise ValueError('same fitted240iteration head and C-only primary policy required')
    shutil.copyfile(meta/'head.json', directory/'meta-head.json')
    write_json(directory/'policy.json', policy)
    small = download(f'v7-wave3-gold-e6-tv0-base-{outer}-refit-A', w.OUT/'assembly-lexical', run=w.old.PARENT)
    compile_forest(l.read(small/'lexical/model.json'))
    if not isinstance(l.read(small/'lexical/idf.json'), dict): raise ValueError('actual saved own-A lexical IDF required')
    (directory/'lexical').mkdir()
    for name in ('model.json', 'idf.json'): shutil.copyfile(small/'lexical'/name, directory/'lexical'/name)
    configure_cpu(plan['recipes'][spec['views'][0]]['CPU'])
    models = {}
    for view in spec['views']:
        source = small if view == 'small' else download(f'v7-wave5-{view}-base-{outer}-refit-A', w.OUT/f'assembly-models/{view}')
        fitted = l.read(source/'fit/fit.json')
        model, tokenizer, upstream = w.provision('base' if view == 'base' else 'small', boundary=view == 'boundary')
        model.load_state_dict(load_file(str(source/'refit-model.safetensors'), device='cpu'), strict=True)
        if not fitted['complete_schedule'] or l.tensor_sha(model.state_dict()) != fitted['final_model_sha256']:
            raise ValueError('exact completed source-bound refit weights must be loaded and checked before assembly')
        target = directory/f'{view}-refit-model.safetensors'
        shutil.copyfile(source/'refit-model.safetensors', target)
        write_json(directory/f'{view}-immutable-upstream.json', upstream)
        models[view] = {'model_file_sha256': sha256(target), 'model_bytes': target.stat().st_size,
            'tensor_state_sha256': fitted['final_model_sha256'], 'actual_optimizer_updates': fitted['optimizer_updates'],
            'fit_report_sha256': sha256(source/'fit/fit.json'), 'all_parameters_loaded_strictly': True}
        del model, tokenizer; gc.collect()
    historical = None
    if spec['system']:
        source = download(f'v7-wave5-historical-{outer}-refit-A', w.OUT/'assembly-historical', run=ORIGINAL)
        historical = {}; target = directory/'historical'; target.mkdir()
        for family in ('winner', 'silver', 'baseline'):
            path = source/'final'/family; proof = l.read(path/'fit-result.json')
            if (sha256(path/'base-models.json') != proof['model_sha256']
                    or sha256(path/'idf.json') != proof['idf_sha256']):
                raise ValueError('same actually fitted historical whole-system components and own-A IDF required')
            (target/family).mkdir()
            for name in ('base-models.json', 'idf.json'): shutil.copyfile(path/name, target/family/name)
            historical[family] = {'models_sha256': proof['model_sha256'], 'idf_sha256': proof['idf_sha256']}
        proof = l.read(source/'system-meta/actual-fit.json')
        if sha256(source/'system-meta/model.json') != proof['model_sha256']:
            raise ValueError('same actually fitted historical80iteration system combiner required')
        shutil.copyfile(source/'system-meta/model.json', target/'system-head.json')
        historical['system_head_sha256'] = proof['model_sha256']
    if variant == 'gold-augmentation' and freeze['warnings'] != ['HUMAN_REVIEW_NOT_PERFORMED__EXPERIMENTAL_AUGMENTATION']:
        raise ValueError('absence of human augmentation review MUST remain visible in experimental configuration')
    report = {'schema': 'v7-wave5-actually-assembled-configuration-no-VAL-v1', 'provenance': provenance(),
        'outer_model': outer, 'scope': scope, 'variant': variant, 'winner': best,
        'frozen_candidate_sha256': sha256(frozen_path/'BEST-CONFIGURATION-VAL-PENDING.json'),
        'meta_head_sha256': sha256(directory/'meta-head.json'), 'policy_sha256': sha256(directory/'policy.json'),
        'lexical_file_sha256': {name: sha256(directory/'lexical'/name) for name in ('model.json', 'idf.json')},
        'models': models, 'historical_system': historical, 'warnings': freeze['warnings'],
        'actual_fitted_parts_loaded_and_bundled': True, 'new_encoder_meta_lexical_or_IDF_fits': 0,
        'VAL_authorized': False, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory/'assembled-configuration.json', report); public(report, f'close-assembled-{outer}')


def main():
    activate()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, choices=('prepare', 'base-pretrain', 'augmentation', 'augmentation-merge', 'base', 'fold', 'collect', 'mixed-collect', 'assemble'))
    parser.add_argument('--scope', choices=('wave5', 'mixed'), default='wave5')
    parser.add_argument('--section', type=int, choices=range(18)); parser.add_argument('--lane', choices=NEW_LANES)
    parser.add_argument('--fold', type=int, choices=range(5)); parser.add_argument('--node', choices=w.NODES)
    parser.add_argument('--shard', type=int, choices=range(8))
    parser.add_argument('--variant', choices=(*MISSING_VARIANTS, *fusion.MIXED_VARIANTS))
    args = parser.parse_args()
    if args.stage == 'prepare': return prepare()
    if args.stage == 'base-pretrain': return base_pretrain(args.section)
    if args.stage == 'base': return base(args.lane, args.fold, args.node, args.section)
    if args.stage == 'fold': return fold(args.variant, args.fold)
    if args.stage == 'assemble': return assemble(args.fold, args.scope)
    if args.stage in ('augmentation', 'augmentation-merge'):
        from tools.v7_wave5_qc_recovery import shard, merge
        w.ci_scope(); return merge() if args.stage == 'augmentation-merge' else shard(args.shard)
    return collect(mixed=args.stage == 'mixed-collect')


if __name__ == '__main__':
    try: main()
    except BaseException:
        (w.OUT/'failure').mkdir(parents=True, exist_ok=True)
        (w.OUT/'failure/traceback.txt').write_text(traceback.format_exc())
        try:
            w.ci_scope()
            public({'schema': 'v7-wave5-close-failure-v1', 'provenance': provenance(),
                'failure': prior.trace_receipt(w.OUT), 'VAL_opened': False, 'held_opened': False,
                'complete_wave5': False, 'all_pass': False}, 'close-failure')
        except Exception:
            pass
        raise
