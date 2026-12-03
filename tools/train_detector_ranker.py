"""D1.4 fresh ranker on approved train (+ declared train-derived microclaims).

No existing model, head, checkpoint, semantic oracle or protected data is read.
Val selects the model and EXACT candidate/pair-gate thresholds under tokenFPR <= .35. Boundaries
come from D1.3, with max_spans rechecked on val for the new score distribution.
Runtime inference is the stdlib candidate export, not sklearn predictions.
For exact CI reproduction install requirements-train-lexical.txt and use
PYTHONHASHSEED=0, OPENBLAS_CORETYPE=Haswell and single-thread BLAS/OMP settings.
The BLAS choice affects training only, not the portable stdlib runtime.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import boundaries, fresh_ranker, ranker
from spanver.claims import candidate_spans
from spanver.evaluate import iou, PROTOCOL_VERSION, FORMULAS
from spanver.local_ranker import predict_trees
from tools.detector_augmentation import generate
from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.sweep_detector import sweep_gated, compact, objective, svg
from tools.training_registry import load_registry

SEED = 0
MODEL_GRID = (
    {'max_iter': 100, 'max_leaf_nodes': 15, 'learning_rate': .08, 'l2_regularization': 5.0, 'min_samples_leaf': 25},
    {'max_iter': 140, 'max_leaf_nodes': 31, 'learning_rate': .08, 'l2_regularization': 5.0, 'min_samples_leaf': 25},
    {'kind': 'linear', 'C': 1.0, 'max_iter': 2000},
)
MAX_SPANS_GRID = (1, 2, 3, 5)


def serialized(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def digest(value):
    return hashlib.sha256(serialized(value)).hexdigest()


def train_rows(pairs):
    vectors, labels, weights, groups = [], [], [], []
    details = Counter()
    for pair in pairs:
        answer, document = pair.get('model_output') or '', pair.get('document_text') or ''
        context = fresh_ranker.Context(answer, document)
        pool = candidate_spans(answer)
        synthetic = pair.get('source_dataset') == 'approved-train-derived-microclaims'
        pair_weight = (.35 if synthetic else 1.0) / math.sqrt(max(1, len(pool)))
        groups.append((pair, len(vectors), [(start, end) for start, end, _ in pool]))
        for start, end, fragment in pool:
            vector, _support = context.vector(fragment, start, end)
            positive = any(iou(start, end, item['start'], item['end']) >= .5 for item in pair.get('spans') or [])
            vectors.append(vector)
            labels.append(int(positive))
            weights.append(pair_weight * (4.0 if positive else 1.0))
            details['synthetic_rows' if synthetic else 'frozen_rows'] += 1
            details['positive_rows' if positive else 'negative_rows'] += 1
    return vectors, labels, weights, dict(details), groups


def params_of(scale, model):
    return {'w': [float(value) for value in model.coef_[0]], 'b': float(model.intercept_[0]),
            'mu': [float(value) for value in scale.mean_], 'sd': [float(value) for value in scale.scale_]}


def fit_pair_matrix(X, y, weights):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    scale = StandardScaler().fit(X)
    model = LogisticRegression(C=1.0, max_iter=2000, random_state=SEED, solver='lbfgs').fit(scale.transform(X), y, sample_weight=weights)
    return params_of(scale, model)


def fit_pair(fitted, X, groups):
    import numpy as np
    probabilities = fitted.predict_proba(X)[:, 1]
    vectors, labels, weights = [], [], []
    for pair, offset, coordinates in groups:
        rows = [{'start': start, 'end': end, 'risk': float(probabilities[offset+i]), 'vector': X[offset+i]}
                for i, (start, end) in enumerate(coordinates)]
        vectors.append(fresh_ranker.pair_features(rows, pair['model_output'], pair['document_text']))
        labels.append(int(bool(pair.get('spans'))))
        weights.append(.1 if pair.get('source_dataset') == 'approved-train-derived-microclaims' else 1.0)
    xp, yp, wp = np.asarray(vectors, dtype=float), np.asarray(labels, dtype=int), np.asarray(weights, dtype=float)
    return fit_pair_matrix(xp, yp, wp), (xp, yp, wp)


def fit(vectors, labels, weights, params):
    if params.get('kind') == 'linear':
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        model = make_pipeline(StandardScaler(), LogisticRegression(C=params['C'], max_iter=params['max_iter'], random_state=SEED))
        return model.fit(vectors, labels, logisticregression__sample_weight=weights)
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(**params, random_state=SEED, early_stopping=False).fit(vectors, labels, sample_weight=weights)


def export(model):
    if hasattr(model, 'named_steps'):
        return {'kind': 'linear', 'params': params_of(model.named_steps['standardscaler'], model.named_steps['logisticregression']),
                'n_features': len(fresh_ranker.FEATURE_NAMES)}
    trees = []
    for predictors in model._predictors:
        if len(predictors) != 1:
            raise ValueError('binary one-tree-per-iteration forest required')
        nodes = predictors[0].nodes
        tree = []
        for row in nodes:
            if row['is_leaf']:
                tree.append({'leaf': True, 'v': float(row['value'])})
            else:
                if row['is_categorical']:
                    raise ValueError('categorical split is not part of this feature schema')
                tree.append({'leaf': False, 'f': int(row['feature_idx']), 't': float(row['num_threshold']),
                             'l': int(row['left']), 'r': int(row['right'])})
        trees.append(tree)
    return {'kind': 'hgb', 'baseline': float(model._baseline_prediction[0, 0]), 'n_features': len(fresh_ranker.FEATURE_NAMES), 'trees': trees}


def val_vectors(pairs):
    result = {}
    for pair in pairs:
        answer, doc = pair.get('model_output') or '', pair.get('document_text') or ''
        context = fresh_ranker.Context(answer, doc)
        rows = []
        for start, end, text in candidate_spans(answer):
            vector, support = context.vector(text, start, end)
            compat = [0.0] * 17
            compat[16] = support
            rows.append({'start': start, 'end': end, 'text': text, 'vector': vector, 'features': compat})
        result[pair['pair_id']] = rows
    return result


def score_tables(rows, forest, pair_params, pairs):
    from spanver.local_ranker import logistic
    by_id = {pair['pair_id']: pair for pair in pairs}
    tables = {}
    for pid, values in rows.items():
        scored = [dict(row, risk=fresh_ranker.predict_candidate(forest, row['vector'])) for row in values]
        pair = by_id[pid]
        probability = logistic(fresh_ranker.pair_features(scored, pair['model_output'], pair['document_text']), pair_params, len(fresh_ranker.PAIR_FEATURE_NAMES))
        tables[pid] = {'rows': scored, 'gate_probability': probability, 'gate': .5, 'config': {'max_spans': 1, 'nms_iou': .1}, 'local_mode': False}
    return tables


def run(train, val, data, out, fixed_boundaries):
    import numpy as np
    import scipy
    import sklearn
    from threadpoolctl import threadpool_info

    augmented, augmentation = generate(train)
    vectors, labels, weights, counts, groups = train_rows(train + augmented)
    X, y, sample_weight = np.asarray(vectors, dtype=float), np.asarray(labels, dtype=int), np.asarray(weights, dtype=float)
    if set(y) != {0, 1} or X.shape[1] != len(fresh_ranker.FEATURE_NAMES) or not np.isfinite(X).all():
        raise ValueError('finite feature matrix and both candidate classes required')
    val_rows = val_vectors(val)
    all_curves, grid, best = [], [], None
    boundary_options = {key: fixed_boundaries[key] for key in ('snap_mode', 'merge_gap_tokens', 'min_tokens')}
    postprocess = lambda spans, pair: boundaries.apply(spans, pair['model_output'], **boundary_options)
    for model_index, params in enumerate(MODEL_GRID):
        print('fresh fit', model_index, params, 'shape', X.shape, flush=True)
        fitted = fit(X, y, sample_weight, params)
        forest = export(fitted)
        # Compare the actual runtime export with sklearn on validation vectors;
        # all threshold selection itself uses the exported stdlib probabilities.
        flat = [row['vector'] for rows in val_rows.values() for row in rows]
        sklearn_probs = fitted.predict_proba(np.asarray(flat, dtype=float))[:, 1]
        runtime_probs = np.asarray([fresh_ranker.predict_candidate(forest, row) for row in flat])
        parity_error = float(np.max(np.abs(sklearn_probs-runtime_probs))) if flat else 0.0
        if parity_error > 1e-10:
            raise ValueError('stdlib forest export differs from fitted model')
        pair_params, pair_matrix = fit_pair(fitted, X, groups)
        tables = score_tables(val_rows, forest, pair_params, val)
        for max_spans in MAX_SPANS_GRID:
            full_grid = out / f'threshold-grid-model{model_index}-max{max_spans}.npz'
            chosen, result, curve, grid_details = sweep_gated(val, tables, max_spans=max_spans, nms_iou=.1,
                                                            postprocess=postprocess, full_grid_path=full_grid)
            cell = {'model_index': model_index, 'parameters': params, 'chosen': chosen, 'raw': compact(result),
                    'threshold': chosen['threshold'], 'stdlib_export_max_abs_error': parity_error, 'grid_details': grid_details}
            grid.append(cell)
            for row in curve:
                row.update(model_index=model_index, max_spans=max_spans)
            all_curves.extend(curve)
            if best is None or objective(cell) > best[0]:
                best = (objective(cell), params, forest, chosen, result, model_index, parity_error, pair_params, pair_matrix)
    _key, params, forest, chosen, val_result, model_index, parity_error, pair_params, pair_matrix = best
    # Separate fresh estimator, no init model or warm_start. Repeat only the
    # val-selected hyperparameters; no second tuning against any other split.
    repeat = export(fit(X, y, sample_weight, params))
    if serialized(repeat) != serialized(forest):
        raise ValueError('independent scratch fit did not reproduce exact forest')
    if serialized(fit_pair_matrix(*pair_matrix)) != serialized(pair_params):
        raise ValueError('independent scratch fit did not reproduce exact pair gate')
    decoder = {'protocol_version': PROTOCOL_VERSION, 'selection_split': 'val', 'max_token_fpr': .35,
               'parameters': {**{key: chosen[key] for key in ('score_family', 'gate_policy', 'threshold', 'gate')}, 'mode_policy': 'global'},
               'training_data_sha256': data['training_data_sha256']}
    boundary = {'protocol_version': PROTOCOL_VERSION, 'selection_split': 'val',
                'parameters': dict(boundary_options, max_spans=chosen['max_spans']),
                'decoder_sha256': digest(decoder), 'training_data_sha256': data['training_data_sha256']}
    payload = {'schema': fresh_ranker.SCHEMA, 'features': list(fresh_ranker.FEATURE_NAMES), 'candidate': forest,
               'pair': pair_params, 'pair_features': list(fresh_ranker.PAIR_FEATURE_NAMES),
               'config': {'threshold': chosen['threshold'], 'gate': chosen['gate'], 'max_spans': chosen['max_spans'], 'nms_iou': .1},
               'training': {'initialization': 'fresh ' + ('StandardScaler+LogisticRegression' if params.get('kind') == 'linear' else 'HistGradientBoostingClassifier') + '; no existing weights loaded',
                            'data_version': data['data_version'], 'training_data_sha256': data['training_data_sha256'],
                            'augmentation_sha256': augmentation['sha256'], 'seed': SEED, 'parameters': params}}
    write_json(out / 'ranker_weights.json', payload)
    write_json(out / 'decoder_config.json', decoder)
    write_json(out / 'boundary_config.json', boundary)
    write_json(out / 'threshold-curve.json', {'provenance': provenance(), 'formulas': FORMULAS, 'rows': all_curves})
    plot_rows = [row for row in all_curves if row['model_index'] == model_index and row['max_spans'] == chosen['max_spans']]
    (out / 'threshold-curve.svg').write_text(svg(plot_rows, chosen), encoding='utf-8')
    return {'fit_complete': True, 'initialization': payload['training']['initialization'], 'seed': SEED,
            'train_pairs': len(train), 'val_pairs': len(val), 'augmentation': augmentation, 'candidate_rows': len(labels),
            'row_counts': counts, 'feature_count': X.shape[1], 'features': list(fresh_ranker.FEATURE_NAMES),
            'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__, 'scikit_learn': sklearn.__version__},
            'numerical_environment': {'python_hash_seed': os.environ.get('PYTHONHASHSEED'),
                                      'openblas_coretype': os.environ.get('OPENBLAS_CORETYPE'),
                                      'thread_pools': [{key: pool.get(key) for key in ('internal_api', 'architecture', 'num_threads', 'version')}
                                                       for pool in threadpool_info()]},
            'config': chosen, 'boundary_options': boundary_options, 'model_parameters': params,
            'independent_repeat_exact_match': True, 'stdlib_export_max_abs_error': parity_error,
            'val': val_result, 'grid': grid, 'threshold_curve_points': len(all_curves),
            'full_joint_grid_points': sum(cell['grid_details']['total_points'] for cell in grid),
            'pair_model': 'fresh StandardScaler + LogisticRegression(C=1, max_iter=2000); synthetic pair sample weight .1',
            'pair_feature_count': len(fresh_ranker.PAIR_FEATURE_NAMES),
            'curve_file': 'threshold-curve.json', 'curve_sha256': sha256(out / 'threshold-curve.json'),
            'weights_sha256': sha256(out / 'ranker_weights.json'), 'decoder_sha256': sha256(out / 'decoder_config.json'),
            'boundary_sha256': sha256(out / 'boundary_config.json'),
            'selection': {'split': 'val', 'objective': 'max span F1, token F1, pair F1, lower token/pair FPR, higher threshold; grid order breaks exact ties',
                          'constraint': 'token_level.fpr <= .35', 'full_exact_score_breakpoints': True, 'semantic_used': False, 'held_used': False}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default=None)
    parser.add_argument('--boundaries', default='spanver/boundary_config.json')
    parser.add_argument('--out', default='out/detector-training')
    parser.add_argument('--verify-bundled', help='Compare the fresh fit to the committed ranker and its sibling decoder/boundary config files')
    args = parser.parse_args(argv)
    out = Path(args.out)
    report = {'provenance': provenance(), 'scope': 'Fresh lexical D1 candidate only; promotion is a separate PR file change. No accepted model head/calibration or held inference',
              'runtime_promoted': False, 'protocol_version': PROTOCOL_VERSION, 'fit_complete': False, 'all_pass': False}
    try:
        train, val, data = load_registry(args.registry, with_provenance=True)
        report.update(data)
        report['source_sha256'] = source_manifest()
        boundary = json.loads(Path(args.boundaries).read_text(encoding='utf-8'))['parameters']
        report.update(run(train, val, data, out, boundary))
        verified = None
        if args.verify_bundled:
            directory = Path(args.verify_bundled).parent
            verified = all((out / generated).read_bytes() == (directory / bundled).read_bytes() for generated, bundled in
                           (('ranker_weights.json', Path(args.verify_bundled).name), ('decoder_config.json', 'decoder_config.json'), ('boundary_config.json', 'boundary_config.json')))
        report['bundled_runtime_reproduced'] = verified
        report['all_pass'] = report['fit_complete'] and verified is not False
    except (OSError, ValueError, KeyError, ImportError) as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
    write_json(out / 'detector-training.json', report)
    print(json.dumps({key: report[key] for key in ('fit_complete', 'all_pass', 'weights_sha256', 'config', 'independent_repeat_exact_match', 'bundled_runtime_reproduced', 'error') if key in report}, ensure_ascii=False, indent=2))
    return 0 if report['all_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
