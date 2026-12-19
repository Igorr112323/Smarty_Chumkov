"""One newly preregistered CI study: sequential curriculum, filter and type models.

Not a repeat/reopening of closed Phase S, fixed MT or review200. Every arm has
its own fresh fit, independent-process exact refit and freely selected type/
pair-gate operating point on the same unchanged corrected VAL. No held/model
promotion, human label fabrication or favorable recipe/checkpoint retries.
"""
import argparse
from collections import Counter
import copy
import gc
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, lexical_v6, fresh_ranker
from spanver.evaluate import metrics
from tools import bootstrap_v6 as boot
from tools import boosting_v6_next as gbt
from tools import type_scorers_v6_next as types
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.detector_augmentation import generate
from tools.experiment_silver_v6 import fnfp_table
from tools.levers_learning_v6 import build_pool, candidate_matrix, contribution, fit_one, gate_matrix, predictions, take
from tools.levers_registry_v6 import load as load_front
from tools.model_feature_cache import load as load_cache
from tools.noise_v6 import components, pair_counts
from tools.operating_point import budget_key, search
from tools.protocol_common import provenance, sha256, write_json
from tools.registry_v6_next import load as load_prepared
from tools.run_levers_v6 import load_matrix, parity, save_matrix
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file, load_auxiliary_registry, load_registry

PLAN = 'data/v6_next_experiment_plan.json'
ARMS = ('fresh_common_control', 'matched_gold_only_HGB', 'matched_gold_only_GBT',
        'curriculum_synthetic6000', 'curriculum_MT750', 'curriculum_RuFacts', 'curriculum_all_sources',
        'gold_heavy_filtered800', 'common_union_features', 'separate_type_scorers')
CURRICULA = ARMS[3:7]


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('new V6 fits require first-attempt manual CI without held/acceptance')
    deny_protected_opens()


def check_plan(root=ROOT):
    root = Path(root)
    receipt = root / 'data/v6_next_experiment_receipt.json'
    if receipt.exists() or receipt.is_symlink(): raise ValueError('completed new V6 experiment cannot be repeated')
    p = _object(root / PLAN)
    if (p.get('schema') != 'v6-next-experiment-plan-v1' or p.get('arms') != list(ARMS)
            or p.get('gold_continuation_passes') != 3 or p.get('new_trees_per_gold_pass') != 40
            or p.get('pretraining_trees') != 120 or p.get('min_inclusion_gain') != .005
            or p.get('resamples') != 20000 or p.get('bootstrap_seed') != 20261203
            or p.get('held_authorized') is not False or p.get('production_promotion_authorized') is not False):
        raise ValueError('new V6 recipe/uncertainty/scope differs from prospective plan')
    for name, digest in p['files_sha256'].items():
        if sha256(_regular_file(root / name)) != digest: raise ValueError('new V6 experiment source pin changed: ' + name)
    if _object(root / 'data/v6_next_noise_receipt.json').get('conclusion') != 'success':
        raise ValueError('noise-first prerequisite incomplete')
    return p


def matrix_spec(folder, name, matrix, kind, parameters, **extra):
    path = folder / (name + '.npz')
    return {'kind': kind, 'matrix': path.name, 'sha256': save_matrix(path, matrix), 'parameters': parameters, **extra}


def read_spec_matrix(folder, spec):
    rel = Path(spec['matrix'])
    if rel.name != str(rel) or rel.suffix != '.npz': raise ValueError('contained exact numerical matrix required')
    path = _regular_file(folder / rel)
    if sha256(path) != spec['sha256']: raise ValueError('independent refit matrix bytes differ')
    return load_matrix(path)


