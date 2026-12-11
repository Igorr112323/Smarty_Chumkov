"""One prospectively pinned V6 parallel contribution study, manual CI only.

Coordinate success is a separate prerequisite. All fits are fresh; independent
process repeats and raw matrices are retained. No held, human-probe/MT repeat,
semantic acceptance fixtures, production overwrite or architectural-ceiling
claim. New auxiliary targets train the lexical 90% scorer and pair classifier;
the five-channel head is freshly refit on verified original cached TRAIN with
corrected targets, mining weights and the refreshed lexical-score channel.
"""
import argparse
from collections import Counter
import copy
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, lexical_v6, model_features
from spanver.evaluate import metrics
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.detector_augmentation import generate
from tools.experiment_silver_v6 import fnfp_table
from tools.levers_learning_v6 import (assign_folds, build_pool, candidate_matrix, contribution,
    fit_one, gate_matrix, head_matrix, mine_candidates, predictions, relabel,
    score_validation, take, vectors)
from tools.levers_registry_v6 import APPROVAL, approval, load as load_front
from tools.model_feature_cache import load as load_cache
from tools.operating_point import search
from tools.protocol_common import provenance, sha256, write_json
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file, load_registry

PLAN = 'data/levers_v6_study_plan.json'


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('V6 fits/measurements require first-attempt manual CI, no held/acceptance')
    deny_protected_opens()


def check_plan():
    receipt = ROOT / 'data/levers_v6_study_receipt.json'
    if receipt.exists() or receipt.is_symlink():
        raise ValueError('completed V6 front study cannot be repeated')
    p = _object(ROOT / PLAN)
    if (p.get('schema') != 'v6-front-study-plan-v1' or p.get('held_access_authorized') is not False
            or p.get('production_promotion_authorized') is not False or p.get('AB_review_completed') is not False
            or p.get('alphas') != [.1] or p.get('rufacts_weights') != [.1, .2, .3]
            or p.get('lexical_min_gain') != .005):
        raise ValueError('registered V6 study scope/arms differ')
    for name, digest in p['files_sha256'].items():
        if sha256(_regular_file(ROOT / name)) != digest:
            raise ValueError('registered V6 study source changed: ' + name)
    if p['registry_approval_sha256'] != sha256(_regular_file(ROOT / APPROVAL)):
        raise ValueError('V6 study data approval changed')
    return p


def save_matrix(path, matrix):
    import numpy as np
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **matrix)
    return sha256(path)


def load_matrix(path):
    import numpy as np
    with np.load(_regular_file(path), allow_pickle=False) as z:
        if not {'vectors', 'labels', 'weights'} <= set(z.files) <= {'vectors', 'labels', 'weights', 'quality'}:
            raise ValueError('unexpected raw-matrix schema')
        return {k: z[k] for k in z.files}


def repeat_fit(proof_path, out, plan):
    proof = _object(proof_path)
    if (proof['plan_sha256'] != sha256(ROOT / PLAN)
            or proof['registry_approval_sha256'] != sha256(ROOT / APPROVAL)
            or proof['source_sha'] != provenance()['sha']):
        raise ValueError('independent refit matrix/data/code binding differs')
    result = {}
    for spec in proof['matrices']:
        if spec['kind'] not in {'lexical', 'head', 'gate'} or spec['file'] != spec['kind'] + '-matrix.npz':
            raise ValueError('unregistered refit kind/path')
        path = Path(proof_path).parent / spec['file']
        if sha256(_regular_file(path)) != spec['sha256']:
            raise ValueError('independent refit matrix SHA differs')
        expected = plan['lexical_parameters'] if spec['kind'] == 'lexical' else plan['head_parameters'] if spec['kind'] == 'head' else {}
        if spec['parameters'] != expected:
            raise ValueError('independent refit changed estimator parameters')
        _, result[spec['kind']] = fit_one(spec['kind'], load_matrix(path), spec['parameters'])
    write_json(Path(out) / 'models.json', result)
    return result


