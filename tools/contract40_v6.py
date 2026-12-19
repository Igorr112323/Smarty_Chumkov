"""Corpus-free registered contract40 recipes, selection and TRAIN calibration.

No old plans/receipts/selector defaults are amended. No model/data I/O on import.
The factorial is simultaneous *registration*, never simultaneous final silver
and gold fitting: every curriculum ends in three strictly gold-only passes.
"""
import copy
import math

from tools.review_gold_v6 import digest

HARD_FPR = .40
SOFT_FPR = .35
TARGET_F1 = .50
MIN_OOF_GAIN = .01
FACTORIAL = (
    'gold_gbt_w1', 'gold_gbt_w4',
    'synthetic800_gold_w1', 'synthetic800_gold_w4',
    'rufacts_gold_w1', 'rufacts_gold_w4',
    'rufacts_synthetic800_gold_w1', 'rufacts_synthetic800_gold_w4',
)
ARMS = ('common_control', 'native_lexical', 'gold_hgb_w1') + FACTORIAL + (
    'MT750_gold_w4', 'all_sources800_gold_w4',
    'lexical_context_compatibility', 'lexical_fuzzy_entities',
    'lexical_phrase_coverage', 'lexical_idf_overlap', 'lexical_all_four',
    'common_union_features',
)


def recipes():
    result = {}
    for name in ARMS:
        r = {'architecture': 'common_base', 'training': 'parent_hgb',
             'pretraining_sources': [], 'gold_weight': 1., 'families': [], 'alpha': .1}
        if name == 'native_lexical':
            r['alpha'] = 0.
        elif name == 'gold_hgb_w1':
            r['training'] = 'gold_hgb'
        elif name in FACTORIAL or name in {'MT750_gold_w4', 'all_sources800_gold_w4'}:
            r['training'] = 'gold_gbt'
            r['gold_weight'] = 4. if name.endswith('_w4') else 1.
            if name.startswith('rufacts'): r['pretraining_sources'].append('RuFacts')
            if 'synthetic800' in name: r['pretraining_sources'].append('filtered800')
            if name == 'MT750_gold_w4': r['pretraining_sources'] = ['MT750']
            if name == 'all_sources800_gold_w4': r['pretraining_sources'] = ['RuFacts', 'MT750', 'filtered800']
        elif name.startswith('lexical_'):
            r['families'] = (['context_compatibility', 'fuzzy_entities', 'phrase_coverage', 'idf_overlap']
                             if name == 'lexical_all_four' else [name.removeprefix('lexical_')])
        elif name == 'common_union_features':
            r['architecture'] = 'common_union'
        result[name] = r
    return result


def comparisons():
    # All non-controls versus control, plus the twelve edges of the 2x2x2
    # RuFacts/synthetic800/gold-weight factorial. One prospectively fixed family.
    result = [(n, ARMS[0]) for n in ARMS[1:]]
    for i, name in enumerate(FACTORIAL):
        for bit in (1, 2, 4):
            j = i ^ bit
            if i > j: result.append((name, FACTORIAL[j]))
    if len(result) != len(set(result)): raise AssertionError('duplicate contrasts')
    return result


def choose_arm(measured, order=ARMS):
    """Max measured HONEST outer OOF F1 with observed tokenFPR<=.40.

    .35 never discards an otherwise feasible higher-F1 arm. Preference and
    simplicity only break exact F1 ties. CIs do not turn infeasible points into
    feasible points; feasibility of a point does not certify population FPR.
    """
    if set(measured) != set(order) or len(order) != len(set(order)):
        raise ValueError('complete unique registered arm set required before selection')
    eligible, rejected = [], []
    for i, name in enumerate(order):
        f1, fpr = measured[name]['span_level']['f1'], measured[name]['token_level']['fpr']
        if (isinstance(f1, bool) or isinstance(fpr, bool) or not isinstance(f1, (int, float))
                or not isinstance(fpr, (int, float)) or not math.isfinite(f1) or not math.isfinite(fpr)
                or not 0 <= f1 <= 1 or not 0 <= fpr <= 1):
            raise ValueError('finite defined F1 and token FPR points required')
        if fpr <= HARD_FPR: eligible.append((f1, int(fpr <= SOFT_FPR), -i, name))
        else: rejected.append(name)
    winner = max(eligible)[-1] if eligible else None
    return {'winner': winner, 'feasible_arms': [n for n in order if n not in rejected],
            'over_budget_arms': rejected, 'hard_tokenFPR_limit': HARD_FPR,
            'soft_preference': SOFT_FPR, 'soft_preference_only_exact_F1_ties': True,
            'contract_F1_target': TARGET_F1,
            'winner_meets_contract_point_targets': bool(winner and measured[winner]['span_level']['f1'] >= TARGET_F1),
            'rule': 'maximum measured outer OOF F1 among points with tokenFPR<=.40; then .35 preference, then preregistered simplicity/order',
            'no_feasible_arm_action': 'no full fit, no VAL confirmation, no threshold rescue',
            'population_or_product_guarantee': False}


def select_policy(pairs, tables, plan, alpha=.1):
    from tools.operating_point_contract40_v6 import search, budget_key
    from tools.campaign_fnfp import Evaluator
    if not pairs or any(p.get('split') != 'train' for p in pairs):
        raise ValueError('only TRAIN calibration or TRAIN OOF may select thresholds')
    if plan['selector']['FPR_limit'] != HARD_FPR or plan['selector']['soft_preference'] != SOFT_FPR:
        raise ValueError('unregistered FPR contract')
    base = copy.deepcopy(plan['base_policy']); base['alpha'] = alpha
    if set(base['thresholds'].values()) != {.5} or base['gate'] != 0.:
        raise ValueError('label-independent cut initialization required')
    opts = plan['selector']; curves, cells = [], []
    def walk(start):
        policy, result, curve = search(pairs, [], tables, start, cap=opts['class_cap'],
                                      passes=opts['passes'], global_cap=opts['global_cap'])
        curves.append(curve); cells.append((policy, result))
        return policy
    policy = walk(base)
    evaluator = Evaluator(pairs, [], tables, base)
    cuts = {0., 1.+1e-10}
    for p in pairs:
        value = tables[p['pair_id']]['gate_probability']
        cuts.update((max(0., value-1e-10), min(1.+1e-10, value+1e-10)))
    frontier = []
    def gates(policy, step):
        for cut in sorted(cuts):
            proposal = dict(copy.deepcopy(policy), gate=cut); result = evaluator.measure(proposal)
            frontier.append({'step': step, 'gate': cut, 'metrics': result['val']})
            if result['val']['token_level']['fpr'] <= HARD_FPR: cells.append((proposal, result))
    gates(policy, 1)
    policy, _ = max(cells, key=lambda c: budget_key(c[1]))
    policy = walk(policy); gates(policy, 2)
    policy, result = max(cells, key=lambda c: budget_key(c[1]))
    if result['val']['token_level']['fpr'] > HARD_FPR: raise AssertionError('selector exceeded hard budget')
    return policy, result['val'], {'selection_population': 'TRAIN only', 'type_curves': curves,
        'gate_curve': frontier, 'calibration_pair_order_sha256': digest([p['pair_id'] for p in pairs]),
        'hard_tokenFPR_limit': HARD_FPR, 'soft_preference': SOFT_FPR, 'VAL_used': False,
        'bounded_not_exhaustive': True, 'legacy_helper_field_val_is_not_dataset_role': True}
