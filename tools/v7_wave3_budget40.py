# SPDX-License-Identifier: MIT
"""Finish the already-running wave3 with C budgets .35/.38/.40, zero refits.

Dispatched once behind the existing wave3 concurrency slot. No polling, timer,
new verification run, cancellation or repetition of successful training. Raw
C grids and frozen base/meta emissions are reused from run48271491330. Only
full bounded OOF can enable the subsequent scientific wave4 and one VAL pass.
"""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_learning as l, v7_wave3 as v3
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import nested_graph
from spanver.v7_budget_selection import BUDGETS, PRIMARY_BUDGET, expand_specs, select_policy, bounded_candidates, winner_key, next_wave

OUT = ROOT / 'out/v7-wave3-budget40'
SOURCE_RUN = 48271491330
CONTROL = 'wave2-focal-e5-depth2-control'
LANES = v3.ALL_LANES + (CONTROL,)


def download(name, directory, *, run=None):
    directory = Path(directory)
    subprocess.run(['gh', 'run', 'download', str(run or os.environ['GITHUB_RUN_ID']), '--name', name, '--dir', str(directory)], check=True)
    return directory


def artifacts(run):
    found = {}; page = 1
    while True:
        batch = l.gh(f'actions/runs/{run}/artifacts?per_page=100&page={page}')['artifacts']
        found.update({a['name']: a for a in batch if not a['expired']})
        if len(batch) < 100:
            return found
        page += 1


def public(report, name):
    l.OUT = OUT
    l.public(report, name)


def prepare():
    run = l.gh(f'actions/runs/{SOURCE_RUN}')
    if run['status'] != 'completed':
        raise ValueError('same concurrency slot must release only after original wave3 is terminal; never interrupt training')
    path = download('v7-wave3-decision', OUT / 'original-decision', run=SOURCE_RUN)
    decision = l.read(path / 'result.json')
    if str(decision['provenance']['run_id']) != str(SOURCE_RUN) or decision['provenance']['sha'] != run['head_sha']:
        raise ValueError('reuse exact existing source-bound wave3 decision, never reconstruct it with current defaults')
    lanes = list(v3.ALL_LANES if decision['positive_branch'] else v3.CHEAP_LANES + v3.TV_LANES)
    inventory = artifacts(SOURCE_RUN)
    missing = [f'v7-wave3-meta-{lane}-outer-{fold}' for lane in lanes for fold in range(5)
               if f'v7-wave3-meta-{lane}-outer-{fold}' not in inventory]
    plan = {'schema': 'v7-wave3-budget40-plan-v1', 'provenance': provenance(),
            'source_run_id': SOURCE_RUN, 'source_run_conclusion': run['conclusion'],
            'original_decision': decision, 'lanes': lanes + [CONTROL], 'missing_parent_artifacts': missing,
            'calibration_budgets': list(BUDGETS), 'primary_calibration_budget': PRIMARY_BUDGET,
            'smaller_C_budgets_are_sensitivity_only_NOT_T_selected_fallback': True,
            'equal_F1_prefer_C_FPR_le': .38, 'main_metric': 'full OOF SpanF1 with ACTUAL tokenFPR<=.40',
            'new_encoder_or_lexical_or_meta_fits': 0, 'raw_matrices_CI_only': True,
            'VAL_authorization': 'only full OOF winner SpanF1>.372 AND actual tokenFPR<=.40',
            'wave4_rules': {'above_0_40': 'scale best configuration with one full global3epoch pretrain',
                            'closed_0_372_to_0_40': 'combine e10 + TV0 + clause merge + stronger stacking + full global3epoch pretrain',
                            'below_0_372': 'analysis and next hypothesis, no VAL or new fit',
                            'incomplete': 'blocked, never interpreted as below threshold'},
            'verification_layer_frozen': True, 'held_opened': False, 'VAL_opened': False, 'all_pass': True}
    write_json(OUT / 'plan/result.json', plan)
    v3.w.output('lanes', json.dumps(plan['lanes']))
    public(plan, 'budget40-plan')
    return plan


def plan_source():
    return l.read(download('v7-wave3-budget40-plan', OUT / 'plan') / 'result.json')


