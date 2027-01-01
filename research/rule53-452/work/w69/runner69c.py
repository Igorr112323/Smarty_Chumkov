"""Wave 69c runner: plan3.md. Train-only; per-fold counters plus sums; no val/M7/M8."""
import json
import math
import sys
import time

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import candmodel as cm
import features69 as F
import runner69b as R
import tokenmodel as tm

LAM = 1.0
STEPS = 40
LR = 0.5
THETAS = tuple(round(0.05 + 0.05 * i, 2) for i in range(19))
SYNTHETIC = {"ru_clause_gen_v19", "rushallu_style_v26_regenerated"}


def doc_keys(row):
    from tools.data_quality import document_keys
    return document_keys(row)


def fit(X, y):
    mu, sd = R.standardize(X)
    return R.fit_gd(R.apply_std(X, mu, sd), y, LAM, steps=STEPS, lr=LR), mu, sd


def score(rows_feats, w, mu, sd):
    out = []
    for row in rows_feats:
        z = sum((a - m) / s * b for a, m, s, b in zip(row, mu, sd, w))
        out.append(R.sigmoid(z))
    return out


def choose_theta(core, blocks, scores, cal, variant):
    best, fallback = None, None
    for th in THETAS:
        preds = {core[i]['pair_id']: emit(core[i], blocks[i], scores[i], th, variant) for i in cal}
        m = c.r39.metrics([core[i] for i in cal], lambda pr: preds[pr['pair_id']])
        cov, tokf = m['span_coverage']['f1'], m['token_level']['f1']
        ansf = m['pair_existence']['f1']
        tfpr = m['token_level']['fpr'] or 0.0
        afpr = m['pair_existence']['fpr'] or 0.0
        over = max(tfpr - 0.30, afpr - 0.30)
        if tfpr <= 0.30 and afpr <= 0.30:
            crit = min(cov, tokf, ansf)
            if best is None or crit > best[0] + 1e-12:
                best = (crit, th, tfpr, afpr, cov, tokf, ansf)
        if fallback is None or over < fallback[0] - 1e-12:
            fallback = (over, th, tfpr, afpr, cov, tokf, ansf)
    return best, fallback


def emit(pair, block, scores, th, variant):
    if not scores:
        return []
    limit = len(block[1]) if variant == 'B2' else block[4]
    idx = [i for i in range(limit)]
    best = max(idx, key=lambda i: (scores[i], -block[1][i][0]))
    if scores[best] < th:
        return []
    a, b = block[1][best]
    return [span_dict(block, a, b, scores[best])]


def span_dict(block, a, b, score):
    answer, meta, feats, rows, _ = block
    piece = answer[a:b + 1]
    inside = [r for r in rows if r['t']['start'] >= a and r['t']['end'] <= b]
    overlap = sum(r['global'] for r in inside) / max(len(inside), 1)
    low = piece.lower()
    f = {'number': 1.0 if cm.NUMBER_RE.search(piece) else 0.0,
         'entity': 1.0 if cm.CAP_RE.search(piece.lstrip()) else 0.0,
         'uncertainty': 1.0 if any(w in low for w in ('возможно', 'вероятно', 'неизвестн', 'около', 'примерно')) else 0.0,
         'negation': 1.0 if any(w in low for w in (' не ', ' нет ', 'никогда', 'кроме', 'лишь', 'только')) else 0.0,
         'doc_overlap': round(overlap, 6)}
    kind = 'number' if f['number'] else ('contradiction' if overlap >= 0.999 else 'unsupported_addition')
    return {'start': a, 'end': b, 'type': kind, 'score': round(min(max(score, 0.0), 1.0), 6),
            'features': f}


