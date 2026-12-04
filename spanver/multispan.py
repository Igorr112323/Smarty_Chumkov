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
CONFIG = Path(__file__).with_name('multispan_config.json')


def decode(table, policy):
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
    if data['schema'] != SCHEMA:
        raise ValueError('unknown multispan decoder schema')
    for name, field in (('ranker_weights.json', 'ranker_sha256'), ('precision_config.json', 'precision_sha256')):
        digest = hashlib.sha256(CONFIG.with_name(name).read_bytes()).hexdigest()
        if data[field] != digest:
            raise ValueError('multispan decoder component changed: ' + name)
    return data
