"""Independent decisions about error existence and the extent of the error.

The geometry model mixes three hypotheses conditional on an error: the
whole answer, one unit, or a subset of two or more units. It marginalizes
over subsets in linear time. All inputs are local to the current answer.
The returned risk is a ranking score, not a calibrated probability.
"""
import math

import numpy as np

from .grounds38 import within


def _fields(mat, unit, names):
    data = mat['U' if unit else 'X']
    keys = list(mat['unit_names' if unit else 'names'])
    return [data[:, keys.index(k)].astype(float) for k in names]


def _lexical(mat, unit):
    """Support gaps of different lengths, with mild shrinkage for quotations."""
    gap, missed, ordered, uncommon = _fields(
        mat, unit, ('g_gap_char', 'g_miss', 'g_ordered', 'g_uncommon'))
    return (.40 * -np.expm1(-gap / 45) + .25 * -np.expm1(-missed / 8)
            + .20 * (1. - ordered) + .15 * np.minimum(1., uncommon * 3))


def risks(mat, channels, requested=None):
    x, u = channels
    owner = mat['I']
    n = np.bincount(owner)
    h = x['hybrid']
    peak = within(u['hybrid'], owner)
    joint = .5 * (h + peak)
    lexical = _lexical(mat, False)
    novelty = _lexical(mat, True)
    # Damp the noisy-OR aggregation to allow correlated neighbouring claims.
    event = np.logaddexp(0., 9. * (u['hybrid'] - .5))
    hazard = -np.expm1(-np.bincount(owner, weights=event) / np.sqrt(n))
    aggregate = .50 * hazard + .34 * h + .16 * x['guard']
    gap = .68 * lexical + .32 * within(novelty, owner)
    amended = .5 * (x['opinion'] + within(u['opinion'], owner))
    # Conclusions and appended assertions warrant a closer look when
    # grounding is incomplete. Require independent evidence of novelty.
    append, enumeration = _fields(mat, True, ('r_append', 'r_list'))
    transition = np.maximum(append, u['opinion'])
    discourse = within(transition * np.sqrt(novelty), owner)
    repeated = within(enumeration * novelty, owner)
    conjecture = np.maximum(discourse, .75 * repeated)
    conflict = within(u['contradiction'] * u['guard'] * u['scale'], owner)
    explicit = np.maximum(conjecture, conflict)
    result = {
        'joint': joint,
        'hazard': aggregate,
        'supported': .63 * joint + .37 * gap,
        'spread': .62 * aggregate + .38 * gap,
        'opinion': .46 * joint + .27 * gap + .15 * x['guard'] + .12 * amended,
        'transition': .55 * joint + .20 * gap + .25 * discourse,
        'assertion': .50 * joint + .20 * gap + .30 * explicit,
        'recurrent': .55 * aggregate + .15 * gap + .30 * conjecture,
    }
    if requested is None or requested in ('consistency', 'localized'):
        # Estimate localization confidence without looking at labels. An
        # ambiguous extent does not eliminate a strong factual warning.
        cfg = dict(mode='mixture', source='hybrid', center=.5, slope=10.,
                   whole_bias=0., multi_bias=0., context=1., cost=.34)
        confidence = regions(mat, channels, cfg, confidence_only=True)
        adj = .50 * (joint + result['transition'])
        result['consistency'] = adj * (.65 + .35 * confidence)
        result['localized'] = .78 * adj + .22 * confidence * np.maximum(peak, h)
    return result


def local_evidence(mat, channels):
    """Evidence of unsupported content in each unit, independent of the gate."""
    u = channels[1]
    lexical = _lexical(mat, True)
    semantic = (.66 * u['hybrid'] + .22 * u['guard'] + .12 * u['semantic'])
    residual = _fields(mat, True, ('g_weighted',))[0]
    return {
        'hybrid': u['hybrid'],
        'agreement': semantic * (.70 + .30 * u['scale']),
        'gap': .70 * u['hybrid'] + .30 * lexical,
        'contextual': .51 * semantic + .30 * lexical + .19 * (1. - residual),
    }


