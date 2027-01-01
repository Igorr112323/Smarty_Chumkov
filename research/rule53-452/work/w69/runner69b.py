"""Wave 69b runner: plan2.md. Train-only, per-fold counters and sums."""
import json
import math
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import candmodel as cm

LAMS = (1.0, 10.0)
THETAS = tuple(round(0.30 + 0.05 * i, 2) for i in range(10))


def standardize(X):
    d = len(X[0])
    mu = [sum(r[j] for r in X) / len(X) for j in range(d)]
    sd = []
    for j in range(d):
        v = sum((r[j] - mu[j]) ** 2 for r in X) / len(X)
        sd.append(math.sqrt(v) if v > 1e-9 else 1.0)
    mu[0], sd[0] = 0.0, 1.0
    return mu, sd


def apply_std(X, mu, sd):
    return [[(r[j] - mu[j]) / sd[j] for j in range(len(r))] for r in X]


def sigmoid(z):
    if z < -30:
        return 0.0
    if z > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def fit_gd(X, y, lam, steps=80, lr=0.6):
    d = len(X[0])
    w = [0.0] * d
    n = max(len(y), 1)
    npos = sum(y) or 1.0
    nneg = (len(y) - sum(y)) or 1.0
    sw = [len(y) / (2 * npos) if t > 0 else len(y) / (2 * nneg) for t in y]
    for _ in range(steps):
        grad = [0.0] * d
        for row, t, k in zip(X, y, sw):
            p = sigmoid(sum(a * b for a, b in zip(row, w)))
            r = k * (p - t) / n
            for j in range(d):
                grad[j] += r * row[j]
        for j in range(1, d):
            grad[j] += lam * w[j] / n
        for j in range(d):
            w[j] -= lr * grad[j] / (1.0 + lr * lam / n if j else 1.0)
    return w


def logloss(X, y, w):
    s = 0.0
    for row, t in zip(X, y):
        p = sigmoid(sum(a * b for a, b in zip(row, w)))
        s += -(t * math.log(p + 1e-12) + (1 - t) * math.log(1 - p + 1e-12))
    return s / max(len(y), 1)


def predict(pair_blocks, doc_ids, folds, k, lam_choice):
    pass