def verify_refit(out, fitted, matrices, plan):
    specs = []
    for kind, matrix in matrices.items():
        path = out / (kind + '-matrix.npz')
        specs.append({'kind': kind, 'file': path.name, 'sha256': save_matrix(path, matrix),
                      'parameters': plan['lexical_parameters'] if kind == 'lexical' else plan['head_parameters'] if kind == 'head' else {}})
    proof = {'schema': 'v6-front-exact-refit-proof-v1', 'source_sha': provenance()['sha'],
             'plan_sha256': sha256(ROOT / PLAN), 'registry_approval_sha256': sha256(ROOT / APPROVAL), 'matrices': specs}
    write_json(out / 'refit-proof.json', proof)
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--repeat-proof', str((out / 'refit-proof.json').resolve()),
                    '--out', str((out / 'independent-repeat').resolve())], check=True)
    repeated = _object(out / 'independent-repeat/models.json')
    if canonical(fitted) != canonical(repeated):
        raise ValueError('independent-process fresh fit differs exactly')
    return {'independent_process_exact_match': True, 'matrices': specs,
            'proof_sha256': sha256(out / 'refit-proof.json')}


def parity(estimator, forest, x, *, head=False, regression=False):
    import numpy as np
    from spanver.exact_forests import compile_forest
    from spanver.local_ranker import predict_trees
    predictor = compile_forest(forest)
    expected = np.clip(estimator.predict(x), 0., 1.) if regression else estimator.predict_proba(x)[:, 1]
    actual = np.asarray([predictor(row) for row in x])
    reference = np.asarray([ensemble.model_risk(row, {'model': forest}) if head else predict_trees(forest, row) for row in x])
    error = max(float(np.max(np.abs(expected - actual))), float(np.max(np.abs(actual - reference)))) if len(x) else 0.
    if error > 1e-10:
        raise ValueError('exported/compiled stdlib probabilities differ from fitted estimator')
    return error