def main():
    t0 = time.perf_counter()
    core = c.load_core()
    all_rows = [json.loads(line) for line in (c.ROOT / 'out/data/train.jsonl').open(encoding='utf8') if line.strip()]
    syn = [r for r in all_rows if r['source_dataset'] in SYNTHETIC]
    raw = json.loads((c.ROOT / 'out/raw_cache.json').read_text(encoding='utf8'))['raws']
    rule53_span = []
    for i, p in enumerate(core):
        out = c.r53.transform(raw[i], p['model_output'], p['document_text'])
        span = (out[0]['start'], out[0]['end']) if out else None
        rule53_span.append(span)
    core_blocks = [F.block(p, extra=(rule53_span[i],) if rule53_span[i] else ()) for i, p in enumerate(core)]
    print('core blocks', round(time.perf_counter() - t0, 1), 's', flush=True)
    syn_blocks = [F.block(r) for r in syn]
    print('all blocks', round(time.perf_counter() - t0, 1), 's', flush=True)
    core_y = [[cm.candidate_label(p, a, b) for a, b in blk[1][:blk[4]]] for p, blk in zip(core, core_blocks)]
    syn_y = [[cm.candidate_label(r, a, b) for a, b in blk[1]] for r, blk in zip(syn, syn_blocks)]
    graph = c.nested_graph(core, seed=20261203)
    core_docs = [doc_keys(p) for p in core]
    out = {}
    for scheme, folds in c.schemes(core).items():
        out[scheme] = {}
        for k in range(5):
            a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
            cal = [i for i, f in enumerate(folds) if f == (k + 1) % 5]
            tgt = [i for i, f in enumerate(folds) if f == k]
            excluded = set().union(*(core_docs[i] for i in cal + tgt))
            keep_syn = [j for j, r in enumerate(syn) if not (doc_keys(r) & excluded)]
            X = [row for i in a for row in core_blocks[i][2]]
            y = [v for i in a for v in core_y[i]]
            for j in keep_syn:
                X.extend(syn_blocks[j][2])
                y.extend(syn_y[j])
            w, mu, sd = fit(X, y)
            sc = {i: score(core_blocks[i][2], w, mu, sd) for i in set(cal + tgt)}
            entry = {'lambda': LAM, 'syn_rows': len(keep_syn), 'train_candidates': len(X),
                     'train_pos': int(sum(y)), 'theta': {}, 'B1': {}, 'B2': {}, 'cal': {}}
            for variant in ('B1', 'B2'):
                best, fb = choose_theta(core, core_blocks, sc, cal, variant)
                use = best if best is not None else None
                entry['cal'][variant] = {'feasible': best is not None,
                                         'chosen': (best if best else fb)}
                th = (best if best else fb)[1]
                entry['theta'][variant] = th
                if variant == 'B1':
                    preds = {core[i]['pair_id']: emit(core[i], core_blocks[i], sc[i], th, 'B1') for i in tgt}
                    m = c.r39.metrics([core[i] for i in tgt], lambda pr: preds[pr['pair_id']])
                    acc = {}
                    c.add_counts(acc, m)
                    entry['B1'] = c.finish(acc)
                else:
                    preds = {core[i]['pair_id']: emit(core[i], core_blocks[i], sc[i], th, 'B2') for i in tgt}
                    m = c.r39.metrics([core[i] for i in tgt], lambda pr: preds[pr['pair_id']])
                    acc = {}
                    c.add_counts(acc, m)
                    entry['B2'] = c.finish(acc)
            out[scheme][k] = entry
            print(scheme, 'fold', k, 'done', round(time.perf_counter() - t0, 1), 's', flush=True)
        for variant in ('B1', 'B2'):
            acc = {}
            for k in range(5):
                for key, vals in out[scheme][k][variant].items():
                    dst = acc.setdefault(key, {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
                    for f in ('tp', 'fp', 'fn', 'tn'):
                        dst[f] += vals[f]
            out[scheme][variant + '_sum'] = c.finish(acc)
    (c.WORK / 'result69c.json').write_text(json.dumps(R.ser(out), indent=1) + '\n', encoding='utf8')
    for scheme in out:
        for variant in ('B1', 'B2'):
            print(scheme, variant, 'SUM', c.fmt_row('', out[scheme][variant + '_sum']), flush=True)
            for k in range(5):
                e = out[scheme][k]
                print('   fold', k, c.fmt_row('', e[variant]), 'th', e['theta'][variant],
                      'feasible', e['cal'][variant]['feasible'], 'syn', e['syn_rows'], flush=True)


if __name__ == '__main__':
    main()
