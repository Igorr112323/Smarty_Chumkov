import math
import re

from spanver.module import TOKEN_RE, stem, NEGATION_WORDS, UNCERTAINTY_WORDS, marker_offsets, normalize

SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]*")
CAP_RE = re.compile(r"^[A-ZА-ЯЁ]")
DIGIT_RE = re.compile(r"\d")
FEATURE_COLUMNS = (
    "bias", "exact", "stem", "jaccard", "covered", "number_missing", "entity_missing",
    "negation", "uncertainty", "bigram_support", "rel_position", "log_len",
)
RUN_COLUMNS = (
    "bias", "mean_p", "max_p", "flagged_frac", "uncovered_number_frac", "uncovered_entity_frac",
    "negation_mismatch", "uncertainty_flag", "doc_overlap_mean", "run_token_frac", "run_position",
    "log_run_chars",
)


def trigrams(word):
    return {word[i:i + 3] for i in range(max(1, len(word) - 2))}


class DocIndex:
    def __init__(self, document_text):
        raw = document_text or ""
        self.text = raw
        toks = [(normalize(m.group(0)), m.start(), m.end() - 1) for m in TOKEN_RE.finditer(raw)]
        self.tokens = toks
        self.low = {t.lower() for t, _, _ in toks}
        self.stems = {stem(t.lower()) for t, _, _ in toks}
        self.numbers = {t.lower() for t, _, _ in toks if DIGIT_RE.search(t)}
        self.grams = {w: trigrams(w) for w in self.low}
        self.prefix = {}
        for w in self.low:
            self.prefix.setdefault(w[:4], set()).add(w)
        st = [stem(t.lower()) for t, _, _ in toks]
        self.bigrams = {(st[i], st[i + 1]) for i in range(len(st) - 1)}

    def jaccard(self, word):
        g = trigrams(word)
        best = 0.0
        for other in self.prefix.get(word[:4], ()):
            og = self.grams[other]
            if not og:
                continue
            inter = len(g & og)
            if inter:
                best = max(best, inter / len(g | og))
        return best


def pair_features(pair):
    """Per-answer-token features + token spans. Label-blind."""
    answer = pair["model_output"] or ""            # coordinates stay on the original answer
    doc = DocIndex(pair["document_text"])
    toks = [(normalize(m.group(0)), m.start(), m.end() - 1) for m in TOKEN_RE.finditer(answer)]
    neg = marker_offsets(answer, NEGATION_WORDS)
    unc = marker_offsets(answer, UNCERTAINTY_WORDS)
    feats, spans = [], []
    prev_stem = None
    n = len(toks) or 1
    for i, (tok, a, b) in enumerate(toks):
        low = tok.lower()
        st = stem(low)
        exact = 1.0 if low in doc.low else 0.0
        stm = 1.0 if st in doc.stems else 0.0
        jac = 0.0 if exact else doc.jaccard(low)
        covered = 1.0 if (exact or stm or jac >= 0.5) else 0.0
        number_missing = 1.0 if (DIGIT_RE.search(tok) and low not in doc.numbers) else 0.0
        entity_missing = 1.0 if (CAP_RE.match(tok) and a > 0 and not covered) else 0.0
        negation = 1.0 if any(l - 12 <= a <= r + 12 for l, r in neg) else 0.0
        uncertainty = 1.0 if any(l - 25 <= a <= r + 25 for l, r in unc) else 0.0
        bigram = 1.0 if (prev_stem is not None and (prev_stem, st) in doc.bigrams) else 0.0
        rel = i / n
        log_len = math.log1p(b - a + 1)
        feats.append([1.0, exact, stm, jac, covered, number_missing, entity_missing,
                      negation, uncertainty, bigram, rel, log_len])
        spans.append((a, b))
        prev_stem = st
    return feats, spans, answer


def gold_labels(pair, spans):
    """Token positive = token covered by a gold span (either endpoint inside, protocol section 3)."""
    y = [0.0] * len(spans)
    for s in pair["spans"]:
        for i, (a, b) in enumerate(spans):
            if (s["start"] <= a <= s["end"]) or (s["start"] <= b <= s["end"]):
                y[i] = 1.0
    return y


def sigmoid(z):
    if z < -30:
        return 0.0
    if z > 30:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def class_weights(y):
    pos = float(sum(y))
    neg = float(len(y) - pos)
    if pos == 0 or neg == 0:
        return [1.0] * len(y)
    wp, wn = len(y) / (2 * pos), len(y) / (2 * neg)
    return [wp if v > 0 else wn for v in y]


def _objective(X, y, w, lam, sw):
    total = 0.0
    for row, t, k in zip(X, y, sw):
        p = sigmoid(sum(a * b for a, b in zip(row, w)))
        total += k * (t * math.log(p + 1e-12) + (1 - t) * math.log(1 - p + 1e-12))
    reg = lam * sum(v * v for v in w[1:]) / 2
    return -total / max(len(y), 1) + reg / max(len(y), 1)


