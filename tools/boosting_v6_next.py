"""Deterministic raw-threshold logistic trees with real gold-only continuation.

Histogram warm_start is deliberately not used on changed populations: old bin
thresholds must not acquire new meanings. Trees here split raw numeric values.
Gold passes update the bias AND every existing leaf from gold residuals, then
fit new trees on gold ONLY. No pretraining matrix is replayed in those passes.
The exported additive logit forest uses the existing verified stdlib evaluator.
"""
import math


def arrays(matrix):
    import numpy as np
    x, y, w = (np.asarray(matrix[k], dtype=float) for k in ('vectors', 'labels', 'weights'))
    if (x.ndim != 2 or y.ndim != 1 or w.ndim != 1 or not len(x) or len(x) != len(y) or len(w) != len(y)
            or not np.isfinite(x).all() or not np.isfinite(y).all() or not np.isfinite(w).all() or (w < 0).any()):
        raise ValueError('aligned finite raw feature matrix and nonnegative weights required')
    active = w > 0.
    if set(np.unique(y[active])) != {0., 1.}: raise ValueError('both explicit active training classes required')
    # sklearn CART internally consumes float32; freeze that conversion so the
    # portable raw-threshold evaluator gets exactly the same side of a split.
    rounded = x[active].astype(np.float32).astype(float)
    if not np.isfinite(rounded).all(): raise ValueError('feature exceeds explicit float32 CART domain')
    return rounded, y[active], w[active]


def export_tree(tree):
    value = tree.tree_
    rows = []
    for i in range(value.node_count):
        if value.children_left[i] < 0: rows.append({'leaf': True, 'v': float(value.value[i, 0, 0])})
        else: rows.append({'leaf': False, 'f': int(value.feature[i]), 't': float(value.threshold[i]),
                          'l': int(value.children_left[i]), 'r': int(value.children_right[i])})
    return rows


def forest(bias, trees, width):
    return {'kind': 'v6-raw-logistic-newton-trees', 'n_features': width, 'baseline': float(bias), 'link': 'logit',
            'trees': [export_tree(t) for t in trees], 'input_conversion': 'IEEE754_float32_then_float64'}


def fit_sequence(stages, parameters):
    """stages list=(named matrix, new_tree_count, gold_leaf_update boolean).

    No checkpoint selection: return the final stage only. Numerical pure helper
    for authored tests; actual data/roles/source restrictions are enforced by
    the separately preregistered manual-CI runner and SHA-bound raw matrices.
    """
    import numpy as np
    from scipy.special import expit
    from sklearn.tree import DecisionTreeRegressor
    from tools.train_model_head import canonical
    import hashlib
    if (not stages or parameters['l2'] <= 0 or not 0 < parameters['learning_rate'] <= 1
            or not 0 < parameters['leaf_update_rate'] <= 1 or parameters['max_leaf_delta'] <= 0):
        raise ValueError('nonempty explicit sequence and positive registered regularization/rates required')
    trees, trace, width, bias = [], [], None, None
    for step, stage in enumerate(stages):
        name, matrix, n_trees, update_existing = stage
        if type(n_trees) is not int or n_trees < 1 or type(update_existing) is not bool:
            raise ValueError('explicit positive tree count and leaf-update switch required')
        x, y, w = arrays(matrix)
        if width is None:
            width = x.shape[1]
            prior = min(1.-1e-9, max(1e-9, float((w*y).sum()/w.sum())))
            bias = math.log(prior/(1.-prior))
        elif x.shape[1] != width:
            raise ValueError('a curriculum cannot change raw feature meanings/width')
        raw = np.full(len(x), bias)
        for tree in trees: raw += tree.predict(x)
        before = hashlib.sha256(canonical(forest(bias, trees, width))).hexdigest()
        changed_old_leaves = 0
        if update_existing:
            p = expit(raw); g = w*(y-p); h = w*p*(1.-p)
            delta = float(np.clip(g.sum()/(h.sum()+parameters['l2']), -parameters['max_leaf_delta'], parameters['max_leaf_delta']))*parameters['leaf_update_rate']
            bias += delta; raw += delta
            for tree in trees:
                leaf = tree.apply(x); p = expit(raw)
                g = np.bincount(leaf, weights=w*(y-p), minlength=tree.tree_.node_count)
                h = np.bincount(leaf, weights=w*p*(1.-p), minlength=tree.tree_.node_count)
                delta = np.clip(g/(h+parameters['l2']), -parameters['max_leaf_delta'], parameters['max_leaf_delta'])*parameters['leaf_update_rate']
                is_leaf = tree.tree_.children_left < 0
                changed_old_leaves += int(np.count_nonzero(delta[is_leaf]))
                tree.tree_.value[:, 0, 0] += delta
                raw += delta[leaf]
        fine_tuned_existing_sha = hashlib.sha256(canonical(forest(bias, trees, width))).hexdigest()
        for iteration in range(n_trees):
            p = expit(raw); h = np.maximum(p*(1.-p), 1e-9)
            tree = DecisionTreeRegressor(max_depth=parameters['max_depth'], max_leaf_nodes=parameters['max_leaf_nodes'],
                min_samples_leaf=parameters['min_samples_leaf'], random_state=parameters['seed'])
            tree.fit(x, (y-p)/h, sample_weight=w*h)
            leaf = tree.apply(x)
            g = np.bincount(leaf, weights=w*(y-p), minlength=tree.tree_.node_count)
            hs = np.bincount(leaf, weights=w*h, minlength=tree.tree_.node_count)
            delta = np.clip(g/(hs+parameters['l2']), -parameters['max_leaf_delta'], parameters['max_leaf_delta'])*parameters['learning_rate']
            tree.tree_.value[:, 0, 0] = delta
            raw += delta[leaf]; trees.append(tree)
        exported = forest(bias, trees, width)
        trace.append({'stage': name, 'active_rows': len(x), 'active_weight': float(w.sum()), 'new_trees': n_trees,
            'old_trees': len(trees)-n_trees, 'total_trees': len(trees), 'gold_leaf_recalibration': update_existing,
            'old_leaf_values_changed': changed_old_leaves, 'before_model_sha256': before,
            'after_existing_leaf_updates_sha256': fine_tuned_existing_sha,
            'after_model_sha256': hashlib.sha256(canonical(exported)).hexdigest(),
            'training_log_loss': float(np.average(np.logaddexp(0., raw)-y*raw, weights=w)),
            'stage_checkpoint_selected_on_VAL': False})
        from spanver.exact_forests import compile_forest
        expected = expit(raw)
        compiled = compile_forest(exported)
        observed = np.asarray([compiled(row) for row in x])
        error = float(np.max(np.abs(expected-observed)))
        if error > 1e-10: raise ValueError('raw CART / portable forest probability parity failed')
        trace[-1]['stdlib_probability_parity_max_abs'] = error
        print('sequential raw GBT', name, 'rows', len(x), 'trees', len(trees), 'old-leaf-updates', changed_old_leaves, flush=True)
    return exported, trace


def predictor(model):
    """Portable predictor with the CART input rounding explicitly serialized."""
    from spanver.exact_forests import compile_forest
    evaluate = compile_forest(model)
    conversion = model.get('input_conversion')
    if conversion is None: return evaluate
    if conversion != 'IEEE754_float32_then_float64': raise ValueError('unknown forest input conversion')
    import struct
    def predict(vector):
        if len(vector) != model['n_features']: raise ValueError('curriculum feature width differs')
        packed = struct.pack('<' + 'f'*len(vector), *vector)
        values = struct.unpack('<' + 'f'*len(vector), packed)
        return evaluate(values)
    return predict
