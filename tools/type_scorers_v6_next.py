"""Research four-scorer features/routing, from input evidence only, never gold.

No data or models opened on import. Base57 lexical features, named extensions,
logical evidence and unchanged five actual cached transformer channels remain
distinct. Four separate lexical forests AND four separate quality heads use
own projections; baseline and matched common-union ranker are separate arms.
"""
from collections import Counter
import copy
import math

from spanver import ensemble, fresh_ranker, lexical_v6, multispan, precision
from spanver.evaluate import metrics
from spanver.local_ranker import logistic
from tools.levers_learning_v6 import candidate_matrix

FAMILIES = ('number', 'entity', 'unsupported_addition', 'contradiction')
LOGIC_NAMES = ('supported_numbers', 'supported_entities', 'logical_support', 'explicit_contradiction', 'explicit_scope',
    'causal_support', 'causal_inversion', 'operator_difference', 'role_difference', 'aligned_content_recall',
    'log_content_words', 'refusal_only', 'missing_entity_fraction')
FEATURE_NAMES = tuple(fresh_ranker.FEATURE_NAMES) + tuple(lexical_v6.FEATURE_NAMES) + tuple('logic:' + n for n in LOGIC_NAMES)
# A diagnostic semantic grouping, NOT a change to the frozen evaluator's types.
GOLD_TO_GROUP = {'number': 'number', 'temporal': 'number', 'entity': 'entity',
    'unsupported_addition': 'unsupported_addition', 'omission': 'unsupported_addition',
    'contradiction': 'contradiction', 'scope': 'contradiction'}


def route(evidence_family):
    name = 'contradiction' if evidence_family == 'scope' else evidence_family
    if name not in FAMILIES: raise ValueError('unknown decision-time family; no gold-type fallback')
    return name


def columns(family):
    if family == 'common': return list(range(len(FEATURE_NAMES)))
    if family not in FAMILIES: raise ValueError('one explicit scorer family required')
    extra = {
        'number': [n for n in lexical_v6.FEATURE_NAMES if n.startswith('context_compatibility:number')],
        'entity': [n for n in lexical_v6.FEATURE_NAMES if n.startswith(('context_compatibility:entity', 'fuzzy_entities:'))],
        'unsupported_addition': [n for n in lexical_v6.FEATURE_NAMES if n.startswith(('phrase_coverage:', 'idf_overlap:'))],
        'contradiction': [n for n in lexical_v6.FEATURE_NAMES if n.startswith('phrase_coverage:')],
    }[family]
    logic = {
        'number': ('supported_numbers', 'operator_difference', 'aligned_content_recall'),
        'entity': ('supported_entities', 'role_difference', 'missing_entity_fraction', 'aligned_content_recall'),
        'unsupported_addition': ('refusal_only', 'log_content_words', 'aligned_content_recall', 'logical_support'),
        'contradiction': LOGIC_NAMES,
    }[family]
    names = tuple(fresh_ranker.FEATURE_NAMES) + tuple(extra) + tuple('logic:' + n for n in logic)
    return [FEATURE_NAMES.index(n) for n in names]


def evidence_features(e):
    return [float(e['supported_numbers']), float(e['supported_entities']), float(e['logical_support']),
        float(e['explicit_kind'] == 'contradiction'), float(e['explicit_kind'] == 'scope'),
        float(e['causal_support']), float(e['causal_inversion']), float(e['operator_difference']), float(e['role_difference']),
        float(e['aligned_content_recall']), math.log1p(e['content_words']), float(e['refusal_only']),
        len(e['missing_entities'])/max(1, len(e['entity_mentions']))]


def extract(pool):
    import numpy as np
    if pool.extra.shape[1] != len(lexical_v6.FEATURE_NAMES): raise ValueError('explicit TRAIN-IDF extended pool required')
    logic, routing = [], []
    for pair, (left, right) in zip(pool.pairs, pool.offsets):
        context = precision.Context(pair['model_output'], pair['document_text'], dict(precision.config().get('parameters', {}), logical_evidence=True))
        for j in range(left, right):
            start, end = map(int, pool.coords[j])
            row = {'start': start, 'end': end, 'text': pair['model_output'][start:end + 1]}
            e = context.analyse(row)
            routing.append(route(e['family'])); logic.append(evidence_features(e))
    matrix = np.concatenate((pool.base, pool.extra, np.asarray(logic, dtype=float).reshape((-1, len(LOGIC_NAMES)))), axis=1)
    if matrix.shape != (len(pool.base), len(FEATURE_NAMES)) or not np.isfinite(matrix).all():
        raise ValueError('per-type features are not finite/fixed-width')
    return {'vectors': matrix, 'routes': np.asarray(routing), 'route_counts': dict(Counter(routing))}


def lexical_matrix(pool, typed, family='common'):
    import numpy as np
    m, meta = candidate_matrix([pool], ())
    mask = np.ones(len(pool.base), dtype=bool) if family == 'common' else typed['routes'] == family
    result = {k: v[mask] for k, v in m.items()}
    result['vectors'] = typed['vectors'][mask][:, columns(family)]
    return result, {'candidate_rows': int(mask.sum()), 'positive_rows': int((result['labels'] == 1).sum()),
        'feature_names': [FEATURE_NAMES[i] for i in columns(family)], 'decision_time_group': family,
        'routing_uses_gold_types': False, 'source_effective_weights_all_routes': meta['effective_source_weights']}