def _posterior(local, coherence, contra, cfg):
    """Return whole-mode mass and unconditional individual match masses.

    p is soft evidence for one unsupported unit. Under the singleton
    hypothesis each position has equal prior weight. Under the multiple
    hypothesis each subset of size >= 2 has equal prior weight. The whole
    hypothesis allows occasional well-supported introductory material.
    """
    n = len(local)
    logits = (local - cfg['center']) * cfg['slope']
    p = 1. / (1. + np.exp(-logits))
    odds = np.exp(logits)
    denom = odds.sum()
    log_none = np.log1p(-p).sum()
    log_one = log_none + math.log(denom)
    prob_many = max(1.e-15, -math.expm1(log_none + math.log1p(denom)))
    # 2**n - n - 1 subsets. Compute the logarithm without large integers.
    log_count = n * math.log(2.) + math.log1p(-(n + 1) * math.exp(-n * math.log(2.)))
    # Similar claims with a persistent evidence level often share one error.
    # Independent contradictions strengthen the multiple hypothesis.
    weights = p / p.sum()
    linked = min(1., float(weights @ coherence) * 5.)
    persistent = float(np.mean(np.minimum(p[:-1], p[1:])))
    conflict = float(weights @ contra)
    shape = cfg['context']
    shared = cfg['whole_bias'] + shape * (2. * linked + persistent - .9)
    split = cfg['multi_bias'] + shape * (2.5 * conflict - linked - .3)
    # Where claims have little in common and exhibit distinct conflicts,
    # prefer separate annotations even if they are consecutive.
    if cfg.get('separable', False):
        support = (1. - p.min()) * p.max()
        factor = support * max(0., 1. - 1.6 * linked) + conflict
        shared -= 2. * factor
        split += 2. * factor
    log_scores = np.array([
        np.log(.14 + .72 * p).sum() + shared,
        log_one - math.log(n),
        math.log(prob_many) - log_count + split,
    ])
    posterior = np.exp(log_scores - log_scores.max())
    whole, one, many = posterior / posterior.sum()
    # P(i present AND >=2 present) = p_i * P(any other present).
    marginals = p * -np.expm1(log_none - np.log1p(-p)) / prob_many
    return whole, one * odds / denom + many * marginals


def _choose(full, units, whole, individual, cost):
    """Expected matched fragments less a fixed cost per emitted fragment.

    The small coverage term resolves ambiguous choices between one long
    unit and the entire answer. Only original answer/unit bounds are used.
    """
    length = full[1] - full[0] + 1
    share = (units[:, 1] - units[:, 0] + 1) / length
    long = share >= .5
    coverage = .18 * share * (2. * (whole + individual) - 1.)
    global_gain = whole + max(individual[long], default=0.) - cost + coverage.sum()
    gains = individual + whole * long - cost + coverage
    chosen = np.flatnonzero(gains > 0.)
    if not len(chosen):
        chosen = [int(gains.argmax())]
    if global_gain >= gains[chosen].sum():
        return [full]
    return [tuple(map(int, units[j])) for j in chosen]


def regions(mat, channels, cfg, confidence_only=False):
    owner = mat['I']
    steps = np.r_[0, np.cumsum(np.bincount(owner))]
    local = local_evidence(mat, channels)[cfg['source']]
    near, other = _fields(mat, True, ('coherence', 'other'))
    coherence = .70 * near + .30 * other
    contra = channels[1]['contradiction']
    result = []
    for i, (a, b) in enumerate(zip(steps, steps[1:])):
        full = tuple(map(int, mat['F'][i]))
        units = mat['B'][a:b]
        if b == a + 1 or cfg['mode'] == 'whole':
            boxes = 1. if confidence_only else [full]
        elif cfg['mode'] == 'single':
            boxes = [tuple(map(int, units[int(local[a:b].argmax())]))]
        elif cfg['mode'] == 'mixture':
            prior = cfg
            if cfg.get('contrast', False):
                # A strong change in support favours a localized error.
                bias = cfg['whole_bias'] + 5. * (.45 - np.ptp(local[a:b]))
                prior = {**cfg, 'whole_bias': bias}
            post = _posterior(local[a:b], coherence[a:b], contra[a:b], prior)
            if confidence_only:
                boxes = max(post[0], post[1].max())
            else:
                boxes = _choose(full, units, *post, cfg['cost'])
        else:
            raise ValueError('unknown localization strategy')
        result.append(boxes)
    return np.asarray(result) if confidence_only else result


def infer(mat, channels, config):
    risk = risks(mat, channels, config['gate'])[config['gate']]
    boxes = regions(mat, channels, config['shape'])
    return risk, [b if p >= config['threshold'] else [] for b, p in zip(boxes, risk, strict=True)]
