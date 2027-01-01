"""Wave 69 runner: frozen plan in work/w69/plan.md. Train-only, folds reported individually."""
import json
import math
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import tokenmodel as tm

LAMS = (0.1, 1.0, 10.0)
THRESHOLDS = tuple(round(0.30 + 0.05 * i, 2) for i in range(10))
GAPS = (0, 1, 2)


def inner_folds(folds, k, doc_ids, n=3):
    """Document-grouped 3-fold inner CV inside A (deterministic, label-blind)."""
    a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
    buckets = {}
    for i in a:
        buckets.setdefault(doc_ids[i] % n, []).append(i)
    return [buckets.get(g, []) for g in range(n)]


def fit(X, y, lam):
    sw = tm.class_weights(y)
    return tm.fit_logistic(X, y, lam, sw)


def logloss(X, y, w):
    s = 0.0
    for row, t in zip(X, y):
        p = tm.sigmoid(sum(a * b for a, b in zip(row, w)))
        s += -(t * math.log(p + 1e-12) + (1 - t) * math.log(1 - p + 1e-12))
    return s / max(len(y), 1)


def main():
    core = c.load_core()
    feats = [tm.pair_features(p) for p in core]
    labels = [tm.gold_labels(p, f[1]) for p, f in zip(core, feats)]
    doc_ids = {}
    graph = c.nested_graph(core, seed=20261203)
    for gid, inds in enumerate(graph['source_component_indices']):
        for i in inds:
            doc_ids[i] = gid
    raw = json.loads((c.ROOT / 'out/raw_cache.json').read_text(encoding='utf8'))['raws']

    result = {}
    for scheme, folds in c.schemes(core).items():
        result[scheme] = {}
        for k in range(5):
            a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
            cal = [i for i, f in enumerate(folds) if f == (k + 1) % 5]
            tgt = [i for i, f in enumerate(folds) if f == k]
            # lambda by inner document-grouped CV on A only
            best_lam, best_ll = None, None
            parts = inner_folds(folds, k, doc_ids)
            for lam in LAMS:
                ll, n = 0.0, 0
                for g in range(3):
                    tr = [i for i in a if i not in set(parts[g])]
                    X = [r for i in tr for r in feats[i][0]]
                    y = [v for i in tr for v in labels[i]]
                    w = fit(X, y, lam)
                    Xv = [r for i in parts[g] for r in feats[i][0]]
                    yv = [v for i in parts[g] for v in labels[i]]
                    ll += logloss(Xv, yv, w) * len(yv)
                    n += len(yv)
                ll /= max(n, 1)
                if best_ll is None or ll < best_ll:
                    best_lam, best_ll = lam, ll
            X = [r for i in a for r in feats[i][0]]
            y = [v for i in a for v in labels[i]]
            w = fit(X, y, best_lam)
            # calibrate gap/threshold on C
            best = None
            for gap in GAPS:
                for th in THRESHOLDS:
                    preds = {}
                    for i in cal:
                        p = tm.token_probs(feats[i][0], w)
                        preds[core[i]['pair_id']] = tm.run_block(p, feats[i][1], feats[i][2], th, gap, "plain")
                    rows = [core[i] for i in cal]
                    m = c.r39.metrics(rows, lambda pr: preds[pr['pair_id']])
                    cov = m['span_coverage']['f1']
                    tokf = m['token_level']['f1']
                    tokfpr = m['token_level']['fpr'] or 0.0
                    ansfpr = m['pair_existence']['fpr'] or 0.0
                    if tokfpr > 0.32 or ansfpr > 0.28:
                        continue
                    crit = min(cov - 0.50, tokf - 0.50)
                    if best is None or crit > best[0]:
                        best = (crit, gap, th)
            gap, th = (best[1], best[2]) if best else (0, 0.5)
            entry = {'lam': best_lam, 'inner_logloss': best_ll, 'gap': gap, 'threshold': th,
                     'cal_crit': None if not best else best[0], 'folds': {}, 'sum': None}
            acc = c.collections.Counter()
            for i in tgt:
                pass
            for snap in (False, True):
                acc = c.collections.Counter()
                per = {}
                for kk in [k]:
                    pass
                preds = {}
                for i in tgt:
                    p = tm.token_probs(feats[i][0], w)
                    preds[core[i]['pair_id']] = tm.run_block(p, feats[i][1], feats[i][2], th, gap, "snap" if snap else "plain")
                rows = [core[i] for i in tgt]
                m = c.r39.metrics(rows, lambda pr: preds[pr['pair_id']])
                c.add_counts(acc, m)
                entry['folds']['snap' if snap else 'plain'] = c.finish(acc)
            result[scheme][k] = entry
        # per-variant sums over the 5 target folds
        for variant in ('plain', 'snap'):
            acc = {}
            for k in range(5):
                block = result[scheme][k]['folds'][variant]
                for key, vals in block.items():
                    dst = acc.setdefault(key, {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
                    for field in ('tp', 'fp', 'fn', 'tn'):
                        dst[field] += vals[field]
            result[scheme][variant + '_sum'] = c.finish(acc)
    (c.WORK / 'result69.json').write_text(json.dumps(_ser(result), indent=1) + '\n', encoding='utf8')
    for scheme in result:
        for variant in ('plain', 'snap'):
            print(scheme, variant, 'SUM', c.fmt_row('', result[scheme][variant + '_sum']), flush=True)
            for k in range(5):
                print('   fold', k, c.fmt_row('', result[scheme][k]['folds'][variant]),
                      'lam', result[scheme][k]['lam'], 'gap', result[scheme][k]['gap'],
                      'th', result[scheme][k]['threshold'], flush=True)


def _as_metric(block):
    return block


def _ser(obj):
    if isinstance(obj, dict):
        return {k: _ser(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_ser(v) for v in obj]
    if isinstance(obj, c.Fraction):
        return f'{obj.numerator}/{obj.denominator}'
    return obj


if __name__ == '__main__':
    main()
