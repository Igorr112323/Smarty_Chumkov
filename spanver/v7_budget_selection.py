# SPDX-License-Identifier: MIT
"""C-only policy reselection and bounded full-OOF decisions, no data/model IO.

Historical wave2 defaults are deliberately unchanged. A C budget is NOT a
promise about actual out-of-fold FPR; overshooting OOF points are ineligible.
"""
BUDGETS = (.35, .38, .40)
PRIMARY_BUDGET = .40
TIE_PREFERENCE = .38


def budget_arm(arm, budget):
    return arm if budget == PRIMARY_BUDGET else arm + '__C' + f'{budget:.2f}'.replace('.', '_')


def expand_specs(specs):
    result = {}
    for arm, spec in specs.items():
        if spec['objective'] == 'max_span_f1':
            result[arm] = {**spec, 'base_arm': arm, 'calibration_budget': None, 'selection_role': 'unrestricted_diagnostic'}
            continue
        for budget in BUDGETS:
            result[budget_arm(arm, budget)] = {**spec, 'base_arm': arm, 'calibration_budget': budget,
                'selection_role': 'primary' if budget == PRIMARY_BUDGET else 'budget_sensitivity_only'}
    return result


def accepted_config(config, geometry, family):
    from spanver.v7_decoding import BASE_DECODER, DECODER_GRID
    from spanver.v7_candidate_stacking import CONFIGS
    if family == 'joint':
        return True
    if family == 'clause_scale_merge':
        return (config if geometry == 'token' else config.get('unit_decoder', {})).get('merge_scope') == 'clause'
    if family == 'no_unit_merge':
        return config in (DECODER_GRID if geometry == 'token' else CONFIGS)
    if family == 'short_error_control':
        return (config in (BASE_DECODER, {**BASE_DECODER, 'pooling': 'word_mean'}) if geometry == 'token'
                else config in CONFIGS and config['min_span_tokens'] == 1)
    raise ValueError('unknown frozen decoder family: ' + family)


def select_policy(candidates, totals, *, geometry, family='joint', budget=PRIMARY_BUDGET):
    """Only C candidate totals enter selection; .38 is an explicit F1-tie preference."""
    from tools.bootstrap_v6 import rates
    from spanver.v7_inputs import digest
    points = rates(totals)
    eligible = [i for i, policy in enumerate(candidates)
                if (policy['threshold'] is None or accepted_config(policy['decoder'], geometry, family))
                and (budget is None or points[i, 1] <= budget)]
    winner = max(eligible, key=lambda i: (points[i, 0], points[i, 1] <= TIE_PREFERENCE,
        -points[i, 1], candidates[i]['threshold'] is None, -i))
    return {**candidates[winner], 'grid_index': winner, 'grid_sha256': digest(candidates),
            'family': family, 'calibration_budget': budget, 'calibration_SpanF1': float(points[winner, 0]),
            'calibration_tokenFPR': float(points[winner, 1]), 'equal_F1_preferred_tokenFPR': TIE_PREFERENCE,
            'target_labels_used_for_policy': False, 'per_type_thresholds': False}


def bounded_candidates(summaries, *, allowed=None):
    """Only primary C-budget.40: T cannot choose a tighter threshold budget.

    .35/.38 points are sensitivity reports for the SAME source/family, not
    candidates for fallback tuning when the .40 policy overshoots on T.
    """
    result = []
    for report in summaries:
        if not report['complete_five_fold_OOF'] or report.get('control_only', False):
            continue
        for arm, point in report['arms'].items():
            spec = point['specification']
            if (spec['objective'] != 'fpr_budget' or spec.get('calibration_budget') != PRIMARY_BUDGET
                    or not spec['eligible_for_final_ensemble']
                    or point['tokenFPR'] > PRIMARY_BUDGET or (allowed is not None and not allowed(spec))):
                continue
            result.append({'lane': report['lane'], 'arm': arm, **point})
    return result


def winner_key(point):
    return (point['SpanF1'], point['tokenFPR'] <= TIE_PREFERENCE, -point['tokenFPR'],
            point['specification']['calibration_budget'] == TIE_PREFERENCE, point['lane'], point['arm'])


def next_wave(best, *, complete):
    if not complete:
        return {'branch': 'blocked_incomplete_OOF', 'VAL_authorized': False, 'wave4_training': False}
    if best is None:
        return {'branch': 'analysis_below_0_372', 'VAL_authorized': False, 'wave4_training': False}
    if best['tokenFPR'] > PRIMARY_BUDGET:
        return {'branch': 'blocked_ineligible_FPR', 'VAL_authorized': False, 'wave4_training': False}
    value = best['SpanF1']
    return {'branch': ('scale_above_0_40' if value > .40 else
                       'combine_0_372_through_0_40' if value >= .372 else 'analysis_below_0_372'),
            'VAL_authorized': value > .372 and best['tokenFPR'] <= .40,
            'wave4_training': value >= .372,
            'boundary_rule': 'strict >.40 scales; [.372,.40] combines; <.372 analyses; VAL strictly >.372'}
