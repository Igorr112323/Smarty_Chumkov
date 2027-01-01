"""Diagnostic only (no variant selection): pair-level discrimination of the candidate ranker."""
import sys
sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import candmodel as cm
import runner69b as R

core = c.load_core()
blocks = [cm.pair_block(p) for p in core]
labels = [[cm.candidate_label(p, a, b) for a, b in blk[1]] for p, blk in zip(core, blocks)]
graph = c.nested_graph(core, seed=20261203)
doc_ids = {}
for gid, inds in enumerate(graph['source_component_indices']):
    for i in inds:
        doc_ids[i] = gid
folds = c.schemes(core)['v7']


def auc(scores, labels):
    n = len(scores)
    order = sorted(range(n), key=lambda i: (scores[i], i))
    rank = [0] * n
    for r, i in enumerate(order):
        rank[i] = r + 1
    pos = sum(labels)
    neg = n - pos
    return (sum(rank[i] for i in range(n) if labels[i] > 0) / pos - (pos + 1) / 2) / neg


for balance in (True, False):
    scores, ys = [], []
    for k in range(5):
        a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
        tgt = [i for i, f in enumerate(folds) if f == k]
        X = [r for i in a for r in blocks[i][2]]
        y = [v for i in a for v in labels[i]]
        mu, sd = R.standardize(X)
        if balance:
            w = R.fit_gd(R.apply_std(X, mu, sd), y, 10.0)
        else:
            w = R.fit_gd(R.apply_std(X, mu, sd), [v * 0.2 for v in y], 10.0, steps=120, lr=0.3)
        for i in tgt:
            Xi = R.apply_std(blocks[i][2], mu, sd)
            s = [R.sigmoid(sum(p * q for p, q in zip(row, w))) for row in Xi]
            scores.append(max(s) if s else 0.0)
            ys.append(1 if core[i]['spans'] else 0)
    print('balanced' if balance else 'natural ', 'pair-level AUC', round(auc(scores, ys), 4),
          'flagged@0.5', sum(1 for s in scores if s >= 0.5), 'positives', sum(ys))
