"""Post-V6, CI-only, no-fit trade-off analysis of the sealed stack_gbm.

Only saved TRAIN OOF tables are decoded. This is not a new V6 stage or model
inference. The finite scalar path and budget-selection optimism are explicit.
Never imports/executes an old campaign main, reads VAL, or changes a policy.
"""
import argparse
import copy
import csv
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import auto_v6_evidence as archive
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import digest

PLAN = 'data/stage1_tradeoff_plan.json'
WORKFLOW = '.github/workflows/stage1-consolidation.yml'
BRANCH = 'arena/a09b0669-smarty-chumkov'
OUTPUT = ROOT / 'out/stage1-tradeoff'
SOURCES = ROOT / 'out/stage1-tradeoff-sources'
LIMITS = ('Conditional on saved models and observed labels. Global frozen-policy '
          'curve and its budget maxima reuse OOF labels: development/selection-optimistic, '
          'NOT unbiased outer-policy evaluation. Disjoint-policy points exclude each '
          'outer fold from policy calibration, but stack_gbm was selected using all '
          'outer labels. No model/annotation/recipe-selection uncertainty is resampled. '
          'Pointwise CIs are not simultaneous curve bands or FPR guarantees. '
          'A finite 0.001-step scalar path is not the optimum over all decoder policies.')


def read(path):
    return archive.strict_json(archive.regular(path).read_bytes())


def checked_plan(root=ROOT):
    root = Path(root); p = read(root / PLAN)
    if (p.get('schema') != 'stage1-frozen-tradeoff-plan-v1'
            or p.get('configuration') != 'stack_gbm'
            or p.get('budgets') != [.2, .3, .35, .4]
            or p.get('axis') != {'minimum': -1.000001, 'maximum': 1.000001,
                                 'integer_grid_min': -1000, 'integer_grid_max': 1000, 'divisor': 1000}
            or p.get('resamples') != 20000 or p.get('seed') != 20261203
            or any(p.get(k) is not False for k in ('model_fit_authorized', 'model_inference_authorized',
                'VAL_authorized', 'held_authorized', 'runtime_promotion_authorized', 'repeat_authorized'))):
        raise ValueError('exact sealed no-fit scope, scalar grid and budgets required')
    for name, expected in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(archive.regular(root / rel)) != expected:
            raise ValueError('trade-off source pin differs: ' + name)
    return p


def context(stage):
    events = {'push', 'workflow_dispatch'} if stage == 'curve-fixtures' else {'workflow_dispatch'}
    if (stage not in {'curve-fixtures', 'curve'} or os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') not in events
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('GITHUB_REPOSITORY') != archive.REPO
            or os.environ.get('GITHUB_REF') != 'refs/heads/' + BRANCH or os.environ.get('SPANVER_ACCEPTANCE')
            or os.environ.get('SPANVER_CONSOLIDATION_STAGE') != stage
            or os.environ.get('SPANVER_SOURCE_SHA') != os.environ.get('GITHUB_SHA')):
        raise ValueError('first-attempt exact-source manual CI on the active branch required')
    if (ROOT / 'data/stage1_tradeoff_receipt.json').exists() and stage == 'curve':
        raise ValueError('trade-off analysis is terminal; no implicit repeat')


def live_source(s):
    r = archive.gh('actions/runs/' + str(s['run_id']))
    a = archive.gh('actions/artifacts/' + str(s['artifact_id']))
    if (r['status'] != 'completed' or r['conclusion'] != 'success' or r['head_sha'] != s['head_sha']
            or r['run_attempt'] != 1 or r['event'] != 'workflow_dispatch'
            or a['expired'] or a['id'] != s['artifact_id'] or a['name'] != s['artifact_name']
            or a['digest'] != s['artifact_digest'] or a['workflow_run']['id'] != s['run_id']
            or a['workflow_run']['head_sha'] != s['head_sha']):
        raise ValueError('original CI artifact identity differs')
    return {'run': r, 'artifact': a}


