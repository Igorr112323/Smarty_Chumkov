"""Prospective mechanical boundary/type purity filter, never a model/VAL rank.

Select800=200clean+600single-error(number/entity/contradiction), balanced over
four domains/five styles. These are strong controlled synthetic labels, not
human semantic review. Near-boundary/multi-error and ambiguous omission/addition
are deliberately not eligible for this one predeclared filtered intervention.
"""
from collections import Counter, defaultdict
import hashlib

from tools.span_coordinates import INCLUSIVE, inspect_pairs
from tools.synthetic_front_v6 import DOMAINS, STYLES, SOURCE, SLOT, join_facts, world

TYPES = ('number', 'entity', 'contradiction')


def purity(row):
    if row.get('source_dataset') != SOURCE or row.get('synthetic') is not True or row.get('split') != 'train':
        raise ValueError('only approved explicit TRAIN synthesis may enter the filter')
    regime = row.get('synthetic_regime')
    if regime not in {'clean', 'easy_single'}:
        return None, 'not_clean_or_unambiguous_easy_single'
    spans = row['spans']
    if regime == 'clean':
        if spans: raise ValueError('clean regime has spans')
        kind = 'clean'
    else:
        if len(spans) != 1: return None, 'not_exactly_one_error'
        kind = spans[0]['type']
        if kind not in TYPES: return None, 'not_predeclared_unambiguous_error_type'
    domain, document, facts, easy, _, _ = world(int(row['synthetic_world_id']) - 10001)
    labels = [None] * len(facts)
    if kind != 'clean':
        facts[SLOT[kind]], labels[SLOT[kind]] = easy[kind], kind
    answer, expected_spans = join_facts(facts, labels, row['synthetic_style'])
    if row['document_text'] != document or row['model_output'] != answer or row['spans'] != expected_spans:
        raise ValueError('controlled-world proposition/boundary/type lineage differs')
    if kind != 'clean':
        span = spans[0]
        if answer[span['start']:span['end'] + 1] != span['text'] or answer.count(span['text']) != 1:
            return None, 'nonunique_or_misaligned_complete_clause'
        if span['text'] in document:
            return None, 'purported_error_verbatim_supported'
    return (domain, row['synthetic_style'], kind), None


def select(rows, *, quota=10):
    if type(quota) is not int or quota < 1: raise ValueError('positive fixed per-cell quota required')
    groups, rejected = defaultdict(list), Counter()
    for row in rows:
        key, reason = purity(row)
        if key is None: rejected[reason] += 1
        else: groups[key].append(row)
    selected, strata = [], {}
    for domain in DOMAINS:
        for style in STYLES:
            for kind in ('clean',) + TYPES:
                key = domain, style, kind
                eligible = sorted(groups[key], key=lambda p: hashlib.sha256(('v6-filter-v1\0' + p['pair_id']).encode()).hexdigest())
                if len(eligible) < quota: raise ValueError('insufficient predeclared purity stratum: ' + '/'.join(key))
                selected.extend(eligible[:quota]); strata['/'.join(key)] = {'eligible': len(eligible), 'selected': quota}
    selected.sort(key=lambda p: p['pair_id'])
    if not inspect_pairs(selected, source_convention=INCLUSIVE)['deduplicated_admission_ok']:
        raise ValueError('filtered rows fail independent coordinate/duplicate QC')
    return selected, {'selection': 'mechanical controlled-world complete-clause/type purity; stable SHA tie-break, never model confidence',
        'pairs': len(selected), 'clean': sum(not p['spans'] for p in selected),
        'positive': sum(bool(p['spans']) for p in selected), 'strata': strata, 'rejected_reasons': dict(rejected),
        'human_semantic_review_completed': False, 'model_predictions_or_VAL_used': False}
