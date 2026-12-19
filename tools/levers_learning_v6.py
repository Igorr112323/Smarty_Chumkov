"""Mechanical building blocks for separately registered CI-only V6 experiments.

No corpus is opened on import. Authored-fixture unit tests may exercise pure
helpers. Actual fitting/quality orchestration is in run_levers_v6 (manual CI).
"""
from collections import Counter
import copy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

from spanver import ensemble, fresh_ranker, lexical_v6, multispan, precision
from spanver.claims import candidate_spans
from spanver.evaluate import iou, match_spans, metrics
from spanver.exact_forests import compile_forest
from spanver.local_ranker import logistic
from tools.data_quality import document_keys
from tools.protocol_common import sha256, write_json
from tools.train_detector_ranker import export, fit as fit_candidate, fit_pair_matrix
from tools.train_model_head import canonical, fit as fit_head


@dataclass
class Pool:
    pairs: list
    offsets: list
    base: object
    extra: object
    coords: object
    quality: object
    labels: object
    weights: object
    support: object


def weak_targets(pair, coordinates):
    """Classification anchors only. Tiny fact units are NEVER IoU gold.

    Positive claims supervise only whole-answer candidates or substantive
    clauses containing supplied claim anchors. Other candidates stay UNKNOWN,
    not negative. Explicit label0 supervises negative candidates. No empty
    ``spans`` field is interpreted as clean here.
    """
    from spanver.module import tokens
    if (pair.get('supervision_role') != 'weak_candidate_classification_only_NOT_boundary_gold'
            or pair.get('boundary_gold_available') is not False or pair.get('split') != 'train'
            or type(pair.get('weak_pair_label')) is not int or pair['weak_pair_label'] not in (0, 1)):
        raise ValueError('explicit registered RuFacts TRAIN weak classification required')
    if pair['weak_pair_label'] == 0:
        return [0] * len(coordinates)
    answer = pair['model_output']
    result = []
    for start, end in coordinates:
        whole = start == 0 and end == len(answer) - 1
        containing = len(tokens(answer[start:end + 1])) >= 4 and any(
            start <= unit['start'] <= unit['end'] <= end for unit in pair['weak_fact_units'])
        result.append(1 if whole or containing else -1)
    return result


def target_arrays(pairs, offsets, coordinates):
    import numpy as np
    y, q, w = [], [], []
    for pair, (left, right) in zip(pairs, offsets):
        coords = coordinates[left:right]
        weak = pair.get('supervision_role') == 'weak_candidate_classification_only_NOT_boundary_gold'
        qualities = ([float(t) for t in weak_targets(pair, coords)] if weak else
                     [max((iou(int(start), int(end), g['start'], g['end']) for g in pair['spans']), default=0.)
                      for start, end in coords])
        labels = [int(v >= .5) if v >= 0. else -1 for v in qualities]
        synthetic = pair.get('source_dataset') in {'approved-train-derived-microclaims', 'v6_front_authored_synthetic_6000'}
        factor = .35 if synthetic else 1.
        y.extend(labels)
        q.extend(qualities)
        w.extend((factor / math.sqrt(max(1, right - left)) * (4. if t == 1 else 1.) if t >= 0 else 0.) for t in labels)
    return np.asarray(y, dtype=np.int32), np.asarray(q, dtype=float), np.asarray(w, dtype=float)


def build_pool(pairs, idf, *, cached=None, extended=True):
    """Pure extraction. Learned baseline risks/token scores are never features."""
    import numpy as np
    bases, extra, offsets, coordinates, support = [], [], [], [], []
    for n, pair in enumerate(pairs):
        answer, document = pair['model_output'], pair['document_text']
        source = cached.get(pair['pair_id']) if cached else None
        pure = fresh_ranker.Context(answer, document) if source is None else None
        context = lexical_v6.Context(answer, document, idf) if extended else None
        expected = [(start, end) for start, end, _ in candidate_spans(answer)]
        if source is not None and expected != [(r['start'], r['end']) for r in source['rows']]:
            raise ValueError('cached candidate membership/order differs from current generator')
        left = len(bases)
        for index, (start, end) in enumerate(expected):
            text = answer[start:end + 1]
            if source is None:
                base, supported = pure.vector(text, start, end)
            else:
                row = source['rows'][index]
                base, supported = row['vector'], row['features'][16]
                if len(base) != len(fresh_ranker.FEATURE_NAMES):
                    raise ValueError('baseline feature schema differs')
            bases.append(base)
            extra.append(context.vector(text, start, end) if context is not None else [])
            coordinates.append((start, end))
            support.append(supported)
        offsets.append((left, len(bases)))
        if n and n % 500 == 0:
            print('lexical extraction', n, '/', len(pairs), flush=True)
    coordinates = np.asarray(coordinates, dtype=np.int32).reshape((-1, 2))
    y, q, w = target_arrays(pairs, offsets, coordinates)
    return Pool(pairs, offsets, np.asarray(bases, dtype=float).reshape((-1, len(fresh_ranker.FEATURE_NAMES))),
                np.asarray(extra, dtype=float).reshape((len(extra), len(lexical_v6.FEATURE_NAMES) if extended else 0)),
                coordinates, q, y, w, np.asarray(support, dtype=float))