def execute_spec(folder, spec, plan):
    """No datasets opened here: first/repeat processes fit the exact same matrices."""
    kind = spec['kind']
    if kind == 'sequential_gbt':
        if spec['parameters'] != plan['sequential_parameters'] or len(spec['stages']) != 4:
            raise ValueError('unregistered sequential estimator/checkpoint count')
        stages = []
        for i, stage in enumerate(spec['stages']):
            if stage['trees'] != (120 if i == 0 else 40) or stage['update_existing_gold_leaves'] != (i > 0):
                raise ValueError('curriculum schedule changed')
            stages.append((stage['stage'], read_spec_matrix(folder, stage), stage['trees'], stage['update_existing_gold_leaves']))
        model, trace = gbt.fit_sequence(stages, spec['parameters'])
        return None, model, trace
    expected = plan['lexical_parameters'] if kind == 'lexical' else plan['head_parameters'] if kind == 'head' else {} if kind == 'gate' else None
    if expected is None or spec['parameters'] != expected: raise ValueError('unregistered component estimator')
    matrix = read_spec_matrix(folder, spec)
    est, model = fit_one(kind, matrix, expected)
    if kind == 'head': model['n_features'] = matrix['vectors'].shape[1]  # explicit genuine projected type-head schema
    if est is not None:
        import numpy as np
        positions = np.unique(np.linspace(0, len(matrix['vectors'])-1, min(1000, len(matrix['vectors'])), dtype=int))
        x = matrix['vectors'][positions]
        expected_probs = np.clip(est.predict(x), 0., 1.) if kind == 'head' else est.predict_proba(x)[:, 1]
        predict = gbt.predictor(model); actual = np.asarray([predict(row) for row in x])
        if float(np.max(np.abs(expected_probs-actual))) > 1e-10:
            raise ValueError('projected sklearn/exported numeric forest parity failed')
    return est, model, []


def verify_refit(folder, specs, models, trace, plan):
    proof = {'schema': 'v6-next-exact-refit-v1', 'source_sha': provenance()['sha'],
        'plan_sha256': sha256(ROOT / PLAN), 'preparation_approval_sha256': sha256(ROOT / 'data/v6_next_preparation_approval.json'),
        'components': specs}
    write_json(folder / 'refit-proof.json', proof)
    target = folder / 'independent-repeat'
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--repeat-proof', str((folder / 'refit-proof.json').resolve()),
                    '--out', str(target.resolve())], check=True)
    repeated = _object(target / 'models.json')
    if canonical(models) != canonical(repeated) or canonical(trace) != canonical(_object(target / 'training-trace.json')):
        raise ValueError('independent-process raw-data refit differs exactly')
    return {'independent_process_exact_match': True, 'components': specs, 'proof_sha256': sha256(folder / 'refit-proof.json')}


def replay(path, out, plan):
    proof = _object(path)
    if (proof.get('schema') != 'v6-next-exact-refit-v1' or proof['source_sha'] != provenance()['sha']
            or proof['plan_sha256'] != sha256(ROOT / PLAN)
            or proof['preparation_approval_sha256'] != sha256(ROOT / 'data/v6_next_preparation_approval.json')):
        raise ValueError('repeat proof source/plan/approved preparation differs')
    models, trace = {'lexical': {}, 'head': {}}, {}
    for section in ('lexical', 'head', 'gate'):
        for key, spec in proof['components'][section].items():
            _, model, own_trace = execute_spec(Path(path).parent, spec, plan)
            if section == 'gate': models['gate'] = model
            else: models[section][key] = model
            if own_trace: trace[key] = own_trace
    write_json(Path(out) / 'models.json', models); write_json(Path(out) / 'training-trace.json', trace)


def own_policy(pairs, tables, base, plan):
    """Free type cuts + own full pair-gate frontier; fixed decoder/alpha, no floor.

    Two type-search seeds (gate0/inherited), all own observed gate breakpoints,
    then a fresh type search at the selected gate and one final gate frontier.
    Bounded alternating search, not a proof of global joint optimization.
    """
    from tools.campaign_fnfp import Evaluator
    opts = plan['selector']; records, cells = [], []
    for gate in dict.fromkeys((0., base['gate'])):
        start = dict(copy.deepcopy(base), gate=gate)
        policy, result, curve = search(pairs, [], tables, start, cap=opts['class_cap'], passes=opts['passes'], global_cap=opts['global_cap'])
        records.append({'type_search_at_gate': gate, 'curve': curve}); cells.append((policy, result))
    evaluator = Evaluator(pairs, [], tables, base)
    values = {0., 1.+1e-10, base['gate']}
    for p in pairs:
        value = tables[p['pair_id']]['gate_probability']
        values.update((max(0., value-1e-10), min(1.+1e-10, value+1e-10)))
    gate_curve = []
    def frontier(policy, stage):
        for cut in sorted(values):
            proposal = dict(copy.deepcopy(policy), gate=cut)
            result = evaluator.measure(proposal)
            gate_curve.append({'stage': stage, 'gate': cut, 'val': result['val']})
            if result['val']['token_level']['fpr'] <= .35: cells.append((proposal, result))
    for i, (policy, _) in enumerate(list(cells)): frontier(policy, f'own gate frontier seed{i}')
    policy, result = max(cells, key=lambda c: budget_key(c[1]))
    policy, result, curve = search(pairs, [], tables, policy, cap=opts['class_cap'], passes=opts['passes'], global_cap=opts['global_cap'])
    records.append({'type_search_at_gate': policy['gate'], 'curve': curve}); cells.append((policy, result))
    frontier(policy, 'final own gate frontier')
    winner = max(cells, key=lambda c: budget_key(c[1]))
    return winner[0], winner[1], {'type_searches': records, 'gate_frontier': gate_curve, 'gate_breakpoints': len(values),
        'search': 'independent VAL-only type and pair-gate operating point per arm; fixed90/10blend/decoder; bounded not exhaustive joint',
        'old_F1_or_dev_floor': False, 'selection_optimism_removed': False}


