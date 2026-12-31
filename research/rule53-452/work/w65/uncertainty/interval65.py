"""Conditional percentile intervals for paired, frozen predictions, protocol §§6, 10.4, 11.

No corpus access or implicit choice of split. Give each T scheme its own call.
Set single-thread math-library variables in the invoking process before NumPy loads.
"""
from collections.abc import Mapping
from fractions import Fraction
from hashlib import sha256
import json

import numpy as np

METRICS = ('coverage', 'one', 'iou', 'tokens', 'answers',
           'tokens_fpr', 'answers_fpr', 'audit_fpr')
_DRAWS = 20000
_BATCH = 256
_I64_MAX = (1 << 63) - 1
_OTHER_BASE = 'rule53-vessel-1'


def _terms(v):
    """Linear numerators and denominators using Python integers."""
    num = [2*v[i] for i in (0, 4, 8, 12, 16)]
    den = [num[j] + v[i+1] + v[i+2] for j, i in enumerate((0, 4, 8, 12, 16))]
    for i in (12, 16, 20):
        num.append(v[i+1])
        den.append(v[i+1] + v[i+3])
    return num, den


def _fraction(x):
    return f'{x.numerator}/{x.denominator}'


def _margins(v):
    # These invariants can expose some order or population mismatches.
    # Equal margins alone cannot prove that the actual paired objects are identical.
    return tuple(v[k] + v[k+2] for k in range(0, 24, 4)) + tuple(
        v[k+1] + v[k+3] for k in (12, 16, 20))


def _validate(data, groups, base):
    if not isinstance(data, Mapping) or not data:
        raise ValueError('expected a nonempty method mapping')
    if any(type(k) is not str or not k for k in data):
        raise ValueError('expected nonempty method names')
    if type(base) is not str or base not in data:
        raise ValueError('unknown baseline')
    methods = sorted(data)
    bases = [base]
    if _OTHER_BASE in data and _OTHER_BASE != base:
        bases.append(_OTHER_BASE)
    if type(data[base]) is not list or not data[base]:
        raise ValueError('empty or malformed method matrix')
    n = len(data[base])
    if type(groups) is not list or not groups:
        raise ValueError('empty partition')
    seen = set()
    for group in groups:
        if type(group) is not list or not group:
            raise ValueError('every component must be a nonempty list')
        for i in group:
            if type(i) is not int or i < 0 or i >= n or i in seen:
                raise ValueError('invalid or duplicate component member')
            seen.add(i)
    if len(seen) != n:
        raise ValueError('incomplete partition')
    totals = {}
    checks = {'one_answer_per_row': True, 'gold_margins_agree': True,
              'fragment_gold_counts_agree': True}
    baseline = None
    for method in methods:
        rows = data[method]
        if type(rows) is not list or len(rows) != n:
            raise ValueError('matrix length mismatch')
        margins = []
        for row in rows:
            if type(row) is not list or len(row) != 25:
                raise ValueError('each row must be a list of 25 raw counters')
            if any(type(x) is not int or x < 0 for x in row):
                raise ValueError('expected nonnegative Python integers, no bool')
            if row[3] or row[7] or row[11]:
                raise ValueError('unavailable fragment TN requires placeholder 0')
            m = _margins(row)
            margins.append(m)
            checks['one_answer_per_row'] &= sum(row[16:20]) == 1
            checks['fragment_gold_counts_agree'] &= m[0] == m[1] == m[2]
        if baseline is None:
            baseline = margins
        checks['gold_margins_agree'] &= baseline == margins
        total = list(map(sum, zip(*rows)))
        # Each resampled count can multiply any original contribution by at most n.
        # Nonnegativity bounds every product and partial sum by this same limit.
        if max(total) > _I64_MAX or max(_terms(total)[1]) > _I64_MAX // n:
            raise OverflowError('cannot certify exact int64 bootstrap sums')
        totals[method] = total
    return n, methods, bases, totals, checks


def _points(totals, methods, bases):
    points, ratios = {}, {}
    for m in methods:
        a, b = _terms(totals[m])
        ratios[m] = [Fraction(x, y) if y else Fraction(0) for x, y in zip(a, b)]
        points[m] = {
            key: {'numerator': x, 'denominator': y, 'fraction': _fraction(rate)}
            for key, x, y, rate in zip(METRICS, a, b, ratios[m])
        }
    deltas = {base: {m: {
        key: _fraction(x-y) for key, x, y in zip(METRICS, ratios[m], ratios[base])
    } for m in methods} for base in bases}
    return points, deltas


