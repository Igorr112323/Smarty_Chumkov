"""CI-only class-wise FN/FP campaign; approved val + frozen declared dev only.

No local quality measurements, blind fixtures, protected data or model fitting.
Every accepted/rejected class retains its full frozen-evaluator matrices. The
original v4 control is never silently replaced by a worse/infeasible cell.
"""
import argparse
import base64
import copy
import json
import math
import os
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, fast_features, model_runtime, multispan, precision, span_confidence
from spanver.evaluate import metrics
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.select_multispan import diagnostics, observe
from tools.tune_type_thresholds import counts, raw_from_counts
from tools.training_registry import load_registry

POWERS = (0., .025, .05, .1, .25, .5, 1.)
STRENGTHS = (0., .25, .5, .75, .9, 1.)
FAMILY_ORDER = ('number', 'entity', 'contradiction', 'scope', 'unsupported_addition')
LEVELS = ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level')


def matrices(raw):
    # Full fragment reports also carry universe metadata; cached sums contain
    # the SAME confusion matrix, not those descriptive fields. Never compare
    # an enriched full dictionary to a count-only reconstruction.
    fields=('tp','fp','fn','tn','precision','recall','f1','fpr','denominators')
    return {level:{k:raw[level][k] for k in fields} for level in LEVELS}


class Evaluator:
    """Only reuse exact predictions' frozen metrics, never approximate matching."""
    def __init__(self, val, dev, tables, base, floor=None):
        self.val, self.dev, self.tables = val, dev, tables
        self.cache = {p['pair_id']: {} for p in val + dev}
        self.calls = 0
        self.control = self.measure(base)
        self.floor = floor or self.control

    def measure(self, policy):
        self.calls += 1
        summed = {name: [0]*16 for name in ('val', 'old', 'multi')}
        complete = {'old': 0, 'multi': 0}
        totals = {'old': 0, 'multi': 0}
        for pair in self.val + self.dev:
            pid = pair['pair_id']
            predictions = ensemble.decode(self.tables[pid], policy)
            key = tuple((s['start'], s['end']) for s in predictions)
            cached = self.cache[pid].get(key)
            if cached is None:
                raw = metrics([pair], lambda _: predictions)
                span = raw['span_level']
                cached = counts(raw), span['fp'] == span['fn'] == 0
                self.cache[pid][key] = cached
            group = pair.get('dev_group', 'val')
            summed[group] = [left+right for left, right in zip(summed[group], cached[0])]
            if group != 'val':
                totals[group] += 1
                complete[group] += int(cached[1])
        return {'val': raw_from_counts(summed['val']), 'dev': {
            group: {'passed': complete[group], 'total': totals[group], 'raw': raw_from_counts(summed[group])}
            for group in ('old', 'multi')}}

    def feasible(self, result):
        raw, dev = result['val'], result['dev']
        floor, control = self.floor['val'], self.floor['dev']
        return (raw['token_level']['fpr'] <= .35
                and raw['span_level']['f1'] >= floor['span_level']['f1']
                and dev['old']['passed'] == dev['old']['total']
                and dev['multi']['passed'] >= control['multi']['passed']
                and dev['multi']['raw']['span_level']['tp'] >= control['multi']['raw']['span_level']['tp'])

    def key(self, result):
        span, token = result['val']['span_level'], result['val']['token_level']
        dev = result['dev']['multi']
        return (int(self.feasible(result)), span['f1'], span['recall'], span['precision'],
                token['f1'], -token['fpr'], -span['fp'], dev['passed'], -dev['raw']['span_level']['fp'])


def breakpoints(pairs, tables, family, policy, cap=None):
    values = sorted({max(0., math.nextafter(r['risk']-policy['margin'], -math.inf))
                     for p in pairs for r in tables[p['pair_id']]['rows'] if r['precision_type'] == family})
    if cap and len(values) > cap:
        values = [values[round(i*(len(values)-1)/(cap-1))] for i in range(cap)]
    return sorted({0., 1., policy['thresholds'][family], *values})