def unique_dispatch():
    current = archive.gh('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    history = archive.gh('actions/workflows/stage1-consolidation.yml/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == BRANCH
           and r['display_title'] == 'Stage1 consolidation / curve']
    if (history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']
            or current['path'] != WORKFLOW or current['head_sha'] != os.environ['SPANVER_SOURCE_SHA']
            or current['run_attempt'] != 1 or current['event'] != 'workflow_dispatch'):
        raise ValueError('one first-attempt post-V6 curve dispatch required; no implicit retry')


def download(p):
    context('curve'); unique_dispatch()
    SOURCES.mkdir(parents=True, exist_ok=False)
    observed = {}
    for name, s in p['sources'].items():
        observed[name] = live_source(s)
        subprocess.run(['gh', 'run', 'download', str(s['run_id']), '--name', s['artifact_name'],
                        '--dir', str(SOURCES / name)], check=True)
    write_json(SOURCES / '_authenticated-sources.json', observed)


def verify_raw(directory, receipt):
    directory = Path(directory); receipt = read(receipt)
    manifest = archive.regular(directory / 'numerical-files.json')
    if sha256(manifest) != receipt['raw_manifest_sha256']:
        raise ValueError('sealed raw manifest differs')
    entries = read(manifest)
    for e in entries:
        rel = Path(e['path'])
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError('contained raw path required')
        path = archive.regular(directory / rel)
        if path.stat().st_size != e['bytes'] or sha256(path) != e['sha256']:
            raise ValueError('sealed raw evidence bytes differ: ' + str(rel))
    return receipt


def load_gold(directory, p):
    path = archive.regular(Path(directory) / 'registry/gold-qc.json')
    contract = p['gold_payload']
    if path.stat().st_size != contract['bytes'] or sha256(path) != contract['sha256']:
        raise ValueError('unchanged corrected TRAIN gold payload required')
    body = read(path)
    if (set(body) != {'schema', 'dataset_name', 'items'}
            or body['schema'] != 'v6-auto-QC-candidate-dataset-v1' or body['dataset_name'] != 'gold-qc'):
        raise ValueError('original gold TRAIN schema required')
    gold = body['items']
    if (len(gold) != contract['pairs'] or sum(len(q['spans']) for q in gold) != contract['spans']
            or any(q.get('split') != 'train' for q in gold)
            or digest(gold) != p['gold_reference_sha256']):
        raise ValueError('exact551/213 TRAIN reference membership, order and labels required')
    return gold


def shifted(policy, value):
    """Only translate all five effective type cuts by the same scalar.

    Pair gate, margin, score/risk values, type differences, split/novelty/NMS,
    features and models are fixed. Out-of-[0,1] cuts allow both endpoints.
    """
    if not isinstance(value, (int, float)) or not __import__('math').isfinite(value):
        raise ValueError('finite scalar required')
    own = copy.deepcopy(policy)
    own['thresholds'] = {family: cut + value for family, cut in policy['thresholds'].items()}
    return own


def axis(p):
    a = p['axis']
    return [a['minimum']] + [i / a['divisor'] for i in range(a['integer_grid_min'], a['integer_grid_max'] + 1)] + [a['maximum']]


def decode_counts(rows, tables, policy, values):
    """Exact frozen matcher counts; cache by ordered interval list, not labels.

    This loops over EVERY registered grid point; no monotonicity assumption:
    structured decoding can replace/split intervals as a cut changes.
    """
    import numpy as np
    from spanver.ensemble import decode
    from spanver.evaluate import metrics
    if (not rows or any(q.get('split') != 'train' for q in rows)
            or set(tables) != {q['pair_id'] for q in rows}):
        raise ValueError('exact TRAIN-only scored cohort required')
    policies = [shifted(policy, v) for v in values]
    result = np.empty((len(values), len(rows), 7), dtype=np.int64)
    for j, q in enumerate(rows):
        cache = {}; table = tables[q['pair_id']]
        for k, own in enumerate(policies):
            spans = decode(table, own)
            key = tuple((s['start'], s['end']) for s in spans)
            if key not in cache:
                m = metrics([q], lambda _: spans)
                cache[key] = [m['span_level'][n] for n in ('tp', 'fp', 'fn')] + [m['token_level'][n] for n in ('tp', 'fp', 'fn', 'tn')]
            result[k, j] = cache[key]
        if (j + 1) % 100 == 0:
            print('No-fit scalar decode, TRAIN pairs', j + 1, '/', len(rows), flush=True)
    return result