def relabel(pool, pairs):
    if [(p['pair_id'], p['document_text'], p['model_output']) for p in pool.pairs] != [
            (p['pair_id'], p['document_text'], p['model_output']) for p in pairs]:
        raise ValueError('relabel may not alter candidate inputs or membership')
    y, q, w = target_arrays(pairs, pool.offsets, pool.coords)
    return Pool(pairs, pool.offsets, pool.base, pool.extra, pool.coords, q, y, w, pool.support)


def take(pool, indices):
    import numpy as np
    pairs, offsets, positions = [], [], []
    for i in indices:
        left, right = pool.offsets[i]
        offsets.append((len(positions), len(positions) + right - left))
        positions.extend(range(left, right))
        pairs.append(pool.pairs[i])
    pos = np.asarray(positions, dtype=np.int32)
    return Pool(pairs, offsets, pool.base[pos], pool.extra[pos], pool.coords[pos],
                pool.quality[pos], pool.labels[pos], pool.weights[pos], pool.support[pos])


def vectors(pool, families):
    import numpy as np
    cols = lexical_v6.columns(families)
    if cols and pool.extra.shape[1] != len(lexical_v6.FEATURE_NAMES):
        raise ValueError('new lexical features were not extracted for this pool')
    return np.concatenate((pool.base, pool.extra[:, cols]), axis=1) if cols else pool.base


def candidate_matrix(pools, families, *, mining=None, weak_weight=0.):
    import numpy as np
    xs, ys, qs, ws, ids, coords = [], [], [], [], [], []
    effective = Counter()
    for pool in pools:
        if any(p.get('split') != 'train' for p in pool.pairs):
            raise ValueError('VAL/held cannot enter a candidate training matrix')
        w = pool.weights.copy()
        for pair, (left, right) in zip(pool.pairs, pool.offsets):
            source = pair.get('source_dataset', 'approved_parent')
            if pair.get('supervision_role') == 'weak_candidate_classification_only_NOT_boundary_gold':
                if not .1 <= weak_weight <= .3:
                    raise ValueError('registered RuFacts weak weight must lie in .1-.3')
                w[left:right] *= weak_weight
            for j in range(left, right):
                if mining and (pair['pair_id'], int(pool.coords[j, 0]), int(pool.coords[j, 1])) in mining:
                    if pool.labels[j] != mining[(pair['pair_id'], int(pool.coords[j, 0]), int(pool.coords[j, 1]))]['target']:
                        raise ValueError('OOF mined target differs from unchanged TRAIN gold')
                    w[j] *= 2.
            effective[source] += float(w[left:right].sum())
            ids.extend([pair['pair_id']] * (right - left))
        xs.append(vectors(pool, families))
        ys.append(pool.labels)
        qs.append(pool.quality)
        ws.append(w)
        coords.append(pool.coords)
    matrix = {'vectors': np.concatenate(xs), 'labels': np.concatenate(ys),
              'quality': np.concatenate(qs), 'weights': np.concatenate(ws)}
    return matrix, {'candidate_rows': len(matrix['labels']), 'positive_rows': int((matrix['labels'] == 1).sum()),
        'unknown_ignored_rows': int((matrix['labels'] == -1).sum()), 'effective_source_weights': dict(effective),
        'row_pair_ids': ids, 'row_coordinates': np.concatenate(coords)}


def fit_one(kind, matrix, parameters):
    import numpy as np
    x, y, w = (np.asarray(matrix[key]) for key in ('vectors', 'labels', 'weights'))
    if x.ndim != 2 or len(x) != len(y) or len(w) != len(y) or not np.isfinite(x).all() or not np.isfinite(w).all() or (w < 0.).any():
        raise ValueError('finite aligned numerical matrix and nonnegative weights required')
    if not set(np.unique(y[w > 0.])) <= {0, 1} or set(np.unique(y[w > 0.])) != {0, 1}:
        raise ValueError('both explicit training classes required; unknown labels must have zero weight')
    if kind == 'gate':
        return None, fit_pair_matrix(x, y, w)
    if kind == 'head':
        if not np.isfinite(matrix['quality']).all():
            raise ValueError('finite head quality targets required')
        return fit_head(matrix, parameters)
    active = w > 0.
    fitted = fit_candidate(x[active], y[active], w[active], parameters)
    forest = export(fitted)
    forest['n_features'] = x.shape[1]
    return fitted, forest