def source_fold(lane, fold):
    if lane == CONTROL:
        name = f'v7-wave2-wave2-focal-w4-e5-goldstyle-outer-{fold}'
        return download(name, OUT / f'parent/{lane}/{fold}', run=v3.WAVE2_INITIALIZER_RUN), name
    name = f'v7-wave3-meta-{lane}-outer-{fold}'
    return download(name, OUT / f'parent/{lane}/{fold}', run=SOURCE_RUN), name


def cached_grid(path, source, geometry):
    import numpy as np
    directory = path / 'calibration'
    if geometry == 'token':
        files = (directory / (source + '-C-counts.npz'), directory / (source + '-C-grid.json'), directory / (source + '-C-order.json'))
    else:
        directory /= source
        files = (directory / 'C-counts.npz', directory / 'C-grid.json', directory / 'C-row-order.json')
    with np.load(files[0], allow_pickle=False) as packet:
        totals = packet['counts'].sum(axis=1)
    return l.read(files[1]), totals, l.read(files[2]), {f.name: sha256(f) for f in files}


def measure(rows, predictions, specs, directory, *, bootstrap=False):
    import numpy as np
    from spanver.evaluate import metrics
    from tools.v7_diagnostics import fast_counts
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    if bootstrap:
        # Reuse the accepted evaluator/parity/source-component20k bootstrap.
        from tools.v7_diagnostics import summarize
        points = summarize(rows, predictions, directory)
        for arm, point in points.items():
            point['specification'] = specs[arm]
            point['eligible_at_actual_FPR_le_0_40'] = (specs[arm]['eligible_for_final_ensemble']
                and specs[arm]['calibration_budget'] == PRIMARY_BUDGET and point['tokenFPR'] <= .40)
        return points
    points = {}; matrices = {}
    for arm, predicted in predictions.items():
        m = metrics(rows, lambda row: predicted[row['pair_id']])
        points[arm] = {'SpanF1': m['span_level']['f1'], 'tokenFPR': m['token_level']['fpr'],
                       'metrics': m, 'specification': specs[arm],
                       'eligible_at_actual_FPR_le_0_40': specs[arm]['eligible_for_final_ensemble'] and specs[arm]['calibration_budget'] == PRIMARY_BUDGET and m['token_level']['fpr'] <= .40}
        matrices[arm] = np.asarray([fast_counts(row, predicted[row['pair_id']]) for row in rows], dtype=np.int64)
    np.savez_compressed(directory / 'seven-counts.npz', **matrices)
    write_json(directory / 'row-order.json', [row['pair_id'] for row in rows])
    return points


def reselect_frozen(path, targets, emissions, original, calibration_ids):
    from spanver.v7_decoding import decode_policy
    from spanver.v7_candidate_stacking import decode_policy as native_decode
    specs = expand_specs(original)
    grids = {}; policies = {}; predictions = {}; receipts = {}
    for source in {s['source'] for s in specs.values()}:
        geometry = next(s['geometry'] for s in specs.values() if s['source'] == source)
        candidates, totals, order, hashes = cached_grid(path, source, geometry)
        if order != calibration_ids:
            raise ValueError('saved candidate counts must belong to exactly this excluded C, never T')
        grids[source] = (candidates, totals)
        receipts[source] = hashes
    for arm, spec in specs.items():
        source = spec['source']; family = spec.get('decoder_family', 'joint')
        policy = select_policy(*grids[source], geometry=spec['geometry'], family=family, budget=spec['calibration_budget'])
        decode = decode_policy if spec['geometry'] == 'token' else native_decode
        policies[arm] = policy
        predictions[arm] = {row['pair_id']: decode(row['model_output'], emissions[source][row['pair_id']], policy) for row in targets}
    return specs, policies, predictions, receipts


