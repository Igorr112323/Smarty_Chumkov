"""Synthetic-only reference for P1B design. Not imported by production.

All inputs are explicitly supplied in memory. No corpus/model/network IO, fit,
weights, or automatic execution. Character offsets are inclusive.
"""
import itertools
import math

K_CAP = 3
N_ACTIVE = 8
NMS_IOU = .1
IOU_THRESHOLD = .5
EPS = 1e-8


def iou(a, b):
    intersection = min(a[1], b[1]) - max(a[0], b[0]) + 1
    if intersection <= 0:
        return 0.0
    return intersection / (max(a[1], b[1]) - min(a[0], b[0]) + 1)


def greedy_match(predicted, gold):
    used = set()
    for p in predicted:
        choices = [(-iou(p, g), j) for j, g in enumerate(gold)
                   if j not in used and iou(p, g) >= IOU_THRESHOLD]
        if choices:
            used.add(min(choices)[1])
    t = len(used)
    return (t, len(predicted) - t, len(gold) - t)


def micro(counts):
    t, f, n = counts
    return 2 * t / (2 * t + f + n) if 2 * t + f + n else 0.0


def postprocess(prefix):
    """Native fixed CONFIGS[4]: NMS=.1, max=3, min words=1.

    Each pair is (inclusive interval, synthetic word count). Prefix order is
    represented by strictly decreasing rank scores; exactly as native sort,
    with coordinates as deterministic secondary keys. No snap or merge.
    """
    out = []
    for span, words in prefix:
        if words < 1 or any(iou(span, old) > NMS_IOU for old in out):
            continue
        out.append(span)
        if len(out) == K_CAP:
            break
    return tuple(out)


def shortlist(candidates):
    """Frozen base score ordering; exact duplicate coordinate collapsed."""
    seen, result = set(), []
    for span, words, base_score in sorted(candidates, key=lambda c: (-c[2], c[0][0], c[0][1])):
        if span not in seen:
            seen.add(span)
            result.append((span, words, base_score))
    return tuple(result[:N_ACTIVE])


def oracle(candidates, gold):
    """Deterministic prefix-local oracle, not maximum-cardinality matching.

    Local corpus baseline B=(TP=1,FP=0,FN=1); B is fixed before data.
    Candidate ties use coordinates. Each tentative prefix is postprocessed.
    """
    candidates = shortlist(candidates)
    prefix, selected = [], []
    def utility(items):
        t, f, n = greedy_match(postprocess(items), gold)
        return micro((1 + t, f, 1 + n))
    for _ in range(min(K_CAP, len(gold), len(candidates))):
        before = utility(prefix)
        choices = []
        for i, (span, words, _) in enumerate(candidates):
            if i not in selected:
                gain = utility(prefix + [(span, words)]) - before
                choices.append((-gain, span, i))
        if not choices:
            break
        neg_gain, span, i = min(choices)
        if -neg_gain <= 1e-12:
            break
        selected.append(i)
        prefix.append((span, candidates[i][1]))
    return tuple(selected)


def _softmax(values):
    if not values or not all(math.isfinite(x) for x in values):
        raise ValueError('finite logits required')
    z = max(values)
    exp = [math.exp(x-z) for x in values]
    den = sum(exp)
    return tuple(x/den for x in exp)


def list_probability(logits, stop_logit, sequence):
    """Teacher-forced PL probability: explicit STOP even at the cap."""
    n = len(logits)
    if n > N_ACTIVE or len(sequence) > K_CAP or len(set(sequence)) != len(sequence):
        raise ValueError('invalid bounded sequence')
    remaining = list(range(n)); p = 1.0
    for i in sequence:
        if i not in remaining:
            raise ValueError('invalid candidate')
        probabilities = _softmax([logits[j] for j in remaining] + [stop_logit])
        p *= probabilities[remaining.index(i)]
        remaining.remove(i)
    p *= _softmax([logits[j] for j in remaining] + [stop_logit])[-1]
    return p


def distribution(logits, stop_logit):
    n = len(logits)
    if n > N_ACTIVE:
        raise ValueError('active bound')
    outcomes = {}
    for k in range(min(n, K_CAP)+1):
        for seq in itertools.permutations(range(n), k):
            p = list_probability(logits, stop_logit, seq)
            if k == K_CAP:
                remaining = [i for i in range(n) if i not in seq]
                p /= _softmax([logits[i] for i in remaining] + [stop_logit])[-1]
            outcomes[seq] = p
    return outcomes


