# SPDX-License-Identifier: MIT
"""Prospective token/pair product-threshold sweep, NO IO/model fitting on import.

Frozen native decoder/evaluator only. Exact inclusive score breakpoints plus
abstain; frozen per-fold decoder geometry. Raw sparse per-pair event matrices
reconstruct the entire curve. No approximate tokenization, token-max projection,
new geometry search, threshold rounding, omitted negatives or label editing.
"""
from copy import deepcopy
import math

from spanver.evaluate import metrics, confusion
from spanver import v7_candidate_stacking as native
from spanver.v7_inputs import digest

LEVELS = ('span_level', 'token_level', 'pair_existence')
COLUMNS = tuple((level, key) for level in LEVELS for key in ('tp', 'fp', 'fn', 'tn') if not (level == 'span_level' and key == 'tn'))
TARGETS = {'token_level': {'F1_at_least': .50, 'FPR_at_most': .40},
           'pair_existence': {'F1_at_least': .50, 'FPR_at_most': .40}}


def counts(result):
    return [result[level][key] for level, key in COLUMNS]


def measured(values):
    if len(values) != len(COLUMNS) or any(type(x) is not int or x < 0 for x in values):
        raise ValueError('all11 exact nonnegative frozen confusion counters required')
    pairs = dict(zip(COLUMNS, values))
    return {level: confusion(pairs[level, 'tp'], pairs[level, 'fp'], pairs[level, 'fn'],
                            None if level == 'span_level' else pairs[level, 'tn']) for level in LEVELS}


def validate(rows, scores, decoders):
    ids = [r['pair_id'] for r in rows]
    if not rows or len(set(ids)) != len(ids) or any(r.get('split') != 'train' for r in rows):
        raise ValueError('nonempty unique TRAIN-only input, never VAL/held')
    if set(scores) != set(ids) or set(decoders) != set(ids):
        raise ValueError('complete same original rows/scores/frozen decoders required')
    for row in rows:
        pid = row['pair_id']; score = scores[pid]
        # Validation belongs to the unchanged decoder, including an optional
        # already-frozen unit postprocessor. No new configuration is searched.
        native.decode_policy(row['model_output'], score, {'threshold': None, 'decoder': decoders[pid]})
        if not score['coordinates'] or len(score['coordinates']) != len(score['probabilities']):
            raise ValueError('all original finite candidate coordinates and scores required')
        for (a, b), p in zip(score['coordinates'], score['probabilities']):
            if (type(a) is not int or type(b) is not int or not 0 <= a <= b < len(row['model_output'])
                    or type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1):
                raise ValueError('finite unrounded native candidate scores/offsets required')
    return ids


def predict(rows, scores, decoders, threshold):
    return {r['pair_id']: native.decode_policy(r['model_output'], scores[r['pair_id']],
            {'threshold': threshold, 'decoder': decoders[r['pair_id']]}) for r in rows}


def exact_curve(rows, scores, decoders):
    """Evaluate each changed per-pair prefix with the UNMODIFIED evaluator.

    Frozen greedy probability-first NMS/min-length/count has the prefix property
    when ONLY the threshold varies. Tied probabilities enter together. Scores
    of suppressed candidates remain on the exact grid, with unchanged counts.
    """
    ids = validate(rows, scores, decoders)
    base, events = [], {}
    raw = {'pair_id_order': ids, 'count_columns': [list(x) for x in COLUMNS],
           'empty_per_pair': [], 'event_pair_indices': [], 'event_thresholds': [], 'event_deltas': [],
           'curve_thresholds': [], 'curve_totals': []}
    for index, row in enumerate(rows):
        pid = row['pair_id']
        previous = counts(metrics([row], lambda _: [])); base.append(previous)
        full = native.decode_policy(row['model_output'], scores[pid], {'threshold': 0., 'decoder': decoders[pid]})
        plain_prefix = decoders[pid] in native.CONFIGS
        row_thresholds = {s['risk'] for s in full} if plain_prefix else set(scores[pid]['probabilities'])
        for threshold in sorted(row_thresholds, reverse=True):
            prefix = ([s for s in full if s['risk'] >= threshold] if plain_prefix else
                      native.decode_policy(row['model_output'], scores[pid], {'threshold': threshold, 'decoder': decoders[pid]}))
            current = counts(metrics([row], lambda _: prefix))
            delta = [a - b for a, b in zip(current, previous)]
            events.setdefault(threshold, []).append(delta)
            raw['event_pair_indices'].append(index); raw['event_thresholds'].append(threshold); raw['event_deltas'].append(delta)
            previous = current
    totals = [sum(v[i] for v in base) for i in range(len(COLUMNS))]
    raw['empty_per_pair'] = base
    thresholds = [None, *sorted({0., 1., *[p for score in scores.values() for p in score['probabilities']]}, reverse=True)]
    curve = []
    for threshold in thresholds:
        for delta in events.get(threshold, []): totals = [a + b for a, b in zip(totals, delta)]
        point = {'threshold': threshold, 'metrics': measured(totals), 'counts': list(totals)}
        curve.append(point); raw['curve_thresholds'].append(threshold); raw['curve_totals'].append(list(totals))
    return {'schema': 'v7-product-exact-native-threshold-curve-v1', 'curve': curve, 'raw_matrix': raw,
            'input_order_sha256': digest(ids), 'frozen_decoder_by_pair_sha256': digest(decoders),
            'threshold_comparison': 'unrounded_score>=threshold; None=abstain', 'evaluator_unchanged': True,
            'new_encoder_lexical_IDF_or_meta_fits': 0}