def fold(lane, outer):
    plan = plan_source(); l.OUT = v3.w.OUT = OUT
    gold, _ = l.load_gold(OUT / 'inputs-gold')
    chain = nested_graph(gold)['chains'][outer]
    path, artifact_name = source_fold(lane, outer)
    parent = l.read(path / 'fold-result.json')
    if not parent['all_pass'] or parent['outer_fold'] != outer or l.read(path / 'executed-DAG.json') != chain:
        raise ValueError('same frozen5x3 A/C/T graph and completed parent fold required')
    emissions = l.read(path / 'C-T-all-arm-emissions.json')
    v3.STRONG = lane != CONTROL
    original = v3.specs()  # Mandatory stronger source cannot disappear silently.
    targets = [r for r in gold if r['pair_id'] in set(chain['outer_target_ids'])]
    specs, policies, predictions, receipts = reselect_frozen(path, targets, emissions, original, chain['C_calibration_ids'])
    directory = OUT / f'folds/{lane}/{outer}'
    points = measure(targets, predictions, specs, directory / 'metrics')
    write_json(directory / 'T-predictions.json', predictions)
    write_json(directory / 'C-selected-policies.json', policies)
    report = {'schema': 'v7-wave3-budget40-fold-v1', 'provenance': provenance(), 'lane': lane, 'outer_fold': outer,
              'parent_run_id': v3.WAVE2_INITIALIZER_RUN if lane == CONTROL else SOURCE_RUN,
              'parent_artifact': artifact_name, 'parent_report_sha256': sha256(path / 'fold-result.json'),
              'C_grid_files': receipts, 'C_pairs': len(chain['C_calibration_ids']), 'T_pairs': len(targets),
              'arms': points, 'new_encoder_updates': 0, 'new_lexical_IDF_or_meta_fits': 0,
              'A_C_T_isolation_preserved': True, 'input_journal_sha256': v3.w.copy_provenance(directory), 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'fold-result.json', report); public(report, f'budget40-{lane}-{outer}')


def table_row(name, arm, point):
    m = point['metrics']['span_level']; bounded = point['tokenFPR'] <= .40
    return f"|{name}|{arm}|{point['SpanF1']:.6f}|{point['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|{'да' if bounded else 'нет'}|"