def run_oof(train, pool, plan, out):
    import numpy as np
    folds, summary = assign_folds(train, n=3)
    all_rows, misses, fit_reports = [], [], []
    # Only parent rows, never extra1400 or VAL, are the OOF prediction cohort.
    if [p['pair_id'] for p in pool.pairs[:len(train)]] != [p['pair_id'] for p in train]:
        raise ValueError('OOF parent prefix changed')
    for fold in range(3):
        own = [p for p in train if folds[p['pair_id']] != fold]
        base_indices = [i for i, p in enumerate(train) if folds[p['pair_id']] != fold]
        parent_part = take(pool, base_indices)
        fold_micro, aug = generate(own, limit=1400)
        # Even the synthetic vocabulary/donor choices are fold-only, not made
        # once on all TRAIN then filtered. IDF is unused in this pure baseline.
        extra = build_pool(fold_micro, None, extended=False)
        matrix, meta = candidate_matrix([parent_part, extra], ())
        estimator, forest = fit_one('lexical', matrix, plan['lexical_parameters'])
        folder = out / f'fold-{fold}'
        refit = verify_refit(folder, {'lexical': forest}, {'lexical': matrix}, plan)
        held_indices = [i for i, p in enumerate(train) if folds[p['pair_id']] == fold]
        held_part = take(pool, held_indices)
        probs = estimator.predict_proba(held_part.base)[:, 1]
        total = Counter()
        for pair, (left, right) in zip(held_part.pairs, held_part.offsets):
            rows, miss = mine_candidates(pair, held_part.coords[left:right], probs[left:right])
            for row in rows:
                row['fold'] = fold
            all_rows.extend(rows)
            misses.append(miss)
            total.update(r['kind'] for r in rows)
        np.savez_compressed(folder / 'OOF-predictions.npz', probabilities=probs,
                            coordinates=held_part.coords, existing_gold_quality=held_part.quality)
        write_json(folder / 'OOF-pair-order.json', {'pair_ids': [p['pair_id'] for p in held_part.pairs],
                                                  'row_intervals': held_part.offsets})
        fit_reports.append({'fold': fold, 'fit_pairs': len(own), 'predicted_pairs': len(held_indices),
            'fold_only_microclaims': aug, 'hard_candidates': dict(total), 'refit': refit,
            'raw_prediction_sha256': sha256(folder / 'OOF-predictions.npz')})
        del matrix, estimator, parent_part, extra, held_part
        gc.collect()
    if len(misses) != len(train) or {m['pair_id'] for m in misses} != {p['pair_id'] for p in train}:
        raise ValueError('OOF predictions must cover every TRAIN pair exactly once')
    mining = {(r['pair_id'], r['start'], r['end']): r for r in all_rows}
    report = {'schema': 'v6-front-TRAIN-OOF-mining-v1', 'provenance': provenance(), **summary,
              'cut': .5, 'max_per_kind_per_pair': 3, 'multiplier': 2., 'fold_fit_reports': fit_reports,
              'mined_candidates': len(mining), 'counts': dict(Counter(r['kind'] for r in all_rows)),
              'mined_by_source': dict(Counter(next(p.get('source_dataset', 'parent') for p in train if p['pair_id'] == r['pair_id']) for r in all_rows)),
              'pairs_with_missed_gold': sum(bool(m['gold_missed_at_fixed_candidate_cut']) for m in misses),
              'unrepresentable_gold_spans': sum(len(m['gold_without_candidate_at_IoU_half']) for m in misses),
              'rows_coordinates_and_gold_indices_only': all_rows, 'missed_gold': misses,
              'new_boundary_labels_created': False, 'all_TRAIN_fitted_risk_or_head_used_for_OOF': False,
              'VAL_mined': False, 'protected_files_opened': [], 'all_pass': True}
    write_json(out.parent / 'v6-front-mining.json', report)
    return mining, report