def best_index(counts, values, budget):
    import numpy as np
    from tools.bootstrap_v6 import rates
    c = np.asarray(counts).sum(axis=1)
    r = rates(c)
    feasible = [i for i in range(len(values)) if r[i, 1] <= budget]
    if not feasible:
        raise ValueError('all-empty endpoint must provide a feasible point')
    def ratio(a, b): return a / b if b else 0.
    return max(feasible, key=lambda i: (r[i, 0], -r[i, 1], ratio(c[i, 0], c[i, 0] + c[i, 2]),
        ratio(c[i, 0], c[i, 0] + c[i, 1]), -c[i, 1], -abs(values[i]), -values[i]))


def incremental_intervals(matrices, draw_weights):
    """Same bootstrap draws at every point, updated by whole-pair count deltas."""
    import numpy as np
    from tools.bootstrap_v6 import rates
    m, w = np.asarray(matrices), np.asarray(draw_weights)
    if m.ndim != 3 or m.shape[2] != 7 or w.shape[1] != m.shape[1]:
        raise ValueError('K x units x seven counts and matching resamples required')
    totals = w @ m[0]
    result = []
    for i, own in enumerate(m):
        if i:
            difference = own - m[i - 1]
            changed = np.flatnonzero(np.any(difference != 0, axis=1))
            if len(changed): totals += w[:, changed] @ difference[changed]
        samples = rates(totals)
        result.append(np.quantile(samples, [.025, .975], axis=0, method='linear').T.tolist())
    return result


def curve_intervals(matrices, groups, p):
    import numpy as np
    from tools.bootstrap_v6 import weights
    grouped = np.stack([matrices[:, group, :].sum(axis=1) for group in groups], axis=1)
    return {'document_source_components': incremental_intervals(grouped, weights(len(groups), p['resamples'], p['seed'] + 1)),
            'whole_pair_sensitivity': incremental_intervals(matrices, weights(matrices.shape[1], p['resamples'], p['seed']))}


def table_point(i, matrices, values, intervals):
    from tools.bootstrap_v6 import rates, FIELDS
    counts = matrices[i].sum(axis=0)
    point = rates(counts)
    return {'grid_index': int(i), 'cut_shift': values[i], 'SpanF1': float(point[0]), 'tokenFPR': float(point[1]),
            'counts': dict(zip(FIELDS, (int(c) for c in counts))),
            'CI95_pointwise_document_source': dict(zip(('SpanF1', 'tokenFPR'), intervals['document_source_components'][i])),
            'CI95_pointwise_whole_pair': dict(zip(('SpanF1', 'tokenFPR'), intervals['whole_pair_sensitivity'][i]))}


@contextmanager
def no_models():
    """Fail closed if a reused helper attempts a fit or fresh model inference."""
    from tools import final_numeric_v6 as n, levers_learning_v6 as learn
    from spanver import model_features, model_runtime
    bindings = [(n, k) for k in ('fit_base', 'fit_meta', 'fit_components', 'score_base', 'select_policy')]
    bindings += [(learn, 'fit_one'), (model_features, 'load_model'), (model_runtime, 'load_bundle')]
    saved = [(m, k, getattr(m, k)) for m, k in bindings]
    def refuse(*args, **kwargs): raise AssertionError('no-fit curve attempted model fit/inference/old selector')
    for m, k, _ in saved: setattr(m, k, refuse)
    try: yield
    finally:
        for m, k, value in saved: setattr(m, k, value)