def _intervals(draws, methods):
    """Type 7 at 1/40 and 39/40 for fixed B=20,000. Do not round values."""
    z = np.partition(draws, (499, 500, 19499, 19500), axis=0)
    lo = z[499] + (z[500] - z[499]) * (39 / 40)
    hi = z[19499] + (z[19500] - z[19499]) * (1 / 40)
    if not (np.isfinite(lo).all() and np.isfinite(hi).all() and (lo <= hi).all()):
        raise ArithmeticError('invalid interval endpoint')
    return {m: {k: [float(lo[i, j]), float(hi[i, j])]
                for j, k in enumerate(METRICS)} for i, m in enumerate(methods)}


def _resample(units, methods, bases, seed):
    # units[unit, method, numerator_or_denominator, metric] contains integer sums.
    size, count = units.shape[:2]
    values = np.zeros((_DRAWS, count, len(METRICS)), dtype=np.float64)
    zero = np.zeros((count, len(METRICS)), dtype=np.int64)
    cols = np.ascontiguousarray(units.reshape(size, -1).T)
    rng = np.random.Generator(np.random.PCG64(seed))
    fingerprint = sha256()
    offset = np.arange(_BATCH, dtype=np.int64)[:, None] * size
    for i in range(0, _DRAWS, _BATCH):
        rows = min(_DRAWS - i, _BATCH)
        ind = rng.integers(0, size, (rows, size), dtype=np.int64, endpoint=False)
        fingerprint.update(ind.astype('<i8', copy=False).tobytes(order='C'))
        ind += offset[:rows]
        multiplicities = np.bincount(ind.ravel(), minlength=rows*size).reshape(rows, size)
        # Integer dot product only. No float BLAS or cancellation in the raw sums.
        acc = (multiplicities @ cols.T).reshape(rows, count, 2, len(METRICS))
        numerator = acc[:, :, 0]
        denominator = acc[:, :, 1]
        nz = denominator != 0
        zero += np.count_nonzero(~nz, axis=0)
        np.divide(numerator, denominator, out=values[i:i+rows], where=nz)
    paired = {}
    for base in bases:
        b = methods.index(base)
        paired[base] = _intervals(values - values[:, b:b+1, :], methods)
    return {
        'units': int(size), 'draws': _DRAWS, 'seed': seed,
        'index_sha256': fingerprint.hexdigest(),
        'ci': _intervals(values, methods), 'paired': paired,
        'zero': {m: {key: int(zero[i, j]) for j, key in enumerate(METRICS)}
                 for i, m in enumerate(methods)}
    }


def compute(data, groups, base='rule53'):
    """Return a strict JSON object for one T scheme. No prediction or training is run.

    data maps method names to equally ordered lists of 25-counter lists.
    groups partitions all row indices; its supplied order determines the component draws.
    Component and pair intervals are marginal. Signed deltas are always method minus base.
    Check the caller's pairing and the reported sanity flags before interpreting results.
    """
    n, methods, bases, totals, checks = _validate(data, groups, base)
    points, deltas = _points(totals, methods, bases)
    pair = np.asarray([[_terms(data[m][i]) for m in methods] for i in range(n)],
                      dtype=np.int64)
    sizes = [len(group) for group in groups]
    order = [i for group in groups for i in group]
    starts = np.cumsum([0] + sizes[:-1], dtype=np.int64)
    blocks = np.add.reduceat(pair[order], starts, axis=0, dtype=np.int64)
    if not np.array_equal(blocks.sum(axis=0), pair.sum(axis=0)):
        raise ArithmeticError('component sum differs from original totals')
    return {
        'schema': 'w65.bootstrap.1',
        'n': n, 'methods': methods, 'base': base, 'bases': bases,
        'metrics': list(METRICS), 'checks': checks,
        'group_count': len(groups), 'group_size_min': min(sizes), 'group_size_max': max(sizes),
        'partition_sha256': sha256(json.dumps(groups, separators=(',', ':')).encode('ascii')).hexdigest(),
        'settings': {
            'conditioning': 'fixed observations, fitted models and selected policies; no refitting',
            'multiplicity': 'marginal, no adjustment for comparisons or selection',
            'generator': 'numpy.random.Generator(PCG64)', 'numpy': str(np.__version__),
            'index_bytes': 'int64 little endian in C order, zero based',
            'batch': _BATCH, 'level': '19/20', 'quantiles': ['1/40', '39/40'],
            'interpolation': 'type 7, h=(B-1)p, binary64 x+(y-x)*w, no decimal rounding',
            'delta': 'method minus baseline within the same replicate, also for FPR',
            'zero_denominator': 'retain as 0, including in paired deltas',
            'fragment_tn': 'raw indices 3,7,11 are placeholders, not true negatives',
            'outside': 'raw index 24 retained only in totals'
        },
        'totals': totals, 'points': points, 'deltas': deltas,
        'component': _resample(blocks, methods, bases, 20261204),
        'pair': _resample(pair, methods, bases, 20261203),
    }
