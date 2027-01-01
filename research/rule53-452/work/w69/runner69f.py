"""Wave 69f: canonicalised-support veto + widening over delivered rule53 (plan6.md)."""
import json
import re
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import candmodel as cm

VGRID = (0.80, 0.85, 0.90, 0.95, 1.01)
SENT = re.compile(r"[^.!?\n]+[.!?]*")
NUM = re.compile(r"\d+(?:[.,]\d+)?")
MULT = (("млрд", 10 ** 9), ("млн", 10 ** 6), ("тыс", 10 ** 3))
MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7,
          "август": 8, "сентябр": 9, "октябр": 10, "ноябр": 11, "декабр": 12}
TRIG = lambda w: {w[i:i + 3] for i in range(max(1, len(w) - 2))}


def canonical_numbers(text):
    low = (text or "").lower().replace("\u00a0", " ")
    out = set()
    for m in NUM.finditer(low):
        raw = m.group(0)
        value = raw.replace(",", ".")
        out.add(value)
        tail = low[m.end():m.end() + 8]
        for word, mult in MULT:
            if tail.lstrip().startswith(word):
                try:
                    out.add(str(int(float(value.replace(" ", "")) * mult)))
                except ValueError:
                    pass
    for stem, num in MONTHS.items():
        if stem in low:
            out.add(f"month:{num}")
    return out


class Doc:
    def __init__(self, text):
        from spanver.module import TOKEN_RE, normalize, stem
        self._stem = stem
        self.tokens = [normalize(m.group(0)).lower() for m in TOKEN_RE.finditer(text or "")]
        self.stems = {stem(t) for t in self.tokens}
        self.numbers = canonical_numbers(text)
        self.prefix = {}
        for t in set(self.tokens):
            self.prefix.setdefault(t[:4], set()).add(t)
        self.grams = {t: TRIG(t) for t in set(self.tokens)}

    def fuzzy(self, word):
        g = TRIG(word)
        best = 0.0
        for other in self.prefix.get(word[:4], ()):
            og = self.grams[other]
            if og:
                inter = len(g & og)
                if inter:
                    best = max(best, inter / len(g | og))
        return best


def support(doc, piece):
    from spanver.module import TOKEN_RE, normalize, stem
    toks = [normalize(m.group(0)).lower() for m in TOKEN_RE.finditer(piece)]
    content = [t for t in toks if t not in cm.STOP]
    if not content:
        return 1.0
    nums = canonical_numbers(piece)
    num_missing = any(n not in doc.numbers for n in nums) if nums else False
    hit = 0
    for t in content:
        if stem(t) in doc.stems or t.isdigit() is False and doc.fuzzy(t) >= 0.80:
            hit += 1
    frac = hit / len(content)
    if num_missing:
        frac = min(frac, 0.79)
    return frac


def sentence_span(answer, span):
    a, b = span
    best = None
    for m in SENT.finditer(answer):
        piece = m.group(0)
        if not piece.strip():
            continue
        lead = len(piece) - len(piece.lstrip())
        trail = len(piece) - len(piece.rstrip())
        s, e = m.start() + lead, m.end() - 1 - trail
        if s <= b and a <= e:
            best = (s, e) if best is None else (min(best[0], s), max(best[1], e))
    return best or span


def run_mode(pair, spans, doc, v, mode):
    if not spans:
        return []
    answer = pair["model_output"] or ""
    first = spans[0]
    sup = support(doc, answer[first["start"]:first["end"] + 1])
    if sup >= v:
        return []
    if mode == 'F0' or mode == 'F1':
        return spans
    if mode == 'F2':
        s, e = sentence_span(answer, (first["start"], first["end"]))
        return [dict(first, start=s, end=e)]
    return [dict(first, start=0, end=len(answer) - 1)]


def main():
    core = c.load_core()
    raw = json.loads((c.ROOT / 'out/raw_cache.json').read_text(encoding='utf8'))['raws']
    idx = {p['pair_id']: i for i, p in enumerate(core)}
    base = [c.r53.transform(raw[i], p['model_output'], p['document_text']) for i, p in enumerate(core)]
    docs = [Doc(p['document_text']) for p in core]
    out = {}
    for scheme, folds in c.schemes(core).items():
        out[scheme] = {}
        for k in range(5):
            cal = [i for i, f in enumerate(folds) if f == (k + 1) % 5]
            tgt = [i for i, f in enumerate(folds) if f == k]

            def predictor(mode, v):
                def fn(pair):
                    i = idx[pair['pair_id']]
                    return run_mode(pair, base[i], docs[i], v, mode)
                return fn
            chosen = {}
            for mode in ('F1', 'F2', 'F3'):
                best = None
                for v in VGRID:
                    m = c.r39.metrics([core[i] for i in cal], predictor(mode, v))
                    tf = m['token_level']['fpr'] or 0.0
                    af = m['pair_existence']['fpr'] or 0.0
                    if tf > 0.30 or af > 0.30:
                        continue
                    crit = min(m['span_coverage']['f1'], m['token_level']['f1'], m['pair_existence']['f1'])
                    if best is None or crit > best[0]:
                        best = (crit, v)
                chosen[mode] = best[1] if best else 1.01
            entry = {'v': chosen}
            for mode in ('F0', 'F1', 'F2', 'F3'):
                v = chosen.get(mode, 1.01)
                m = c.r39.metrics([core[i] for i in tgt], predictor(mode, v))
                acc = {}
                c.add_counts(acc, m)
                entry[mode] = c.finish(acc)
            out[scheme][k] = entry
        for mode in ('F0', 'F1', 'F2', 'F3'):
            acc = {}
            for k in range(5):
                for key, vals in out[scheme][k][mode].items():
                    dst = acc.setdefault(key, {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
                    for f in ('tp', 'fp', 'fn', 'tn'):
                        dst[f] += vals[f]
            out[scheme][mode + '_sum'] = c.finish(acc)
    (c.WORK / 'result69f.json').write_text(json.dumps(ser(out), indent=1) + '\n', encoding='utf8')
    for scheme in out:
        for mode in ('F0', 'F1', 'F2', 'F3'):
            print(scheme, mode, 'SUM', c.fmt_row('', out[scheme][mode + '_sum']), flush=True)
            for k in range(5):
                print('   fold', k, c.fmt_row('', out[scheme][k][mode]), 'v', out[scheme][k]['v'].get(mode, 1.01), flush=True)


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
