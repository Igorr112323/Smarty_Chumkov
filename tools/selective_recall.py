"""CI-only corroborated recall/boundary experiment AFTER a completed paired fit.

Approved val chooses cells; fixed dev is diagnostic, never a legacy floor.
No training, changed labels/evaluator, blind input or protected corpus access.
"""
import argparse
import base64
from collections import Counter
import copy
import itertools
import json
import os
from pathlib import Path
import shutil
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, fast_features, model_runtime, pair_verifier, selective_refinement
from spanver.evaluate import iou, match_spans, metrics
from tools.campaign_fnfp import Evaluator, matrices, table_for
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.select_multispan import diagnostics
from tools.training_registry import load_registry

DELTAS = (.025, .05, .1, .2)


def completed_pair(receipt, run_id):
    """Enforce experiment order from the source artifact, not a human assertion."""
    if (str(receipt.get('provenance', {}).get('run_id')) != str(run_id)
            or receipt.get('all_pass') is not True or not receipt.get('independent_repeat_exact_match')
            or not receipt.get('actual_runtime_matches_selection') or not receipt.get('fit', {}).get('last_block_changed')
            or receipt['fit']['learned_tensors_sha256'] != receipt['repeat']['learned_tensors_sha256']):
        raise ValueError('Part3 requires a completed, independently repeated genuine Part2 fit/runtime receipt')


def matched_predictions(predicted, gold):
    used, previous = set(), 0
    for index in range(len(predicted)):
        count, _, _ = match_spans(predicted[:index+1], gold)
        if count > previous: used.add(index)
        previous = count
    return used


def transitions(pairs, baseline, candidate, baseline_stages=None):
    totals = Counter(); by_type = {}; recovered_stages = Counter()
    for pair in pairs:
        pid = pair['pair_id']; gold = pair['spans']
        old, new = baseline[pid], candidate[pid]
        _, old_gold, _ = match_spans(old, gold); _, new_gold, _ = match_spans(new, gold)
        for label, indices in (('FN_recovered', new_gold-old_gold), ('TP_lost', old_gold-new_gold)):
            totals[label] += len(indices)
            for index in indices:
                family = gold[index].get('type', gold[index].get('label', 'unspecified'))
                by_type.setdefault(family, Counter())[label] += 1
                if label == 'FN_recovered' and baseline_stages:
                    recovered_stages[baseline_stages.get((pid, gold[index]['start'], gold[index]['end']), 'unknown')] += 1
        def false_coordinates(spans):
            used = matched_predictions(spans, gold)
            return {(s['start'], s['end']) for i, s in enumerate(spans) if i not in used}
        old_fp, new_fp = false_coordinates(old), false_coordinates(new)
        totals['FP_added'] += len(new_fp-old_fp); totals['FP_removed'] += len(old_fp-new_fp)
    return {**{k: totals[k] for k in ('FN_recovered', 'TP_lost', 'FP_added', 'FP_removed')},
            'by_gold_type': {k: dict(v) for k, v in by_type.items()},
            'FN_recovered_from_baseline_stage': dict(recovered_stages),
            'FP_accounting': 'prediction-coordinate set transitions, NOT only the net FP delta'}


def overlap_histogram(pairs, predictions):
    counts = Counter()
    for pair in pairs:
        for span in predictions[pair['pair_id']]:
            value = max((iou(span['start'], span['end'], g['start'], g['end']) for g in pair['spans']), default=0.)
            bucket = ('zero' if value == 0. else '(0,.25)' if value < .25 else '[.25,.5)' if value < .5
                      else '[.5,.75)' if value < .75 else '[.75,1)' if value < 1. else 'exact')
            counts[bucket] += 1
    return dict(counts)


def complexity(policy):
    rules = policy.get('conditional_recall', {})
    return len(rules)+int(bool(policy.get('type_localization'))), sum(p['delta'] for p in rules.values())


def key(cell):
    span, token = cell['val']['span_level'], cell['val']['token_level']
    size, delta = complexity(cell['policy'])
    return span['f1'], -size, -delta, -token['fpr'], span['recall'], -span['fp']


