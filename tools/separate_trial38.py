"""Development-only experiment on independent detection and localization.

Run python -m tools.separate_trial38 --select-only to inspect validation
curves. Without the option, the exact selection is saved before scoring the
five disjoint development folds. No model is fitted on any of those folds.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from spanver.separate38 import infer, regions, risks
from tools.blend38 import get_groups
from tools.scoreboard38 import CounterRow, REPORT, concise, rates, report, totals


DEST = REPORT / 'separate-study.json'
SOURCES = ('val', 'authored')
GRID = np.arange(.30, .801, .02).round(3)
SMOOTH = np.array([1., 2., 3., 2., 1.]) / 9.
SCRIPTS = ('spanver/separate38.py', 'tools/separate_trial38.py',
           'tools/blend38.py', 'tools/scoreboard38.py', 'spanver/grounds38.py',
           'spanver/support38.py')


def binary(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def numeric_digest(mat, channels):
    """Fingerprint allowed, numeric model inputs without any row identifiers."""
    h = hashlib.sha256()
    h.update(binary([list(mat['names']), list(mat['unit_names'])]))
    for collection in ({k: mat[k] for k in ('X', 'U', 'F', 'B', 'I')}, *channels):
        for key, array in sorted(collection.items()):
            values = np.asarray(array)
            h.update(binary([key, values.dtype.str, list(values.shape)]))
            h.update(values.tobytes())
    return h.hexdigest()


def shapes():
    items = {
        'whole': dict(mode='whole', source='hybrid'),
        'single': dict(mode='single', source='hybrid'),
    }
    for source in ('hybrid', 'agreement', 'gap', 'contextual'):
        for name, context, whole, multi, slope, center, cost in (
            ('flat', 0., 0., 0., 10., .50, .34),
            ('linked', 1., 0., 0., 10., .50, .34),
            ('context', 2., 0., 0., 10., .50, .34),
            ('shared', 2., 1., -.5, 10., .50, .40),
            ('distinct', 2., -.5, .7, 10., .50, .28),
            ('smooth', 2., 0., 0., 7., .46, .34),
        ):
            items[source + '-' + name] = dict(
                mode='mixture', source=source, context=context,
                whole_bias=whole, multi_bias=multi, slope=slope,
                center=center, cost=cost)
    for source in ('hybrid', 'agreement', 'gap', 'contextual'):
        for variant in ('shared', 'context'):
            key = source + '-' + variant
            items[key + '-separate'] = dict(items[key], separable=True)
    for source in ('hybrid', 'agreement', 'gap', 'contextual'):
        items[source + '-contrast'] = dict(items[source + '-shared'], contrast=True)
    return items


def sweep(group, policies):
    rows, mat, channels, halves = group
    gates = risks(mat, channels)
    activation = np.stack([v[None, :] >= GRID[:, None] for v in gates.values()])
    counters = [CounterRow(row) for row in rows]
    clean = np.array([c.counts([]) for c in counters])
    changes = []
    for cfg in policies.values():
        boxes = regions(mat, channels, cfg)
        found = np.array([c.counts(b) for c, b in zip(counters, boxes, strict=True)])
        changes.append(found - clean)
    delta = np.stack(changes, axis=1).reshape(len(rows), -1)
    # Layout: document half, gate, geometry, threshold, 17 counters.
    curves = []
    for ix in halves:
        new = activation[:, :, ix].astype(float) @ delta[ix].astype(float)
        curves.append(new.reshape(len(gates), len(GRID), len(policies), 17)
                      + clean[ix].sum(axis=0))
    return list(gates), np.stack(curves).transpose(0, 1, 3, 2, 4).astype(np.int32)


def utility(samples):
    def one(c):
        s, t, a, u, v, w = np.moveaxis(rates(c), -1, 0)
        constraint = sum(np.maximum(f - .35, 0.) for f in (u, v, w))
        return .60 * s + .25 * t + .15 * a - constraint
    return .65 * one(samples['val']) + .35 * one(samples['authored'])


def optimize(cubes, gates, policies):
    value = utility(cubes)
    smooth = np.pad(value, [(0, 0)] * 3 + [(2, 2)], mode='edge')
    cut = sum(w * smooth[..., j:j+len(GRID)] for j, w in enumerate(SMOOTH)).argmax(-1)
    left, right = cut
    center = (left + right) // 2
    pooled = {k: c.sum(0) for k, c in cubes.items()}

    def choose(c, idx):
        return np.take_along_axis(c, idx[..., None, None], axis=-2)[..., 0, :]

    cross = {k: choose(c[0], right) + choose(c[1], left) for k, c in cubes.items()}
    selected = {
        label: {k: choose(c, idx) for k, c in pooled.items()}
        for label, idx in zip('TCM', (left, right, center))
    }
    robust = np.minimum(utility(selected['T']), utility(selected['C']))
    score = (.50 * utility(cross) + .35 * robust + .15 * utility(selected['M'])
             - .10 * np.abs(GRID[left] - GRID[right]))
    # The primary goal requires *all* six conditions to pass. Select the
    # smallest deficit, even when a different method has a higher mean.
    floors = []
    for row in [*selected.values(), cross]:
        for name in SOURCES:
            metrics = rates(row[name])
            floors.extend([metrics[..., :3].min(-1) - .50, .40 - metrics[..., 3:].max(-1)])
    worst_margin = np.minimum.reduce(floors)
    trials = {}
    for i, gate in enumerate(gates):
        for j, name in enumerate(policies):
            key = gate + '/' + name
            cuts = {s: float(GRID[a[i, j]]) for s, a in zip('TCM', (left, right, center))}
            trials[key] = dict(score=float(score[i, j]), cuts=cuts, margin=float(worst_margin[i, j]),
                               cross={k: c[i, j].tolist() for k, c in cross.items()})
    best = max(trials, key=lambda k: (trials[k]['margin'], trials[k]['score']))
    weighted = max(trials, key=lambda k: trials[k]['score'])
    # Retain the weighted alternative and three matched-gate ablations.
    gate, geometry = best.split('/')
    arms = dict(chosen=best, whole=gate + '/whole', single=gate + '/single',
                joint='joint/' + geometry, flat=gate + '/hybrid-flat', weighted=weighted)
    methods = {}
    for arm, key in arms.items():
        method, shape = key.split('/')
        # Hold the answer gate and its cuts fixed for each geometry ablation.
        tune = key if arm in ('joint', 'weighted') else best
        cuts = trials[tune]['cuts']
        methods[arm] = dict(key=key, cuts=cuts,
                            config=dict(gate=method, shape=policies[shape], threshold=cuts['M']))
    return methods, trials


def verify_batch_independence(mat, z, cfg):
    """A request must give the same result alone and as a member of a batch."""
    risk, boxes = infer(mat, z, cfg)
    for i, expected in enumerate(boxes):
        pos = mat['I'] == i
        one = dict(X=mat['X'][i:i+1], U=mat['U'][pos], I=np.zeros(pos.sum(), dtype=int),
                   F=mat['F'][i:i+1], B=mat['B'][pos], names=mat['names'],
                   unit_names=mat['unit_names'])
        part = ({k: a[i:i+1] for k, a in z[0].items()}, {k: a[pos] for k, a in z[1].items()})
        p, b = infer(one, part, cfg)
        assert abs(p[0] - risk[i]) < 1.e-12 and b == [expected]
    return len(boxes)


def validation_reports(groups, methods, gates, policies, cubes):
    summary = {}
    for arm, spec in methods.items():
        print(arm, spec['key'], spec['cuts'], flush=True)
        gate, shape = spec['key'].split('/')
        summary[arm] = {}
        for k in SOURCES:
            rows, m, z, _ = groups[k]
            by_cut = {}
            for label, t in spec['cuts'].items():
                cfg = {**spec['config'], 'threshold': t}
                p, boxes = infer(m, z, cfg)
                assert len(p) == len(rows) and np.isfinite(p).all()
                assert np.all((p >= 0.) & (p <= 1.))
                r = report(rows, boxes, domains=False)['total']
                counts = cubes[k][:, gates.index(gate), list(policies).index(shape),
                                  GRID.tolist().index(t)].sum(0)
                assert r == totals(counts)
                by_cut[label] = r
            summary[arm][k] = by_cut
            print(k, concise(by_cut['M']), flush=True)
    return summary


def main(select_only=False):
    groups, folds = get_groups('top-224n', ['authored'], [], True, False)
    policies = shapes()
    cubes = {}
    for name in SOURCES:
        gates, cubes[name] = sweep(groups[name], policies)
    methods, trials = optimize(cubes, gates, policies)
    stages = {}
    for label, nkeep, pkeep in [('initial', 5, 20), ('detection', 8, 20),
                                 ('geometry', 8, 34), ('confidence', len(gates), len(policies))]:
        eligible = [key for key in trials if key.split('/')[0] in gates[:nkeep]
                    and key.split('/')[1] in list(policies)[:pkeep]]
        best = max(eligible, key=lambda k: trials[k]['score'])
        stages[label] = dict(gates=nkeep, policies=pkeep, best=best)
        print(label, best, trials[best]['score'], flush=True)
    stages['maximin'] = dict(gates=len(gates), policies=len(policies), best=methods['chosen']['key'])
    summary = validation_reports(groups, methods, gates, policies, cubes)
    checks = {k: verify_batch_independence(*groups[k][1:3], methods['chosen']['config'])
              for k in SOURCES}
    study = dict(
        view='top-224n', experts=[], guard=True, training='none',
        sources={k: [len(h) for h in groups[k][3]] for k in SOURCES},
        numeric_sha256={k: numeric_digest(*groups[k][1:3]) for k in SOURCES},
        batch_independence=checks, validation=summary,
        scripts={k: digest(Path(k).read_bytes()) for k in SCRIPTS},
        protocol='1.0.0; one-to-one span IoU >= 0.5; inclusive coordinates',
        formula='F1=2TP/(2TP+FP+FN); FPR=FP/(FP+TN); fixed candidates for fragment FPR',
        axes=['half', 'gate', 'policy', 'threshold', 'counter'],
        counters='TP FP FN TN by span, token, answer, fixed candidate, then outside; span TN=0 placeholder',
        calibration='T=first document half; C=second; M=grid midpoint rounded down; cross=opposite cuts',
        objective=('q=.65 val+.35 authored of .60 spanF1+.25 tokenF1+.15 answerF1'
                   '-sum(max(0,FPR-.35)); cuts maximize triangularly smoothed half q; '
                   'score=.50 q(cross)+.35 min(q(T),q(C))+.15 q(M)-.10 abs(T-C); '
                   'margin=min(F1-.50,.40-FPR) across metrics, sources, T/C/M/cross; '
                   'primary=max(margin, score) lexicographically; weighted=max(score)'),
        grid=GRID.tolist(), smooth=SMOOTH.tolist(), gates=gates, policies=list(policies),
        geometries=policies, methods=methods, trials=trials, stages=stages,
        validation_curves={name: c.tolist() for name, c in cubes.items()})
    lock = digest(binary(study))
    result = dict(selection=study, selection_sha256=lock)
    print('Selection SHA256', lock, flush=True)
    for key in sorted(trials, key=lambda k: (-trials[k]['margin'], -trials[k]['score']))[:5]:
        r = trials[key]
        print('val cross', key, round(r['score'], 5), r['cuts'],
              *(concise(totals(r['cross'][k])) for k in SOURCES), flush=True)
    if select_only:
        return
    DEST.parent.mkdir(exist_ok=True, parents=True)
    DEST.write_bytes(binary(result))
    # No development row, label or score enters the selection above.
    rows, m, z, _ = groups['train']
    assert len(rows) == 551 and sorted(set(folds)) == list(range(5))
    scores = {}
    for arm, spec in methods.items():
        scores[arm] = {}
        for name, cut in spec['cuts'].items():
            cfg = {**spec['config'], 'threshold': cut}
            _, boxes = infer(m, z, cfg)
            r = report(rows, boxes, folds, domains=arm == 'chosen')
            scores[arm][name] = r
            print(arm, name, concise(r['total']), flush=True)
    assert digest(binary(json.loads(DEST.read_bytes())['selection'])) == lock
    result['five_folds'] = scores
    result['five_folds_numeric_sha256'] = numeric_digest(m, z)
    result['change_vs_whole'] = {}
    for label in 'TCM':
        before = scores['whole'][label]['total']['span']
        after = scores['chosen'][label]['total']['span']
        result['change_vs_whole'][label] = dict(net_tp=after['tp'] - before['tp'],
                                                  net_fp_removed=before['fp'] - after['fp'])
    DEST.write_bytes(binary(result))
    print('Report bytes', DEST.stat().st_size, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--select-only', action='store_true')
    main(**vars(ap.parse_args()))
