"""Joint non-overlapping interval decoding, independent of corpora/gold/IDs.

Positive per-type evidence is additive: two independent supported error
candidates can defeat a high-scoring compound. No global max1/max2 cap and no
splitting/reinterpretation of predictions in the evaluator. Original candidate
coordinates and prediction-order greedy matching stay unchanged.
"""
from bisect import bisect_left
from functools import lru_cache
import hashlib
import json
from pathlib import Path

SCHEMA = 'interval-evidence-v1'
ANCHORED = 'anchored-claims-v1'
EVIDENCE = 'structured-evidence-v2'
EVIDENCE3 = 'structured-evidence-v3'
EVIDENCE4 = 'structured-independent-v4'
CONFIG = Path(__file__).with_name('multispan_config.json')


def decode(table, policy):
    if policy.get('decoder') in (ANCHORED, EVIDENCE, EVIDENCE3, EVIDENCE4):
        return anchored(table, policy)
    if table['gate_probability'] < policy['gate']:
        return []
    power = policy.get('length_power', .5)
    pool = []
    for row in table['rows']:
        cut = policy['thresholds'][row['precision_type']] + policy['margin']
        excess = row['risk'] - cut
        if excess <= 0.:
            continue
        utility = excess * (row['end'] - row['start'] + 1) ** power
        pool.append((row['end'], row['start'], -row['risk'], row, utility))
    pool.sort(key=lambda item: item[:3])
    ends = [item[0] for item in pool]
    # Persistent backpointers avoid quadratic copying on very long answers.
    best = [(0., 0, 0, None)]  # utility, covered chars, negative count, path
    for index, (_, start, _, row, utility) in enumerate(pool):
        previous = best[bisect_left(ends, start, 0, index)]
        take = (previous[0] + utility, previous[1] + row['end'] - row['start'] + 1,
                previous[2] - 1, (row, previous[3]))
        best.append(take if take[:3] > best[-1][:3] else best[-1])
    rows, path = [], best[-1][3]
    while path is not None:
        row, path = path
        rows.append(row)
    rows.sort(key=lambda row: (-row['risk'], row['start'], row['end']))
    return [{'start': r['start'], 'end': r['end'], 'risk': round(r['risk'], 4),
             'type': r['precision_type'], 'confidence': round(r['risk'], 4)} for r in rows]


@lru_cache(maxsize=1)
def lexical_config():
    if not CONFIG.is_file():
        return None
    data = json.loads(CONFIG.read_text(encoding='utf-8'))
    if data['schema'] not in (SCHEMA, ANCHORED, EVIDENCE, EVIDENCE3, EVIDENCE4):
        raise ValueError('unknown multispan decoder schema')
    for name, field in (('ranker_weights.json', 'ranker_sha256'), ('precision_config.json', 'precision_sha256')):
        digest = hashlib.sha256(CONFIG.with_name(name).read_bytes()).hexdigest()
        if data[field] != digest:
            raise ValueError('multispan decoder component changed: ' + name)
    return data


def with_units(table, answer):
    """Label existing candidates aligned to sentence/clause boundaries; add none."""
    from .claims import CLAUSE_BREAK_RE
    from .module import sentence_spans
    units, sentence_units = set(), set()
    def add(left, stop):
        while left < stop and answer[left].isspace(): left += 1
        while stop > left and answer[stop-1].isspace(): stop -= 1
        if left < stop:
            units.add((left, stop-1))
            return (left, stop-1)
    for left, right in sentence_spans(answer):
        whole = add(left, right+1)
        if whole is not None: sentence_units.add(whole)
        cursor = left
        for match in CLAUSE_BREAK_RE.finditer(answer, left, right+1):
            add(cursor, match.start()); cursor = match.end()
        add(cursor, right+1)
    return dict(table, atomic_spans=units, sentence_units=sentence_units)


def evidence_allowed(row, policy):
    if policy.get('decoder') not in (EVIDENCE, EVIDENCE3, EVIDENCE4) or row['precision_type'] != 'unsupported_addition':
        return True
    evidence = row['precision_evidence']
    if evidence['content_words'] < policy['minimum_content_words']:
        return False
    return not (evidence['aligned_content_recall'] >= policy['addition_support_cutoff']
                and not evidence['operator_difference'] and not evidence['role_difference'])


