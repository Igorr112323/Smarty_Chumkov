"""Wave 69e: E1/E2 span widening over delivered rule53. Train-only; per-fold counters and sums."""
import json
import re
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c

TAUS = (0.0, 0.60, 0.70, 0.74, 0.78, 0.82, 0.86, 0.90, 0.94, 0.98)
SENT = re.compile(r"[^.!?\n]+[.!?]*")


def sentence_union(answer, span):
    a, b = span
    picked = []
    for m in SENT.finditer(answer):
        piece = m.group(0)
        lead = len(piece) - len(piece.lstrip())
        trail = len(piece) - len(piece.rstrip())
        if not piece.strip():
            continue
        s = m.start() + lead
        e = m.end() - 1 - trail
        if s <= b and a <= e:
            picked.append((s, e))
    if not picked:
        return span
    return (min(s for s, _ in picked), max(e for _, e in picked))


def widen(pair, spans, tau, mode):
    if not spans:
        return []
    answer = pair["model_output"] or ""
    risk = max(s["risk"] for s in spans)
    if risk < tau:
        return spans
    if mode == "E1":
        return [dict(spans[0], start=0, end=len(answer) - 1)]
    a, b = sentence_union(answer, (spans[0]["start"], spans[0]["end"]))
    return [dict(spans[0], start=a, end=b)]


def main():
    core = c.load_core()
    raw = json.loads((c.ROOT / 'out/raw_cache.json').read_text(encoding='utf8'))['raws']
    idx = {p['pair_id']: i for i, p in enumerate(core)}
    base_spans = [c.r53.transform(raw[i], p['model_output'], p['document_text']) for i, p in enumerate(core)]

    def predictor(mode, tau):
        def fn(pair):
            spans = base_spans[idx[pair['pair_id']]]
            return spans if mode == 'E0' else widen(pair, spans, tau, mode)
        return fn

    schemes = c.schemes(core)
    out = {}
    for scheme, folds in schemes.items():
        out[scheme] = {}
        for k in range(5):
            cal = [p for i, p in enumerate(core) if folds[i] == (k + 1) % 5]
            tgt = [p for i, p in enumerate(core) if folds[i] == k]
            chosen = {}
            for mode in ('E1', 'E2'):
                best = None
                for tau in TAUS:
                    m = c.r39.metrics(cal, predictor(mode, tau))
                    tf = m['token_level']['fpr'] or 0.0
                    af = m['pair_existence']['fpr'] or 0.0
                    if tf > 0.30 or af > 0.30:
                        continue
                    crit = min(m['span_coverage']['f1'], m['token_level']['f1'], m['pair_existence']['f1'])
                    if best is None or crit > best[0]:
                        best = (crit, tau)
                chosen[mode] = best[1] if best else TAUS[0]
            entry = {'tau': chosen}
            for mode in ('E0', 'E1', 'E2'):
                tau = chosen.get(mode, 0.0)
                m = c.r39.metrics(tgt, predictor(mode, tau))
                acc = {}
                c.add_counts(acc, m)
                entry[mode] = c.finish(acc)
            out[scheme][k] = entry
        for mode in ('E0', 'E1', 'E2'):
            acc = {}
            for k in range(5):
                for key, vals in out[scheme][k][mode].items():
                    dst = acc.setdefault(key, {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
                    for f in ('tp', 'fp', 'fn', 'tn'):
                        dst[f] += vals[f]
            out[scheme][mode + '_sum'] = c.finish(acc)
    (c.WORK / 'result69e.json').write_text(json.dumps(ser(out), indent=1) + '\n', encoding='utf8')
    for scheme in out:
        for mode in ('E0', 'E1', 'E2'):
            print(scheme, mode, 'SUM', c.fmt_row('', out[scheme][mode + '_sum']), flush=True)
            for k in range(5):
                print('   fold', k, c.fmt_row('', out[scheme][k][mode]),
                      'tau', out[scheme][k]['tau'].get(mode, 0.0), flush=True)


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