def experiment(val, dev, raw, tables, base, name, out):
    evaluator = Evaluator(val, dev, tables, base)
    baseline = {p['pair_id']: ensemble.decode(tables[p['pair_id']], base) for p in val+dev}
    before = diagnostics(val, raw, tables, base)
    stages = {(r['pair_id'], r['start'], r['end']): r['stage'] for r in before['unmatched_gold']}
    cells = []; seen = {}; predictions = {}
    def measure(policy, stage):
        encoded = json.dumps(policy, sort_keys=True, separators=(',', ':'))
        if encoded in seen: return seen[encoded]
        result = evaluator.measure(policy)
        proposed = {p['pair_id']: ensemble.decode(tables[p['pair_id']], policy) for p in val+dev}
        accounting = transitions(val, baseline, proposed, stages)
        old = evaluator.control['val']['span_level']; new = result['val']['span_level']
        if (new['tp']-old['tp'] != accounting['FN_recovered']-accounting['TP_lost']
                or new['fp']-old['fp'] != accounting['FP_added']-accounting['FP_removed']):
            raise ValueError('rule transition counts disagree with frozen evaluator')
        affected = sum('conditional_rules' in r for p in val
                       for r in selective_refinement.apply(tables[p['pair_id']], policy)['rows'])
        cell = {'stage': stage, 'policy': copy.deepcopy(policy), **result,
                'val_transition_vs_control': accounting,
                'dev_transition_vs_control': transitions(dev, baseline, proposed),
                'conditional_candidate_rows_affected': affected,
                'prediction_gold_best_IoU': overlap_histogram(val, proposed)}
        cells.append(cell); seen[encoded] = cell; predictions[encoded] = proposed
        return cell
    def best(candidates):
        feasible = [c for c in candidates if c['val']['token_level']['fpr'] <= .35]
        # Isolated seeds may all be over budget; keep a visible soft-penalty
        # seed for combinations rather than inventing an inherited barrier.
        return max(feasible, key=key) if feasible else max(candidates, key=lambda c: (
            c['val']['span_level']['f1']-max(0., c['val']['token_level']['fpr']-.35), key(c)))
    control = measure(base, 'control')
    per_rule = {}
    for rule in selective_refinement.RULES:
        isolated = []
        for level, delta in itertools.product((1, 2), DELTAS):
            policy = copy.deepcopy(base)
            policy['conditional_recall'] = {rule: {'level': level, 'delta': delta}}
            isolated.append(measure(policy, 'isolated:'+rule))
        # Do not discard a below-baseline isolated rule before combinations.
        per_rule[rule] = best(isolated)
    for mask in itertools.product((False, True), repeat=len(per_rule)):
        policy = copy.deepcopy(base)
        policy['conditional_recall'] = {name: per_rule[name]['policy']['conditional_recall'][name]
                                       for name, enabled in zip(per_rule, mask) if enabled}
        if not policy['conditional_recall']: policy.pop('conditional_recall')
        measure(policy, 'subset of independently best rule settings')
    recall = best(cells)
    for seed in (control['policy'], recall['policy']):
        for mode, slack in itertools.product(selective_refinement.MODES, (0., .05, .1)):
            policy = copy.deepcopy(seed); policy['type_localization'] = {'mode': mode, 'slack': slack}
            measure(policy, 'type-aware boundary, isolated or combined')
    winner = best(cells); chosen = winner['policy']
    selected_predictions = predictions[json.dumps(chosen, sort_keys=True, separators=(',', ':'))]
    actual = metrics(val, lambda p: selected_predictions[p['pair_id']])
    if matrices(actual) != winner['val']: raise ValueError('cached selection/full raw matrices differ')
    adjusted = {pid: selective_refinement.apply(table, chosen) for pid, table in tables.items()}
    regularization = []
    feasible = [c for c in cells if c['val']['token_level']['fpr'] <= .35]
    for penalty in (0., .001, .003, .01):
        selected = max(feasible, key=lambda c: (c['val']['span_level']['f1']-penalty*complexity(c['policy'])[0], key(c)))
        regularization.append({'penalty_per_enabled_component': penalty, 'policy': selected['policy'],
                               'val': selected['val'], 'dev': selected['dev']})
    result = {'control': control, 'selected': dict(winner, val=actual), 'isolated_rule_best': per_rule,
              'cells': cells, 'unique_cells': len(cells), 'baseline_diagnostics': {
                  k: before[k] for k in ('by_gold_type', 'stages', 'fp_by_candidate_type')},
              'selected_diagnostics': diagnostics(val, raw, adjusted, chosen),
              'regularization_curve': regularization,
              'selection': 'max observed val F1 at tokenFPR<=.35; ties fewer components/smaller delta; no legacy F1/dev floors',
              'search_limit': 'fixed isolated rule grids,16subsets of best isolated settings,9boundary settings on control/recall winner; not a joint global optimum',
              'warning': 'repeatedly reused150-pair val; optimistic and NOT independent held validation'}
    write_json(out/name/'selective-recall.json', result)
    return result


