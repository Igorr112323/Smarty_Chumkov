"""CI-only uncertainty reanalysis of frozen Phase S, never reruns its models."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import bootstrap_v6 as boot
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.data_quality import document_keys
from tools.levers_registry_v6 import load as load_front
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import _object, _regular_file, load_registry
from spanver.evaluate import metrics

PLAN = 'data/v6_next_noise_plan.json'


def check_plan(root=ROOT):
    root = Path(root)
    receipt = root / 'data/v6_next_noise_receipt.json'
    if receipt.exists() or receipt.is_symlink():
        raise ValueError('closed V6 uncertainty analysis cannot be repeated')
    p = _object(root / PLAN)
    if (p.get('schema') != 'v6-next-noise-plan-v1' or p.get('resamples') != 20000
            or p.get('seed') != 20261203 or p.get('held_authorized') is not False):
        raise ValueError('unregistered uncertainty protocol')
    for name, expected in p['files_sha256'].items():
        if sha256(_regular_file(root / name)) != expected:
            raise ValueError('noise source pin changed: ' + name)
    return p


def components(pairs):
    parent, owner = list(range(len(pairs))), {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, pair in enumerate(pairs):
        for key in sorted(document_keys(pair)):
            if key in owner:
                parent[find(i)] = find(owner[key])
            else:
                owner[key] = i
    grouped = {}
    for i in range(len(pairs)):
        grouped.setdefault(find(i), []).append(i)
    return sorted(grouped.values(), key=lambda g: g[0])


def pair_counts(pairs, predictions):
    import numpy as np
    if set(predictions) != {p['pair_id'] for p in pairs}:
        raise ValueError('frozen prediction cohort differs')
    rows = []
    for pair in pairs:
        m = metrics([pair], lambda p: predictions[p['pair_id']])
        rows.append([m['span_level'][k] for k in ('tp', 'fp', 'fn')] +
                    [m['token_level'][k] for k in ('tp', 'fp', 'fn', 'tn')])
    return np.asarray(rows, dtype=np.int64)


def analyse(matrices, resamples, seed):
    import numpy as np
    control = matrices['coordinate_control']
    names = [n for n in matrices if n not in {'original_reference', 'coordinate_control'}]
    if len(names) != 11:
        raise ValueError('closed Phase S contains exactly11interventions plus2controls')
    w = boot.weights(len(control), resamples, seed)
    results = {n: boot.paired_summary(a, control, w, family_size=len(names)) for n, a in matrices.items()}
    summary = {}
    for level in boot.LEVELS:
        adjusted = boot.holm({n: results[n][level]['centered_bootstrap_p_two_sided'] for n in names})
        for n in names:
            r = results[n][level]
            r['Holm_p_family11'] = adjusted[n]
            r['Holm_reject_two_sided_05'] = adjusted[n] < .05
            direction = r['delta_vs_control']
            worse = direction < 0 if level == 'SpanF1' else direction > 0
            r['interpretation'] = ('significantly_worse' if worse else 'significantly_better') if adjusted[n] < .05 else 'not_distinguishable_from_zero_NOT_equivalence'
        summary[level] = {'new_interventions': len(names),
            'negative_direction_points': sum(results[n][level]['delta_vs_control'] < 0 for n in names),
            'unadjusted_paired_CI_excludes_zero': sum(not r[level]['paired_delta_CI95_percentile'][0] <= 0 <= r[level]['paired_delta_CI95_percentile'][1] for n, r in results.items() if n in names),
            'Holm_significantly_worse': sum(results[n][level]['interpretation'] == 'significantly_worse' for n in names),
            'Holm_significantly_better': sum(results[n][level]['interpretation'] == 'significantly_better' for n in names),
            'not_distinguishable_from_zero': sum(not results[n][level]['Holm_reject_two_sided_05'] for n in names)}
    return {'control': boot.control_summary(control, w), 'arms': results, 'interpretation_counts': summary}, w


def run(args, plan):
    import numpy as np
    train, parent_val, _ = load_registry(args.registry, with_provenance=True)
    front, approval = load_front(args.front_registry, train, parent_val)
    val = front['val.jsonl']
    path = _regular_file(Path(args.study) / 'v6-front-study.json')
    if sha256(path) != plan['phase_S_report_sha256']:
        raise ValueError('source Phase S aggregate bytes differ')
    study = _object(path)
    if (study['all_pass'] is not True or study['provenance']['sha'] != plan['phase_S_head']
            or int(study['provenance']['run_id']) != plan['phase_S_run']):
        raise ValueError('Phase S successful identity differs')
    matrices, pins = {}, {}
    for name, arm in study['arms'].items():
        p = _regular_file(Path(args.study) / 'arms' / name / 'predictions.json')
        pred = _object(p)
        # Check every raw matrix, not just a rounded F1, before any resampling.
        observed = metrics(val, lambda pair: pred[pair['pair_id']])
        if observed != arm['val']:
            raise ValueError('frozen predictions no longer reproduce Phase S matrices: ' + name)
        matrices[name] = pair_counts(val, pred)
        pins[name] = sha256(p)
    iid, w = analyse(matrices, plan['resamples'], plan['seed'])
    groups = components(val)
    clustered = None
    if len(groups) >= 2:
        gm = {name: np.asarray([a[g].sum(axis=0) for g in groups]) for name, a in matrices.items()}
        clustered, cw = analyse(gm, plan['resamples'], plan['seed'] + 1)
        np.savez_compressed(Path(args.out) / 'cluster-draw-weights.npz', weights=cw)
    np.savez_compressed(Path(args.out) / 'pair-counts.npz', **matrices)
    np.savez_compressed(Path(args.out) / 'pair-draw-weights.npz', weights=w)
    write_json(Path(args.out) / 'pair-order.json', {'fields': list(boot.FIELDS), 'pair_ids': [p['pair_id'] for p in val], 'document_component_pair_indices': groups})
    report = {'schema': 'v6-next-noise-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'source_run': plan['phase_S_run'], 'source_head': plan['phase_S_head'], 'source_report_sha256': sha256(path),
        'resamples': plan['resamples'], 'seed': plan['seed'], 'n_pairs': len(val),
        'gold_spans': sum(len(p['spans']) for p in val), 'point_metrics_reproduced_exactly': True,
        'prediction_files_sha256': pins, 'original_phase_S_arms': len(study['arms']), 'controls': 2, 'new_interventions': 11,
        'pair_bootstrap': iid, 'document_component_sensitivity': {'components': len(groups),
            'sizes': sorted([len(g) for g in groups], reverse=True), 'seed': plan['seed'] + 1,
            'variable_pairs_per_cluster_draw': True, 'analysis': clustered},
        'files_sha256': {n: sha256(Path(args.out) / n) for n in ('pair-counts.npz', 'pair-draw-weights.npz', 'pair-order.json')},
        'multiplicity': 'primary SpanF1:Holm11; secondary tokenFPR:separate Holm11; Bonferroni simultaneous CIs also retained',
        'limits': 'Conditional on fixed models/VAL-selected policies/gold. Not nested training or selection variance, independent generalization, equivalence or annotation uncertainty. MDE is approximate and covariance-dependent.',
        'fit_performed': False, 'new_model_inference': False, 'threshold_selection': False,
        'protected_files_opened': [], 'held_opened': False, 'product_changed': False, 'all_pass': True}
    write_json(Path(args.out) / 'v6-next-noise.json', report)
    print(json.dumps({'control': iid['control'], 'counts': iid['interpretation_counts']}, indent=2), flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--study', default='out/phase-S'); p.add_argument('--out', default='out/v6-next-noise')
    args = p.parse_args(argv)
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('noise measurements require first-attempt manual CI; no held')
    deny_protected_opens()
    plan = check_plan()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    try:
        run(args, plan)
    except Exception as error:
        write_json(Path(args.out) / 'v6-next-failure.json', {'provenance': provenance(), 'stage': 'noise', 'error': str(error), 'all_pass': False, 'repeat_authorized': False})
        raise


if __name__ == '__main__':
    main()