def effective(matrix):
    import numpy as np
    return {'candidate_rows': len(matrix['labels']), 'positive_rows': int((matrix['labels'] == 1).sum()),
            'unknown_ignored_rows': int((matrix['labels'] < 0).sum()), 'effective_weight': float(matrix['weights'].sum()),
            'features': int(matrix['vectors'].shape[1])}


def sequence_spec(folder, pretrain, gold, plan, *, scratch=False):
    before = matrix_spec(folder, 'scratch-gold' if scratch else 'pretrain', pretrain, 'numerical', {})
    final = matrix_spec(folder, 'gold-only-continuation', gold, 'numerical', {})
    stages = [dict(before, stage='matched_scratch_gold' if scratch else 'silver_pretraining', trees=120, update_existing_gold_leaves=False)]
    stages.extend(dict(final, stage=f'gold_only_pass_{i+1}', trees=40, update_existing_gold_leaves=True) for i in range(3))
    return {'kind': 'sequential_gbt', 'parameters': plan['sequential_parameters'], 'stages': stages}


def train_arm(name, pools, head_pool, val_pool, cache, plan, out, *, matrix=None, sequential=None,
              architecture='common_base', typed_train=None, typed_head=None, typed_val=None,
              gold_final=False, weight_ledger=None, filtered_gate=False):
    import numpy as np
    folder = out / 'arms' / name; folder.mkdir(parents=True, exist_ok=True)
    models, trace, specs = {'lexical': {}, 'head': {}}, {}, {'lexical': {}, 'head': {}, 'gate': {}}
    features = typed_train or {}
    typed_head, typed_val = typed_head or {}, typed_val or {}
    first_estimator = None
    training_pool = pools[0]
    if architecture in {'common_union', 'separate_type'}:
        for family in (types.FAMILIES if architecture == 'separate_type' else ('common',)):
            own, meta = types.lexical_matrix(training_pool, features, family)
            spec = matrix_spec(folder, 'lexical-' + family, own, 'lexical', plan['lexical_parameters'])
            estimator, model, _ = execute_spec(folder, spec, plan)
            specs['lexical'][family], models['lexical'][family] = spec, model
        full_probs = types.lexical_probabilities(training_pool, features, models['lexical'], architecture=architecture)
    else:
        if sequential is not None:
            spec = sequence_spec(folder, sequential['pretrain'], sequential['gold'], plan, scratch=sequential.get('scratch', False))
            estimator, model, own_trace = execute_spec(folder, spec, plan)
            trace['common'] = own_trace
            specs['lexical']['common'], models['lexical']['common'] = spec, model
            full_probs = types.lexical_probabilities(training_pool, {}, models['lexical'], architecture='common_base')
        else:
            if matrix is None: matrix, _ = candidate_matrix(pools, ())
            spec = matrix_spec(folder, 'lexical-common', matrix, 'lexical', plan['lexical_parameters'])
            estimator, model, _ = execute_spec(folder, spec, plan)
            first_estimator = estimator
            specs['lexical']['common'], models['lexical']['common'] = spec, model
            full_probs = estimator.predict_proba(matrix['vectors'])[:, 1]
    # No silver/auxiliary is used after pretraining in any curriculum arm.
    g_matrix = gate_matrix(pools, full_probs)
    if gold_final: g_matrix['weights'] *= plan['gold_weight_multiplier']
    if filtered_gate:
        n = len(pools[0].pairs)
        g_matrix['weights'][:n] *= plan['gold_weight_multiplier']
        g_matrix['weights'][n:] *= .25 * g_matrix['weights'][:n].sum()/g_matrix['weights'][n:].sum()
    spec = matrix_spec(folder, 'pair-gate', g_matrix, 'gate', {})
    _, models['gate'], _ = execute_spec(folder, spec, plan); specs['gate']['shared'] = spec
    head_probs = types.lexical_probabilities(head_pool, typed_head, models['lexical'], architecture=architecture)
    h_shapes = {}
    for family in (types.FAMILIES if architecture == 'separate_type' else ('common',)):
        h_matrix = types.head_matrix(head_pool, typed_head, cache['train'], models['lexical'], architecture=architecture, family=family,
                                     probabilities=head_probs)
        if gold_final or filtered_gate: h_matrix['weights'] *= plan['gold_weight_multiplier']
        spec = matrix_spec(folder, 'head-' + family, h_matrix, 'head', plan['head_parameters'])
        _, model, _ = execute_spec(folder, spec, plan)
        models['head'][family], specs['head'][family], h_shapes[family] = model, spec, effective(h_matrix)
    refit = verify_refit(folder, specs, models, trace, plan)
    write_json(folder / 'models.json', models); write_json(folder / 'training-trace.json', trace)
    scored = types.score(val_pool, typed_val, cache['val'], models, architecture=architecture)
    # Reconcile all exported components against their actual sklearn estimators
    # where one exists; sequential raw-CART parity was checked at every stage.
    lex_parity = None
    if first_estimator is not None: lex_parity = parity(first_estimator, models['lexical']['common'], val_pool.base)
    base = copy.deepcopy(plan['base_policy'])
    fixed = predictions(val_pool.pairs, scored, base)
    policy, selected, curve = own_policy(val_pool.pairs, scored, base, plan)
    pred = predictions(val_pool.pairs, scored, policy)
    raw = metrics(val_pool.pairs, lambda p: pred[p['pair_id']])
    for level in ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level'):
        for key in ('tp', 'fp', 'fn', 'tn'):
            if raw[level][key] != selected['val'][level][key]: raise ValueError('selector/full frozen raw matrices disagree')
    result = {'arm': name, 'architecture': architecture, 'training_pair_pools': [len(p.pairs) for p in pools],
        'head_training_pairs': len(head_pool.pairs), 'gold_only_final_training': gold_final,
        'weight_ledger': weight_ledger, 'head_matrices': h_shapes, 'pair_gate_rows': len(g_matrix['labels']),
        'gate_effective_weight': float(g_matrix['weights'].sum()), 'refit': refit, 'sequential_training_trace': trace,
        'lexical_stdlib_parity_max_abs': lex_parity, 'val_fixed_policy': metrics(val_pool.pairs, lambda p: fixed[p['pair_id']]),
        'val': raw, 'selected_policy': policy, 'per_type': types.per_type_metrics(val_pool.pairs, pred),
        'FN_FP_by_type': fnfp_table(val_pool.pairs, pred), 'model_sha256': sha256(folder / 'models.json'),
        'separate_models': {'lexical': len(models['lexical']), 'quality_head': len(models['head']), 'gate': 1},
        'head_token_channels': 'five true frozen encoder channels x mean/max/min/std; no fabricated auxiliary vectors',
        'runtime_promoted': False, 'all_pass': True}
    write_json(folder / 'predictions.json', pred); write_json(folder / 'fixed-policy-predictions.json', fixed)
    write_json(folder / 'search-curve.json', curve); write_json(folder / 'arm-result.json', result)
    print('MEASURED NEW V6', name, raw['span_level'], 'tokenFPR', raw['token_level']['fpr'], flush=True)
    del matrix, g_matrix, h_matrix, models, estimator, scored, full_probs, head_probs
    gc.collect()
    return result, pred


