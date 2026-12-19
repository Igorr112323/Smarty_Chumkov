# SPDX-License-Identifier: MIT
"""Measured <.372 wave3 -> wave4 new lever, without repeating any encoder fit.

Ten scientific meta jobs: two fixed multi-view feature sets x five outer folds.
Saved A-inner-OOF/refit-A encoders, lexical and IDF are reused, not retrained.
The prepare job also reads the requested original durable train journals in CI;
this is one scientific dispatch, not another auxiliary/code-gate launch.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_learning as l, v7_wave3 as v3, v7_wave3_budget40 as b
from tools.protocol_common import provenance, sha256, write_json, require_acceptance, _append_access_record
from spanver import v7_multiview_stacking as fusion
from spanver.v7_inputs import nested_graph
from spanver.v7_budget_selection import expand_specs, bounded_candidates, winner_key, select_policy

OUT = ROOT / 'out/v7-wave4-fusion'
PARENT = 48271491330
BUDGET_RUN = 48278920323
SOURCE_SHAS = {PARENT: '5a4afeb04b9553ed725e47fd10e68b3f59a0d09b',
               BUDGET_RUN: '5eda80d59a961c45f4733c786e1ffc27b1fe5ff5'}
PREVIOUS_ARM = 'stack_native_stronger_inner_OOF__no_unit_merge__fpr_budget'
CONTROLS = {'wave3_best_frozen': PREVIOUS_ARM, 'lexical_native_frozen': 'lexical_native_only__fpr_budget',
            'lexical_projection_frozen': 'lexical_projection_only__fpr_budget'}


def public(report, name):
    l.OUT = OUT; l.public(report, name)


def source_name(variant):
    return variant + '_native_A_inner_OOF'


def specs(variant):
    source = source_name(variant)
    return expand_specs({source + '__' + objective: {'source': source, 'geometry': 'native', 'objective': objective,
        'category': 'multiview-stacking', 'decoder_family': 'no_unit_merge',
        'eligible_for_final_ensemble': objective == 'fpr_budget'} for objective in ('fpr_budget', 'max_span_f1')})


def first_last_journal(artifact):
    """Use existing authenticated archive transport; open only fit metadata/logs."""
    from tools.v7_wave2_handoff_diagnostic import fetch_archive
    directory = OUT / 'journal-inputs' / str(artifact['id'])
    packet = fetch_archive(artifact, directory)
    with zipfile.ZipFile(packet) as archive:
        raw = archive.read('fit/fit-journal.jsonl')
        fit_raw = archive.read('fit/fit.json'); fit = json.loads(fit_raw)
        commits = [event for line in raw.splitlines() if (event := json.loads(line)).get('phase') == 'batch_committed']
        start, final = fit['section_start_batch'], fit['optimizer_updates']
        if (not commits or len(commits) != final - start or commits[-1]['committed_counts'] != fit['committed_counts']
                or str(fit['provenance']['run_id']) != str(PARENT) or fit['provenance']['sha'] != SOURCE_SHAS[PARENT]):
            raise ValueError('actual complete durable commits must bind the original source and completed fit report')
        for update, event in enumerate(commits, start + 1):
            body = {k: v for k, v in event.items() if k not in ('created_utc', 'history_sha256')}
            if (event['committed_counts']['optimizer_updates'] != update or event['completed_batch'] != update - 1
                    or event['increments']['optimizer_updates'] != 1 or v3.digest(body) != event['history_sha256']
                    or update > start + 1 and event['parent_history_sha256'] != commits[update-start-2]['history_sha256']):
                raise ValueError('continuous actual optimizer-update1 commits and hash-chained durable journal required')
        if '-base-' in artifact['name']:
            summary = json.loads(archive.read('base-result.json'))['summary']
            if (hashlib.sha256(fit_raw).hexdigest() != summary['fit_file_sha256'] or not fit['complete_schedule']
                    or start != 0 or commits[0]['committed_counts']['optimizer_updates'] != 1
                    or any(summary[k] != fit[k] for k in ('optimizer_updates', 'final_model_sha256', 'completed_epochs_by_phase'))):
                raise ValueError('actual first and last gold optimizer commits, not DAG success, required')
        else:
            section = json.loads(archive.read('section-result.json'))
            manifest_raw = archive.read('fit/checkpoint/manifest.json')
            if (not fit['section_budget_completed'] or section['fit'] != fit
                    or start != section['section'] * 1251 or final != (section['section'] + 1) * 1251
                    or hashlib.sha256(manifest_raw).hexdigest() != fit['checkpoint']['manifest_sha256']
                    or json.loads(manifest_raw) != fit['checkpoint']['manifest']
                    or fit['checkpoint']['manifest']['history_sha256'] != commits[-1]['history_sha256']):
                raise ValueError('whole additional synthetic section and pinned committed manifest required')
    result = {'artifact_id': artifact['id'], 'artifact_name': artifact['name'], 'source_run_id': PARENT,
        'archive_digest': artifact['digest'], 'journal_sha256': hashlib.sha256(raw).hexdigest(),
        'fit_report_sha256': hashlib.sha256(fit_raw).hexdigest(), 'optimizer_updates': fit['optimizer_updates'],
        'complete_schedule': fit['complete_schedule'], 'section_start_batch': fit['section_start_batch'],
        'first_durable_batch_committed': commits[0], 'last_durable_batch_committed': commits[-1],
        'committed_log_records': len(commits)}
    if '-shared-section-' in artifact['name']:
        fields = ('schema', 'parent_manifest_sha256', 'parent_history_sha256', 'child_history_sha256',
            'parent_signature_sha256', 'child_signature_sha256', 'handoff_has_no_optimizer_step', 'restored_next_batch',
            'all_numerical_state_unchanged', 'changed_runtime_fields', 'explicit_source_only_transition',
            'numerical_state_sha256_before_and_after', 'stateful_continuation_NOT_optimizer_restart')
        result['cross_job_continuations'] = [{k: c[k] for k in fields} for c in fit['cross_job_continuations']]
        result['checkpoint_manifest_sha256'] = fit['checkpoint']['manifest_sha256']
    shutil.rmtree(directory)
    return result


def validate_added_phase(prefix, final):
    """Bind the accepted runtime-adapter bridge, not false raw hash equality.

    The frozen adapter intentionally links parent history to a new CPU runtime
    signature without an optimizer update. Never change the adapter or restart
    training to make an audit's cosmetic equality assumption pass.
    """
    handoffs = final['cross_job_continuations']
    if len(handoffs) != 1:
        raise ValueError('one original added-phase section handoff required')
    bridge = handoffs[0]; previous = prefix['last_durable_batch_committed']['history_sha256']
    expected = v3.digest(['v7-explicit-stateful-runtime-handoff-v1', bridge['parent_manifest_sha256'],
        previous, bridge['child_signature_sha256'], bridge['restored_next_batch']]) if bridge['changed_runtime_fields'] else previous
    if (bridge['schema'] != 'v7-explicit-stateful-runtime-handoff-v1'
            or bridge['parent_manifest_sha256'] != prefix['checkpoint_manifest_sha256']
            or bridge['parent_history_sha256'] != previous or bridge['child_history_sha256'] != expected
            or bridge['child_history_sha256'] != final['first_durable_batch_committed']['parent_history_sha256']
            or bridge['explicit_source_only_transition'] is not None or bridge['restored_next_batch'] != 1251
            or not bridge['all_numerical_state_unchanged'] or not bridge['handoff_has_no_optimizer_step']
            or not bridge['stateful_continuation_NOT_optimizer_restart']
            or final['optimizer_updates'] != 2502 or not final['complete_schedule']
            or prefix['committed_log_records'] + final['committed_log_records'] != 2502):
        raise ValueError('original stateful runtime-adapter bridge and all2502 actual added-phase commits required')
    return bridge


def audit_original_journals():
    require_acceptance('User: facts from completed wave3 durable train journals; no new encoder fits or VAL/held access')
    inventory = b.artifacts(PARENT)
    pattern = r'v7-wave3-(gold-e8|gold-e10|gold-e6-tv0|pretrain3-best)-base-[0-4]-(refit-A|inner-[0-2])'
    selected = [a for name, a in inventory.items() if re.fullmatch(pattern, name)]
    if len(selected) != 80:
        raise ValueError('all80 completed original base artifacts required; never repeat completed work')
    selected += [inventory[f'v7-wave3-shared-section-{i}'] for i in range(2)]
    if any(a['workflow_run']['id'] != PARENT or a['workflow_run']['head_sha'] != SOURCE_SHAS[PARENT] for a in selected):
        raise ValueError('original completed source-run artifacts only')
    for a in selected:
        _append_access_record(OUT / 'journal-access.jsonl', {'phase': 'intent_before_archive_download', **provenance(),
            'source_run_id': PARENT, 'artifact_id': a['id'], 'digest': a['digest'],
            'members': ['fit/fit-journal.jsonl', 'fit/fit.json', 'base-result.json if base, else section-result.json and fit/checkpoint/manifest.json'],
            'corpus_or_tensor_members_to_be_parsed': False, 'VAL_or_held_to_be_opened': False})
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        observed = list(pool.map(first_last_journal, selected))
    sections = {r['artifact_name']: r for r in observed if '-shared-section-' in r['artifact_name']}
    prefix, final = (sections[f'v7-wave3-shared-section-{i}'] for i in range(2))
    accepted_handoff = validate_added_phase(prefix, final)
    old_path = ROOT / 'docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json'
    old = l.read(old_path)['first_update_log_records_by_fold']
    reused = {name: row for name, row in old.items() if re.fullmatch(r'v7-wave2-wave2-ce-w2-e6-goldstyle-outer-[0-4]', name)}
    if len(reused) != 5 or sum(len(r['first_commits_by_base']) for r in reused.values()) != 20:
        raise ValueError('existing20 gold-e6 durable commit witnesses required; no repeated fits')
    report = {'schema': 'v7-wave3-complete-durable-journals-v1', 'provenance': provenance(), 'source_run_id': PARENT,
        'new_encoder_base_fits_confirmed': 80, 'new_encoder_base_fits_complete': 80,
        'new_gold_optimizer_updates': sum(r['optimizer_updates'] for r in observed if '-base-' in r['artifact_name']),
        'observed_logs': observed, 'accepted_runtime_handoff': accepted_handoff,
        'reused_gold_e6_base_fits_confirmed': 20, 'reused_e6_witnesses': reused,
        'prior_witness_file_sha256': sha256(old_path), 'additional_synthetic_updates': 2502,
        'synthetic_total_including_preserved5004': 7506, 'pretrain_protocol': '2+1; fresh optimizer for added third pass, NOT uninterrupted3epochs',
        'new_optimizer_updates_in_this_audit': 0, 'raw_journals_remain_CI_only': True,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(OUT / 'facts/result.json', report); public(report, 'wave3-durable-journals')
    return report


def prepare():
    l.OUT = OUT
    for run_id, expected_sha in SOURCE_SHAS.items():
        actual = l.gh(f'actions/runs/{run_id}')
        if (actual['id'] != run_id or actual['head_sha'] != expected_sha or actual['status'] != 'completed'
                or actual['conclusion'] != 'success' or actual['run_attempt'] != 1
                or actual['head_branch'] != 'arena/a09b0669-smarty-chumkov'
                or actual['path'] != '.github/workflows/v7-pilot-log-diagnostic.yml'):
            raise ValueError('exact completed source-pinned wave3 and budget continuation required')
    prior = b.download('v7-wave3-budget40-OOF', OUT / 'previous-OOF', run=BUDGET_RUN)
    result = l.read(prior / 'result.json'); best = result['best_bounded_arm']
    if (str(result['provenance']['run_id']) != str(BUDGET_RUN) or result['provenance']['sha'] != SOURCE_SHAS[BUDGET_RUN]
            or not result['complete_wave3'] or result['missing_fold_reports'] or best is None
            or best['SpanF1'] >= .372 or best['tokenFPR'] > .40):
        raise ValueError('this NEW scientific wave4 dispatch is specifically the measured full bounded <.372 branch')
    original = l.read(b.download('v7-wave3-decision', OUT / 'original-decision', run=PARENT) / 'result.json')
    if str(original['provenance']['run_id']) != str(PARENT) or original['provenance']['sha'] != SOURCE_SHAS[PARENT]:
        raise ValueError('same executed wave3 decision required, never inferred recipes')
    plan = {'schema': 'v7-wave4-fusion-plan-v1', 'provenance': provenance(), 'branch': 'below_0_372_new_multiview_lever',
        'source_run_shas': SOURCE_SHAS,
        'parent_source_run_id': PARENT, 'parent_budget_run_id': BUDGET_RUN, 'previous_best': best,
        'previous_OOF_report_sha256': sha256(prior / 'result.json'), 'variants': {k: list(v) for k, v in fusion.VIEWS.items()},
        'recipes': {view: original['lanes'][view]['recipe'] for view in fusion.VIEWS['fusion4']},
        'same_head_parameters_as_wave3_winner': fusion.PARAMETERS, 'decoder_family': 'no_unit_merge',
        'new_lever': 'A-inner-OOF native candidate DL-view fusion; lexical/geometry once; same head capacity as TV0 winner',
        'hypothesis': 'epoch and TV0 effects reverse between ordinary and stronger heads; excluded view diversity may recover TP without token-max projection FP',
        'increased_capacity_or_complementarity_proven_before_experiment': False,
        'primary_C_budget': .40, 'tie_safety_only': .38, 'sensitivity_C_budgets': [.35, .38, .40],
        'new_encoder_fits': 0, 'new_lexical_or_IDF_fits': 0, 'new_common_pretrain_fits': 0,
        'new_A_inner_OOF_meta_fits': 10, 'max_parallel': 10, 'all5folds_required_for_both_variants': True,
        'previous_wave2_control': result['wave2_budgeted_control'], 'historical_GBM': result['historical_GBM'],
        'VAL_gate': 'complete both5fold variants; primary-Cbudget.40 winner SpanF1>.372 AND actual tokenFPR<=.40',
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(OUT / 'plan/result.json', plan); public(plan, 'wave4-fusion-plan')
    audit_original_journals()
    return plan


def plan_source():
    return l.read(b.download('v7-wave4-fusion-plan', OUT / 'plan') / 'result.json')


def base_records(view, outer, directory):
    directory = Path(directory); result = {}
    if view == 'gold-e6':
        run = v3.WAVE2_RUN if outer == 1 else v3.WAVE2_INITIALIZER_RUN
        path = b.download(f'v7-wave2-wave2-ce-w2-e6-goldstyle-outer-{outer}', directory / 'legacy', run=run)
        report = l.read(path / 'fold-result.json')
        for i, name in enumerate(('refit-A', 'inner-0', 'inner-1', 'inner-2')):
            summary = report['refit_actual_counts'] if i == 0 else report['inner_actual_counts'][i - 1]
            if (not summary['complete_schedule'] or sha256(path / name / 'fit/fit.json') != summary['fit_file_sha256']
                    or sha256(path / name / 'base-emissions-and-membership.json') != summary['emissions_sha256']):
                raise ValueError('same complete reused e6 fit and score bytes required')
            result[name] = l.read(path / name / 'base-emissions-and-membership.json')
    else:
        for name in ('refit-A', 'inner-0', 'inner-1', 'inner-2'):
            path = b.download(f'v7-wave3-{view}-base-{outer}-{name}', directory / name, run=PARENT)
            packet = l.read(path / 'base-result.json'); summary = packet['summary']
            if (not summary['complete_schedule'] or sha256(path / 'fit/fit.json') != summary['fit_file_sha256']
                    or sha256(path / 'base-emissions-and-membership.json') != summary['emissions_sha256']
                    or packet['record'] != l.read(path / 'base-emissions-and-membership.json')):
                raise ValueError('same complete wave3 fit and score bytes required')
            result[name] = packet['record']
    return result


def fold(variant, outer):
    import numpy as np
    from spanver import v7_candidate_stacking as native
    from spanver.v7_stacking import validate_exclusions
    plan = plan_source(); l.OUT = OUT
    gold, _ = l.load_gold(OUT / 'inputs-gold'); chain = nested_graph(gold)['chains'][outer]
    directory = OUT / f'folds/{variant}/{outer}'; directory.mkdir(parents=True)
    by_id = {r['pair_id']: r for r in gold}
    fitting = [by_id[i] for i in chain['A_fit_ids']]; calibration = [by_id[i] for i in chain['C_calibration_ids']]
    targets = [by_id[i] for i in chain['outer_target_ids']]; predicted = [by_id[i] for i in chain['refit_A']['predict_ids']]
    records = {}; refits = {}; validations = {}
    for view in fusion.VIEWS[variant]:
        bases = base_records(view, outer, OUT / f'parents/{view}/{outer}')
        refits[view] = bases['refit-A']; records[view] = [bases[f'inner-{i}'] for i in range(3)]
        validations[view] = validate_exclusions(gold, chain, records[view], {k: v for k, v in refits[view].items()
            if k in ('fit_gold_ids', 'shared_pretrain_gold_labels_used', 'scores')})
    head, matrix = fusion.fit_meta(fitting, records, variant)
    write_json(directory / 'fusion-head.json', head); np.savez_compressed(directory / 'A-inner-matrix.npz', **matrix)
    committed = {'schema': 'v7-wave4-fusion-meta-committed-v1', 'provenance': provenance(), 'variant': variant, 'outer_fold': outer,
        'phase': 'meta_fit_committed_after_actual_estimator_fit', 'iterations_completed': head['iterations_completed'],
        'fit_A_pairs': head['fit_A_pairs'], 'fit_candidates': head['fit_candidates'], 'positive_candidates': head['positive_candidates'],
        'head_sha256': sha256(directory / 'fusion-head.json'), 'A_inner_matrix_sha256': sha256(directory / 'A-inner-matrix.npz'),
        'encoder_optimizer_updates': 0, 'C_or_T_used_for_fit': False, 'quality_result': None,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'actual-meta-fit.json', committed); public(committed, f'fusion-fit-{variant}-{outer}')
    encoders = {view: refits[view]['scores']['encoder'] for view in fusion.VIEWS[variant]}
    scores = fusion.apply_meta(predicted, encoders, refits['gold-e6-tv0']['native_lexical'], head)
    source = source_name(variant); arm_specs = specs(variant)
    v3.w.native_choose(calibration, scores, directory / 'calibration' / source, configs=native.CONFIGS)
    candidates, totals, order, grid_hashes = b.cached_grid(directory, source, 'native')
    if order != chain['C_calibration_ids']:
        raise ValueError('only frozen excluded C may choose the threshold')
    predictions = {}; policies = {}
    for arm, spec in arm_specs.items():
        policy = select_policy(candidates, totals, geometry='native', family='no_unit_merge', budget=spec['calibration_budget'])
        policies[arm] = policy
        predictions[arm] = {r['pair_id']: native.decode_policy(r['model_output'], scores[r['pair_id']], policy) for r in targets}
    control_dir = b.download(f'v7-wave3-budget40-gold-e6-tv0-outer-{outer}', OUT / f'controls/{outer}', run=BUDGET_RUN)
    old_report = l.read(control_dir / 'fold-result.json')
    if (old_report['outer_fold'] != outer or old_report['lane'] != 'gold-e6-tv0' or not old_report['all_pass']
            or str(old_report['provenance']['run_id']) != str(BUDGET_RUN)
            or old_report['provenance']['sha'] != SOURCE_SHAS[BUDGET_RUN]):
        raise ValueError('unchanged source-bound previous-wave controls required')
    old_predictions = l.read(control_dir / 'T-predictions.json')
    for name, arm in CONTROLS.items():
        predictions[name] = old_predictions[arm]
        arm_specs[name] = {'source': name, 'geometry': 'native' if 'projection' not in name else 'token',
            'objective': 'fpr_budget', 'calibration_budget': .40, 'category': 'frozen-control',
            'eligible_for_final_ensemble': False, 'selection_role': 'control_only'}
    points = b.measure(targets, predictions, arm_specs, directory / 'metrics')
    write_json(directory / 'T-predictions.json', predictions); write_json(directory / 'C-selected-policies.json', policies)
    write_json(directory / 'C-T-fusion-emissions.json', scores); write_json(directory / 'executed-DAG.json', chain)
    shutil.copyfile(OUT / 'inputs-gold/gold-access.jsonl', directory / 'gold-access.jsonl')
    report = {'schema': 'v7-wave4-fusion-fold-v1', 'provenance': provenance(), 'lane': variant, 'outer_fold': outer,
        'arms': points, 'actual_meta_fit': committed, 'graph_validations_by_view': validations,
        'C_grid_files': grid_hashes, 'source_views': list(fusion.VIEWS[variant]),
        'gold_access_journal_sha256': sha256(directory / 'gold-access.jsonl'),
        'new_encoder_or_lexical_or_IDF_fits': 0, 'A_inner_only': True,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'fold-result.json', report); public(report, f'wave4-fusion-{variant}-{outer}')


def collect():
    plan = plan_source(); l.OUT = OUT
    gold, _ = l.load_gold(OUT / 'inputs-gold'); available = b.artifacts(os.environ['GITHUB_RUN_ID'])
    graph = nested_graph(gold)
    summaries = []; missing = []; raw_policies = {}; head_hashes = {}
    for variant in fusion.VIEWS:
        predictions = {}; folds = []; arm_specs = {}; raw_policies[variant] = {}; head_hashes[variant] = {}
        for outer in range(5):
            name = f'v7-wave4-fusion-{variant}-outer-{outer}'
            if name not in available:
                missing.append(name); continue
            path = b.download(name, OUT / f'collected/{variant}/{outer}')
            if not (path / 'fold-result.json').is_file():
                missing.append(name + '/fold-result.json'); continue
            report = l.read(path / 'fold-result.json')
            if (not report['all_pass'] or report['lane'] != variant or report['outer_fold'] != outer
                    or report['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']
                    or report['provenance']['sha'] != os.environ['GITHUB_SHA']
                    or l.read(path / 'executed-DAG.json') != graph['chains'][outer]
                    or sha256(path / 'fusion-head.json') != report['actual_meta_fit']['head_sha256']):
                raise ValueError('same-source actual meta fit and unchanged per-fold A/C/T graph required')
            fold_specs = {a: p['specification'] for a, p in report['arms'].items()}
            if arm_specs and arm_specs != fold_specs:
                raise ValueError('identical preregistered arms required across all5folds')
            arm_specs = fold_specs; folds.append(outer)
            raw_policies[variant][str(outer)] = l.read(path / 'C-selected-policies.json')
            head_hashes[variant][str(outer)] = sha256(path / 'fusion-head.json')
            predicted = l.read(path / 'T-predictions.json')
            if set(predicted) != set(arm_specs):
                raise ValueError('every frozen arm requires its own T predictions')
            for arm, values in predicted.items():
                own = predictions.setdefault(arm, {})
                if set(own) & set(values) or set(values) != set(graph['chains'][outer]['outer_target_ids']):
                    raise ValueError('exactly one own-T prediction per arm and row required for five-fold OOF')
                own.update(values)
        rows = [r for r in gold if predictions and r['pair_id'] in predictions[next(iter(predictions))]]
        points = b.measure(rows, predictions, arm_specs, OUT / f'OOF/{variant}/metrics', bootstrap=True) if rows else {}
        write_json(OUT / f'OOF/{variant}/OOF-predictions.json', predictions)
        summaries.append({'lane': variant, 'complete_five_fold_OOF': folds == list(range(5)) and len(rows) == 551,
            'completed_folds': folds, 'OOF_pairs': len(rows), 'OOF_spans': sum(len(r['spans']) for r in rows), 'arms': points})
    complete = all(r['complete_five_fold_OOF'] for r in summaries)
    eligible = bounded_candidates(summaries); best = max(eligible, key=winner_key) if eligible else None
    authorize = complete and best is not None and best['SpanF1'] > .372 and best['tokenFPR'] <= .40
    report = {'schema': 'v7-wave4-fusion-OOF-v1', 'provenance': provenance(), 'complete_wave4': complete,
        'summaries': summaries, 'missing_fold_reports': missing, 'best_bounded_arm': best,
        'previous_wave3_control': plan['previous_best'], 'previous_wave2_control': plan['previous_wave2_control'],
        'historical_GBM': plan['historical_GBM'], 'main_metric': 'full OOF SpanF1 at actual tokenFPR<=.40, primary Cbudget.40 only',
        'new_encoder_fits': 0, 'new_A_inner_OOF_meta_fits': sum(len(r['completed_folds']) for r in summaries),
        'VAL_authorized': bool(authorize), 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(OUT / 'OOF/result.json', report)
    freeze = {'schema': 'v7-wave4-fusion-frozen-VAL-candidate-v1', 'provenance': provenance(), 'complete_wave3': complete,
        'VAL_authorized': bool(authorize), 'winner': best, 'source_run_id': int(os.environ['GITHUB_RUN_ID']),
        'parent_source_run_id': PARENT, 'parent_budget_run_id': BUDGET_RUN,
        'views': list(fusion.VIEWS[best['lane']]) if best else [], 'recipes': plan['recipes'],
        'meta_head_sha256_by_fold': head_hashes[best['lane']] if best else {},
        'policies': {fold: values[best['arm']] for fold, values in raw_policies[best['lane']].items()} if best else {},
        'VAL_selection_or_tuning': False, 'held_authorized': False,
        'routing': 'sha256(document_text) modulo5; one frozen multi-view outer head per document; NOT full551 refit'}
    write_json(OUT / 'OOF/VAL-freeze.json', freeze)
    lines = ['# V7 — wave4 / новый рычаг: A-inner-OOF multi-view fusion', '',
        '|Scope|Arm|SpanF1 @ actual FPR≤.40|actual tokenFPR|TP–FP–FN|', '|---|---|---:|---:|---|']
    p = plan['previous_best']; m = p['metrics']['span_level']
    lines.append(f"|Предыдущая wave3 / FULL5|TV0+strong/no-unit|{p['SpanF1']:.6f}|{p['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    for summary in summaries:
        for arm, p in summary['arms'].items():
            if p['specification'].get('calibration_budget') != .40:
                continue
            m = p['metrics']['span_level']; value = f"{p['SpanF1']:.6f}" if p['tokenFPR'] <= .40 else '— overshoot'
            lines.append(f"|{summary['lane']} / {'FULL5' if summary['complete_five_fold_OOF'] else 'PARTIAL'}|{arm}|{value}|{p['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|")
    lines += ['', f'Полные обе5fold: {complete}. VAL разрешён: {bool(authorize)}. Held закрыт.']
    (OUT / 'OOF/RESULTS.md').write_text('\n'.join(lines) + '\n')
    v3.w.output('VAL_authorized', 'true' if authorize else 'false'); public(report, 'wave4-fusion-OOF')


def frozen_val_fold(outer):
    """No fit: exactly one pre-frozen fused candidate, same routed VAL protocol."""
    from safetensors.torch import load_file
    from tools.v7_engineering_pilot import offline
    from tools import v7_frozen_val as val
    from spanver.v7_candidate_stacking import decode_policy
    wave = 'wave4-fusion'; freeze, frozen_sha = val.frozen(wave)
    variant = freeze['winner']['lane']; run = freeze['source_run_id']
    directory = val.OUT / wave / f'fold-{outer}'; directory.mkdir(parents=True)
    meta = b.download(f'v7-wave4-fusion-{variant}-outer-{outer}', directory / 'meta', run=run)
    head = l.read(meta / 'fusion-head.json'); policy = freeze['policies'][str(outer)]; bases = {}
    if (sha256(meta / 'fusion-head.json') != freeze['meta_head_sha256_by_fold'][str(outer)]
            or head['variant'] != variant or head['views'] != freeze['views']
            or policy['calibration_budget'] != .40 or policy['family'] != 'no_unit_merge'
            or head['C_or_T_used_for_fit'] or not head['meta_fitted_on_A_inner_OOF_only']):
        raise ValueError('same frozen A-only fusion head and primary Cbudget.40 policy required before VAL')
    for view in freeze['views']:
        if view == 'gold-e6':
            old_run = v3.WAVE2_RUN if outer == 1 else v3.WAVE2_INITIALIZER_RUN
            path = b.download(f'v7-wave2-wave2-ce-w2-e6-goldstyle-outer-{outer}', directory / view, run=old_run) / 'refit-A'
        else:
            path = b.download(f'v7-wave3-{view}-base-{outer}-refit-A', directory / view, run=PARENT)
        bases[view] = path
    l.OUT = directory; l.RECIPE = freeze['recipes']['gold-e6-tv0']
    model, tokenizer, _ = l.provision_small()
    # Every model is fixed and checked against its accepted fit report before
    # any VAL bytes are opened. One model object, no repeated runtime init.
    for view, path in bases.items():
        model.load_state_dict(load_file(str(path / 'refit-model.safetensors'), device='cpu'), strict=True)
        fit = l.read(path / 'fit/fit.json')
        if not fit['complete_schedule'] or l.tensor_sha(model.state_dict()) != fit['final_model_sha256']:
            raise ValueError('same completed frozen encoder view required before VAL')
    rows = val.val_rows(directory / 'inputs', frozen_sha); targets = [r for r in rows if val.route(r) == outer]
    encoded = l.Encoded(targets, tokenizer, directory / 'inference'); encoders = {}
    with offline():
        for view, path in bases.items():
            model.load_state_dict(load_file(str(path / 'refit-model.safetensors'), device='cpu'), strict=True)
            encoders[view] = l.infer(model, encoded, targets) if targets else {}
    _, lexical = val.apply_lexical(targets, encoders['gold-e6-tv0'], bases['gold-e6-tv0'] / 'lexical')
    scores = fusion.apply_meta(targets, encoders, lexical, head)
    predictions = {r['pair_id']: decode_policy(r['model_output'], scores[r['pair_id']], policy) for r in targets}
    write_json(directory / 'predictions.json', predictions)
    write_json(directory / 'result.json', {'wave': wave, 'outer_model': outer, 'frozen_candidate_sha256': frozen_sha,
        'VAL_subset_pairs': len(targets), 'new_fits_or_policy_search': 0, 'VAL_opened': True, 'held_opened': False})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('prepare', 'fold', 'collect'), required=True)
    parser.add_argument('--variant', choices=tuple(fusion.VIEWS)); parser.add_argument('--fold', type=int, choices=range(5))
    args = parser.parse_args(); l.OUT = OUT
    try:
        return prepare() if args.stage == 'prepare' else fold(args.variant, args.fold) if args.stage == 'fold' else collect()
    except BaseException:
        (OUT / 'failure').mkdir(parents=True, exist_ok=True)
        (OUT / 'failure/traceback.txt').write_text(traceback.format_exc()); raise


if __name__ == '__main__':
    main()
