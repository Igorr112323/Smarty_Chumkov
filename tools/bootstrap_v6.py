"""Paired, pair-block bootstrap of frozen public-protocol count vectors.

Pure numerical helpers. No model fitting, policy selection or corpus I/O here.
A row is an entire answer/document pair; spans/tokens are never resampled apart.
Intervals are conditional on already selected models/policies and observed gold.
"""
import math

FIELDS = ('span_tp', 'span_fp', 'span_fn', 'token_tp', 'token_fp', 'token_fn', 'token_tn')
LEVELS = ('SpanF1', 'tokenFPR')
Z_ALPHA_05_POWER_80 = 1.959963984540054 + .8416212335729143


def rates(counts):
    import numpy as np
    c = np.asarray(counts)
    if c.shape[-1] != 7 or not np.isfinite(c).all() or (c < 0).any():
        raise ValueError('finite nonnegative seven-count rows required')
    fden = 2 * c[..., 0] + c[..., 1] + c[..., 2]
    tden = c[..., 4] + c[..., 6]
    values = np.stack((np.divide(2 * c[..., 0], fden, out=np.zeros_like(fden, dtype=float), where=fden != 0),
                       np.divide(c[..., 4], tden, out=np.zeros_like(tden, dtype=float), where=tden != 0)), axis=-1)
    return values


def weights(n, resamples, seed):
    import numpy as np
    if type(n) is not int or n < 2 or type(resamples) is not int or resamples < 1000:
        raise ValueError('at least two whole-pair units and1000resamples required')
    return np.random.default_rng(seed).multinomial(n, np.full(n, 1. / n), size=resamples)


def interval(samples, alpha=.05):
    import numpy as np
    x = np.asarray(samples, dtype=float)
    if x.ndim != 1 or len(x) < 1000 or not np.isfinite(x).all() or not 0 < alpha < 1:
        raise ValueError('finite scalar bootstrap draws and explicit alpha required')
    return [float(v) for v in np.quantile(x, [alpha / 2., 1. - alpha / 2.], method='linear')]


def holm(pvalues):
    result, running = {}, 0.
    ordered = sorted(pvalues, key=lambda k: (pvalues[k], k))
    for i, name in enumerate(ordered):
        value = pvalues[name]
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError('valid bootstrap p values required')
        running = max(running, min(1., (len(ordered) - i) * value))
        result[name] = running
    return result


def paired_summary(counts, control, resample_weights, *, family_size):
    import numpy as np
    a, b = np.asarray(counts), np.asarray(control)
    w = np.asarray(resample_weights)
    if a.shape != b.shape or a.ndim != 2 or a.shape[1] != 7 or w.shape[1] != len(a):
        raise ValueError('same frozen pair membership/order required for paired uncertainty')
    if family_size < 1:
        raise ValueError('comparison family must be preregistered')
    totals_a, totals_b = w @ a, w @ b
    samples_a, samples_b = rates(totals_a), rates(totals_b)
    points_a, points_b = rates(a.sum(axis=0)), rates(b.sum(axis=0))
    result = {}
    for i, level in enumerate(LEVELS):
        delta = samples_a[:, i] - samples_b[:, i]
        point = float(points_a[i] - points_b[i])
        centered = delta - point
        p = float((1 + (np.abs(centered) >= abs(point)).sum()) / (len(delta) + 1))
        se = float(np.std(delta, ddof=1))
        result[level] = {'point': float(points_a[i]), 'CI95_percentile': interval(samples_a[:, i]),
            'delta_vs_control': point, 'paired_delta_CI95_percentile': interval(delta),
            'paired_delta_Bonferroni_simultaneous_CI95': interval(delta, .05 / family_size),
            'centered_bootstrap_p_two_sided': p, 'paired_delta_bootstrap_SE': se,
            'approx_MDE_alpha05_power80': Z_ALPHA_05_POWER_80 * se if se else None,
            'MDE_note': 'Wald/local-shift approximation for this observed paired covariance, not a universal detectable gain; null for identical predictions',
            'bootstrap_zero_denominator_draws': int((totals_a[:, (0 if i == 0 else 4)] * (2 if i == 0 else 1)
                + (totals_a[:, 1] + totals_a[:, 2] if i == 0 else totals_a[:, 6]) == 0).sum())}
    return result


def control_summary(counts, resample_weights):
    import numpy as np
    a = np.asarray(counts)
    samples, point = rates(np.asarray(resample_weights) @ a), rates(a.sum(axis=0))
    return {level: {'point': float(point[i]), 'CI95_percentile': interval(samples[:, i]),
        'bootstrap_SE': float(np.std(samples[:, i], ddof=1)),
        'approx_MDE_two_independent_equal_precision_alpha05_power80':
            Z_ALPHA_05_POWER_80 * math.sqrt(2.) * float(np.std(samples[:, i], ddof=1)),
        'MDE_assumption': 'two independent estimates of equal precision; real paired-model MDE depends on prediction disagreement/covariance'}
        for i, level in enumerate(LEVELS)}