def change(policy, name, value):
    result = copy.deepcopy(policy)
    if name.startswith('cut:'):
        result['thresholds'][name[4:]] = value
    elif name.startswith('power:'):
        result.setdefault('primary_length_power_by_type', {})[name[6:]] = value
    elif name.startswith('extra:'):
        result.setdefault('secondary_strength_by_type', {})[name[6:]] = value
    else:
        result[name] = value
    return result


def probe_cut(evaluator, base, family):
    """Lower ONE cut, holding every other byte/knob fixed. Never adopt here."""
    control = evaluator.control
    cells, best, duplicates, cuts_tested = [], None, {}, 0
    for cut in breakpoints(evaluator.val+evaluator.dev, evaluator.tables, family, base):
        if cut >= base['thresholds'][family]:
            continue
        cuts_tested += 1
        policy = change(base, 'cut:'+family, cut)
        measured = evaluator.measure(policy)
        no_fp_growth = measured['val']['span_level']['fp'] <= control['val']['span_level']['fp']
        preserves_val_tp = measured['val']['span_level']['tp'] >= control['val']['span_level']['tp']
        dev_gain = (measured['dev']['multi']['passed'] > control['dev']['multi']['passed']
                    or measured['dev']['multi']['raw']['span_level']['tp'] > control['dev']['multi']['raw']['span_level']['tp'])
        eligible = evaluator.feasible(measured) and no_fp_growth and preserves_val_tp and dev_gain
        cell = {'cut': cut, 'effective_cut': cut+base['margin'], **measured,
                'no_val_fp_growth': no_fp_growth, 'val_tp_preserved': preserves_val_tp,
                'multi_dev_improved': dev_gain, 'eligible': eligible}
        signature = json.dumps(measured, sort_keys=True, separators=(',', ':'))
        if signature in duplicates:
            duplicates[signature].setdefault('equivalent_cuts', []).append(cut)
        else:
            duplicates[signature] = cell
            cells.append(cell)
        if eligible and (best is None or evaluator.key(measured) > evaluator.key(best)):
            best = cell
    return {'family': family, 'scope': 'only this cut lowered; all other knobs fixed; diagnostic, not automatic promotion',
            'baseline_cut': base['thresholds'][family], 'eligible_without_val_fp_growth': best is not None,
            'best': best, 'cuts_tested': cuts_tested, 'distinct_metric_cells': len(cells), 'cells': cells}