def anchored(table, policy, trace=None):
    """Preserve the primary prediction; decompound and add independent claims.

    Only additional/split candidates must align to existing semantic units.
    Atoms such as isolated digits cannot crowd out a good primary localization.
    There is no global cardinality cap and no gold/span fabrication.
    """
    if trace is not None:
        trace.update(gate_probability=table['gate_probability'], gate_cut=policy['gate'])
    if table['gate_probability'] < policy['gate']:
        if trace is not None: trace['stop']='pair_gate'
        return []
    structured = policy.get('decoder') in (EVIDENCE, EVIDENCE3, EVIDENCE4)
    def usable(row):
        return evidence_allowed(row, policy) and row['risk'] >= policy['thresholds'][row['precision_type']] + policy['margin']
    eligible = [r for r in table['rows'] if usable(r)]
    if not eligible:
        if trace is not None: trace['stop']='no_eligible_rows'
        return []
    eligible.sort(key=lambda r: (-r['risk'], r['start'], r['end']))
    if policy.get('decoder') in (EVIDENCE3, EVIDENCE4):
        power = policy['primary_length_power']
        # Optional class-level localization prior. Missing overrides preserve
        # the exact frozen-v4 policy; no gold, corpus IDs or text exceptions.
        by_type = policy.get('primary_length_power_by_type', {})
        primary = max(eligible, key=lambda r: (r['risk']*(r['end']-r['start']+1)**by_type.get(r['precision_type'], power), r['risk'], -r['start'], -r['end']))
    else:
        primary = eligible[0]
    if trace is not None:
        trace.update(primary={k:primary[k]for k in ('start','end','risk','precision_type')},
                     eligible=[{**{k:r[k]for k in ('start','end','risk','precision_type')},
                                'cut':policy['thresholds'][r['precision_type']]+policy['margin']}
                               for r in eligible], independence=[])
    def independence_result(row, result, reason):
        if trace is not None:
            trace['independence'].append({**{k:row[k]for k in ('start','end','risk','precision_type')},
                         'allowed':result,'reason':reason,'evidence':row.get('precision_evidence'),
                         'sentence':(row['start'],row['end'])in table.get('sentence_units',())})
        return result
    def independent(row):
        if not structured:
            return independence_result(row, True, 'unstructured')
        evidence = row['precision_evidence']
        novel = evidence['content_words']*(1.-evidence['aligned_content_recall']) >= policy['minimum_novel_words']
        # Unsupported independent claims need not align with the document.
        # Only v4 may admit sufficiently novel ORIGINAL sentence/clause units;
        # every unit still passes its learned risk/type cut and split/drop gate.
        if policy.get('decoder') == EVIDENCE4 and policy.get('allow_unaligned_units') and novel:
            cut = policy['thresholds'][row['precision_type']] + policy['margin']
            strong = row['risk'] >= cut + policy.get('novel_unit_strength', 0.)*(1.-cut)
            sentence = (row['start'],row['end']) in table.get('sentence_units', ())
            if strong and (policy.get('unaligned_unit_scope','all') == 'all' or sentence):
                return independence_result(row, True, 'novel_unit_route')
        if evidence['aligned_content_recall'] < policy['split_min_alignment']:
            return independence_result(row, False, 'alignment_floor_or_novel_strength')
        allowed = (bool(evidence['explicit_kind'] or evidence['operator_difference'] or evidence['role_difference'])
                   or row['precision_type'] in ('number', 'entity') or novel)
        return independence_result(row, allowed, 'aligned_independent' if allowed else 'not_independent')
    atoms = [r for r in eligible if (r['start'], r['end']) in table['atomic_spans'] and independent(r)]
    children = [r for r in atoms if primary['start'] <= r['start'] and r['end'] <= primary['end']
                and (r['start'], r['end']) != (primary['start'], primary['end'])
                and (not structured or r['risk'] >= primary['risk'] - policy['split_risk_drop'])]
    unit_policy = dict(policy, decoder=SCHEMA, thresholds={f: 0. for f in policy['thresholds']}, margin=0., length_power=.5)
    split = decode(dict(table, rows=children), unit_policy)
    coverage = sum(s['end']-s['start']+1 for s in split) / (primary['end']-primary['start']+1)
    if trace is not None:
        trace.update(child_split=split, coverage=coverage, coverage_cut=policy['split_coverage'],
                     decompound=len(split)>=2 and coverage>=policy['split_coverage'])
    if len(split) >= 2 and coverage >= policy['split_coverage']:
        accepted = split
    else:
        accepted = [{'start': primary['start'], 'end': primary['end'], 'risk': round(primary['risk'],4),
                     'type': primary['precision_type'], 'confidence': round(primary['risk'],4)}]
    outside = []
    for row in atoms:
        cut = policy['thresholds'][row['precision_type']] + policy['margin']
        strength = policy.get('secondary_strength_by_type', {}).get(row['precision_type'], policy['secondary_strength'])
        secondary = cut + strength * (1.-cut)
        if row['risk'] < secondary:
            continue
        if any(not (row['end'] < s['start'] or row['start'] > s['end']) for s in accepted):
            continue
        outside.append(row)
    accepted.extend(decode(dict(table, rows=outside), unit_policy))
    return sorted(accepted, key=lambda s: (-s['risk'], s['start'], s['end']))