def write_csv(path, points):
    fields = ['grid_index', 'cut_shift', 'tokenFPR', 'SpanF1']
    for scope in ('document_source', 'whole_pair'):
        for metric in ('SpanF1', 'tokenFPR'):
            fields += [f'{scope}_{metric}_low', f'{scope}_{metric}_high']
    fields += list(points[0]['counts'])
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader()
        for point in points:
            row = {k: point[k] for k in ('grid_index', 'cut_shift', 'tokenFPR', 'SpanF1')}
            row.update(point['counts'])
            for scope in ('document_source', 'whole_pair'):
                for metric, bounds in point['CI95_pointwise_' + scope].items():
                    row[f'{scope}_{metric}_low'], row[f'{scope}_{metric}_high'] = bounds
            writer.writerow(row)


def svg(points, selected, path):
    """Dependency-free figure; full path + pointwise F1 limits, not a smoothed ROC."""
    from html import escape
    x = lambda v: 80 + 760 * v
    y = lambda v: 540 - 440 * v
    line = lambda pts: ' '.join(f'{x(a):.2f},{y(b):.2f}' for a, b in pts)
    bits = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="650" viewBox="0 0 960 650">',
            '<rect width="960" height="650" fill="white"/>',
            '<g font-family="sans-serif" fill="#17212b"><text x="65" y="32" font-size="20">Frozen stack_gbm · TRAIN OOF development trade-off</text>',
            '<text x="65" y="56" font-size="13">No fits / no VAL / pointwise 95% component CIs / selection-optimistic</text>']
    for v in [0., .2, .3, .35, .4, .5, .6, .8, 1.]:
        bits += [f'<path d="M{x(v):.1f} 100 V540" stroke="#e0e5eb"/>', f'<text x="{x(v)-9:.1f}" y="563" font-size="12">{v:g}</text>']
    for v in [0., .2, .4, .5, .6, .8, 1.]:
        bits += [f'<path d="M80 {y(v):.1f} H840" stroke="#e0e5eb"/>', f'<text x="45" y="{y(v)+4:.1f}" font-size="12">{v:g}</text>']
    for side in (0, 1):
        bits.append('<polyline fill="none" stroke="#b9cce1" stroke-width="1" points="' + line([(p['tokenFPR'], p['CI95_pointwise_document_source']['SpanF1'][side]) for p in points]) + '"/>')
    bits.append('<polyline fill="none" stroke="#245c98" stroke-width="1.5" points="' + line([(p['tokenFPR'], p['SpanF1']) for p in points]) + '"/>')
    for budget, p in selected.items():
        bits += [f'<circle cx="{x(p["tokenFPR"]):.2f}" cy="{y(p["SpanF1"]):.2f}" r="4" fill="#ad3b24"/>',
                 f'<text x="{x(p["tokenFPR"])+6:.2f}" y="{y(p["SpanF1"])-8:.2f}" font-size="11">budget {escape(budget)}</text>']
    bits += ['<text x="365" y="602" font-size="16">Realized token FPR (not requested budget)</text>',
             '<text transform="translate(22,365) rotate(-90)" font-size="16">Span F1</text>',
             '<text x="65" y="632" font-size="12">All scalar-grid points and both-axis confidence limits: frozen-winner-curve.csv. No held claim.</text></g></svg>']
    Path(path).write_text('\n'.join(bits) + '\n', encoding='utf-8')