def lexical_probabilities(pool, features, forests, *, architecture):
    import numpy as np
    from tools.boosting_v6_next import predictor
    result = np.empty(len(pool.base), dtype=float)
    functions = {k: predictor(v) for k, v in forests.items()}
    projected = {k: columns(k) for k in forests} if architecture in {'separate_type', 'common_union'} else {}
    for j in range(len(result)):
        key = route(str(features['routes'][j])) if architecture == 'separate_type' else 'common'
        x = (features['vectors'][j, projected[key]] if architecture in {'separate_type', 'common_union'} else pool.base[j])
        result[j] = functions[key](x)
    return result


def token_channels(pool, cached):
    import numpy as np
    rows = []
    for pair, (left, right) in zip(pool.pairs, pool.offsets):
        source = cached[pair['pair_id']]['rows']
        if len(source) != right-left: raise ValueError('actual cached head membership differs')
        for j, row in zip(range(left, right), source):
            if (row['start'], row['end']) != tuple(pool.coords[j]) or len(row['head_vector']) != len(ensemble.FEATURE_NAMES):
                raise ValueError('five-channel cache coordinates/width changed')
            rows.append(row['head_vector'][len(fresh_ranker.FEATURE_NAMES):-1])
    result = np.asarray(rows, dtype=float)
    if result.shape != (len(pool.base), 20): raise ValueError('exactly five real channels times four statistics required')
    return result


def head_matrix(pool, typed, cached, lexical, *, architecture, family='common', probabilities=None):
    import numpy as np
    if probabilities is None: probabilities = lexical_probabilities(pool, typed, lexical, architecture=architecture)
    m, _ = candidate_matrix([pool], ())
    mask = np.ones(len(pool.base), dtype=bool) if family == 'common' else typed['routes'] == family
    selected = typed['vectors'][:, columns(family)] if architecture in {'common_union', 'separate_type'} else pool.base
    values = np.concatenate((selected, token_channels(pool, cached), probabilities[:, None]), axis=1)
    for key in m: m[key] = m[key][mask]
    m['vectors'] = values[mask]
    return m


def score(pool, typed, cached, models, *, architecture):
    """Same decoder/filter/gate inputs; own projected scorer and head per route."""
    from tools.boosting_v6_next import predictor
    lex = lexical_probabilities(pool, typed, models['lexical'], architecture=architecture)
    heads = {k: predictor(v) for k, v in models['head'].items()}
    channels = token_channels(pool, cached)
    projected = {k: columns(k) for k in heads} if architecture in {'separate_type', 'common_union'} else {}
    tables = {}
    for p, (left, right) in zip(pool.pairs, pool.offsets):
        rows = []
        for j, original in zip(range(left, right), cached[p['pair_id']]['rows']):
            key = str(typed['routes'][j]) if architecture == 'separate_type' else 'common'
            selected = typed['vectors'][j, projected[key]] if architecture in {'common_union', 'separate_type'} else pool.base[j]
            hv = list(selected) + list(channels[j]) + [float(lex[j])]
            risk = heads[key](hv)
            rows.append(dict(original, head_vector=hv, lexical_risk=float(lex[j]), model_risk=risk,
                             risk=(1.-.1)*float(lex[j]) + .1*risk))
        # Gate must use the lexical score BEFORE neural blending, as baseline.
        gate_rows = [dict(row, risk=row['lexical_risk']) for row in rows]
        gate_probability = logistic(fresh_ranker.pair_features(gate_rows, p['model_output'], p['document_text']),
                                    models['gate'], len(fresh_ranker.PAIR_FEATURE_NAMES))
        table = dict(cached[p['pair_id']], rows=rows, gate_probability=gate_probability)
        filtered = precision.apply(table, p['model_output'], p['document_text'])
        if architecture in {'common_union', 'separate_type'}:
            routed = {(int(pool.coords[j, 0]), int(pool.coords[j, 1])): str(typed['routes'][j]) for j in range(left, right)}
            if any(route(r['precision_type']) != routed[(r['start'], r['end'])] for r in filtered['rows']):
                raise ValueError('TRAIN/VAL decision-time router differs from actual precision evidence')
        tables[p['pair_id']] = multispan.with_units(filtered, p['model_output'])
    return tables


def per_type_metrics(pairs, predicted):
    result = {}
    for family in FAMILIES:
        reference = [dict(p, spans=[s for s in p['spans'] if GOLD_TO_GROUP[s['type']] == family]) for p in pairs]
        selected = {pid: [s for s in spans if GOLD_TO_GROUP[s['type']] == family] for pid, spans in predicted.items()}
        raw = metrics(reference, lambda p: selected[p['pair_id']])
        result[family] = {'gold_types': [k for k, v in GOLD_TO_GROUP.items() if v == family], 'val': raw,
            'pair_count_with_gold': sum(bool(p['spans']) for p in reference),
            'scope': 'typed one-vs-rest diagnostic on same150pairs; other-type spans/predictions removed uniformly. NOT a decomposition of untyped overall TP or an independently selected type-specific test cohort.'}
    return result
