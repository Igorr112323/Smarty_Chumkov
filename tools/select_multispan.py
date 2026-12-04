"""CI-only interval decoder selection on approved val + declared development control.

The blind semantic suite is never opened here. Frozen evaluator/candidates
are unchanged. Existing candidates are jointly decoded; no gold-based splits.
"""
import argparse
import base64
from collections import Counter
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, model_features, multispan, precision, ranker, span_confidence
from spanver.evaluate import metrics, iou, match_spans, FORMULAS
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_registry
from tools.tune_type_thresholds import counts, raw_from_counts, objective
from tools.sweep_detector import compact

POWERS = (0., .25, .5)


def development():
    payload = json.loads((ROOT / 'tests/fixtures/semantic_dev_v1.json').read_text())
    return [{'pair_id': 'dev-' + str(c['id']), 'model_output': c['answer'],
             'document_text': c['document'], 'spans': c['oracle_spans']} for c in payload['cases']]


def search(val, dev, tables, base):
    grids = {}
    for family in ensemble.FAMILIES:
        values = sorted({r['risk'] for p in val for r in tables[p['pair_id']]['rows'] if r['precision_type'] == family})
        observed = values if len(values) <= 40 else [values[round(i * (len(values)-1) / 39)] for i in range(40)]
        grids[family] = sorted({0., 1., base['thresholds'][family]} | {max(0., math.nextafter(v - .01, -math.inf)) for v in observed})
    caches = {p['pair_id']: {} for p in val + dev}
    evaluated = 0
    def evaluate(policy):
        nonlocal evaluated
        evaluated += 1
        summed = [0] * 16
        dev_passed = 0
        for is_dev, pairs in ((False, val), (True, dev)):
            for p in pairs:
                pid = p['pair_id']
                predicted = multispan.decode(tables[pid], policy)
                key = tuple((s['start'], s['end']) for s in predicted)
                cached = caches[pid].get(key)
                if cached is None:
                    raw = metrics([p], lambda _: predicted)
                    exact = raw['span_level']['fp'] == raw['span_level']['fn'] == 0
                    cached = (counts(raw), exact)
                    caches[pid][key] = cached
                if is_dev:
                    dev_passed += int(cached[1])
                else:
                    summed = [x + y for x, y in zip(summed, cached[0])]
        raw = raw_from_counts(summed)
        # Development is a regression control, never the blind suite.
        feasible = raw['token_level']['fpr'] <= .35 and dev_passed == len(dev)
        return ((int(feasible), dev_passed if not feasible else 0) + objective(raw)), raw, dev_passed
    best = None
    summaries = []
    rule_grids = {
        'primary_length_power': (0., .025, .05, .1, .25, .5),
        'addition_support_cutoff': (1., .9, .8, .7, .6),
        'minimum_content_words': (2, 3, 4),
        'gate': tuple(sorted({base['gate'], 0., .001, .003, .01, .03, .1, .3, .5})),
        'split_min_alignment': (0., .25, .5, .75, 1.),
        'minimum_novel_words': (1., 2., 3.),
        'split_risk_drop': (0., .05, .15, .3, 1.),
        'split_coverage': (.5, .8, 1.),
        'secondary_strength': (0., .5, .75, .9, 1.),
    }
    for start in (None, .4, .7):
        current = dict(base, decoder=multispan.EVIDENCE3, max_spans=0, secondary_threshold=0.,
                       primary_length_power=0., split_coverage=.8, secondary_strength=1., split_min_alignment=.5,
                       minimum_novel_words=2., split_risk_drop=.15,
                       addition_support_cutoff=1., minimum_content_words=2)
        current['thresholds'] = copy.deepcopy(base['thresholds']) if start is None else {f: start for f in ensemble.FAMILIES}
        key, raw, dev_passed = evaluate(current)
        for _ in range(3):
            changed = False
            for name, values in list(rule_grids.items()) + [('type:' + family, grids[family]) for family in ensemble.FAMILIES]:
                fb = key, current, raw, dev_passed
                for value in values:
                    if name.startswith('type:'):
                        p = dict(current, thresholds=dict(current['thresholds'], **{name[5:]: value}))
                    else:
                        p = dict(current, **{name: value})
                    pk, pr, pd = evaluate(p)
                    if pk > fb[0]:
                        fb = pk, p, pr, pd
                if fb[0] > key:
                    changed = True
                    key, current, raw, dev_passed = fb
            if not changed:
                break
        summaries.append({'policy': current, 'val': compact(raw), 'dev_passed': dev_passed})
        if best is None or key > best[0]:
            best = key, current, raw, dev_passed
    # Coupled support/cut/gate effects can be invisible to a coordinate walk.
    # Evaluate this declared joint grid, preserving all frozen dev constraints.
    seed = best[1]
    for support in rule_grids['addition_support_cutoff']:
        for minimum in rule_grids['minimum_content_words']:
            for gate in rule_grids['gate']:
                for cut in grids['unsupported_addition']:
                    policy = dict(seed, addition_support_cutoff=support, minimum_content_words=minimum, gate=gate,
                                  thresholds=dict(seed['thresholds'], unsupported_addition=cut))
                    key, raw, dev_passed = evaluate(policy)
                    if key > best[0]:
                        best = key, policy, raw, dev_passed
    summaries.append({'policy': best[1], 'val': compact(best[2]), 'dev_passed': best[3], 'stage': 'joint-addition-gate'})
    return best, {'cells_evaluated': evaluated, 'starts': summaries,
                  'search': 'three-round coordinate search including primary length prior; then joint addition support/content/cut/gate grid; not exhaustive over all parameters'}