def main():
    core = c.load_core()
    blocks = [cm.pair_block(p) for p in core]
    doc_ids = {}
    graph = c.nested_graph(core, seed=20261203)
    for gid, inds in enumerate(graph['source_component_indices']):
        for i in inds:
            doc_ids[i] = gid
    labels = [[cm.candidate_label(p, a, b) for a, b in blk[1]] for p, blk in zip(core, blocks)]
    out = {}
    for scheme, folds in c.schemes(core).items():
        out[scheme] = {}
        for k in range(5):
            a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
            cal = [i for i, f in enumerate(folds) if f == (k + 1) % 5]
            tgt = [i for i, f in enumerate(folds) if f == k]
            # inner document-grouped 3-fold CV on A for lambda
            best_lam, best_ll = None, None
            bucket = {}
            for i in a:
                bucket.setdefault(doc_ids[i] % 3, []).append(i)
            for lam in LAMS:
                ll, n = 0.0, 0
                for g in range(3):
                    tr = [i for i in a if i not in set(bucket.get(g, []))]
                    X = [r for i in tr for r in blocks[i][2]]
                    y = [v for i in tr for v in labels[i]]
                    mu, sd = standardize(X)
                    w = fit_gd(apply_std(X, mu, sd), y, lam)
                    Xv = [r for i in bucket.get(g, []) for r in blocks[i][2]]
                    yv = [v for i in bucket.get(g, []) for v in labels[i]]
                    ll += logloss(apply_std(Xv, mu, sd), yv, w) * len(yv)
                    n += len(yv)
                ll /= max(n, 1)
                if best_ll is None or ll < best_ll:
                    best_lam, best_ll = lam, ll
            X = [r for i in a for r in blocks[i][2]]
            y = [v for i in a for v in labels[i]]
            mu, sd = standardize(X)
            w = fit_gd(apply_std(X, mu, sd), y, best_lam)
            # scores for calibration and target partitions
            scored = {}
            for i in cal + tgt:
                Xi = apply_std(blocks[i][2], mu, sd) if blocks[i][2] else []
                scored[i] = [sigmoid(sum(p * q for p, q in zip(row, w))) for row in Xi]
            # calibrate theta on C
            best = None
            for th in THETAS:
                preds = {}
                for i in cal:
                    preds[core[i]['pair_id']] = emit(core[i], blocks[i], scored[i], th, 'A1')
                m = c.r39.metrics([core[i] for i in cal], lambda pr: preds[pr['pair_id']])
                cov = m['span_coverage']['f1']
                tokf = m['token_level']['f1']
                tokfpr = m['token_level']['fpr'] or 0.0
                ansfpr = m['pair_existence']['fpr'] or 0.0
                if tokfpr > 0.32 or ansfpr > 0.28:
                    continue
                crit = min(cov - 0.50, tokf - 0.50)
                if best is None or crit > best[0]:
                    best = (crit, th)
            th = best[1] if best else 0.5
            entry = {'lam': best_lam, 'theta': th, 'cal_crit': None if not best else best[0]}
            for variant in ('A1', 'A2'):
                preds = {core[i]['pair_id']: emit(core[i], blocks[i], scored[i], th, variant) for i in tgt}
                m = c.r39.metrics([core[i] for i in tgt], lambda pr: preds[pr['pair_id']])
                acc = {}
                c.add_counts(acc, m)
                entry[variant] = c.finish(acc)
            out[scheme][k] = entry
        for variant in ('A1', 'A2'):
            acc = {}
            for k in range(5):
                for key, vals in out[scheme][k][variant].items():
                    dst = acc.setdefault(key, {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
                    for f in ('tp', 'fp', 'fn', 'tn'):
                        dst[f] += vals[f]
            out[scheme][variant + '_sum'] = c.finish(acc)
    (c.WORK / 'result69b.json').write_text(json.dumps(ser(out), indent=1) + '\n', encoding='utf8')
    for scheme in out:
        for variant in ('A1', 'A2'):
            print(scheme, variant, 'SUM', c.fmt_row('', out[scheme][variant + '_sum']), flush=True)
            for k in range(5):
                e = out[scheme][k]
                print('   fold', k, c.fmt_row('', e[variant]), 'lam', e['lam'], 'th', e['theta'],
                      'crit', None if e['cal_crit'] is None else round(e['cal_crit'], 4), flush=True)


def blk_items(m):
    for key in ('span_coverage', 'span_coverage_1to1', 'span_strict', 'token_level',
                'pair_existence', 'fragment_candidate_level'):
        yield key, m[key]


def emit(pair, block, scores, th, variant):
    answer, meta, feats, rows = block
    if not scores:
        return []
    best = max(range(len(scores)), key=lambda i: (scores[i], -meta[i][0]))
    if scores[best] < th:
        if variant == 'A2':
            pick = None
            for idx, r in enumerate(rows):
                if r['number_missing']:
                    pos = r['t']['start']
                    cands = [i for i, (a, b) in enumerate(meta) if a <= pos <= b]
                    if cands:
                        pick = min(cands, key=lambda i: (meta[i][1] - meta[i][0], i))
                        break
            if pick is None:
                return []
            a, b = meta[pick]
            return [span_dict(pair, a, b, 0.5, block)]
        return []
    a, b = meta[best]
    return [span_dict(pair, a, b, scores[best], block)]


def span_dict(pair, a, b, score, block):
    answer = block[0]
    piece = answer[a:b + 1]
    inside = [r for r in block[3] if r['t']['start'] >= a and r['t']['end'] <= b]
    overlap = sum(r['global'] for r in inside) / max(len(inside), 1)
    low = piece.lower()
    feats = {
        'number': 1.0 if cm.NUMBER_RE.search(piece) else 0.0,
        'entity': 1.0 if cm.CAP_RE.search(piece.lstrip()) else 0.0,
        'uncertainty': 1.0 if any(w in low for w in ('возможно', 'вероятно', 'неизвестн', 'около', 'примерно')) else 0.0,
        'negation': 1.0 if any(w in low for w in (' не ', ' нет ', 'никогда', 'кроме', 'лишь', 'только')) else 0.0,
        'doc_overlap': round(overlap, 6),
    }
    kind = 'number' if feats['number'] else ('contradiction' if overlap >= 0.999 else 'unsupported_addition')
    return {'start': a, 'end': b, 'type': kind, 'score': round(min(max(score, 0.0), 1.0), 6),
            'features': feats}


def ser(obj):
    if isinstance(obj, dict):
        return {k: ser(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [ser(v) for v in obj]
    if isinstance(obj, c.Fraction):
        return f'{obj.numerator}/{obj.denominator}'
    return obj


if __name__ == '__main__':
    main()
