# SPDX-License-Identifier: MIT
"""Wave5 native-candidate fusion of the HISTORICAL SYSTEM, DL and lexical.

stack_gbm here means winner+silver+baseline -> the historical 80-tree stack,
including the original frozen five-channel statistics, lexical/head/gates and
precision filter. It is NOT the new stronger GBM meta algorithm's name.
Every input record has its OWN A exclusions; full551 old OOF is never a feature.
"""
import math
from spanver import v7_candidate_stacking as native
from spanver.v7_inputs import digest

PARAMETERS = {'max_iter': 240, 'max_leaf_nodes': 15, 'min_samples_leaf': 10,
              'l2_regularization': .5, 'learning_rate': .05, 'early_stopping': False, 'random_state': 20261203}
VARIANTS = {
    'gbm-small': {'views': ['small'], 'system': True, 'lever': 1},
    'base': {'views': ['base'], 'system': False, 'lever': 2},
    'gbm-small-base': {'views': ['small', 'base'], 'system': True, 'lever': '1+2'},
    'gold-augmentation': {'views': ['aug'], 'system': False, 'lever': 3},
    'gold-repeat-control': {'views': ['repeat'], 'system': False, 'lever': '3-matched-no-paraphrase-control'},
    'start-end': {'views': ['boundary'], 'system': False, 'lever': 4},
}
# Conditional next wave: new meta fits ONLY, never repeat completed encoders.
MIXED_VARIANTS = {
    'mixed-gbm-small-base-boundary': {'views': ['small', 'base', 'boundary'], 'system': True, 'lever': '1+2+4'},
    'mixed-gbm-base-boundary': {'views': ['base', 'boundary'], 'system': True, 'lever': '1+2+4-without-small'},
}
ALL_VARIANTS = dict(VARIANTS, **MIXED_VARIANTS)
BOUNDARY_FEATURES = ('start_at_left', 'end_at_right', 'start_mean', 'start_max', 'end_mean', 'end_max', 'endpoint_geomean')
SYSTEM_FEATURES = ('historical_system_risk', 'historical_system_logit', 'historical_system_gate', 'historical_candidate_survived_filter')


def feature_names(variant):
    spec = ALL_VARIANTS[variant]
    return (list(native.BASE_FEATURES)
            + [view + '__' + name for view in spec['views'] for name in (BOUNDARY_FEATURES if view == 'boundary' else native.DL_FEATURES)]
            + (list(SYSTEM_FEATURES) if spec['system'] else []))


def endpoint_features(row, score, coordinates):
    import numpy as np
    offsets = score['offsets']; start, end = (np.asarray(score[k], dtype=float) for k in ('start_probabilities', 'end_probabilities'))
    # Frozen offset/coverage validator, without inventing membership labels.
    from spanver.v7_token_labels import probability_spans
    probability_spans(row['model_output'], offsets, [1] * len(offsets), [1] * len(offsets), start.tolist(), threshold=.5)
    if end.shape != start.shape or not np.isfinite(end).all() or ((end < 0) | (end > 1)).any():
        raise ValueError('aligned finite separate start/end probabilities required')
    vectors = []
    for a, b in coordinates:
        ix = [i for i, (left, right) in enumerate(offsets) if left <= b and right > a]
        if not ix: raise ValueError('native candidate without original endpoint coverage')
        ps, pe = float(start[ix[0]]), float(end[ix[-1]])
        vectors.append([ps, pe, float(start[ix].mean()), float(start[ix].max()),
                        float(end[ix].mean()), float(end[ix].max()), math.sqrt(ps * pe)])
    return np.asarray(vectors, dtype=float)


def features(row, encoders, lexical, system, variant):
    import numpy as np
    spec = ALL_VARIANTS[variant]
    if set(encoders) != set(spec['views']): raise ValueError('exact preregistered DL views required')
    parts = [native.candidate_features(row, None, lexical, include_DL=False)]
    for view in spec['views']:
        if view == 'boundary': parts.append(endpoint_features(row, encoders[view], lexical['coordinates']))
        else: parts.append(native.candidate_features(row, encoders[view], lexical, include_DL=True)[:, len(native.BASE_FEATURES):])
    if spec['system']:
        if (system is None or system['coordinates'] != lexical['coordinates']
                or len(system['probabilities']) != len(lexical['coordinates'])
                or len(system['present']) != len(lexical['coordinates'])):
            raise ValueError('full historical-system emissions aligned to ORIGINAL candidates required')
        gate = system['gate_probability']; values = []
        if not math.isfinite(gate) or not 0 <= gate <= 1: raise ValueError('finite historical system gate')
        for risk, present in zip(system['probabilities'], system['present']):
            if not math.isfinite(risk) or not 0 <= risk <= 1 or type(present) is not bool:
                raise ValueError('finite full-system probabilities and explicit filter membership required')
            p = min(1 - 1e-5, max(1e-5, risk))
            values.append([risk, math.log(p) - math.log1p(-p), gate, float(present)])
        parts.append(np.asarray(values))
    elif system is not None: raise ValueError('system emissions forbidden in isolated no-system arm')
    result = np.concatenate(parts, axis=1)
    if result.shape[1] != len(feature_names(variant)) or not np.isfinite(result).all():
        raise ValueError('finite registered wave5 feature matrix required')
    return result


