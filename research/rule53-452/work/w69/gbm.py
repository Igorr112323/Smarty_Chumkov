"""Deterministic pure-stdlib gradient-boosted stumps/trees on logistic loss (wave 69e)."""
import math


def sigmoid(z):
    if z < -30:
        return 0.0
    if z > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def _best_split(X, r, idx, min_leaf):
    base = sum(r[i] for i in idx) / len(idx)
    best = (None, None, 0.0)
    best_gain = 1e-9
    d = len(X[0])
    for j in range(d):
        order = sorted(idx, key=lambda i: (X[i][j], i))
        left, left_sum = 0, 0.0
        total = sum(r[i] for i in idx)
        for k in range(len(order) - 1):
            i = order[k]
            left += 1
            left_sum += r[i]
            if X[order[k]][j] == X[order[k + 1]][j]:
                continue
            if left < min_leaf or len(order) - left < min_leaf:
                continue
            lmean = left_sum / left
            rmean = (total - left_sum) / (len(order) - left)
            gain = left * (lmean - base) ** 2 + (len(order) - left) * (rmean - base) ** 2
            if gain > best_gain:
                best_gain = gain
                best = (j, (X[order[k]][j] + X[order[k + 1]][j]) / 2, base)
    return best


def _build(X, r, idx, depth, min_leaf, max_depth):
    if depth >= max_depth or len(idx) < 2 * min_leaf:
        return ("leaf", sum(r[i] for i in idx) / max(len(idx), 1))
    j, th, base = _best_split(X, r, idx, min_leaf)
    if j is None:
        return ("leaf", base)
    left = [i for i in idx if X[i][j] <= th]
    right = [i for i in idx if X[i][j] > th]
    if not left or not right:
        return ("leaf", base)
    return ("split", j, th, _build(X, r, left, depth + 1, min_leaf, max_depth),
            _build(X, r, right, depth + 1, min_leaf, max_depth))


def _predict_tree(node, row):
    while node[0] == "split":
        node = node[3] if row[node[1]] <= node[2] else node[4]
    return node[1]


def fit(X, y, trees=150, depth=3, lr=0.1, min_leaf=20, weights=None):
    n = len(X)
    pos = sum(y) or 1.0
    neg = (n - sum(y)) or 1.0
    sw = weights or [n / (2 * pos) if v > 0 else n / (2 * neg) for v in y]
    p0 = sum(v for v in y) / n
    base = math.log(p0 / (1 - p0)) if 0 < p0 < 1 else 0.0
    f = [base] * n
    model = [base]
    for _ in range(trees):
        r = [sw[i] * (y[i] - sigmoid(f[i])) for i in range(n)]
        tree = _build(X, r, list(range(n)), 0, min_leaf, depth)
        model.append(tree)
        for i in range(n):
            f[i] += lr * _predict_tree(tree, X[i])
    return model


def predict(model, row, lr=0.1):
    f = model[0]
    for tree in model[1:]:
        f += lr * _predict_tree(tree, row)
    return sigmoid(f)