def gate_matrix(pools, probabilities, *, weak_weight=0.):
    import numpy as np
    x, y, w, cursor = [], [], [], 0
    for pool in pools:
        for pair, (left, right) in zip(pool.pairs, pool.offsets):
            rows = [{'start': int(pool.coords[j, 0]), 'end': int(pool.coords[j, 1]),
                     'risk': float(probabilities[cursor + j]), 'vector': pool.base[j]}
                    for j in range(left, right)]
            x.append(fresh_ranker.pair_features(rows, pair['model_output'], pair['document_text']))
            weak = pair.get('supervision_role') == 'weak_candidate_classification_only_NOT_boundary_gold'
            y.append(pair['weak_pair_label'] if weak else int(bool(pair['spans'])))
            synthetic = pair.get('source_dataset') in {'approved-train-derived-microclaims', 'v6_front_authored_synthetic_6000'}
            w.append(weak_weight if weak else .1 if synthetic else 1.)
        cursor += len(pool.base)
    return {'vectors': np.asarray(x, dtype=float), 'labels': np.asarray(y, dtype=np.int32),
            'weights': np.asarray(w, dtype=float)}


def head_matrix(pool, cached, forest, families, *, mining=None):
    import numpy as np
    predict = compile_forest(forest)
    x = []
    for pair, (left, right) in zip(pool.pairs, pool.offsets):
        source = cached[pair['pair_id']]['rows']
        if len(source) != right - left:
            raise ValueError('cached head rows differ from approved pool')
        for j, row in zip(range(left, right), source):
            if (row['start'], row['end']) != tuple(pool.coords[j]):
                raise ValueError('cached head coordinates differ')
            feature = list(row['head_vector'])
            if len(feature) != len(ensemble.FEATURE_NAMES):
                raise ValueError('five-channel head width changed')
            feature[-1] = predict(vectors_for_row(pool, j, families))
            x.append(feature)
    # New auxiliary data trains the 90% lexical scorer/gate, not an invented
    # five-channel tensor. Head is freshly refit on exact original five-channel
    # TRAIN+400-unit data, refreshed lexical score, corrected targets/mining.
    m, _ = candidate_matrix([pool], (), mining=mining)
    m['vectors'] = np.asarray(x, dtype=float)
    return m


def vectors_for_row(pool, j, families):
    return list(pool.base[j]) + [float(pool.extra[j, i]) for i in lexical_v6.columns(families)]


def score_validation(pool, cached, lexical, gate, head, families):
    import numpy as np
    lexical_predict, head_predict = compile_forest(lexical), compile_forest(head)
    unfiltered, scored = {}, {}
    for pair, (left, right) in zip(pool.pairs, pool.offsets):
        rows = []
        source = cached[pair['pair_id']]
        if len(source['rows']) != right - left:
            raise ValueError('validation cache/candidate rows changed')
        for j, original in zip(range(left, right), source['rows']):
            risk = lexical_predict(vectors_for_row(pool, j, families))
            head_vector = list(original['head_vector'])
            head_vector[-1] = risk
            rows.append(dict(original, risk=risk, head_vector=head_vector))
        gate_probability = logistic(fresh_ranker.pair_features(rows, pair['model_output'], pair['document_text']),
                                    gate, len(fresh_ranker.PAIR_FEATURE_NAMES))
        table = dict(source, rows=rows, gate_probability=gate_probability)
        unfiltered[pair['pair_id']] = table
        score = ensemble.score_table(table, {'model': head}, .1, head_predict)
        score = precision.apply(score, pair['model_output'], pair['document_text'])
        scored[pair['pair_id']] = multispan.with_units(score, pair['model_output'])
    return unfiltered, scored


def predictions(pairs, tables, policy):
    return {p['pair_id']: ensemble.decode(tables[p['pair_id']], policy) for p in pairs}


def fp_coordinates(predicted, gold):
    before, result = 0, set()
    for i, span in enumerate(predicted):
        after, _, _ = match_spans(predicted[:i + 1], gold)
        if after == before:
            result.add((span['start'], span['end']))
        before = after
    return result