def objective(rows):
    """NLL + one corpus ratio-of-expected-counts micro-F1 surrogate.

    rows=(candidate list after shortlist, logits, STOP logit, gold, target).
    Enumerates <=8P0+8P1+8P2+8P3 outcomes for synthetic references only.
    Lambda=1, epsilon=1e-8; no per-pair mean-F1. Gold is training-only.
    """
    if not rows:
        raise ValueError('nonempty batch required')
    nll = 0.; total = [0., 0., 0.]
    for candidates, logits, stop, gold, target in rows:
        if len(candidates) != len(logits):
            raise ValueError('candidate/logit mismatch')
        p = list_probability(logits, stop, target)
        nll -= math.log(max(p, 1e-300))
        for seq, prob in distribution(logits, stop).items():
            spans = postprocess([(candidates[i][0], candidates[i][1]) for i in seq])
            for j, value in enumerate(greedy_match(spans, gold)):
                total[j] += prob * value
    t, f, n = total
    return nll / len(rows) + 1. - 2*t/(2*t+f+n+EPS)


def token_fp_proxy(spans, probs, token_intervals):
    """Independent correctness proxy over token union; NOT calibrated FPR."""
    total = 0.
    for a, b in token_intervals:
        covering = [p for (l, r), p in zip(spans, probs) if l <= a <= r or l <= b <= r]
        if covering:
            total += math.prod(1-p for p in covering)
    return total


def decode(candidates, logits, stop_logit, token_intervals, fp_cost):
    """One beam, fixed shortlist; no gold. Logits aligned with shortlist.

    U(S)=log P(STOP now at empty)+sum(q-lambda*(1-q))-.01*tokenFPproxy.
    q=sigmoid(candidate logit - STOP logit), a noncalibrated proxy.
    Try highest logit before STOP; strict U increase only; equality stops.
    """
    candidates = shortlist(candidates)
    if len(candidates) != len(logits) or fp_cost not in (0., .25, .5, 1.):
        raise ValueError('frozen policy grid or candidate mismatch')
    ps = _softmax(list(logits)+[stop_logit]); baseline = math.log(ps[-1])
    q = [1/(1+math.exp(-max(-700., min(700., v-stop_logit)))) for v in logits]
    chosen = []
    def value(indices):
        spans = postprocess([(candidates[i][0], candidates[i][1]) for i in indices])
        by_span = {c[0]: i for i, c in enumerate(candidates)}
        ids = [by_span[s] for s in spans]
        return (baseline + sum(q[i]-fp_cost*(1-q[i]) for i in ids)
                - .01*token_fp_proxy(spans, [q[i] for i in ids], token_intervals)), spans
    current, output = value(chosen)
    remaining = set(range(len(candidates)))
    for _ in range(K_CAP):
        ranked = sorted(remaining, key=lambda i: (-logits[i], candidates[i][0]))
        if not ranked or logits[ranked[0]] <= stop_logit:
            break
        i = ranked[0]; nxt, spans = value(chosen+[i])
        if nxt <= current + 1e-12:
            break
        chosen.append(i); remaining.remove(i); current, output = nxt, spans
    return output


def check_split(expected, declared, rows, split_manifest):
    """Verify claimed split AND row membership against an authoritative manifest."""
    if (expected not in ('A', 'C', 'T') or declared != expected
            or type(rows) is not list or type(split_manifest) is not dict
            or set(split_manifest) != {'A', 'C', 'T'}):
        raise ValueError('split isolation')
    groups = [split_manifest[k] for k in ('A', 'C', 'T')]
    if any(type(group) is not set for group in groups):
        raise ValueError('split manifest')
    if any(groups[i] & groups[j] for i in range(3) for j in range(i+1,3)):
        raise ValueError('split manifest overlap')
    if (len(rows) != len(set(rows)) or any(type(row) is not str or len(row) != 64
            or any(c not in '0123456789abcdef' for c in row) for row in rows)
            or not set(rows) <= split_manifest[expected]):
        raise ValueError('split row mismatch')
    return True


def validate_public(value):
    """Tiny closed-schema demonstration: scalar fixed aggregate only."""
    if type(value) is not dict or set(value) != {'schema','counts','fit_authorized','full_STOP'}:
        raise ValueError('public schema')
    if value['schema'] != 'p1b-structured-set-aggregate-v1' or value['fit_authorized'] is not False or value['full_STOP'] is not True:
        raise ValueError('public enum')
    counts = value['counts']
    if type(counts) is not dict or set(counts) != {'TP','FP','FN'} or any(type(x) is not int or not 0 <= x <= 10000000 for x in counts.values()):
        raise ValueError('bounded aggregate')
    return True