def uncertainty(val, all_predictions, plan, out):
    import numpy as np
    names = list(all_predictions)
    if names != list(ARMS): raise ValueError('new V6 must complete the exact predeclared arm list')
    matrices = {n: pair_counts(val, pred) for n, pred in all_predictions.items()}
    comparisons = [(n, ARMS[0]) for n in ARMS[1:]] + [(n, 'matched_gold_only_GBT') for n in CURRICULA]
    comparisons += [('gold_heavy_filtered800', 'matched_gold_only_HGB'), ('separate_type_scorers', 'common_union_features')]
    if len(comparisons) != 15: raise ValueError('predeclared uncertainty comparison family differs')
    w = boot.weights(len(val), plan['resamples'], plan['bootstrap_seed'])
    summary = {a + '__vs__' + b: boot.paired_summary(matrices[a], matrices[b], w, family_size=15) for a, b in comparisons}
    for level in boot.LEVELS:
        adjusted = boot.holm({n: r[level]['centered_bootstrap_p_two_sided'] for n, r in summary.items()})
        for n, p in adjusted.items(): summary[n][level]['Holm_p_family15'] = p
    groups = components(val)
    cw = boot.weights(len(groups), plan['resamples'], plan['bootstrap_seed'] + 1)
    cm = {n: np.asarray([m[g].sum(axis=0) for g in groups]) for n, m in matrices.items()}
    sensitivity = {a + '__vs__' + b: boot.paired_summary(cm[a], cm[b], cw, family_size=15) for a, b in comparisons}
    for level in boot.LEVELS:
        adjusted = boot.holm({n: r[level]['centered_bootstrap_p_two_sided'] for n, r in sensitivity.items()})
        for n, p in adjusted.items(): sensitivity[n][level]['Holm_p_family15'] = p
    np.savez_compressed(out / 'pair-counts.npz', **matrices)
    np.savez_compressed(out / 'bootstrap-weights.npz', pairs=w, document_components=cw)
    write_json(out / 'pair-order.json', {'pair_ids': [p['pair_id'] for p in val], 'count_fields': list(boot.FIELDS), 'document_components': groups})
    return {'resamples': plan['resamples'], 'seed': plan['bootstrap_seed'], 'comparison_family_size': 15,
        'control': boot.control_summary(matrices[ARMS[0]], w), 'paired_comparisons': summary,
        'document_component_sensitivity': {'components': len(groups), 'comparisons': sensitivity},
        'limits': 'conditional fixed selected models/policies/gold only, no nested refit/VAL-selection correction or independent evaluation; non-significance is not equivalence. Point+.005 is practical inclusion, not a power guarantee.'}