def run(a):
    paired_receipt = json.loads(Path(a.paired_receipt).read_text())
    completed_pair(paired_receipt, a.paired_run)
    if sha256(a.paired_head) != paired_receipt['head_sha256']:
        raise ValueError('Part2 head bytes differ from completed source receipt')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    report = {'provenance': provenance(), 'scope': 'Part3 approved val + fixed dev only, after completed genuine Part2',
              'paired_source': paired_receipt['provenance'], 'paired_receipt_sha256': sha256(a.paired_receipt),
              'blind_read': False, 'held_read': False, 'all_pass': False, 'runtime_promoted': False, 'backends': {}}
    write_json(out/'selective-recall.json', report)
    _, val, data = load_registry(a.registry, with_provenance=True)
    head = ensemble.load_head(weights=a.weights)
    cached, cache_source = load_cache(a.feature_cache, data, head['weights_sha256'])
    if set(cached['val']) != {p['pair_id'] for p in val}: raise ValueError('val cache membership differs')
    dev = development(); raw = {p['pair_id']: cached['val'][p['pair_id']] for p in val}
    bundle = model_runtime.load_bundle(a.weights); bundle['torch'].set_num_threads(1)
    for p in dev: raw[p['pair_id']] = fast_features.feature_table(bundle, p['model_output'], p['document_text'])[0]
    paired_head = ensemble.load_head(a.paired_head, a.weights)
    bases = {'retained-ensemble': head, 'paired-positive': paired_head}
    report.update(**data, feature_cache_source=cache_source['provenance'],
                  frozen_head_sha256=sha256(ensemble.DEFAULT_HEAD),
                  dev_sha256={n: sha256(ROOT/'tests/fixtures'/n) for n in ('semantic_dev_v1.json', 'multierror_dev_v3.json')})
    packets = {}
    for name, source in bases.items():
        tables = table_for(val+dev, raw, source, source['policy']['alpha'])
        if 'pair_verifier' in source:
            verifier = pair_verifier.Verifier(a.paired_head, source['pair_verifier'], bundle['sha'])
            tables = {p['pair_id']: verifier.apply(tables[p['pair_id']], p['model_output'], p['document_text'])[0]
                      for p in val+dev}
        result = experiment(val, dev, raw, tables, source['policy'], name, out)
        expected_control = paired_receipt['best_positive']['val'] if 'pair_verifier' in source else json.loads(
            (ROOT/'data/decoder_selection_evidence.json').read_text())['backends']['ensemble']['val']
        if result['control']['val'] != matrices(expected_control): raise ValueError('source baseline reproduction differs')
        candidate = copy.deepcopy(source); candidate['policy'] = result['selected']['policy']
        candidate.pop('span_calibration', None); candidate['selective_source'] = provenance()
        target = out/name/'model_head.json'
        if 'pair_verifier' in candidate:
            shutil.copytree(Path(a.paired_head).parent/candidate['pair_verifier']['directory'],
                            target.parent/candidate['pair_verifier']['directory'], dirs_exist_ok=True)
        write_json(target, candidate)
        predictor = ensemble.Predictor(a.weights, target)
        runtime = metrics(val, lambda p: predictor(p['model_output'], p['document_text'])['spans'])
        if runtime != result['selected']['val']: raise ValueError('new conditional/boundary runtime differs from selection')
        result.update(actual_runtime_matches_selection=True, head_sha256=sha256(target),
                      numeric_targets={'span_f1_ge_046': runtime['span_level']['f1'] >= .46,
                                       'recall_ge_058': runtime['span_level']['recall'] >= .58,
                                       'token_fpr_le_035': runtime['token_level']['fpr'] <= .35},
                      paired_gain_ge_0015=runtime['span_level']['f1'] >= .4369747899159664+.015
                      if 'pair_verifier' in source else None)
        report['backends'][name] = result
        packets[name] = {'head_sha256': sha256(target), 'head_zlib_base64': base64.b64encode(zlib.compress(target.read_bytes(), 9)).decode()}
        write_json(out/'selective-recall.json', report)
        print('SELECTIVE', name, runtime['span_level'], 'FPR', runtime['token_level']['fpr'], flush=True)
    report.update(all_pass=True, all_pass_scope='prerequisite/source reproduction/rule accounting/actual-runtime parity; NOT quality/speed/blind acceptance')
    write_json(out/'selective-recall.json', report)
    write_json(out/'selective-candidate.json', {'provenance': provenance(), 'candidates': packets})
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--weights', default='models/rubert-tiny2')
    p.add_argument('--feature-cache', required=True); p.add_argument('--paired-receipt', required=True)
    p.add_argument('--paired-head', required=True); p.add_argument('--paired-run', required=True)
    p.add_argument('--out', default='out/selective'); a = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('CI workflow_dispatch only, before any local/protected IO; Part2 receipt required')
    try: return run(a)
    except Exception as error:
        import traceback
        path = Path(a.out)/'selective-recall.json'
        report = json.loads(path.read_text()) if path.exists() else {'provenance': provenance()}
        report.update(all_pass=False, error_type=type(error).__name__, error=str(error), traceback=traceback.format_exc()[-7000:])
        write_json(path, report); raise


if __name__ == '__main__': raise SystemExit(main())