def fit_logistic(X, y, lam, sw, iters=40):
    """Deterministic full-batch Newton steps with backtracking; pure stdlib."""
    d = len(X[0]) if X else 1
    w = [0.0] * d
    n = max(len(y), 1)
    for _ in range(iters):
        grad = [0.0] * d
        hess = [[0.0] * d for _ in range(d)]
        for row, t, k in zip(X, y, sw):
            z = sum(a * b for a, b in zip(row, w))
            p = sigmoid(z)
            r = k * (p - t) / n
            h = k * p * (1 - p) / n
            for i in range(d):
                grad[i] += r * row[i]
                hi = h * row[i]
                for j in range(d):
                    hess[i][j] += hi * row[j]
        for i in range(1, d):
            grad[i] += lam * w[i] / n
            hess[i][i] += lam / n
        for i in range(d):
            hess[i][i] += 1e-9
        step = _solve(hess, grad)
        if step is None:
            break
        obj = _objective(X, y, w, lam, sw)
        t = 1.0
        improved = False
        for _ in range(20):
            cand = [a - t * b for a, b in zip(w, step)]
            if _objective(X, y, cand, lam, sw) <= obj:
                w = cand
                improved = True
                break
            t *= 0.5
        if not improved:
            break
    return w


def _solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            return None
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for r in range(n):
            if r != col and M[r][col]:
                f = M[r][col] / pv
                for c in range(col, n + 1):
                    M[r][c] -= f * M[col][c]
    return [M[i][n] / M[i][i] for i in range(n)]


def token_probs(feats, w):
    return [sigmoid(sum(a * b for a, b in zip(row, w))) for row in feats]


def decode(p, spans, threshold, gap):
    """Contiguous runs of flagged tokens; gaps of <= gap unflagged tokens tolerated."""
    flag = [v >= threshold for v in p]
    runs = []
    i, n = 0, len(flag)
    while i < n:
        if not flag[i]:
            i += 1
            continue
        j = last = i
        while j + 1 < n:
            if flag[j + 1]:
                j += 1
                last = j
            else:
                nxt = None
                for k in range(1, gap + 1):
                    if j + 1 + k < n and flag[j + 1 + k]:
                        nxt = j + 1 + k
                        break
                if nxt is None:
                    break
                j = last = nxt
        runs.append((i, last))
        i = last + 1
    if not runs:
        return []
    best = max(runs, key=lambda r: (sum(p[r[0]:r[1] + 1]) / (r[1] - r[0] + 1), -r[0]))
    return [(spans[best[0]][0], spans[best[1]][1])]


def snap_sentence(answer, span):
    a, b = span
    for m in SENTENCE_RE.finditer(answer):
        if m.start() <= a and b <= m.end() - 1:
            piece = m.group(0)
            lead = len(piece) - len(piece.lstrip())
            trail = len(piece) - len(piece.rstrip())
            return (m.start() + lead, m.end() - 1 - trail)
    return span


TYPE_PRIOR = ((DIGIT_RE, "number"), (None, "unsupported_addition"))


def span_type(answer, a, b, doc_covered_all, p):
    piece = answer[a:b + 1]
    if DIGIT_RE.search(piece):
        return "number"
    if doc_covered_all >= 0.999:
        return "contradiction"
    return "unsupported_addition"


def run_block(p, spans, answer, threshold, gap, snap, kind="plain"):
    """Decoded spans as evaluator span dicts: inclusive coordinates, type, score, five features."""
    pred = decode(p, spans, threshold, gap)
    if kind == "snap":
        pred = [snap_sentence(answer, s) for s in pred]
    out = []
    for a, b in pred:
        inside = [v for v, sp in zip(p, spans) if sp[0] >= a and sp[1] <= b]
        flagged = [v for v in inside if v >= threshold]
        score = sum(flagged) / len(flagged) if flagged else 0.0
        covered = len(flagged) / len(inside) if inside else 0.0
        piece = answer[a:b + 1]
        feats = {
            "number": 1.0 if DIGIT_RE.search(piece) else 0.0,
            "entity": 1.0 if CAP_RE.search(piece.lstrip()) else 0.0,
            "uncertainty": 1.0 if any(w in piece.lower() for w in ("возможно", "вероятно", "неизвестн")) else 0.0,
            "negation": 1.0 if any(w in piece.lower() for w in ("не ", "нет ", "никогда", "кроме")) else 0.0,
            "doc_overlap": round(1.0 - covered, 6),
        }
        out.append({"start": a, "end": b, "type": span_type(answer, a, b, 0.0, p),
                    "score": round(min(max(score, 0.0), 1.0), 6), "features": feats})
    return out
