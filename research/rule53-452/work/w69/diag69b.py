"""Diagnostic (no selection): score quality of the 40-column ranker on v7 folds."""
import json
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import candmodel as cm
import features69 as F
import runner69b as R
import runner69c as R3

core = c.load_core()
rows_all = [json.loads(l) for l in (c.ROOT / 'out/data/train.jsonl').open(encoding='utf8') if l.strip()]
syn = [r for r in rows_all if r['source_dataset'] in R3.SYNTHETIC]
core_blocks = [F.block(p) for p in core]
syn_blocks = [F.block(r) for r in syn]
core_y = [[cm.candidate_label(p, a, b) for a, b in blk[1]] for p, blk in zip(core, core_blocks)]
syn_y = [[cm.candidate_label(r, a, b) for a, b in blk[1]] for r, blk in zip(syn, syn_blocks)]
folds = c.schemes(core)['v7']


def auc(pairs):
    pairs = sorted(pairs)
    n = len(pairs)
    pos = sum(1 for _, l in pairs if l > 0)
    neg = n - pos
    rk = 0.0
    i = 0
    s = 0.0
    while i < n:
        j = i
        while j + 1 < n and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            if pairs[k][1] > 0:
                s += avg
        i = j + 1
    return (s / pos - (pos + 1) / 2) / neg if pos and neg else float('nan')


for k in range(5):
    a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
    tgt = [i for i, f in enumerate(folds) if f == k]
    X = [r for i in a for r in core_blocks[i][2]]
    y = [v for i in a for v in core_y[i]]
    for j in range(len(syn)):
        X.extend(syn_blocks[j][2]); y.extend(syn_y[j])
    w, mu, sd = R3.fit(X, y)
    cand_pairs, pair_pairs = [], []
    for i in tgt:
        sc = R3.score(core_blocks[i][2], w, mu, sd)
        for s, l in zip(sc, core_y[i]):
            cand_pairs.append((round(s, 6), l))
        pair_pairs.append((max(sc) if sc else 0.0, 1 if core[i]['spans'] else 0))
    print('fold', k, 'cand AUC', round(auc(cand_pairs), 4), 'pair AUC', round(auc(pair_pairs), 4),
          'n_cand', len(cand_pairs), 'pos_frac', round(sum(l for _, l in cand_pairs) / len(cand_pairs), 3),
          'score p50/p90', round(sorted(s for s, _ in cand_pairs)[len(cand_pairs) // 2], 3),
          round(sorted(s for s, _ in cand_pairs)[int(len(cand_pairs) * 0.9)], 3), flush=True)