def select(curve, level):
    if level not in TARGETS: raise ValueError('token and answer existence objectives are separate')
    eligible = [p for p in curve if p['metrics'][level]['fpr'] <= TARGETS[level]['FPR_at_most']]
    if not eligible: raise ValueError('curve must retain the explicit abstain endpoint')
    def key(p):
        m = p['metrics'][level]
        return m['f1'], -m['fpr'], -m['fp'], float('inf') if p['threshold'] is None else p['threshold']
    return deepcopy(max(eligible, key=key))


def target_met(point, level):
    m = point['metrics'][level]; target = TARGETS[level]
    return (m['tp'] + m['fn'] > 0 and m['fp'] + m['tn'] > 0
            and m['f1'] >= target['F1_at_least'] and m['fpr'] <= target['FPR_at_most'])


def recheck(rows, scores, decoders, point):
    actual = metrics(rows, lambda r: native.decode_policy(r['model_output'], scores[r['pair_id']],
                     {'threshold': point['threshold'], 'decoder': decoders[r['pair_id']]}))
    if counts(actual) != point['counts']: raise ValueError('exact curve point differs from frozen full evaluator')
    return actual


def honest_fold(rows_C, scores_C, rows_T, scores_T, decoder, *, policy_lock=None):
    """Lock each threshold using own-C ONLY; no T label enters selection."""
    if {r['pair_id'] for r in rows_C} & {r['pair_id'] for r in rows_T}:
        raise ValueError('original own-C and own-T must be disjoint')
    C_decoders = {r['pair_id']: deepcopy(decoder) for r in rows_C}
    T_decoders = {r['pair_id']: deepcopy(decoder) for r in rows_T}
    C_curve = exact_curve(rows_C, scores_C, C_decoders)
    selected = {level: select(C_curve['curve'], level) for level in TARGETS}
    locked_sha256 = digest({'thresholds': {level: p['threshold'] for level, p in selected.items()},
                            'C_input_order_sha256': C_curve['input_order_sha256'],
                            'C_score_payload_sha256': digest(scores_C),
                            'frozen_decoder_by_pair_sha256': C_curve['frozen_decoder_by_pair_sha256']})
    if policy_lock is not None:
        # The CI caller durably fsyncs this C-only lock before measuring the
        # NEW policies on T. A lock/write failure must prevent that evaluation.
        policy_lock({'C_only_policy_lock_sha256': locked_sha256,
                     'selected_C_points': deepcopy(selected), 'frozen_decoder': deepcopy(decoder),
                     'T_used_for_threshold_selection': False})
    validate(rows_T, scores_T, T_decoders)
    results, predictions = {}, {}
    for level, chosen in selected.items():
        recheck(rows_C, scores_C, C_decoders, chosen)
        predictions[level] = predict(rows_T, scores_T, T_decoders, chosen['threshold'])
        actual = metrics(rows_T, lambda row: predictions[level][row['pair_id']])
        results[level] = {'C_selected_threshold': chosen['threshold'], 'C_metrics': chosen['metrics'],
                         'T_metrics': actual, 'C_only_policy_lock_sha256': locked_sha256,
                         'T_used_for_threshold_selection': False}
    return {'schema': 'v7-product-honest-C-only-threshold-fold-v1', 'selected': results,
            'C_curve_and_raw_matrix': C_curve, 'T_predictions': predictions,
            'T_decoders': T_decoders, 'T_threshold_selection': False}


