"""Wave 69g runner: plan7.md. Train-only; per-fold counters and sums."""
import json
import re
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
import candmodel as cm
import subword69 as sw
import runner69c as R3

VGRID = tuple(round(0.10 + 0.05 * i, 2) for i in range(11))
SENT = re.compile(r"[^.!?\n]+[.!?]*")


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


def main():
    core = c.load_core()
    rows_all = [json.loads(l) for l in (c.ROOT / 'out/data/train.jsonl').open(encoding='utf8') if l.strip()]
    syn = [r for r in rows_all if r['source_dataset'] in R3.SYNTHETIC]
    raw = json.loads((c.ROOT / 'out/raw_cache.json').read_text(encoding='utf8'))['raws']
    idx = {p['pair_id']: i for i, p in enumerate(core)}
    base = [c.r53.transform(raw[i], p['model_output'], p['document_text']) for i, p in enumerate(core)]
    core_docs = [cm.Doc(p['document_text']) for p in core] if hasattr(cm, 'Doc') else None
    from subword69 import pair_vector  # noqa: F401
    docs = [None] * len(core)
    vecs = []
    for i, p in enumerate(core):
        vecs.append(pair_vector(p, cm.Doc(p['document_text'])))
    syn_vecs = [pair_vector(r, cm.Doc(r['document_text'])) for r in syn]
    syn_y = [1.0 if r['spans'] else 0.0 for r in syn]
    y_core = [1.0 if p['spans'] else 0.0 for p in core]
    from tools.data_quality import document_keys
    out = {}
    for scheme, folds in c.schemes(core).items():
        out[scheme] = {}
        for k in range(5):
            a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
            cal = [i for i, f in enumerate(folds) if f == (k + 1) % 5]
            tgt = [i for i, f in enumerate(folds) if f == k]
            excluded = set().union(*(document_keys(core[i]) for i in cal + tgt))
            keep = [j for j, r in enumerate(syn) if not (document_keys(r) & excluded)]
            X = [vecs[i] for i in a] + [syn_vecs[j] for j in keep]
            y = [y_core[i] for i in a] + [syn_y[j] for j in keep]
            w = sw.fit(X, y)
            probs = {i: sw.score(w, vecs[i]) for i in set(cal + tgt)}
            chosen = {}
            for mode in ('G1', 'G2'):
                best = None
                for v in VGRID:
                    def pred(pair, v=v, mode=mode):
                        i = idx[pair['pair_id']]
                        spans = base[i]
                        if not spans or probs[i] < v:
                            return []
                        if mode == 'G2':
                            s, e = sentence_span(pair['model_output'] or '', (spans[0]['start'], spans[0]['end']))
                            return [dict(spans[0], start=s, end=e)]
                        return spans
                    m = c.r39.metrics([core[i] for i in cal], pred)
                    tf = m['token_level']['fpr'] or 0.0
                    af = m['pair_existence']['fpr'] or 0.0
                    if tf > 0.30 or af > 0.30:
                        continue
                    crit = min(m['span_coverage']['f1'], m['token_level']['f1'], m['pair_existence']['f1'])
                    if best is None or crit > best[0]:
                        best = (crit, v)
                chosen[mode] = best[1] if best else 0.0
            entry = {'v': chosen, 'syn': len(keep), 'mean_p_pos': None}
            pos = [probs[i] for i in tgt if core[i]['spans']]
            neg = [probs[i] for i in tgt if not core[i]['spans']]
            entry['mean_p_pos'] = round(sum(pos) / max(len(pos), 1), 4)
            entry['mean_p_neg'] = round(sum(neg) / max(len(neg), 1), 4)
            for mode in ('G0', 'G1', 'G2'):
                v = chosen.get(mode, 0.0)

                def pred(pair, v=v, mode=mode):
                    i = idx[pair['pair_id']]
                    spans = base[i]
                    if mode == 'G0':
                        return spans
                    if not spans or probs[i] < v:
                        return []
                    if mode == 'G2':
                        s, e = sentence_span(pair['model_output'] or '', (spans[0]['start'], spans[0]['end']))
                        return [dict(spans[0], start=s, end=e)]
                    return spans
                m = c.r39.metrics([core[i] for i in tgt], pred)
                acc = {}
                c.add_counts(acc, m)
                entry[mode] = c.finish(acc)
            out[scheme][k] = entry
            print(scheme, 'fold', k, 'v', entry['v'], 'p_pos', entry['mean_p_pos'], 'p_neg', entry['mean_p_neg'], flush=True)
        for mode in ('G0', 'G1', 'G2'):
            acc = {}
            for k in range(5):
                for key, vals in out[scheme][k][mode].items():
                    dst = acc.setdefault(key, {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
                    for f in ('tp', 'fp', 'fn', 'tn'):
                        dst[f] += vals[f]
            out[scheme][mode + '_sum'] = c.finish(acc)
    (c.WORK / 'result69g.json').write_text(json.dumps(ser(out), indent=1) + '\n', encoding='utf8')
    for scheme in out:
        for mode in ('G0', 'G1', 'G2'):
            print(scheme, mode, 'SUM', c.fmt_row('', out[scheme][mode + '_sum']), flush=True)
            for k in range(5):
                print('   fold', k, c.fmt_row('', out[scheme][k][mode]), 'v', out[scheme][k]['v'].get(mode, 0.0), flush=True)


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