def class_search(val, dev, tables, base, *, floor=None, exact=True, explore_infeasible=False, threshold_passes=1):
    if type(threshold_passes)is not int or not 1<=threshold_passes<=2:
        raise ValueError('only the declared one/two class passes are supported')
    evaluator = Evaluator(val, dev, tables, base, floor=floor)
    current, result = copy.deepcopy(base), evaluator.control
    stages = [{'stage': 'control', 'accepted': False, 'policy': copy.deepcopy(current), **result}]
    probes = {f: probe_cut(evaluator, base, f) for f in ('number', 'entity')} if exact else {}

    def axis(name, values):
        nonlocal current, result
        best_policy, best_result = current, result
        for value in values:
            policy = change(current, name, value)
            measured = evaluator.measure(policy)
            if evaluator.key(measured) > evaluator.key(best_result):
                best_policy, best_result = policy, measured
        # Never let the boolean feasible rank hide a worse fallback.
        if ((explore_infeasible or evaluator.feasible(best_result))
                and evaluator.key(best_result) > evaluator.key(result)):
            current, result = best_policy, best_result

    for iteration in range(threshold_passes):
        for family in FAMILY_ORDER:
            before = copy.deepcopy(current)
            axis('cut:'+family, breakpoints(val, tables, family, current, cap=None if exact else 32))
            name='type-cut:'+family+(':pass2'if iteration else '')
            stages.append({'stage': name, 'accepted': current != before,
                           'feasible':evaluator.feasible(result),
                           'policy': copy.deepcopy(current), **result})
            print('class cut', name, result['val']['span_level'], 'dev',
                  {k:v['passed'] for k,v in result['dev'].items()}, flush=True)
    # Localization losses: optional family priors preserve the v4 behavior when absent.
    for family in ('unsupported_addition', 'number', 'entity'):
        before = copy.deepcopy(current)
        axis('power:'+family, POWERS)
        axis('extra:'+family, STRENGTHS)
        axis('cut:'+family, breakpoints(val, tables, family, current, cap=None if exact else 32))
        stages.append({'stage': 'localization:'+family, 'accepted': current != before,
                       'policy': copy.deepcopy(current), **result})
    if exact:
        # Bounded coupled FP-addition grid; all candidates still ORIGINAL.
        before = copy.deepcopy(current)
        seed, best_result, best_policy = copy.deepcopy(current), result, current
        for support in (.6, .7, .8, .9, 1.):
            for minimum in (2, 3, 4):
                for cut in breakpoints(val, tables, 'unsupported_addition', seed, cap=40):
                    p = change(seed, 'cut:unsupported_addition', cut)
                    p.update(addition_support_cutoff=support, minimum_content_words=minimum)
                    measured = evaluator.measure(p)
                    if evaluator.key(measured) > evaluator.key(best_result):
                        best_result, best_policy = measured, p
        if evaluator.feasible(best_result) and evaluator.key(best_result) > evaluator.key(result):
            result, current = best_result, best_policy
        stages.append({'stage': 'FP:unsupported_addition-support-content-cut', 'accepted': current != before,
                       'policy': copy.deepcopy(current), **result})
        for family in ('number', 'entity'):
            before = copy.deepcopy(current)
            axis('cut:'+family, breakpoints(val, tables, family, current))
            stages.append({'stage': 'FP:final-cut:'+family, 'accepted': current != before,
                           'policy': copy.deepcopy(current), **result})
    return current, result, {'stages': stages, 'residual_cut_probes': probes,
                             'cells_evaluated': evaluator.calls,
                             'search': ('ordered class-wise '+('all observed'if exact else 'capped32')+
                                        ' val cut sweeps; per-type localization; '+
                                        ('bounded joint addition grid; 'if exact else '')+'not a global optimum'),
                             'explore_infeasible':explore_infeasible,'threshold_passes':threshold_passes,
                             'accepted_scope':'candidate search path only, NOT runtime promotion',
                             'feasible': evaluator.feasible(result)}


def table_for(pairs, raw, head, alpha):
    return {p['pair_id']: multispan.with_units(precision.apply(
        ensemble.score_table(raw[p['pair_id']], head, alpha), p['model_output'], p['document_text']), p['model_output'])
        for p in pairs}


def table_markdown(backends):
    lines = ['# Class-wise val/development CI results', '',
             '| Backend / stage | Adopted | Val span TP/FP/FN/TN | F1 / precision / recall | Token TP/FP/FN/TN | Token FPR | Old / multi dev |',
             '|---|---|---|---|---|---|---|']
    def matrix(row):
        return '/'.join('null' if row[k] is None else str(row[k]) for k in ('tp','fp','fn','tn'))
    for backend, result in backends.items():
        for step in result['selection']['stages']:
            span, token = step['val']['span_level'], step['val']['token_level']
            dev = step['dev']
            lines.append(f"| {backend} / {step['stage']} | {step['accepted']} | {matrix(span)} | {span['f1']:.9f} / {span['precision']:.9f} / {span['recall']:.9f} | {matrix(token)} | {token['fpr']:.9f} | {dev['old']['passed']}/{dev['old']['total']} + {dev['multi']['passed']}/{dev['multi']['total']} |")
    return '\n'.join(lines)+'\n'


