# SPDX-License-Identifier: MIT
"""Wave4 low-branch lever: excluded native-candidate DL view fusion.

Only saved A-inner-OOF encoder evidence is fitted. Lexical/IDF and candidate
geometry come from the frozen TV0 base, once, not duplicated per view. C/T
never enter fitting. No encoder architecture/weights or evaluator changes.
"""
from spanver import v7_candidate_stacking as single
from spanver.v7_inputs import digest

SCHEMA = 'v7-A-inner-OOF-multiview-native-meta-v1'
VIEWS = {
    'fusion2': ('gold-e6-tv0', 'gold-e6'),
    'fusion4': ('gold-e6-tv0', 'gold-e6', 'gold-e8', 'gold-e10'),
}
# Same head capacity as the measured wave3 winner; the new lever is VIEWS,
# not simultaneous extra tree capacity or a new encoder/pretraining schedule.
PARAMETERS = {'max_iter': 240, 'max_leaf_nodes': 15, 'min_samples_leaf': 10,
              'l2_regularization': .5, 'learning_rate': .05,
              'early_stopping': False, 'random_state': 20261203}
CROSS_FEATURES = ('DL_mean_range', 'DL_mean_std', 'DL_mean_majority_ge_half', 'DL_max_range')


def feature_names(variant):
    return list(single.BASE_FEATURES) + [view + ':' + name for view in VIEWS[variant] for name in single.DL_FEATURES] + list(CROSS_FEATURES)


def candidate_features(row, encoders, lexical, variant):
    import numpy as np
    views = VIEWS[variant]
    if set(encoders) != set(views):
        raise ValueError('exact preregistered encoder view set required')
    complete = [single.candidate_features(row, encoders[view], lexical, include_DL=True) for view in views]
    # Accepted single-view features already check original offsets/candidate
    # geometry. No annotation boundaries, predicted labels or T statistics.
    dl = [x[:, len(single.BASE_FEATURES):] for x in complete]
    means = np.stack([x[:, 0] for x in dl], axis=1)
    maxima = np.stack([x[:, 1] for x in dl], axis=1)
    cross = np.stack((np.ptp(means, axis=1), means.std(axis=1),
                      (means >= .5).mean(axis=1), np.ptp(maxima, axis=1)), axis=1)
    return np.concatenate([complete[0][:, :len(single.BASE_FEATURES)], *dl, cross], axis=1)


def fit_meta(rows_A, records_by_view, variant):
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from spanver.evaluate import iou
    from spanver.exact_forests import compile_forest
    from tools.train_detector_ranker import export
    views = VIEWS[variant]
    if not rows_A or any(r.get('split') != 'train' for r in rows_A) or set(records_by_view) != set(views):
        raise ValueError('only complete A-inner-OOF TRAIN and exact frozen views may fit meta')
    expected = {r['pair_id'] for r in rows_A}; maps = {}
    for view in views:
        own = {}
        for record in records_by_view[view]:
            node = record['node']; targets = set(node['predict_ids'])
            if (record['fit_gold_ids'] != {b: node['fit_gold_ids'] for b in ('encoder', 'lexical', 'idf')}
                    or set(node['fit_gold_ids']) & targets or record['shared_pretrain_gold_labels_used']
                    or set(record['scores']['encoder']) != targets or set(record['native_lexical']) != targets):
                raise ValueError('each saved encoder/lexical/IDF view must exclude its own targets')
            if set(own) & targets:
                raise ValueError('duplicate A-inner emissions are not OOF')
            own.update({pid: record for pid in targets})
        if set(own) != expected or len(expected) != len(rows_A):
            raise ValueError('complete same A only, not pooled outer or C/T rows')
        maps[view] = own
    xs, ys, ws, coordinates, offsets = [], [], [], [], [0]
    for row in rows_A:
        pid = row['pair_id']
        native = maps[views[0]][pid]['native_lexical'][pid]
        encoders = {view: maps[view][pid]['scores']['encoder'][pid] for view in views}
        x = candidate_features(row, encoders, native, variant)
        y = np.asarray([int(max((iou(a, b, s['start'], s['end']) for s in row['spans']), default=0.) >= .5)
                        for a, b in native['coordinates']], dtype=np.int32)
        w = np.where(y == 1, 4., 1.); w = w / w.sum()
        xs.append(x); ys.append(y); ws.append(w)
        coordinates.extend(native['coordinates']); offsets.append(offsets[-1] + len(y))
    x, y, w = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws)
    if set(np.unique(y)) != {0, 1}:
        raise ValueError('both A-local candidate classes required')
    model = HistGradientBoostingClassifier(**PARAMETERS).fit(x, y, sample_weight=w)
    forest = export(model); forest['n_features'] = x.shape[1]; predict = compile_forest(forest)
    if np.max(np.abs(model.predict_proba(x)[:, 1] - np.asarray([predict(v) for v in x]))) > 1e-10:
        raise ValueError('portable fusion head differs from the fitted estimator')
    head = {'schema': SCHEMA, 'variant': variant, 'views': list(views), 'features': feature_names(variant),
            'parameters': dict(PARAMETERS), 'forest': forest, 'fit_A_pairs': len(rows_A),
            'fit_candidates': len(y), 'positive_candidates': int(y.sum()), 'iterations_completed': int(model.n_iter_),
            'pair_normalized_total_weight': float(w.sum()), 'A_pair_order_sha256': digest([r['pair_id'] for r in rows_A]),
            'meta_fitted_on_A_inner_OOF_only': True, 'C_or_T_used_for_fit': False,
            'new_encoder_fits': 0, 'new_lexical_or_IDF_fits': 0}
    return head, {'vectors': x, 'labels': y, 'weights': w, 'pair_offsets': np.asarray(offsets, dtype=np.int64),
                  'coordinates': np.asarray(coordinates, dtype=np.int32)}


def apply_meta(rows, encoders_by_view, lexical, head):
    from spanver.exact_forests import compile_forest
    variant = head['variant']; expected = {r['pair_id'] for r in rows}
    if (head['schema'] != SCHEMA or head['views'] != list(VIEWS[variant]) or head['features'] != feature_names(variant)
            or head['parameters'] != PARAMETERS or set(encoders_by_view) != set(VIEWS[variant])
            or set(lexical) != expected or any(set(scores) != expected for scores in encoders_by_view.values())):
        raise ValueError('frozen complete matched multiview head and emissions required')
    predict = compile_forest(head['forest'])
    return {row['pair_id']: {'coordinates': lexical[row['pair_id']]['coordinates'], 'probabilities': [float(predict(x)) for x in
        candidate_features(row, {view: encoders_by_view[view][row['pair_id']] for view in VIEWS[variant]}, lexical[row['pair_id']], variant)]}
        for row in rows}
