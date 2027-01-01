"""Assemble wave-69 counters (train-only folds) into outputs/wave69/counters.json."""
import json
import sys
from fractions import Fraction
from pathlib import Path

WORK = Path(__file__).resolve().parent
OUT = WORK.parents[1] / 'outputs/wave69'
KEYS = ('span_coverage', 'span_coverage_1to1', 'span_strict', 'token_level', 'pair_existence',
        'fragment_candidate_level')


def load(name):
    path = WORK / name
    return json.loads(path.read_text(encoding='utf8')) if path.exists() else None


def block(entry, variant, raw):
    """entry holds finished blocks; raw gives the integer counters."""
    out = {}
    for key in KEYS:
        v = entry[variant][key]
        tp, fp, fn, tn = raw[key]['tp'], raw[key]['fp'], raw[key]['fn'], raw[key]['tn']
        row = {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
               'precision': str(Fraction(tp, tp + fp)) if tp + fp else '0',
               'recall': str(Fraction(tp, tp + fn)) if tp + fn else '0',
               'f1': str(Fraction(2 * tp, 2 * tp + fp + fn) if 2 * tp + fp + fn else Fraction(0)),
               'fpr': (str(Fraction(fp, fp + tn)) if tn else None)}
        out[key] = row
    return out


def main():
    data = {}
    for name, tags in (('result69b.json', ('A1', 'A2')),
                       ('result69c.json', ('B1', 'B2')),
                       ('result69e.json', ('E0', 'E1', 'E2')),
                       ('result69f.json', ('F0', 'F1', 'F2', 'F3')),
                       ('result69g.json', ('G0', 'G1', 'G2'))):
        obj = load(name)
        if obj is None:
            continue
        data[name] = obj
    agg = {}
    for name, obj in data.items():
        for scheme in ('v7', 'gkf'):
            if scheme not in obj:
                continue
            for variant in obj[scheme]:
                if not variant.endswith('_sum') and variant in ('plain', 'snap', 'A1', 'A2', 'B1', 'B2'):
                    pass
            for variant in [k for k in obj[scheme] if k.endswith('_sum')]:
                base = variant[:-4]
                rows = {}
                for key in KEYS:
                    tot = {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0}
                    for k in range(5):
                        b = obj[scheme][str(k)][base][key]
                        for f in ('tp', 'fp', 'fn', 'tn'):
                            tot[f] += b[f]
                    rows[key] = tot
                agg[f'{name}:{scheme}:{base}'] = rows
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'counters.json').write_text(json.dumps(agg, indent=1) + '\n', encoding='utf8')
    for key, rows in agg.items():
        tok = rows['token_level']
        cov = rows['span_coverage']
        ans = rows['pair_existence']
        f1 = lambda tp, fp, fn: (2 * tp / (2 * tp + fp + fn)) if 2 * tp + fp + fn else 0.0
        print(f'{key:34s} cov tp{cov["tp"]:4d} fp{cov["fp"]:4d} fn{cov["fn"]:4d} F1 {f1(*[cov[k] for k in ("tp","fp","fn")]):.6f} | '
              f'tok tp{tok["tp"]:5d} fp{tok["fp"]:5d} fn{tok["fn"]:5d} tn{tok["tn"]:5d} F1 {f1(*[tok[k] for k in ("tp","fp","fn")]):.6f} '
              f'FPR {tok["fp"]/(tok["fp"]+tok["tn"]):.6f} | ans tp{ans["tp"]} fp{ans["fp"]} fn{ans["fn"]} tn{ans["tn"]} '
              f'F1 {f1(*[ans[k] for k in ("tp","fp","fn")]):.6f} FPR {ans["fp"]/(ans["fp"]+ans["tn"]):.6f}')


if __name__ == '__main__':
    main()
