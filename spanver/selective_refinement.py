"""Opt-in corroborated recall and type-aware localization, never gold-aware.

All candidates/features/precision removals are inherited unchanged. Rules may
boost only a below-cut surviving row with independent document evidence. All
boundary targets already exist in the scored candidate table. Defaults are a
strict no-op; no corpus IDs, fixture exceptions, new matcher or new universe.
"""
import math
from . import claim_evidence, claims, fresh_ranker

RULES = ('number_context', 'entity_lexical', 'operator_context', 'novel_clause')
MODES = ('clauses', 'typed-atoms', 'combined')
EVIDENCE_INDEX = {name: len(fresh_ranker.BASE_COLUMNS)+i
                  for i, name in enumerate(claim_evidence.FEATURE_NAMES)}


def validate(policy):
    rules = policy.get('conditional_recall', {})
    if not isinstance(rules, dict) or set(rules)-set(RULES):
        raise ValueError('unknown conditional-recall rule')
    for parameters in rules.values():
        if not isinstance(parameters, dict) or set(parameters) != {'delta', 'level'}:
            raise ValueError('conditional recall requires explicit delta/level')
        delta, level = parameters['delta'], parameters['level']
        if (type(delta) not in (int, float) or not math.isfinite(delta) or not 0. < delta <= .2
                or type(level) is not int or level not in (1, 2)):
            raise ValueError('conditional-recall parameters out of bounds')
    localization = policy.get('type_localization')
    if localization is not None:
        if (not isinstance(localization, dict) or set(localization) != {'mode', 'slack'}
                or localization['mode'] not in MODES or type(localization['slack']) not in (int, float)
                or not math.isfinite(localization['slack']) or not 0. <= localization['slack'] <= .1):
            raise ValueError('invalid type-aware localization policy')


def corroborates(row, rule, level):
    evidence = row.get('precision_evidence', {})
    vector = row.get('vector', ())
    if len(vector) != len(fresh_ranker.FEATURE_NAMES):
        return False  # no invented/missing evidence channel
    def feature(name): return vector[EVIDENCE_INDEX[name]]
    lexical = row.get('lexical_risk', row['risk'])
    alignment = evidence.get('aligned_content_recall', 0.)
    words = evidence.get('content_words', 0)
    strict = level == 2
    if evidence.get('refusal_only') or feature('exact_normalized_fragment'):
        return False
    if rule == 'number_context':
        context_changed = (alignment < 1. or evidence.get('operator_difference')
                           or evidence.get('role_difference'))
        return bool(row['precision_type'] == 'number' and feature('has_number')
                    and feature('aligned_number_changed') and context_changed
                    and not evidence.get('supported_numbers') and words >= 2
                    and alignment >= (.5 if strict else .25)
                    and lexical >= (.25 if strict else .15))
    if rule == 'entity_lexical':
        return bool(row['precision_type'] == 'entity' and evidence.get('missing_entities')
                    and feature('aligned_name_missing') > 0. and feature('global_name_missing') > 0.
                    and not evidence.get('supported_entities') and words >= 2
                    and alignment >= (.4 if strict else .2) and lexical >= (.6 if strict else .4))
    if rule == 'operator_context':
        aligned_change = any(feature(name) for name in (
            'aligned_negation_changed', 'aligned_quantifier_opposition', 'aligned_temporal_change'))
        corroborated_change = (evidence.get('explicit_kind') or evidence.get('role_difference')
                               or (evidence.get('operator_difference') and aligned_change))
        return bool(corroborated_change and feature('aligned_common_content') >= (3 if strict else 2)
                    and alignment >= (.6 if strict else .4) and lexical >= (.25 if strict else .15))
    if rule == 'novel_clause':
        return bool(row['precision_type'] == 'unsupported_addition' and words >= (6 if strict else 4)
                    and feature('candidate_sentence_count') == 1
                    and feature('global_content_missing') >= (.6 if strict else .4)
                    and .2 <= alignment <= (.6 if strict else .75)
                    and words*(1.-alignment) >= (3 if strict else 2)
                    and lexical >= (.3 if strict else .2))
    raise ValueError('unknown conditional-recall rule')


def apply(table, policy):
    parameters = policy.get('conditional_recall')
    if not parameters or table.get('_conditional_policy') == parameters:
        return table
    validate(policy)
    rows = []
    for row in table['rows']:
        original = row.get('conditional_original_risk', row['risk'])
        cut = policy['thresholds'][row['precision_type']] + policy['margin']
        matches = [name for name, p in parameters.items()
                   if original < cut and corroborates(row, name, p['level'])]
        if matches:
            delta = max(parameters[name]['delta'] for name in matches)
            rows.append(dict(row, risk=min(1., original+delta),
                             conditional_original_risk=original, conditional_rules=matches))
        else:
            rows.append(row)
    return dict(table, rows=rows, _conditional_policy=parameters)


def _iou(left, right):
    overlap = max(0, min(left['end'], right['end'])-max(left['start'], right['start'])+1)
    return overlap / max(1, left['end']-left['start']+right['end']-right['start']+2-overlap)


def localize(spans, table, policy):
    parameters = policy.get('type_localization')
    if not parameters or not spans:
        return spans
    validate(policy)
    from .multispan import evidence_allowed
    atoms = table.get('atomic_spans', ())
    mode, slack = parameters['mode'], parameters['slack']
    result = []
    for index, span in enumerate(spans):
        family = span['type']
        def permitted(row):
            return (row['precision_type'] == family
                    and row['risk']+slack >= span['risk']
                    and row['risk'] >= policy['thresholds'][family]+policy['margin']
                    and evidence_allowed(row, policy))
        eligible = [row for row in table['rows'] if permitted(row)]
        targets = []
        if mode in ('typed-atoms', 'combined') and family in ('number', 'entity'):
            pattern = claims.NUMBER_RE if family == 'number' else claims.NAME_RE
            targets = [row for row in eligible if span['start'] <= row['start'] <= row['end'] <= span['end']
                       and pattern.fullmatch(row['text'].strip(' .!?;,:'))]
        if not targets and mode in ('clauses', 'combined'):
            targets = [row for row in eligible if (row['start'], row['end']) in atoms
                       and (row['start'], row['end']) != (span['start'], span['end'])
                       and _iou(row, span) >= .5]
        if targets:
            chosen = min(targets, key=lambda row: (row['end']-row['start'], -row['risk'], row['start']))
            overlaps_other = any(i != index and not (chosen['end'] < other['start'] or chosen['start'] > other['end'])
                                 for i, other in enumerate(spans))
            overlaps_previous = any(not (chosen['end'] < other['start'] or chosen['start'] > other['end'])
                                    for other in result)
            if not overlaps_other and not overlaps_previous:
                span = dict(span, start=chosen['start'], end=chosen['end'])
        result.append(span)
    return result  # original risk/confidence/type/order, only raw inclusive offsets change
