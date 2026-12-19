# SPDX-License-Identifier: MIT
"""Complete own-T coverage and the predeclared strict wave5/mixed decision."""
import json
import os
from pathlib import Path

from spanver import v7_system_fusion as fusion
from spanver.v7_inputs import nested_graph
from spanver.v7_budget_selection import bounded_candidates, winner_key
from tools.protocol_common import provenance, sha256, write_json
from tools import v7_learning as l, v7_wave3_budget40 as b


def decision(summaries, *, scope):
    expected = list(fusion.MIXED_VARIANTS if scope == 'mixed' else ('gbm-small',) if scope == 'first' else fusion.VARIANTS)
    complete = (len(summaries) == len(expected) and {r['lane'] for r in summaries} == set(expected)
                and all(r['complete_five_fold_OOF'] for r in summaries))
    eligible = bounded_candidates(summaries)
    best = max(eligible, key=winner_key) if eligible else None
    authorize = bool(scope != 'first' and complete and best and best['SpanF1'] > .372 and best['tokenFPR'] <= .40)
    return {'complete': complete, 'best': best, 'authorize_VAL': authorize,
            'run_next_mixed_wave': bool(scope == 'wave5' and complete and not authorize)}


def collect(scope):
    from tools import v7_wave5 as w
    plan = w.plan_source(); gold, _ = l.load_gold(w.OUT/'inputs-gold'); graph = nested_graph(gold)
    available = b.artifacts(os.environ['GITHUB_RUN_ID'])
    variants = list(fusion.MIXED_VARIANTS if scope == 'mixed' else ('gbm-small',) if scope == 'first' else fusion.VARIANTS)
    summaries, missing, all_policies, heads = [], [], {}, {}
    for variant in variants:
        predictions, folds, specs = {}, [], {}
        all_policies[variant] = {}; heads[variant] = {}
        for outer in range(5):
            name = f'v7-wave5-{variant}-outer-{outer}'
            if name not in available: missing.append(name); continue
            path = w.download(name, w.OUT/f'collected/{scope}/{variant}/{outer}')
            if not (path/'fold-result.json').is_file(): missing.append(name+'/fold-result.json'); continue
            report = l.read(path/'fold-result.json'); witness = report['actual_meta_fit']
            if (not report['all_pass'] or report['lane'] != variant or report['outer_fold'] != outer
                    or report['provenance']['run_id'] != os.environ['GITHUB_RUN_ID'] or report['provenance']['sha'] != os.environ['GITHUB_SHA']
                    or l.read(path/'executed-DAG.json') != graph['chains'][outer]
                    or sha256(path/'head.json') != witness['head_sha256']
                    or sha256(path/'A-inner-matrix.npz') != witness['matrix_sha256']
                    or witness['phase'] != 'actual_meta_fit_completed' or witness['iterations_completed'] != 240
                    or witness['C_or_T_used_for_fit'] or l.read(path/'actual-meta-fit.json') != witness):
                raise ValueError('source-bound actual A-only post-fit matrix/model and exact A/C/T graph required')
            own_specs = {a: p['specification'] for a, p in report['arms'].items()}
            if specs and own_specs != specs: raise ValueError('same preregistered arms across all5folds required')
            specs = own_specs; folds.append(outer)
            all_policies[variant][str(outer)] = l.read(path/'C-selected-policies.json')
            heads[variant][str(outer)] = sha256(path/'head.json')
            own = l.read(path/'T-predictions.json')
            if set(own) != set(specs): raise ValueError('every arm/control needs its own predictions')
            for arm, values in own.items():
                merged = predictions.setdefault(arm, {})
                if set(values) != set(graph['chains'][outer]['outer_target_ids']) or set(merged) & set(values):
                    raise ValueError('one and only one own-T prediction per original pair/arm')
                merged.update(values)
        rows = [r for r in gold if predictions and r['pair_id'] in predictions[next(iter(predictions))]]
        directory = w.OUT/f'OOF/{scope}/{variant}'
        points = b.measure(rows, predictions, specs, directory/'metrics', bootstrap=True) if rows else {}
        write_json(directory/'predictions.json', predictions)
        summaries.append({'lane': variant, 'complete_five_fold_OOF': folds == list(range(5)) and len(rows) == 551,
            'completed_folds': folds, 'OOF_pairs': len(rows), 'OOF_spans': sum(len(r['spans']) for r in rows),
            'human_review_pending': variant == 'gold-augmentation', 'arms': points})
    selected = decision(summaries, scope=scope); best = selected['best']
    report = {'schema': 'v7-wave5-OOF-v1', 'provenance': provenance(), 'scope': scope,
        'summaries': summaries, 'complete_numeric_wave': selected['complete'], 'missing_fold_reports': missing,
        'best_bounded_arm': best, 'previous_TV0_e6_stronger': plan['controls'],
        'historical_GBM_reference': plan['historical_GBM_reference'], 'historical_reference_is_NOT_paired': True,
        'augmentation_human_sample_review_completed': False, 'augmentation_final_eligibility': False,
        'main_metric': 'FULL5 SpanF1 at ACTUAL tokenFPR<=.40; primary Cbudget.40 only',
        'VAL_authorized': selected['authorize_VAL'], 'conditional_next_mixed_wave': selected['run_next_mixed_wave'],
        'selection_uncertainty_not_removed_by_conditional_CI': True, 'verification_frozen': True,
        'VAL_opened': False, 'held_opened': False, 'all_pass': True,
        'PASS_means': 'collector finished; completeness and each arm actual FPR are separate fields'}
    if scope == 'wave5':
        by_lane = {r['lane']: r for r in summaries}; a, c = by_lane['gold-augmentation'], by_lane['gold-repeat-control']
        def primary(summary):
            return next((p for arm, p in summary['arms'].items() if arm.startswith(summary['lane']+'__')
                and p['specification']['calibration_budget'] == .40), None)
        left, right = primary(a), primary(c)
        report['augmentation_vs_schedule_matched_control'] = {
            'both_FULL5': a['complete_five_fold_OOF'] and c['complete_five_fold_OOF'],
            'delta_SpanF1': left['SpanF1']-right['SpanF1'] if left and right else None,
            'actual_FPR_augmented': left['tokenFPR'] if left else None,
            'actual_FPR_repeat_control': right['tokenFPR'] if right else None,
            'human_review_pending_NOT_accepted_gold': True}
    result = w.OUT/f'OOF/{scope}'; result.mkdir(parents=True, exist_ok=True)
    write_json(result/'result.json', report)
    freeze = {'schema': 'v7-wave5-frozen-VAL-candidate-v1', 'provenance': provenance(), 'scope': scope,
        'complete_wave3': selected['complete'],  # Compatibility field of the UNCHANGED frozen VAL reader.
        'VAL_authorized': selected['authorize_VAL'], 'winner': best, 'source_run_id': int(os.environ['GITHUB_RUN_ID']),
        'meta_head_sha256_by_fold': heads[best['lane']] if best else {},
        'policies': {fold: values[best['arm']] for fold, values in all_policies[best['lane']].items()} if best else {},
        'recipes': plan['recipes'], 'views': fusion.ALL_VARIANTS[best['lane']]['views'] if best else [],
        'historical_system': fusion.ALL_VARIANTS[best['lane']]['system'] if best else False,
        'VAL_selection_or_tuning': False, 'held_authorized': False,
        'routing': 'sha256(document_text) modulo5; one frozen own-A outer configuration per document; NOT full551 refit'}
    write_json(result/'VAL-freeze.json', freeze)
    lines = ['# V7 — wave5 / четыре новых рычага', '',
        '|Arm / status|SpanF1|actual tokenFPR|Span TP / FP / FN|', '|---|---:|---:|---|']
    historical = plan['historical_GBM_reference']; tp, fp, fn = historical['span_TP_FP_FN']
    lines += [f"|Historical stack_gbm / frozen DIFFERENT3fold procedure|{historical['SpanF1']:.6f}|{historical['tokenFPR']:.6f}|{tp} / {fp} / {fn}|"]
    for summary in summaries:
        for arm, p in summary['arms'].items():
            if p['specification']['calibration_budget'] != .40: continue
            s = p['metrics']['span_level']; status = 'FULL5' if summary['complete_five_fold_OOF'] else 'PARTIAL'
            if summary['human_review_pending']: status += '; HUMAN REVIEW PENDING'
            if p['tokenFPR'] > .40: status += '; FPR OVERSHOOT'
            lines.append(f"|{arm} / {status}|{p['SpanF1']:.6f}|{p['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|")
    lines += ['', 'Historical stack_gbm — сохранённый другой3fold/policy procedure, не новый paired5fold результат. Rebuilt-risk native-decoder control использует новый native decoder и не переименовывается в исходный historical результат.',
        'Аугментация не является новыми человеческими gold-метками; ручная проверка человеком не выполнена.',
        f"Численно полная wave: {selected['complete']}. VAL разрешён: {selected['authorize_VAL']}. Held закрыт."]
    (result/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    w.v3.w.output('VAL_authorized', 'true' if selected['authorize_VAL'] else 'false')
    w.v3.w.output('run_mixed', 'true' if selected['run_next_mixed_wave'] else 'false')
    w.public(report, 'wave5-OOF-'+scope)