def observe(pairs, tables, policy):
    predictions = {p['pair_id']: ensemble.decode(tables[p['pair_id']], policy) for p in pairs}
    raw = metrics(pairs, lambda p: predictions[p['pair_id']])
    observations = []
    for p in pairs:
        previous = 0
        spans = predictions[p['pair_id']]
        for j, span in enumerate(spans):
            matched, _, _ = match_spans(spans[:j+1], p['spans'])
            observations.append((span['risk'], int(matched > previous)))
            previous = matched
    assert sum(y for _, y in observations) == raw['span_level']['tp']
    return observations, raw, predictions


def diagnostics(pairs, raw_tables, filtered_tables, policy):
    gold_types, fp_types, stages, details, false_positives = {}, {}, Counter(), [], []
    for p in pairs:
        pid = p['pair_id']; gold = p['spans']
        table = filtered_tables[pid]
        predicted = ensemble.decode(table, policy)
        _, used_gold, _ = match_spans(predicted, gold)
        used_predictions, previous = set(), 0
        for j in range(len(predicted)):
            matched, _, _ = match_spans(predicted[:j+1], gold)
            if matched > previous:
                used_predictions.add(j)
            previous = matched
        for j, g in enumerate(gold):
            raw = [r for r in raw_tables[pid]['rows'] if iou(r['start'], r['end'], g['start'], g['end']) >= .5]
            kept = [r for r in table['rows'] if iou(r['start'], r['end'], g['start'], g['end']) >= .5]
            allowed = [r for r in kept if multispan.evidence_allowed(r, policy)]
            eligible = [r for r in allowed if r['risk'] >= policy['thresholds'][r['precision_type']] + policy['margin']]
            stage = ('matched' if j in used_gold else 'no_candidate' if not raw else 'filtered' if not kept
                     else 'gate' if table['gate_probability'] < policy['gate'] else 'decoder_evidence_filter' if not allowed
                     else 'below_type_cut' if not eligible else 'joint_selection')
            family = g.get('type', g.get('label', 'unspecified'))
            gold_types.setdefault(family, Counter())[stage] += 1
            stages[stage] += 1
            if j not in used_gold:
                details.append({'pair_id': pid, 'gold_type': family, 'start': g['start'], 'end': g['end'], 'stage': stage,
                                'best_raw_iou': max((iou(r['start'], r['end'], g['start'], g['end']) for r in raw_tables[pid]['rows']), default=0.),
                                'surviving_candidates': [{'start': r['start'], 'end': r['end'], 'risk': r['risk'], 'type': r['precision_type'],
                                    'atomic': (r['start'], r['end']) in table.get('atomic_spans', ()),
                                    'evidence': r.get('precision_evidence')} for r in sorted(kept, key=lambda r: -r['risk'])[:5]]})
        for j, s in enumerate(predicted):
            if j in used_predictions:
                continue
            bucket = fp_types.setdefault(s['type'], Counter())
            bucket['total'] += 1
            bucket['on_clean' if not gold else 'on_error_pair'] += 1
            best_iou = max((iou(s['start'], s['end'], g['start'], g['end']) for g in gold), default=0.)
            reason = 'duplicate_match' if best_iou >= .5 else 'localization' if best_iou > 0 else 'no_gold_overlap'
            bucket[reason] += 1
            original = next(r for r in table['rows'] if (r['start'], r['end']) == (s['start'], s['end']))
            false_positives.append({'pair_id': pid, 'start': s['start'], 'end': s['end'], 'type': s['type'],
                                    'risk': s['risk'], 'reason': reason, 'on_clean': not bool(gold),
                                    'evidence': original.get('precision_evidence')})
    return {'by_gold_type': {k: dict(v) for k, v in gold_types.items()}, 'stages': dict(stages),
            'fp_by_candidate_type': {k: dict(v) for k, v in fp_types.items()}, 'unmatched_gold': details,
            'false_positives': false_positives}