def analyse(p):
    import numpy as np
    from tools import oof_v6 as oof, final_numeric_v6 as n
    from tools.bootstrap_v6 import rates
    from tools.noise_v6 import pair_counts
    from tools.run_oof_v6 import summarize_comparisons
    from spanver.evaluate import metrics
    context('curve')
    stack_receipt = verify_raw(SOURCES / 'stack', ROOT / 'data/v6_final_campaign/stack-receipt.json')
    freeze_receipt = verify_raw(SOURCES / 'freeze', ROOT / 'data/v6_final_campaign/freeze-receipt.json')
    frozen = SOURCES / 'freeze'; stack = SOURCES / 'stack'
    if (sha256(frozen / 'frozen-configuration.json') != p['frozen_configuration_sha256']
            or sha256(frozen / 'policy.json') != p['frozen_policy_sha256']):
        raise ValueError('original sealed winner/policy required')
    config, policy = read(frozen / 'frozen-configuration.json'), read(frozen / 'policy.json')
    if config['configuration'] != 'stack_gbm' or config['policy'] != policy:
        raise ValueError('frozen winner means final stack_gbm, NOT the old arm named winner')
    gold = load_gold(SOURCES / 'qc', p)
    folds, groups, fold_info = oof.fold_assignment(gold)
    if read(stack / 'gold-folds.json') != {'assignment': folds, 'groups': groups}:
        raise ValueError('original label-blind component allocation must be unchanged')
    tables = n.restore_input_units(gold, read(stack / 'OOF-scores/stack_gbm.json'))
    anchor_raw, anchor_predictions = n.measured(gold, tables, policy)
    if anchor_raw != config['selected_OOF_development_metrics_NOT_unbiased_outer_OOF']:
        raise ValueError('full frozen development anchor does not reproduce')
    honest_predictions = read(stack / 'predictions/stack_gbm.json')
    if metrics(gold, lambda q: honest_predictions[q['pair_id']]) != config['honest_disjoint_policy_outer_OOF']:
        raise ValueError('full archived honest-policy anchor does not reproduce')
    OUTPUT.mkdir(parents=True, exist_ok=False)
    public, raw = OUTPUT / 'public', OUTPUT / 'raw'
    public.mkdir(); raw.mkdir()
    values = axis(p)
    matrices = decode_counts(gold, tables, policy, values)
    if not np.array_equal(matrices[values.index(0.)], pair_counts(gold, anchor_predictions)):
        raise ValueError('zero-shift seven-count anchor differs')
    # A fixed pair gate can keep some pairs empty even at the permissive end.
    if np.any(matrices[-1, :, :2] != 0): raise ValueError('strict all-empty endpoint missing')
    intervals = curve_intervals(matrices, groups, p)
    points = [table_point(i, matrices, values, intervals) for i in range(len(values))]
    best = best_index(matrices, values, 1.)
    development = {}
    for budget in p['budgets']:
        i = best_index(matrices, values, budget)
        development[str(budget)] = {**points[i], 'requested_tokenFPR_budget': budget,
            'loss_vs_best_on_same_scalar_path': float(rates(matrices[best].sum(axis=0))[0] - points[i]['SpanF1']),
            'budget_selected_on_same_OOF_labels': True}
    write_csv(public / 'frozen-winner-curve.csv', points)
    svg(points, development, public / 'frozen-winner-curve.svg')
    np.savez_compressed(raw / 'development-seven-counts.npz', counts=matrices)
    write_json(raw / 'row-order.json', {'pair_ids': [q['pair_id'] for q in gold], 'groups': groups, 'values': values})
    disjoint_predictions = {str(b): {} for b in p['budgets']}; fold_choices = []
    for fold in range(3):
        cal = [q for q in gold if folds[q['pair_id']] == (fold + 1) % 3]
        target = [q for q in gold if folds[q['pair_id']] == fold]
        # This baseline policy was learned ONLY on this disjoint calibration fold.
        # The final full-OOF policy is deliberately NOT used in these points.
        fold_policy = read(stack / f'policies/gbm/outer-{fold}.json')
        inner = n.restore_input_units(cal, read(stack / f'scores/outer-{fold}-inner/gbm.json'))
        outer = {q['pair_id']: tables[q['pair_id']] for q in target}
        calibration_counts = decode_counts(cal, inner, fold_policy, values)
        for budget in p['budgets']:
            i = best_index(calibration_counts, values, budget)
            own = shifted(fold_policy, values[i])
            measured, predictions = n.measured(target, outer, own)
            disjoint_predictions[str(budget)].update(predictions)
            fold_choices.append({'fold': fold, 'budget': budget, 'cut_shift': values[i],
                'policy_sha256': digest(own), 'calibration_point': rates(calibration_counts[i].sum(axis=0)).tolist(),
                'outer_point': [measured['span_level']['f1'], measured['token_level']['fpr']],
                'outer_labels_used_for_policy': False})
            write_json(raw / f'policies/{fold}-{budget}.json', own)
        del calibration_counts
    # Helper expects the target folder to exist; this is not a new training stage.
    (raw / 'uncertainty').mkdir()
    ci = summarize_comparisons(gold, disjoint_predictions, groups, [], p, raw / 'uncertainty')
    honest = {b: {'metrics': metrics(gold, lambda q: pred[q['pair_id']]),
        'CI95_document_source': ci['primary_document_source_components']['arms'][b],
        'CI95_whole_pair_sensitivity': ci['whole_pair_sensitivity']['arms'][b],
        'budget_is_calibration_constraint_not_outer_FPR_guarantee': True,
        'model_family_selected_using_all_outer_labels': True} for b, pred in disjoint_predictions.items()}
    write_json(raw / 'fold-choices.json', fold_choices)
    for b, pred in disjoint_predictions.items(): write_json(raw / f'predictions/{b}.json', pred)
    report = {'schema': 'stage1-frozen-tradeoff-result-v1', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'protocol_version': '1.0.0', 'configuration': 'stack_gbm',
        'frozen_configuration_sha256': p['frozen_configuration_sha256'], 'frozen_policy_sha256': p['frozen_policy_sha256'],
        'gold_reference_sha256': digest(gold), 'gold_pairs': len(gold), 'gold_spans': 213,
        'folds': fold_info, 'grid_points': len(values), 'axis': p['axis'],
        'global_curve_label': 'OOF scores; full-policy and budget selection use same OOF labels; development, selection-optimistic',
        'development_budget_maxima': development, 'best_on_scalar_path': points[best],
        'frozen_policy_zero_shift': points[values.index(0.)],
        'disjoint_policy_outer_points': honest, 'resamples': p['resamples'], 'seed': p['seed'],
        'all_original_anchor_metrics_reproduced': True, 'CIs_are_pointwise_not_simultaneous': True,
        'sources': p['sources'], 'limits': LIMITS, 'model_fits_performed': False,
        'fresh_model_inference_performed': False, 'VAL_reference_or_payload_opened': False,
        'held_opened': False, 'frozen_policy_changed': False, 'runtime_promoted': False,
        'all_pass': True, 'PASS_means': 'analysis executed and original anchors reproduced; NOT product acceptance'}
    report['public_files'] = {name: {'sha256': sha256(public / name), 'bytes': (public / name).stat().st_size}
        for name in ('frozen-winner-curve.csv', 'frozen-winner-curve.svg')}
    write_json(public / 'tradeoff.json', report)
    print(json.dumps({'development': development, 'disjoint_policy_outer': honest}, ensure_ascii=False), flush=True)


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--guard', action='store_true'); a.add_argument('--download', action='store_true')
    args = a.parse_args(); p = checked_plan()
    stage = os.environ.get('SPANVER_CONSOLIDATION_STAGE', '')
    context(stage)
    if args.guard: return
    if args.download: download(p); return
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens()
    # An additional audit hook denies VAL paths too, including hashing.
    def no_val(event, args):
        if event == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)):
            if Path(os.fsdecode(args[0])).name.lower() in {'val.jsonl', 'val.json', 'test.jsonl'}:
                raise PermissionError('trade-off analysis must not open VAL/test payloads')
    sys.addaudithook(no_val)
    with no_models(): analyse(p)


if __name__ == '__main__': main()