def conditional_intervals(rows, predictions, *, control_predictions=None, groups=None, resamples=20000, seed=20261203):
    """Whole-source bootstrap and optional paired differences vs frozen control.

    No model/threshold-selection bootstrap, multiplicity-corrected winner claim
    or independent blind validation. Reuse frozen components/resample helpers.
    """
    import numpy as np
    from spanver.v7_inputs import components
    from tools.bootstrap_v6 import weights, interval
    if not rows or len({r['pair_id'] for r in rows}) != len(rows) or any(r.get('split') != 'train' for r in rows):
        raise ValueError('nonempty unique TRAIN-only bootstrap input required')
    groups = components(rows) if groups is None else groups
    if (any(not g or any(type(i) is not int for i in g) for g in groups)
            or sorted(i for g in groups for i in g) != list(range(len(rows)))):
        raise ValueError('disjoint complete whole-source components required')
    def matrix_for(predicted):
        if set(predicted) != {r['pair_id'] for r in rows}:
            raise ValueError('same full prediction membership required')
        matrix = np.asarray([counts(metrics([r], lambda _: predicted[r['pair_id']])) for r in rows], dtype=np.int64)
        actual = metrics(rows, lambda r: predicted[r['pair_id']])
        if matrix.sum(axis=0).tolist() != counts(actual):
            raise ValueError('bootstrap matrix differs from frozen evaluator')
        return matrix
    matrix = matrix_for(predictions)
    draws = weights(len(groups), resamples, seed)
    def sampled_counts(m):
        return draws @ np.asarray([m[g].sum(axis=0) for g in groups], dtype=np.int64)
    def rates_for(m, start):
        tp, fp, fn, tn = [m[:, start+i] for i in range(4)]
        fden, rden = 2*tp+fp+fn, fp+tn
        f1 = np.divide(2*tp, fden, out=np.zeros_like(tp, dtype=float), where=fden != 0)
        fpr = np.divide(fp, rden, out=np.zeros_like(fp, dtype=float), where=rden != 0)
        return f1, fpr, fden, rden
    sampled = sampled_counts(matrix)
    control = None if control_predictions is None else matrix_for(control_predictions)
    control_sampled = None if control is None else sampled_counts(control)
    report = {}
    for level, start in (('token_level', 3), ('pair_existence', 7)):
        f1, fpr, fden, rden = rates_for(sampled, start)
        report[level] = {'F1_CI95_marginal': interval(f1), 'FPR_CI95_marginal': interval(fpr),
                         'F1_zero_denominator_draws': int((fden == 0).sum()),
                         'FPR_zero_denominator_draws': int((rden == 0).sum())}
        if control_sampled is not None:
            c_f1, c_fpr, _, _ = rates_for(control_sampled, start)
            point, baseline = measured(matrix.sum(axis=0).tolist())[level], measured(control.sum(axis=0).tolist())[level]
            report[level]['paired_delta_vs_frozen_original_policy'] = {
                'F1': point['f1'] - baseline['f1'], 'FPR': point['fpr'] - baseline['fpr'],
                'F1_CI95_marginal': interval(f1-c_f1), 'FPR_CI95_marginal': interval(fpr-c_fpr)}
    result = {'intervals': report, 'conditional_on_models_and_selected_policies': True,
              'not_selection_bootstrap_or_blind_confirmation': True, 'not_simultaneous_or_selection_corrected': True,
              'resamples': resamples, 'seed': seed, 'source_component_count': len(groups),
              'source_components': groups, 'per_pair_count_matrix': matrix, 'resample_weights': draws}
    if control is not None:
        result['control_per_pair_count_matrix'] = control
    return result


def development_profile(rows_T_full5, scores_T_full5, decoders_by_pair):
    """Explicit user-authorized TRAIN-OOF PRODUCT development selection.

    Legitimate threshold objective, NOT blind confirmation, NOT a replacement
    for honest own-C OOF comparison or the separate primary SpanF1 gate.
    """
    data = exact_curve(rows_T_full5, scores_T_full5, decoders_by_pair)
    profiles = {}
    for level in TARGETS:
        chosen = select(data['curve'], level); recheck(rows_T_full5, scores_T_full5, decoders_by_pair, chosen)
        profiles[level] = {'point': chosen, 'target_met_on_observed_population': target_met(chosen, level),
                           'selection_scope': 'explicit_PRODUCT_TRAIN_OOF_development_selection_NOT_blind_confirmation'}
    return {'schema': 'v7-product-TRAIN-OOF-development-profiles-v1', 'curves': data, 'profiles': profiles,
            'changes_primary_wave6_SpanF1_verdict': False, 'VAL_authorized': False, 'held_authorized': False}