def indexed_records(records, *, system=False):
    index = {}
    for record in records:
        node = record['node']; expected = set(node['predict_ids'])
        if (set(node['fit_gold_ids']) & expected or not expected <= set(node['excluded_gold_ids'])
                or not set(node['fit_gold_ids']).isdisjoint(node['excluded_gold_ids'])):
            raise ValueError('every predicted ancestor must be excluded from its own system/encoder fit')
        if system:
            if (record['system_fit_gold_ids'] != node['fit_gold_ids'] or set(record['system_scores']) != expected
                    or not record['further_crossfit_complete'] or not record['all_component_ancestor_exclusions_checked']):
                raise ValueError('entire historical base-to-meta system own-A exclusion required')
        else:
            if (record['fit_gold_ids'] != {k: node['fit_gold_ids'] for k in ('encoder', 'lexical', 'idf')}
                    or record['shared_pretrain_gold_labels_used'] or set(record['native_lexical']) != expected
                    or set(record['scores']['encoder']) != expected):
                raise ValueError('actual encoder, lexical and IDF exclusions must match, no pooled OOF substitute')
        for pid in expected:
            if pid in index: raise ValueError('an A row may be emitted exactly once per view')
            index[pid] = record
    return index


def fit_meta(rows_A, view_records, system_records, variant):
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from spanver.evaluate import iou
    from spanver.exact_forests import compile_forest
    from tools.train_detector_ranker import export
    spec = ALL_VARIANTS[variant]; expected = {r['pair_id'] for r in rows_A}
    if (not rows_A or len(expected) != len(rows_A) or any(r.get('split') != 'train' for r in rows_A)
            or set(view_records) != set(spec['views'])): raise ValueError('complete unique TRAIN A and fixed views required')
    indexed = {v: indexed_records(records) for v, records in view_records.items()}
    systems = indexed_records(system_records, system=True) if spec['system'] else None
    if any(set(index) != expected for index in indexed.values()) or systems is not None and set(systems) != expected:
        raise ValueError('complete A-inner-OOF, not C/T or fit-A emissions')
    lexical_view = spec['views'][0]; xs, ys, ws, coordinates, offsets = [], [], [], [], [0]
    for row in rows_A:
        pid = row['pair_id']; records = {v: index[pid] for v, index in indexed.items()}
        nodes = [record['node'] for record in records.values()] + ([systems[pid]['node']] if systems else [])
        if any(node != nodes[0] for node in nodes): raise ValueError('all systems/views must share EXACT own-A nodes')
        lexical = records[lexical_view]['native_lexical'][pid]
        x = features(row, {v: r['scores']['encoder'][pid] for v, r in records.items()}, lexical,
                     systems[pid]['system_scores'][pid] if systems else None, variant)
        y = np.asarray([int(max((iou(a, b, s['start'], s['end']) for s in row['spans']), default=0.) >= .5)
                        for a, b in lexical['coordinates']], dtype=np.int32)
        w = np.where(y == 1, 4., 1.); w /= w.sum()
        xs.append(x); ys.append(y); ws.append(w); coordinates.extend(lexical['coordinates']); offsets.append(offsets[-1] + len(y))
    x, y, w = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws)
    if set(np.unique(y)) != {0, 1}: raise ValueError('both A-local candidate classes required')
    fitted = HistGradientBoostingClassifier(**PARAMETERS).fit(x, y, sample_weight=w)
    forest = export(fitted); forest['n_features'] = x.shape[1]; predict = compile_forest(forest)
    if np.max(np.abs(fitted.predict_proba(x)[:, 1] - np.asarray([predict(v) for v in x]))) > 1e-10:
        raise ValueError('actual fitted/exported wave5 meta parity failed')
    head = {'schema': 'v7-wave5-system-fusion-v1', 'variant': variant, 'specification': spec,
            'features': feature_names(variant), 'parameters': dict(PARAMETERS), 'forest': forest,
            'iterations_completed': int(fitted.n_iter_), 'fit_A_pairs': len(rows_A), 'fit_candidates': len(y),
            'positive_candidates': int(y.sum()), 'meta_fit_pair_order_sha256': digest([r['pair_id'] for r in rows_A]),
            'meta_fitted_on_A_inner_OOF_only': True, 'C_or_T_used_for_fit': False,
            'historical_full_system_emission_included': spec['system'],
            'human_augmentation_review_complete': False if 'aug' in spec['views'] else None}
    return head, {'vectors': x, 'labels': y, 'weights': w, 'coordinates': np.asarray(coordinates, dtype=np.int32),
                  'pair_offsets': np.asarray(offsets, dtype=np.int64)}


def apply_meta(rows, encoders, lexical, systems, head):
    from spanver.exact_forests import compile_forest
    variant = head['variant']; spec = ALL_VARIANTS[variant]; ids = {r['pair_id'] for r in rows}
    if (head['schema'] != 'v7-wave5-system-fusion-v1' or head['features'] != feature_names(variant)
            or head['parameters'] != PARAMETERS or head['specification'] != spec
            or set(encoders) != set(spec['views']) or set(lexical) != ids
            or any(set(values) != ids for values in encoders.values())
            or spec['system'] and (systems is None or set(systems) != ids)):
        raise ValueError('frozen head and complete aligned excluded C/T emissions required')
    predict = compile_forest(head['forest'])
    return {r['pair_id']: {'coordinates': lexical[r['pair_id']]['coordinates'], 'probabilities': [predict(x) for x in
                features(r, {v: p[r['pair_id']] for v, p in encoders.items()}, lexical[r['pair_id']],
                         systems[r['pair_id']] if systems is not None else None, variant)]} for r in rows}