def contribution(pairs, before, after):
    recovered, lost, added, removed = [], [], [], []
    for p in pairs:
        pid, gold = p['pair_id'], p['spans']
        _, old, _ = match_spans(before[pid], gold)
        _, new, _ = match_spans(after[pid], gold)
        for index in sorted(new - old):
            recovered.append({'pair_id': pid, 'gold_index': index, 'gold_type': gold[index]['type']})
        for index in sorted(old - new):
            lost.append({'pair_id': pid, 'gold_index': index, 'gold_type': gold[index]['type']})
        prev_fp, next_fp = fp_coordinates(before[pid], gold), fp_coordinates(after[pid], gold)
        added.extend({'pair_id': pid, 'start': s, 'end': e} for s, e in sorted(next_fp - prev_fp))
        removed.extend({'pair_id': pid, 'start': s, 'end': e} for s, e in sorted(prev_fp - next_fp))
    return {'FN_recovered': len(recovered), 'TP_lost': len(lost), 'FP_added': len(added), 'FP_removed': len(removed),
            'recovered': recovered, 'lost': lost, 'added_FP_coordinates': added, 'removed_FP_coordinates': removed}


def assign_folds(train, n=3):
    """Connected raw/normalized/component/ID/known-donor groups, TRAIN only."""
    if any(p.get('split') != 'train' for p in train) or len({p['pair_id'] for p in train}) != len(train):
        raise ValueError('OOF grouping requires unique approved TRAIN only, never VAL')
    parent, owner = list(range(len(train))), {}
    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, p in enumerate(train):
        keys = document_keys(p)
        if p.get('donor_document_sha256'):
            keys.add('raw:' + p['donor_document_sha256'])
        for key in sorted(keys):
            if key in owner:
                parent[find(i)] = find(owner[key])
            else:
                owner[key] = i
    groups = {}
    for i in range(len(train)):
        groups.setdefault(find(i), []).append(i)
    if len(groups) < n:
        raise ValueError('not enough independent known-document/donor components for registered OOF')
    ordered = sorted(groups.values(), key=lambda group: (-len(group), hashlib.sha256(
        '\0'.join(sorted(train[i]['pair_id'] for i in group)).encode()).hexdigest()))
    folds, sizes = {}, [0] * n
    for group in ordered:
        fold = min(range(n), key=lambda f: (sizes[f], f))
        for i in group:
            folds[train[i]['pair_id']] = fold
        sizes[fold] += len(group)
    return folds, {'folds': n, 'known_document_donor_components': len(groups), 'fold_sizes': sizes,
                   'largest_component': len(ordered[0]), 'VAL_examples_consulted': 0,
                   'limit': 'exact/raw/normalized/component/ID and available donor hashes; missing historical fragment lineage is not paraphrase independence'}


def mine_candidates(pair, coords, probabilities, *, cap=3):
    """Fixed .5 OOF rule: negatives are FP-LIKE, positives remain existing gold."""
    if pair.get('split') != 'train':
        raise ValueError('VAL mining is forbidden')
    quality = [max((iou(int(s), int(e), g['start'], g['end']) for g in pair['spans']), default=0.) for s, e in coords]
    negatives = sorted((i for i, q in enumerate(quality) if q < .5 and probabilities[i] >= .5),
                       key=lambda i: (-probabilities[i], int(coords[i][0]), int(coords[i][1])))[:cap]
    missed, unrepresentable, proposals = [], [], set()
    for gi, gold in enumerate(pair['spans']):
        positives = [i for i, (s, e) in enumerate(coords) if iou(int(s), int(e), gold['start'], gold['end']) >= .5]
        if not positives:
            unrepresentable.append(gi)
        elif not any(probabilities[i] >= .5 for i in positives):
            missed.append(gi)
            proposals.add(max(positives, key=lambda i: (iou(int(coords[i][0]), int(coords[i][1]), gold['start'], gold['end']),
                                                        -probabilities[i], -i)))
    positives = sorted(proposals, key=lambda i: (probabilities[i], -quality[i], i))[:cap]
    rows = [{'pair_id': pair['pair_id'], 'start': int(coords[i][0]), 'end': int(coords[i][1]),
             'target': int(quality[i] >= .5), 'OOF_probability': float(probabilities[i]),
             'existing_gold_max_iou': quality[i], 'kind': 'missed_gold_positive' if quality[i] >= .5 else 'FP_like_negative',
             'training_weight_multiplier': 2.} for i in negatives + positives]
    return rows, {'pair_id': pair['pair_id'], 'gold_missed_at_fixed_candidate_cut': missed,
                  'gold_without_candidate_at_IoU_half': unrepresentable}