def run(args):
    train, val, data = load_registry(args.registry, with_provenance=True)
    head = ensemble.load_head(weights=args.weights)
    cached, cache_report = load_cache(args.feature_cache, data, head['weights_sha256'])
    if set(cached['val']) != {p['pair_id'] for p in val} or not {p['pair_id'] for p in train} <= set(cached['train']):
        raise ValueError('cache membership differs from approved train/val')
    dev = development()
    bundle = model_features.load_model(args.weights)
    bundle['torch'].set_num_threads(1)
    raw_tables = {p['pair_id']: cached[split][p['pair_id']] for split, pairs in (('train', train), ('val', val)) for p in pairs}
    for p in dev:
        raw_tables[p['pair_id']] = ensemble.feature_table(bundle, p['model_output'], p['document_text'])[0]
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    result = {'provenance': provenance(), **data, 'protocol_version': '1.0.0', 'formulas': FORMULAS,
              'scope': 'val + development decoder selection; blind semantic suite not read; no held',
              'base_head_sha256': sha256(ensemble.DEFAULT_HEAD), 'feature_cache_source': cache_report['provenance'], 'backends': {}}
    lexical_payload = None
    for backend, alpha in (('lexical', 0.), ('ensemble', head['policy']['alpha'])):
        tables = {p['pair_id']: multispan.with_units(precision.apply(ensemble.score_table(raw_tables[p['pair_id']], head, alpha), p['model_output'], p['document_text']), p['model_output']) for p in train + val + dev}
        if backend == 'ensemble':
            base = dict(head['policy'])
        else:
            base = dict(head['policy'], alpha=0., thresholds=ranker.type_config()['thresholds'], margin=ranker.type_config()['margin'])
        _, control, _ = observe(val, tables, base)
        control_diag = diagnostics(val, raw_tables, tables, base)
        (key, policy, selected, dev_passed), cells = search(val, dev, tables, base)
        train_obs, train_raw, _ = observe(train, tables, policy)
        val_obs, val_raw, _ = observe(val, tables, policy)
        if compact(selected) != compact(val_raw):
            raise ValueError('selection differs from full frozen evaluator')
        prior = min(1-1e-12, max(1e-12, sum(y for _, y in train_obs) / max(1, len(train_obs))))
        confidence = span_confidence.fit(val_obs, prior)
        result['backends'][backend] = {'control': control, 'val': val_raw, 'train': train_raw,
            'policy': policy, 'dev_passed': dev_passed, 'dev_total': len(dev), 'selection': cells,
            'baseline_diagnostics': control_diag, 'diagnostics': diagnostics(val, raw_tables, tables, policy),
            'all_pass': bool(key[0])}
        if backend == 'ensemble':
            head['policy'] = policy; head['span_calibration'] = confidence
            head['decoder_selection_source'] = provenance()
        else:
            lexical_payload = {'schema': policy['decoder'], 'policy': policy, 'span_calibration': confidence,
                'ranker_sha256': sha256(ROOT/'spanver/ranker_weights.json'), 'precision_sha256': sha256(ROOT/'spanver/precision_config.json'),
                'training_data_sha256': data['training_data_sha256'], 'selection_source': provenance()}
    write_json(out/'model_head.json', head)
    write_json(out/'multispan_config.json', lexical_payload)
    result['head_sha256'] = sha256(out/'model_head.json')
    result['lexical_config_sha256'] = sha256(out/'multispan_config.json')
    result['all_pass'] = all(r['all_pass'] for r in result['backends'].values())
    write_json(out/'decoder-selection.json', result)
    candidate = {'provenance': provenance(), 'head_sha256': result['head_sha256'],
                 'head_zlib_base64': base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(), 9)).decode(),
                 'lexical_config': lexical_payload, 'lexical_config_sha256': result['lexical_config_sha256']}
    write_json(out/'decoder-candidate.json', candidate)
    for backend, r in result['backends'].items():
        print(backend, r['val']['span_level'], r['val']['token_level']['fpr'], 'dev', r['dev_passed'], '/', r['dev_total'], flush=True)
    return int(not result['all_pass'])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--feature-cache', required=True); p.add_argument('--out', default='out/decoder')
    a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('decoder selection is CI-only, never protected context')
    return run(a)


if __name__ == '__main__':
    raise SystemExit(main())