def wave4_plan(result, original):
    decision = result['next_wave']; best = result['best_bounded_arm']
    if not decision['wave4_training']:
        return {'schema': 'v7-wave4-plan-v1', 'provenance': provenance(), **decision,
                'wave3_complete': result['complete_wave3'], 'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    lane = best['lane']; recipe = deepcopy(original['lanes'][lane]['recipe'])
    combine = decision['branch'] == 'combine_0_372_through_0_40'
    if combine:
        recipe['gold_replay_epochs'] = 10
        recipe['goldstyle'] = True
    recipe.update(synthetic_epochs=3, calibration_tokenFPR_budget=.40, measurement_scope='wave4-global3epoch-after-bounded-wave3')
    shared = deepcopy(original['shared_recipe']); shared.update(synthetic_epochs=3, calibration_tokenFPR_budget=.40,
        measurement_scope='wave4-ONE-global7506-update-schedule-no-2plus1-reset',
        budget_note='Full20016x3/global7506updates, six stateful CI sections; ONE optimizer/scheduler stream, never a reset after epoch2')
    spec = best['specification']
    return {'schema': 'v7-wave4-plan-v1', 'provenance': provenance(), **decision, 'wave3_complete': True,
            'wave3_best_bounded': best, 'recipe': recipe, 'shared_recipe': shared,
            'TV0_replay': combine or lane == 'gold-e6-tv0',
            'primary_source': 'stack_native_stronger_inner_OOF' if combine else spec['source'],
            'primary_decoder_family': 'clause_scale_merge' if combine else spec.get('decoder_family', 'joint'),
            'full_pretrain_schedule': {'unique_synthetic': 20016, 'epochs': 3, 'presentations': 60048,
                'updates': 7506, 'sections': 6, 'updates_per_section': 1251,
                'ONE_optimizer_scheduler_stream': True, 'optimizer_restart_after_epoch2': False,
                'stateful_CI_handoffs_are_NOT_2plus1_reset': True,
                'single_OS_process_or_cross_CPU_bitwise_equivalence_claimed': False},
            'depth_comparison': result['depth_comparison'],
            'full3_reason': ('mandatory_combination_branch' if combine else
                '2plus1_worse_than_matched2epoch_parent' if result['depth_comparison']['worse'] is True else
                'strengthened_global_schedule_scaling_trial; NOT a claim 2plus1 is worse'),
            'full3_vs_2plus1_previously_measured': False,
            'full3_is_new_registered_schedule_NOT_replay_of_original2e_fit': True,
            'VAL_does_not_select_wave4_recipe': True, 'VAL_opened': False, 'held_opened': False, 'all_pass': True}


def contribution_deltas(summaries):
    """Descriptive paired source/lever differences, never a causal-proof claim."""
    reports = {r['lane']: r for r in summaries if r['complete_five_fold_OOF']}
    result = []
    def add(label, new_lane, new_arm, old_lane, old_arm):
        if new_lane not in reports or old_lane not in reports:
            return
        new = reports[new_lane]['arms'].get(new_arm); old = reports[old_lane]['arms'].get(old_arm)
        if new is None or old is None:
            return
        result.append({'contrast': label, 'new_lane': new_lane, 'old_lane': old_lane,
            'new_arm': new_arm, 'old_arm': old_arm,
            'SpanF1_delta': new['SpanF1'] - old['SpanF1'], 'tokenFPR_delta': new['tokenFPR'] - old['tokenFPR'],
            'span_count_deltas': {k: new['metrics']['span_level'][k] - old['metrics']['span_level'][k] for k in ('tp', 'fp', 'fn')},
            'both_actual_FPR_le_0_40': new['tokenFPR'] <= .40 and old['tokenFPR'] <= .40,
            'conditional_on_frozen_fits_and_C_selected_policies_NOT_causal_proof': True})
    ordinary = 'stack_native_inner_OOF_GBM__fpr_budget'
    strong = 'stack_native_stronger_inner_OOF__fpr_budget'
    for lane in reports:
        if lane == CONTROL:
            continue
        add('native stacking+DL minus native meta without DL', lane, ordinary, lane, 'stack_native_lexical_geometry_no_DL__fpr_budget')
        add('token stacking+DL minus lexical projection', lane, 'stack_token_inner_OOF__fpr_budget', lane, 'lexical_projection_only__fpr_budget')
        add('stronger minus ordinary native stacking+DL', lane, strong, lane, ordinary)
        add('forced clause minus no-unit merge / stronger', lane, 'stack_native_stronger_inner_OOF__clause_scale_merge__fpr_budget',
            lane, 'stack_native_stronger_inner_OOF__no_unit_merge__fpr_budget')
    for lane in ('gold-e8', 'gold-e10', 'gold-e6-tv0'):
        add(lane + ' minus gold-e6 / ordinary native', lane, ordinary, 'gold-e6', ordinary)
    add('2plus1 minus matched focal-e5 depth2 / ordinary native', 'pretrain3-best', ordinary, CONTROL, ordinary)
    return result


def collect():
    plan = plan_source(); l.OUT = OUT
    gold, _ = l.load_gold(OUT / 'inputs-gold'); inventory = artifacts(os.environ['GITHUB_RUN_ID'])
    summaries = []; missing = []; raw_policies = {}
    for lane in plan['lanes']:
        predictions = {}; folds = []; specs = None; raw_policies[lane] = {}
        for outer in range(5):
            name = f'v7-wave3-budget40-{lane}-outer-{outer}'
            if name not in inventory:
                missing.append(name); continue
            path = download(name, OUT / f'collected/{lane}/{outer}')
            if not (path / 'fold-result.json').is_file():
                missing.append(name + '/fold-result.json'); continue
            report = l.read(path / 'fold-result.json'); folds.append(outer)
            specs = {a: p['specification'] for a, p in report['arms'].items()}
            raw_policies[lane][str(outer)] = l.read(path / 'C-selected-policies.json')
            for arm, values in l.read(path / 'T-predictions.json').items():
                current = predictions.setdefault(arm, {})
                if set(current) & set(values):
                    raise ValueError('duplicate outer target predictions are not full OOF')
                current.update(values)
        if not predictions:
            continue
        evaluated = [r for r in gold if r['pair_id'] in predictions[next(iter(predictions))]]
        directory = OUT / 'OOF' / lane
        points = measure(evaluated, predictions, specs, directory / 'metrics', bootstrap=True)
        write_json(directory / 'OOF-predictions.json', predictions)
        summaries.append({'lane': lane, 'control_only': lane == CONTROL, 'completed_folds': folds,
            'complete_five_fold_OOF': folds == list(range(5)) and len(evaluated) == 551,
            'OOF_pairs': len(evaluated), 'OOF_spans': sum(len(r['spans']) for r in evaluated), 'arms': points})
    required = [r for r in summaries if not r['control_only']]
    complete = len(required) == len(plan['lanes']) - 1 and all(r['complete_five_fold_OOF'] for r in required)
    eligible = bounded_candidates(summaries); best = max(eligible, key=winner_key) if eligible else None
    decision = next_wave(best, complete=complete)
    by_lane = {r['lane']: r for r in summaries}
    depth = {'matched_parent': CONTROL, 'depth_lane': 'pretrain3-best', 'worse': None,
             'comparison_scope': 'same focal-e5 gold recipe, same ordinary source/family/C budget; actual-FPR eligibility enforced'}
    if CONTROL in by_lane and 'pretrain3-best' in by_lane and all(by_lane[k]['complete_five_fold_OOF'] for k in (CONTROL, 'pretrain3-best')):
        controls = bounded_candidates([{**by_lane[CONTROL], 'control_only': False}])
        if controls:
            control = max(controls, key=winner_key)
            same = by_lane['pretrain3-best']['arms'].get(control['arm'])
            if same:
                depth.update(parent_point=control, depth_point=same,
                    worse=same['tokenFPR'] > .40 or same['SpanF1'] < control['SpanF1'])
    result = {'schema': 'v7-wave3-budget40-OOF-v1', 'provenance': provenance(), 'source_run_id': SOURCE_RUN,
              'complete_wave3': complete, 'missing_fold_reports': missing, 'summaries': summaries,
              'best_bounded_arm': best, 'next_wave': decision, 'depth_comparison': depth,
              'source_and_lever_contribution_deltas': contribution_deltas(summaries),
              'main_metric': 'SpanF1 at ACTUAL tokenFPR<=.40; no unrestricted decision',
              'calibration_budgets': list(BUDGETS), 'C_budget_is_not_actual_OOF_FPR_guarantee': True,
              'budget_sensitivity_points_not_used_for_selection': True,
              'CI_scope': 'accepted20k whole-source-component bootstrap, conditional on frozen fits/C-policies; excludes model and arm-selection uncertainty',
              'wave2_budgeted_control': plan['original_decision']['best_wave2_budgeted_control'],
              'historical_GBM': l.read(ROOT / 'data/v7_learning_wave2_results.json')['GBM_historical_reference'],
              'raw_matrices_CI_only': True, 'new_encoder_lexical_meta_fits': 0,
              'VAL_opened': False, 'held_opened': False, 'all_pass': True}
    directory = OUT / 'OOF'; write_json(directory / 'result.json', result)
    # Freeze the ONE winner's five policies before any VAL job may open bytes.
    freeze = {'schema': 'v7-wave3-frozen-VAL-candidate-v1', 'provenance': provenance(),
              'complete_wave3': complete, 'VAL_authorized': decision['VAL_authorized'], 'winner': best,
              'source_run_id': SOURCE_RUN,
              'policies': ({fold: values[best['arm']] for fold, values in raw_policies[best['lane']].items()} if best else {}),
              'routing': 'sha256(document_text) modulo5 selects one frozen outer model; fixed before VAL; NOT a full551 refit',
              'VAL_selection_or_tuning': False, 'held_authorized': False}
    write_json(directory / 'VAL-freeze.json', freeze)
    write_json(directory / 'wave4-plan.json', wave4_plan(result, plan['original_decision']))
    render(result, directory / 'RESULTS.md')
    v3.w.output('wave4_training', 'true' if decision['wave4_training'] else 'false')
    v3.w.output('VAL_authorized', 'true' if decision['VAL_authorized'] else 'false')
    v3.w.output('branch', decision['branch'])
    public(result, 'budget40-OOF')
    return result


def render(result, path):
    baseline = result['wave2_budgeted_control']; m = baseline['span_counts']
    anchor = result['historical_GBM']
    lines = ['# V7 — wave3: SpanF1 при actual tokenFPR≤0.40', '',
             '|Профиль / scope|Arm / C-budget|SpanF1|actual tokenFPR|Span TP–FP–FN|FPR≤.40|', '|---|---|---:|---:|---|---|',
             f"|Wave2 best / FULL5|C-budget.35|{baseline['SpanF1']:.6f}|{baseline['tokenFPR']:.6f}|{m['tp']}–{m['fp']}–{m['fn']}|да|",
             f"|GBM anchor / другая процедура|historical|{anchor['SpanF1']:.6f}|{anchor['tokenFPR']:.6f}|" + '–'.join(map(str, anchor['span_TP_FP_FN'])) + '|да|']
    for report in result['summaries']:
        values = bounded_candidates([{**report, 'control_only': False}])
        if values:
            point = max(values, key=winner_key)
            lines.append(table_row(report['lane'] + (' / FULL5' if report['complete_five_fold_OOF'] else ' / PARTIAL'), point['arm'], point))
        lexical = report['arms'].get('lexical_native_only__fpr_budget')
        if lexical:
            lines.append(table_row(report['lane'] + ' / lexical-only', 'C-budget.40', lexical))
    best = result['best_bounded_arm']
    lines += ['', '## Один фиксированный лучший arm: точки C-budget .35 / .38 / .40', '',
              'Основной отбор использует только C-budget.40. .35/.38 — sensitivity того же source/family, не T-selected fallback. Бюджет C не гарантирует T-FPR; overshoot не засчитывается.', '',
              '|Профиль / scope|Arm / C-budget|SpanF1|actual tokenFPR|Span TP–FP–FN|FPR≤.40|', '|---|---|---:|---:|---|---|']
    if best:
        from spanver.v7_budget_selection import budget_arm
        report = next(r for r in result['summaries'] if r['lane'] == best['lane'])
        base = best['specification']['base_arm']
        for budget in BUDGETS:
            point = report['arms'][budget_arm(base, budget)]
            lines.append(table_row(best['lane'], f'C-budget {budget:.2f}', point))
    else:
        lines.append('|Ещё нет полного eligible arm|—|—|—|—|—|')
    lines += ['', '## Все arms, включая отдельно маркированный unrestricted diagnostic', '',
              '|Профиль / scope|Arm / C-budget|SpanF1|actual tokenFPR|Span TP–FP–FN|FPR≤.40|', '|---|---|---:|---:|---|---|']
    for report in result['summaries']:
        for arm, point in report['arms'].items():
            lines.append(table_row(report['lane'] + (' / FULL5' if report['complete_five_fold_OOF'] else ' / PARTIAL'), arm, point))
    lines += ['', '## Раздельные вклады / только полный OOF, C-budget.40', '',
              '|Lane / contrast|ΔSpanF1|Δactual FPR|ΔTP–FP–FN|Оба actual≤.40|', '|---|---:|---:|---|---|']
    for delta in result['source_and_lever_contribution_deltas']:
        m = delta['span_count_deltas']
        lines.append(f"|{delta['new_lane']} / {delta['contrast']}|{delta['SpanF1_delta']:+.6f}|{delta['tokenFPR_delta']:+.6f}|{m['tp']:+d}/{m['fp']:+d}/{m['fn']:+d}|{delta['both_actual_FPR_le_0_40']}|")
    lines.append('Разности условны на замороженных fits и отдельно C-selected policies; не доказательство единственной причины и не paired comparison с историческим GBM.')
    lines += ['', '## Решение', '', f"Полная wave3: **{result['complete_wave3']}**. Ветка: **{result['next_wave']['branch']}**. VAL разрешён: **{result['next_wave']['VAL_authorized']}**.",
              'VAL не выбирает рецепт wave4. Partial, FPR>.40 и unrestricted не включаются в решение. Held закрыт.']
    if result['next_wave']['branch'] == 'analysis_below_0_372':
        if best:
            m = best['metrics']['span_level']
            lines.append(f"Лучший bounded arm: TP={m['tp']},FP={m['fp']},FN={m['fn']}; недобор до.372 составляет {.372-best['SpanF1']:.6f} SpanF1. При этом фактический FPR={best['tokenFPR']:.6f}; его unrestricted сосед не заменяет эту точку.")
        lines += ['', '## Анализ вместо нового training', '',
                  'Измеренные строки выше разделяют token/native stacking+DL, native meta без DL, lexical-only, clause/no-unit merge и все три бюджета. Разности условны на замороженных fits/C-политиках, не доказывают единственную причину.',
                  'Следующая гипотеза: проверить покрытие native candidates и калибровку DL evidence для длинных annotation units на A-inner-OOF, прежде чем увеличивать объём pretrain. Высокий unrestricted F1 при большом FPR не подтверждает полезность DL. Архитектура не меняется; VAL/held не открываются.']
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('prepare', 'fold', 'collect'), required=True)
    parser.add_argument('--lane', choices=LANES); parser.add_argument('--fold', type=int, choices=range(5))
    args = parser.parse_args(); l.OUT = OUT
    try:
        return prepare() if args.stage == 'prepare' else fold(args.lane, args.fold) if args.stage == 'fold' else collect()
    except BaseException:
        (OUT / 'failure').mkdir(parents=True, exist_ok=True)
        (OUT / 'failure/traceback.txt').write_text(traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