def run(a):
    train, val, data = load_registry(a.registry, with_provenance=True)
    head = ensemble.load_head(weights=a.weights)
    cached, original = load_cache(a.feature_cache, data, head['weights_sha256'])
    if set(cached['val']) != {p['pair_id'] for p in val}:
        raise ValueError('approved val membership differs from original CI cache')
    dev = development()
    bundle = model_runtime.load_bundle(a.weights)
    bundle['torch'].set_num_threads(1)
    raw = {p['pair_id']: cached[split][p['pair_id']] for split, pairs in (('train', train), ('val', val)) for p in pairs}
    for pair in dev:
        raw[pair['pair_id']] = fast_features.feature_table(bundle, pair['model_output'], pair['document_text'])[0]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    report = {'provenance': provenance(), **data, 'scope': 'class-wise approved val + fixed dev48 ONLY; no blind/held read or local measurements',
              'base_head_sha256': sha256(ensemble.DEFAULT_HEAD), 'feature_cache_source': original['provenance'],
              'dev_sha256': {n: sha256(ROOT/'tests/fixtures'/n) for n in ('semantic_dev_v1.json','multierror_dev_v3.json')},
              'baseline_evidence_sha256': sha256(ROOT/'data/decoder_selection_evidence.json'), 'backends': {},
              'acceptance_read': False, 'held_read': False, 'runtime_promoted': False}
    baseline_evidence = json.loads((ROOT/'data/decoder_selection_evidence.json').read_text())
    lex = copy.deepcopy(multispan.lexical_config())
    for backend, alpha, base in (('lexical', 0., lex['policy']), ('ensemble', head['policy']['alpha'], head['policy'])):
        tables = table_for(train+val+dev, raw, head, alpha)
        control_raw = metrics(val, lambda p: ensemble.decode(tables[p['pair_id']], base))
        if matrices(control_raw) != matrices(baseline_evidence['backends'][backend]['val']):
            raise ValueError('frozen control no longer matches original CI evidence')
        policy, selected, selection = class_search(val, dev, tables, base)
        report['backends'][backend] = {'policy': policy, 'selection': selection, 'selected_aggregate': selected}
        write_json(out/'fnfp-campaign.json', report)
        train_obs, train_raw, _ = observe(train, tables, policy)
        val_obs, val_raw, _ = observe(val, tables, policy)
        if matrices(val_raw) != selected['val']:
            raise ValueError('cached class selection differs from complete frozen evaluation')
        prior = min(1.-1e-12, max(1e-12, sum(y for _,y in train_obs)/max(1,len(train_obs))))
        calibration = span_confidence.fit(val_obs, prior)
        report['backends'][backend] = {'val': val_raw, 'train': train_raw, 'dev': selected['dev'],
            'selection': selection, 'policy': policy,
            'baseline_diagnostics': diagnostics(val, raw, tables, base),
            'diagnostics': diagnostics(val, raw, tables, policy),
            'development_diagnostics': diagnostics(dev, raw, tables, policy),
            'session_targets': {'span_f1_ge_047': val_raw['span_level']['f1'] >= .47,
                                'recall_ge_060': val_raw['span_level']['recall'] >= .60,
                                'precision_ge_045': val_raw['span_level']['precision'] >= .45,
                                'token_fpr_le_035': val_raw['token_level']['fpr'] <= .35}}
        if backend == 'ensemble':
            head = copy.deepcopy(head)
            head.update(policy=policy, span_calibration=calibration, decoder_selection_source=provenance())
        else:
            lex.update(policy=policy, span_calibration=calibration, selection_source=provenance())
        write_json(out/'fnfp-campaign.json', report)
    write_json(out/'model_head.json', head); write_json(out/'multispan_config.json', lex)
    report.update(head_sha256=sha256(out/'model_head.json'), lexical_config_sha256=sha256(out/'multispan_config.json'),
                  all_pass=all(v['selection']['feasible'] for v in report['backends'].values()),
                  all_pass_scope='mechanical run + val/dev non-regression only; explicit session_targets remain authoritative')
    write_json(out/'fnfp-campaign.json', report)
    write_json(out/'decoder-candidate.json', {'provenance': provenance(), 'head_sha256': report['head_sha256'],
        'head_zlib_base64': base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(),9)).decode(),
        'lexical_config': lex, 'lexical_config_sha256': report['lexical_config_sha256']})
    (out/'class-table.md').write_text(table_markdown(report['backends']))
    print(table_markdown(report['backends']), flush=True)
    return int(not report['all_pass'])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--feature-cache', required=True); p.add_argument('--out', default='out/fnfp')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('CI-only approved val/dev campaign; no local/protected context, no blind input')
    return run(a)


if __name__ == '__main__':
    raise SystemExit(main())
