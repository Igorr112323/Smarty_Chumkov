"""Wave 69g frozen components: hashed char-4-gram novelty features and sparse logistic fit."""
import math
import re
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import candmodel as cm

NUM = re.compile(r"\d+(?:[.,]\d+)?")
CAP = re.compile(r"^[A-ZА-ЯЁ]")
MOD = 1 << 16


def grams(word):
    out = []
    w = f"<{word}>"
    for i in range(max(1, len(w) - 3)):
        out.append(w[i:i + 4])
    return out


def pair_vector(pair, doc):
    from spanver.module import TOKEN_RE, normalize, stem
    answer = pair["model_output"] or ""
    doc_stems = {stem(normalize(m.group(0)).lower()) for m in TOKEN_RE.finditer(pair["document_text"] or "")}
    doc_low = {normalize(m.group(0)).lower() for m in TOKEN_RE.finditer(pair["document_text"] or "")}
    doc_numbers = set()
    for t in doc_low:
        for m in NUM.finditer(t):
            doc_numbers.add(m.group(0).replace(",", "."))
    vec, novel, supported, unmatched_num, unmatched_cap, tokens = {}, 0, 0, 0, 0, 0
    for m in TOKEN_RE.finditer(answer):
        raw = m.group(0)
        low = normalize(raw).lower()
        st = stem(low)
        tokens += 1
        supported_here = st in doc_stems or doc.fuzzy(low) >= 0.80
        if supported_here:
            supported += 1
            prefix = "S:"
        else:
            novel += 1
            prefix = "N:"
        for g in grams(low):
            key = hash(prefix + g) % MOD
            vec[key] = vec.get(key, 0.0) + 1.0
        for num in NUM.findall(raw):
            if num.replace(",", ".") not in doc_numbers:
                unmatched_num += 1
        if CAP.match(raw) and m.start() > 0 and not supported_here:
            unmatched_cap += 1
    total = max(tokens, 1)
    scalars = {MOD + 1: novel / total, MOD + 2: math.log1p(novel), MOD + 3: math.log1p(tokens),
               MOD + 4: math.log1p(len(doc_stems)), MOD + 5: unmatched_num, MOD + 6: unmatched_cap}
    for k, v in scalars.items():
        vec[k] = float(v)
    return vec


def fit(vectors, y, lam=1.0, steps=30, lr=0.5):
    d = MOD + 7
    w = [0.0] * d
    n = max(len(y), 1)
    pos = sum(y) or 1.0
    neg = (len(y) - sum(y)) or 1.0
    sw = [n / (2 * pos) if t > 0 else n / (2 * neg) for t in y]
    for _ in range(steps):
        grad = [0.0] * d
        for vec, t, k in zip(vectors, y, sw):
            z = sum(w[i] * v for i, v in vec.items())
            p = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
            r = k * (p - t) / n
            for i, v in vec.items():
                grad[i] += r * v
        for i in range(d):
            if grad[i]:
                w[i] -= lr * (grad[i] + lam * w[i] / n) / (1.0 + lr * lam / n)
    return w


def score(w, vec):
    z = sum(w[i] * v for i, v in vec.items())
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