def fit_arm(name, pools, head_pool, val_pool, cache, plan, out, *, families=(), mining=None, weak_weight=0., original_val=None):
    import numpy as np
    print('FRESH ARM', name, 'families', families, 'RuFacts weight', weak_weight, flush=True)
    folder = out / 'arms' / name
    folder.mkdir(parents=True, exist_ok=True)
    matrix, metadata = candidate_matrix(pools, families, mining=mining, weak_weight=weak_weight)
    estimator, lexical = fit_one('lexical', matrix, plan['lexical_parameters'])
    p_matrix = gate_matrix(pools, estimator.predict_proba(matrix['vectors'])[:, 1], weak_weight=weak_weight)
    _, gate = fit_one('gate', p_matrix, {})
    h_matrix = head_matrix(head_pool, cache['train'], lexical, families, mining=mining)
    head_estimator, head = fit_one('head', h_matrix, plan['head_parameters'])
    fitted = {'lexical': lexical, 'gate': gate, 'head': head}
    refit = verify_refit(folder, fitted, {'lexical': matrix, 'gate': p_matrix, 'head': h_matrix}, plan)
    write_json(folder / 'models.json', fitted)
    write_json(folder / 'matrix-row-identities.json', {'row_pair_ids': metadata.pop('row_pair_ids'),
        'row_coordinates': metadata.pop('row_coordinates').tolist(), 'pairs_by_pool': [[p['pair_id'] for p in pool.pairs] for pool in pools]})
    lexical_error = parity(estimator, lexical, vectors(val_pool, families))
    unfiltered, scored = score_validation(val_pool, cache['val'], lexical, gate, head, families)
    head_x = np.asarray([r['head_vector'] for p in val_pool.pairs for r in unfiltered[p['pair_id']]['rows']])
    head_error = parity(head_estimator, head, head_x, head=True, regression=True)
    base_policy = copy.deepcopy(plan['base_policy'])
    fixed = predictions(val_pool.pairs, scored, base_policy)
    fixed_raw = metrics(val_pool.pairs, lambda p: fixed[p['pair_id']])
    policy, selected, curve = search(val_pool.pairs, [], scored, base_policy, cap=32, passes=2, global_cap=96)
    pred = predictions(val_pool.pairs, scored, policy)
    raw = metrics(val_pool.pairs, lambda p: pred[p['pair_id']])
    for level in ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level'):
        for k in ('tp', 'fp', 'fn', 'tn'):
            if selected['val'][level][k] != raw[level][k]:
                raise ValueError('full frozen evaluator disagrees with operating-point cached counts')
    old_reference = metrics(original_val, lambda p: pred[p['pair_id']]) if original_val is not None else None
    result = {'arm': name, 'families': list(families), 'RuFacts_weight': weak_weight,
        'OOF_mining_applied': bool(mining), 'training_pools': [len(p.pairs) for p in pools],
        'lexical_matrix': metadata, 'head_rows': len(h_matrix['labels']),
        'gate_rows': len(p_matrix['labels']), 'gate_effective_weight': float(p_matrix['weights'].sum()),
        'head_effective_weight': float(h_matrix['weights'].sum()),
        'head_training_scope': 'fresh original TRAIN+400-unit microclaims; corrected targets, refreshed lexical risk and optional OOF weights; NO invented auxiliary five-channel values',
        'refit': refit, 'lexical_stdlib_parity_max_abs': lexical_error, 'head_stdlib_parity_max_abs': head_error,
        'val_fixed_policy': fixed_raw, 'val': raw, 'val_same_predictions_original_reference': old_reference,
        'selected_policy': policy, 'FN_FP_by_type': fnfp_table(val_pool.pairs, pred),
        'model_sha256': sha256(folder / 'models.json'), 'all_pass': True}
    write_json(folder / 'search-curve.json', curve)
    write_json(folder / 'predictions.json', pred)
    write_json(folder / 'fixed-policy-predictions.json', fixed)
    result['search_curve_sha256'] = sha256(folder / 'search-curve.json')
    write_json(folder / 'arm-result.json', result)
    print('MEASURED', name, raw['span_level'], 'TokenFPR', raw['token_level']['fpr'], flush=True)
    del matrix, h_matrix, p_matrix, estimator, head_estimator, unfiltered, scored
    gc.collect()
    return result, pred, fitted