def run(args, plan):
    import numpy as np
    import scipy, sklearn
    from threadpoolctl import threadpool_info
    parent_train, parent_val, data = load_registry(args.registry, with_provenance=True)
    front, fprov = load_front(args.front_registry, parent_train, parent_val)
    prepared, pprov = load_prepared(args.prepared_registry, front)
    aux, aprov = load_auxiliary_registry(Path(args.auxiliary_registry) / 'registry', purpose='isolated_silver_experiment')
    train, val, gold = front['train.jsonl'], front['val.jsonl'], prepared['gold-only.jsonl']
    cache, cprov = load_cache(args.feature_cache, data, plan['encoder_sha256'])
    if (int(cprov['provenance']['run_id']) != plan['feature_source_run'] or cprov['feature_cache_sha256'] != plan['feature_cache_sha256']
            or cprov['feature_matrix_sha256'] != plan['feature_matrix_sha256']): raise ValueError('exact cached five-channel source differs')
    micro, aug = generate(parent_train, limit=1400); hextra, haug = generate(parent_train, limit=400)
    if generate(train, limit=1400) != (micro, aug) or cprov['augmentation'] != haug:
        raise ValueError('coordinate-only preparation changed original document-derived microclaims')
    if set(cache['train']) != {p['pair_id'] for p in parent_train + hextra} or set(cache['val']) != {p['pair_id'] for p in parent_val}:
        raise ValueError('exact original cache membership differs')
    idf = lexical_v6.fit_idf(train); out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    write_json(out / 'idf.json', idf)
    pool = build_pool(train + micro, idf, cached=cache['train'])
    hp = build_pool(train + hextra, idf, cached=cache['train']); vp = build_pool(val, idf, cached=cache['val'])
    gi = {p['pair_id'] for p in gold}; gp = take(pool, [i for i, p in enumerate(pool.pairs) if p['pair_id'] in gi])
    if canonical(gp.pairs) != canonical(gold): raise ValueError('gold-only final population changed')
    def retain_order(name, own):
        write_json(out / 'raw-matrix-row-orders' / (name+'.json'), {'pair_ids': [p['pair_id'] for p in own.pairs],
            'row_intervals': own.offsets, 'coordinates': own.coords.tolist(), 'role': 'VAL_evaluation_only' if name=='VAL' else 'TRAIN'})
    for name, own in (('base', pool), ('head', hp), ('gold-only', gp), ('VAL', vp)): retain_order(name, own)
    results, pred = {}, {}
    report = {'schema': 'v6-next-experiment-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'scope': 'new sequential silver→gold-only, filtered800and separate-type VAL research after noise; not product/held acceptance',
        'preparation_run': pprov['run_id'], 'front_manifest_sha256': fprov['manifest_sha256'],
        'silver_manifest_sha256': aprov['auxiliary_manifest_sha256'], 'five_channel_cache_source': cprov['provenance'],
        'human_origin_gold_only': pprov['outputs']['gold-only.jsonl'], 'human_AB_agreement': None,
        'new_human_labels_used': 0, 'runtime_promoted': False, 'held_opened': False, 'protected_files_opened': [],
        'arms': results, 'all_pass': False}
    def measure(name, pools, head=hp, **kwargs):
        r, own = train_arm(name, pools, head, vp, cache, plan, out, **kwargs)
        results[name], pred[name] = r, own
        if name != ARMS[0]:
            r['delta_vs_control'] = r['val']['span_level']['f1']-results[ARMS[0]]['val']['span_level']['f1']
            r['contribution_vs_control'] = contribution(val, pred[ARMS[0]], own)
            r['point_gain_at_least_005'] = r['delta_vs_control'] >= plan['min_inclusion_gain']
        write_json(out / 'v6-next-experiment.json', report)
    measure(ARMS[0], [pool])
    old = _object(ROOT / 'docs/reports/v6-parallel-evidence/v6-front-study.json')['arms']['coordinate_control']
    # Original-policy matrices must reproduce exactly; own selection now also
    # permits pair-gate movement, so a free winner need not equal old free winner.
    if results[ARMS[0]]['val_fixed_policy'] != old['val_fixed_policy']:
        raise ValueError('fresh unchanged-data control no longer reproduces every original-policy matrix')
    report['fresh_control_fixed_policy_reproduces_PhaseS'] = True
    gold_matrix, _ = candidate_matrix([gp], ()); gold_matrix['weights'] *= plan['gold_weight_multiplier']
    gold_ledger = {'meaning': 'existing human-origin551pairs/213C1-C1U-P1spans, NOT new double-human annotations',
        'gold_weight_multiplier': plan['gold_weight_multiplier'], 'matrix': effective(gold_matrix),
        'silver_or_synthetic_rows_in_gold_continuation': 0}
    measure('matched_gold_only_HGB', [gp], head=gp, matrix=copy.deepcopy(gold_matrix), gold_final=True, weight_ledger=gold_ledger)
    measure('matched_gold_only_GBT', [gp], head=gp, sequential={'pretrain': gold_matrix, 'gold': gold_matrix, 'scratch': True}, gold_final=True, weight_ledger=gold_ledger)
    syn = build_pool(front['synthetic6000.jsonl'], None, extended=False)
    mt = build_pool(aux['silver_train.jsonl'], None, extended=False)
    weak = build_pool(front['rufactsweak.jsonl'], None, extended=False)
    for key, own in (('synthetic6000', syn), ('MT750', mt), ('RuFacts', weak)): retain_order(key, own)
    source_matrices = {}
    for key, source_pool in (('synthetic6000', syn), ('MT750', mt), ('RuFacts', weak)):
        m, metadata = candidate_matrix([source_pool], (), weak_weight=.2)
        if key == 'MT750': m['weights'] *= .2
        source_matrices[key] = m
    all_sources = {k: np.concatenate([source_matrices[s][k] for s in ('synthetic6000', 'MT750', 'RuFacts')]) for k in gold_matrix}
    source_matrices['all_sources'] = all_sources
    for name in CURRICULA:
        source = name.removeprefix('curriculum_')
        own = source_matrices[source]
        measure(name, [gp], head=gp, sequential={'pretrain': own, 'gold': gold_matrix}, gold_final=True,
            weight_ledger={**gold_ledger, 'pretraining_source': source, 'pretraining_matrix': effective(own),
                'final_gold_pair_IDs_sha256': __import__('hashlib').sha256(canonical([p['pair_id'] for p in gp.pairs])).hexdigest(),
                'algorithm': '120raw-threshold logistic trees on silver;3gold-only passes update bias/all old leaves+40newtrees each; no silver replay or VAL-selected checkpoint'})
    chosen = {p['pair_id'] for p in prepared['filtered800.jsonl']}
    filtered = take(syn, [i for i, p in enumerate(syn.pairs) if p['pair_id'] in chosen])
    if canonical(filtered.pairs) != canonical(prepared['filtered800.jsonl']):
        # Synthesis source order need not equal the filter's explicitly sorted
        # pair-ID order. Reindex by the frozen filtered registry, never resample.
        by_id = {p['pair_id']: i for i, p in enumerate(syn.pairs)}
        filtered = take(syn, [by_id[p['pair_id']] for p in prepared['filtered800.jsonl']])
    retain_order('filtered800', filtered)
    fm, _ = candidate_matrix([filtered], ())
    fm['weights'] *= .25*gold_matrix['weights'].sum()/fm['weights'].sum()
    mixed = {k: np.concatenate((gold_matrix[k], fm[k])) for k in gold_matrix}
    measure('gold_heavy_filtered800', [gp, filtered], head=gp, matrix=mixed, filtered_gate=True,
        weight_ledger={'gold_fraction_effective_candidate_mass': float(gold_matrix['weights'].sum()/mixed['weights'].sum()),
            'gold': effective(gold_matrix), 'filtered_synthetic': effective(fm), 'gold_only_head': True,
            'boundary_type_quality_filter_is_human_review': False})
    typed, htyped, vtyped = types.extract(pool), types.extract(hp), types.extract(vp)
    report['type_architecture'] = {'decision_time_router': 'precision evidence family; scope→contradiction; never gold type or pair ID',
        'training_route_counts': typed['route_counts'], 'head_training_route_counts': htyped['route_counts'],
        'VAL_route_counts_without_labels': vtyped['route_counts'], 'projections': {f: [types.FEATURE_NAMES[i] for i in types.columns(f)] for f in types.FAMILIES},
        'scope_subtype_threshold': 'current five precision-type cuts selected freely, scope shares contradiction model but retains its own existing child cut',
        'common_union_features': list(types.FEATURE_NAMES)}
    measure('common_union_features', [pool], architecture='common_union', typed_train=typed, typed_head=htyped, typed_val=vtyped)
    measure('separate_type_scorers', [pool], architecture='separate_type', typed_train=typed, typed_head=htyped, typed_val=vtyped)
    report['uncertainty'] = uncertainty(val, pred, plan, out)
    report['practical_inclusion_candidates_NOT_promotion'] = [n for n in ARMS[1:] if results[n]['point_gain_at_least_005']]
    report['separate_type_gain_vs_matched_common_features'] = results['separate_type_scorers']['val']['span_level']['f1']-results['common_union_features']['val']['span_level']['f1']
    report['environment'] = {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
        'sklearn': sklearn.__version__, 'threadpools': threadpool_info(), 'OPENBLAS_CORETYPE': os.environ.get('OPENBLAS_CORETYPE')}
    report['warning'] = 'reused VAL is descriptive/selected and uncertain, not independent generalization or architecture ceiling; no product promotion even if point gain passes .005'
    report['all_pass'] = True; write_json(out / 'v6-next-experiment.json', report)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--auxiliary-registry', default='out/auxiliary-source'); p.add_argument('--prepared-registry', default='out/next-source')
    p.add_argument('--feature-cache', default='out/feature-source'); p.add_argument('--out', default='out/v6-next-experiment')
    p.add_argument('--repeat-proof')
    args = p.parse_args(argv); context(); plan = check_plan()
    try:
        if args.repeat_proof: replay(args.repeat_proof, args.out, plan); return 0
        return run(args, plan)
    except Exception as e:
        write_json(Path(args.out) / 'v6-next-failure.json', {'provenance': provenance(), 'phase': 'experiment',
            'all_pass': False, 'error_type': type(e).__name__, 'error': str(e), 'retry_authorized': False})
        raise


if __name__ == '__main__':
    main()