def main_run(args, plan):
    import numpy as np
    import scipy, sklearn
    from threadpoolctl import threadpool_info
    parent_train, parent_val, data = load_registry(args.registry, with_provenance=True)
    groups, front = load_front(args.front_registry, parent_train, parent_val)
    train, val = groups['train.jsonl'], groups['val.jsonl']
    baseline_head = ensemble.load_head(weights=args.weights)
    if (baseline_head['model_parameters'] != plan['head_parameters'] or baseline_head['policy'] != plan['base_policy']
            or model_features.weights_sha(args.weights) != plan['encoder_sha256']):
        raise ValueError('baseline head/policy/five-channel encoder differs from preregistration')
    feature_files = {}
    for name in ('features.jsonl', 'matrix.json', 'model-head-training.json'):
        found = list(Path(args.feature_cache).rglob(name))
        if len(found) != 1:
            raise ValueError('one original registered feature artifact file required: ' + name)
        feature_files[name] = _regular_file(found[0])
    cache, cache_source = load_cache(args.feature_cache, data, plan['encoder_sha256'])
    if (str(cache_source['provenance']['run_id']) != str(plan['feature_source_run'])
            or cache_source['feature_cache_sha256'] != plan['feature_cache_sha256']
            or cache_source['feature_matrix_sha256'] != plan['feature_matrix_sha256']
            or sha256(feature_files['matrix.json']) != plan['feature_matrix_sha256']):
        raise ValueError('original registered feature/matrix provenance differs')
    head_extra, head_aug = generate(parent_train, limit=400)
    if cache_source['augmentation'] != head_aug or set(cache['train']) != {p['pair_id'] for p in parent_train + head_extra} or set(cache['val']) != {p['pair_id'] for p in parent_val}:
        raise ValueError('baseline cache membership/augmentation changed')
    idf = lexical_v6.fit_idf(train)
    out = Path(args.out)
    write_json(out / 'idf.json', idf)
    micro, augmentation = generate(parent_train, limit=1400)
    if generate(train, limit=1400) != (micro, augmentation):
        raise ValueError('coordinate-only changes altered original document-derived synthetic pool')
    original_pool = build_pool(parent_train + micro, idf, cached=cache['train'])
    pool = relabel(original_pool, train + micro)
    original_head_pool = build_pool(parent_train + head_extra, idf, cached=cache['train'])
    h_pool = relabel(original_head_pool, train + head_extra)
    original_vpool = build_pool(parent_val, idf, cached=cache['val'])
    vpool = relabel(original_vpool, val)
    all_results, all_predictions, models = {}, {}, {}
    progress = {'schema': 'v6-front-study-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'scope': 'new user-authorized parallel Parts1-6, VAL-only research; human A/B still external/incomplete',
        'registry': front, 'original_parent': data, 'encoder_sha256': plan['encoder_sha256'],
        'original_cache_run': cache_source['provenance']['run_id'], 'original_cache_SHA': cache_source['feature_cache_sha256'],
        'original_lexical_microclaims': augmentation, 'original_head_microclaims': head_aug,
        'alpha': .1, 'five_token_channels_preserved': True, 'runtime_promoted': False, 'protected_files_opened': [],
        'AB_review_completed': False, 'held_inference_performed': False, 'arms': all_results, 'all_pass': False}
    def measure(name, pools, hp=h_pool, vp=vpool, **options):
        r, pred, model = fit_arm(name, pools, hp, vp, cache, plan, out, original_val=parent_val, **options)
        all_results[name], all_predictions[name], models[name] = r, pred, model
        if 'coordinate_control' in all_results:
            r['delta_vs_coordinate_control'] = r['val']['span_level']['f1'] - all_results['coordinate_control']['val']['span_level']['f1']
            r['contribution_vs_coordinate_control'] = contribution(val, all_predictions['coordinate_control'], pred)
        r['delta_vs_historical_0.436975'] = r['val']['span_level']['f1'] - plan['historical_reference_f1']
        write_json(out / 'v6-front-study.json', progress)
        return r
    reference = measure('original_reference', [original_pool], hp=original_head_pool, vp=original_vpool)
    checked_lexical = _object(ROOT / 'spanver/ranker_weights.json')
    if (canonical(models['original_reference']['lexical']) != canonical(checked_lexical['candidate'])
            or canonical(models['original_reference']['gate']) != canonical(checked_lexical['pair'])
            or canonical(models['original_reference']['head']) != canonical(baseline_head['model'])
            or reference['val_fixed_policy']['span_level']['f1'] != plan['historical_reference_f1']):
        raise ValueError('fresh original control does not exactly reproduce checked-in forests/gate/fixed F1')
    progress['original_fresh_control_exact'] = True
    # Same unchanged model/prediction sequence, new coordinate reference only.
    reference_fixed = json.loads((out / 'arms/original_reference/fixed-policy-predictions.json').read_text())
    progress['label_only_effect_at_original_fixed_policy'] = {
        'original_reference': reference['val_fixed_policy'], 'corrected_reference_same_predictions': metrics(val, lambda p: reference_fixed[p['pair_id']]),
        'note': 'same historical fixed-policy predictions; this is label-only rescoring, NOT learned gain'}
    progress['label_only_effect_at_original_freely_selected_policy'] = {
        'original_reference': reference['val'], 'corrected_reference_same_predictions': metrics(val, lambda p: all_predictions['original_reference'][p['pair_id']]),
        'note': 'original-reference free policy is kept fixed while changing only the coordinate reference'}
    control = measure('coordinate_control', [pool])
    synth_pool = build_pool(groups['synthetic6000.jsonl'], idf)
    measure('plus_synthetic6000', [pool, synth_pool])
    mining, mining_report = run_oof(train, pool, plan, out / 'OOF')
    progress['mining_summary'] = {k: mining_report[k] for k in ('counts', 'mined_candidates', 'fold_sizes', 'unrepresentable_gold_spans')}
    measure('plus_TRAIN_OOF_mining', [pool], mining=mining)
    for family in lexical_v6.FAMILIES:
        measure('lexical_' + family, [pool], families=(family,))
    measure('lexical_all_four', [pool], families=lexical_v6.FAMILIES)
    if all_results['lexical_all_four']['delta_vs_coordinate_control'] >= .005:
        accepted = list(lexical_v6.FAMILIES)
    else:
        accepted = [f for f in lexical_v6.FAMILIES if all_results['lexical_' + f]['delta_vs_coordinate_control'] >= .005]
        if len(accepted) > 1:
            union = measure('lexical_accepted_union', [pool], families=accepted)
            if union['delta_vs_coordinate_control'] < .005:
                accepted = [max(accepted, key=lambda f: all_results['lexical_' + f]['val']['span_level']['f1'])]
    progress['accepted_lexical_families'] = accepted
    progress['lexical_acceptance_rule'] = 'absolute VAL F1 gain >=.005 vs freely selected coordinate control, alone or explicitly measured combination'
    weak_pool = build_pool(groups['rufactsweak.jsonl'], idf)
    rufacts_names = []
    for weight in (.1, .2, .3):
        name = f'RuFacts_weak_{weight:.1f}'
        measure(name, [pool, weak_pool], weak_weight=weight)
        rufacts_names.append(name)
    helpful = max(rufacts_names, key=lambda n: (all_results[n]['val']['span_level']['f1'], -all_results[n]['RuFacts_weight']))
    combined = measure('combined_without_RuFacts', [pool, synth_pool], families=accepted, mining=mining)
    final_name = 'combined_without_RuFacts'
    if all_results[helpful]['delta_vs_coordinate_control'] > 0.:
        weight = all_results[helpful]['RuFacts_weight']
        trial = measure('combined_with_selected_RuFacts', [pool, synth_pool, weak_pool],
                        families=accepted, mining=mining, weak_weight=weight)
        trial['contribution_vs_same_combination_without_RuFacts'] = contribution(val, all_predictions[final_name], all_predictions[trial['arm']])
        if trial['val']['span_level']['f1'] > combined['val']['span_level']['f1']:
            final_name = trial['arm']
    progress['RuFacts_selected_standalone'] = helpful
    progress['RuFacts_in_combined'] = all_results[final_name]['RuFacts_weight']
    progress['combined_frozen_arm'] = final_name
    progress['best_observed_arm_not_independent_evaluation'] = max(all_results, key=lambda n: all_results[n]['val']['span_level']['f1'])
    frozen = out / 'frozen'
    frozen.mkdir(parents=True, exist_ok=True)
    write_json(frozen / 'models.json', models[final_name])
    shutil.copyfile(out / 'idf.json', frozen / 'idf.json')
    from spanver.levers_runtime_v6 import SCHEMA as RUNTIME_SCHEMA
    manifest = {'schema': RUNTIME_SCHEMA, 'arm': final_name, 'provenance': provenance(),
        'files_sha256': {name: sha256(frozen / name) for name in ('models.json', 'idf.json')},
        'feature_source_sha256': plan['inference_source_sha256'], 'families': accepted,
        'policy': all_results[final_name]['selected_policy'], 'encoder_sha256': plan['encoder_sha256'],
        'baseline_lexical_sha256': sha256(ROOT / 'spanver/ranker_weights.json'),
        'head_features': list(ensemble.FEATURE_NAMES), 'extra_lexical_schema': lexical_v6.SCHEMA,
        'plan_sha256': sha256(ROOT / PLAN), 'registry_manifest_sha256': front['manifest_sha256'],
        'registry_output_sha256': {n: front['outputs'][n]['sha256'] for n in front['outputs']},
        'lexical_training_files': ['train.jsonl', 'synthetic6000.jsonl'] + (['rufactsweak.jsonl'] if all_results[final_name]['RuFacts_weight'] else []),
        'additional_training': 'original TRAIN-derived1400-unit microclaims; OOF reweighting; token head original cached TRAIN+400 units with refreshed lexical risk',
        'VAL_role': 'selection/reference/parity only, never fitted, mined or used for IDF',
        'VAL': all_results[final_name]['val'], 'runtime_promoted': False, 'held_opened': False,
        'scope': 'FROZEN research candidate. No original-product/held/speed acceptance or confidence calibration claim.'}
    write_json(frozen / 'candidate.json', manifest)
    # Freeze FIRST, then VAL-only implementation parity; never a blind control.
    from spanver.levers_runtime_v6 import Predictor
    predictor = Predictor(frozen, args.weights)
    observed = {p['pair_id']: predictor(p['model_output'], p['document_text']) for p in val}
    expected = all_predictions[final_name]
    if any([(s['start'], s['end'], s['type'], s['risk']) for s in observed[pid]] !=
           [(s['start'], s['end'], s['type'], s['risk']) for s in expected[pid]] for pid in expected):
        raise ValueError('frozen full five-channel runtime differs from cached VAL predictions')
    actual = metrics(val, lambda p: observed[p['pair_id']])
    if actual != all_results[final_name]['val']:
        raise ValueError('frozen runtime full VAL matrices differ')
    progress['freeze'] = {'candidate_sha256': sha256(frozen / 'candidate.json'), 'manifest': manifest,
        'post_freeze_VAL_runtime_parity': True, 'tuning_after_freeze': False,
        'blind_or_held_control_performed': False}
    progress['combined_target_0.46_met'] = actual['span_level']['f1'] >= .46
    progress['environment'] = {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
        'sklearn': sklearn.__version__, 'threadpools': threadpool_info(), 'OPENBLAS_CORETYPE': os.environ.get('OPENBLAS_CORETYPE')}
    progress['warning'] = 'small repeatedly reused VAL; maxima descriptive/optimistic, no independent generalization or universal architecture ceiling'
    progress['all_pass'] = True
    write_json(out / 'v6-front-study.json', progress)
    write_json(out / 'v6-front-freeze.json', {'provenance': provenance(), **progress['freeze'],
        'combined_target_0.46_met': progress['combined_target_0.46_met'], 'combined_arm': final_name,
        'combined_VAL': actual, 'accepted_lexical_families': accepted, 'RuFacts_weight': progress['RuFacts_in_combined'],
        'original_fresh_control_exact': True, 'protected_files_opened': [], 'all_pass': True})
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default='out/data')
    parser.add_argument('--front-registry', default='out/front-source')
    parser.add_argument('--feature-cache', default='out/feature-source')
    parser.add_argument('--weights', default='models/rubert-tiny2')
    parser.add_argument('--out', default='out/v6-front-study')
    parser.add_argument('--repeat-proof')
    args = parser.parse_args(argv)
    context()
    plan = check_plan()
    if args.repeat_proof:
        repeat_fit(args.repeat_proof, args.out, plan)
        return 0
    try:
        return main_run(args, plan)
    except Exception as error:
        write_json(Path(args.out) / 'v6-front-failure.json', {'provenance': provenance(), 'all_pass': False,
            'error_type': type(error).__name__, 'error': str(error), 'note': 'terminal failed execution, no result-dependent rerun authorized'})
        raise


if __name__ == '__main__':
    raise SystemExit(main())
