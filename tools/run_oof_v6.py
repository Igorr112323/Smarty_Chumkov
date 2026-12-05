"""First-attempt manual-CI gold551 OOF selection, then separately sealed VAL.

This is NOT run_v6_next or its closed study. No held/model promotion. Outer
OOF predictions use policies calibrated on an inner disjoint TRAIN fold by a
model fitted without BOTH that calibration fold and the outer evaluation fold.
Each numerical fit (including control, inner fits and full fits) has a fresh
independent-process exact refit. Recipes, checkpoints and decisions are pinned.
"""
import argparse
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
from spanver.evaluate import metrics
from tools import bootstrap_v6 as boot, boosting_v6_next as gbt, oof_v6 as oof
from tools import type_scorers_v6_next as shared
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.detector_augmentation import generate
from tools.levers_learning_v6 import build_pool, candidate_matrix, fit_one, gate_matrix, predictions
from tools.levers_registry_v6 import load as load_front
from tools.model_feature_cache import load as load_cache
from tools.noise_v6 import pair_counts, components
from tools.prepare_v6_next import GOLD_SOURCES
from tools.protocol_common import provenance, sha256, write_json
from tools.registry_v6_next import load as load_prepared
from tools.review_gold_v6 import digest
from tools.run_levers_v6 import save_matrix, load_matrix
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file, load_registry

PLAN = 'data/v6_oof_plan.json'
SELECTION = 'data/v6_oof_selection_receipt.json'
CONFIRMATION = 'data/v6_oof_confirmation_receipt.json'
PREPARATION = 'data/v6_human_proposal_receipt.json'


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('OOF study requires first-attempt manual CI without acceptance/held')
    deny_protected_opens()


def check_plan(mode='fixtures', root=ROOT):
    if mode not in {'fixtures','prepare-only','select','confirm'}:
        raise ValueError('explicit registered OOF stage required')
    root = Path(root)
    terminal = root / (CONFIRMATION if mode == 'confirm' else SELECTION)
    if terminal.exists() or terminal.is_symlink(): raise ValueError('closed OOF phase cannot be repeated')
    p = _object(root / PLAN)
    if (p.get('schema') != 'v6-gold551-oof-plan-v1' or p.get('arms') != list(oof.ARMS)
            or p.get('outer_folds') != 3 or p.get('inner_calibration') != 'cyclic_disjoint_one_of_other_two_folds'
            or p.get('resamples') != 20000 or p.get('seed') != 20261203 or p.get('comparison_family_size') != 7
            or p.get('min_oof_gain') != .01 or p.get('filtered_pairs') != 800
            or p.get('held_authorized') is not False or p.get('product_promotion_authorized') is not False
            or p.get('favorable_retry_authorized') is not False):
        raise ValueError('unregistered OOF protocol/scope')
    for name, expected in p['files_sha256'].items():
        if sha256(_regular_file(root / name)) != expected: raise ValueError('prospective OOF source pin changed: ' + name)
    initial = _object(root / 'docs/reports/v6-oof-evidence/initial-preregistration-plan.json')
    numerical = lambda plan: {k:v for k,v in plan.items() if k not in {'files_sha256','pre_fit_incidents'}}
    if numerical(p) != numerical(initial): raise ValueError('pre-fit repair cannot change registered numerical OOF rules')
    if mode in {'select','confirm'}:
        if not (root / PREPARATION).is_file() or (root / PREPARATION).is_symlink():
            raise ValueError('successful prepare-only input/proposal receipt required before first model fit')
        prep = _object(root / PREPARATION)
        if (prep.get('schema') != 'v6-human-proposal-input-preflight-receipt-v1'
                or prep.get('conclusion') != 'success' or prep.get('run_attempt') != 1
                or prep.get('event') != 'workflow_dispatch' or prep.get('stage') != 'prepare-only'
                or prep.get('plan_sha256') != sha256(root / PLAN)
                or prep.get('all_input_pools_validated') is not True
                or any(prep.get(k) is not False for k in ('model_fits_performed','model_inference_performed',
                    'OOF_metrics_or_bootstrap_performed','VAL_inference_performed','held_opened','applied','TRAIN_admission_authorized'))):
            raise ValueError('same-plan successful no-fit preparation receipt required')
        for field in ('inputs_report','human_proposal_report'):
            if sha256(_regular_file(root / prep[field+'_path'])) != prep[field+'_sha256']:
                raise ValueError('archived no-fit preparation report bytes changed')
    if mode == 'confirm':
        r = _object(root / SELECTION)
        if (r.get('conclusion') != 'success' or r.get('run_attempt') != 1 or r.get('event') != 'workflow_dispatch'
                or r.get('plan_sha256') != sha256(root / PLAN) or r.get('VAL_inference_performed') is not False
                or r.get('all_refits_exact') is not True or r.get('repeat_authorized') is not False):
            raise ValueError('committed terminal OOF selection/freeze required before VAL')
    return p


def spec_matrix(folder, name, matrix, kind, parameters):
    path = folder / (name + '.npz')
    return {'kind': kind, 'matrix': path.name, 'sha256': save_matrix(path, matrix), 'parameters': parameters}


def read_matrix(folder, spec):
    rel = Path(spec['matrix'])
    if rel.name != str(rel) or rel.suffix != '.npz': raise ValueError('contained numeric matrix required')
    path = _regular_file(folder / rel)
    if sha256(path) != spec['sha256']: raise ValueError('refit matrix SHA differs')
    return load_matrix(path)


def execute_spec(folder, spec, plan):
    if spec['kind'] == 'sequential':
        if spec['parameters'] != plan['sequential_parameters'] or len(spec['stages']) != 4:
            raise ValueError('unregistered sequential fit')
        stages = []
        for i, stage in enumerate(spec['stages']):
            if stage['trees'] != (120 if i == 0 else 40) or stage['update_existing'] != (i > 0):
                raise ValueError('unregistered checkpoint/continuation')
            stages.append((stage['stage'], read_matrix(folder, stage), stage['trees'], stage['update_existing']))
        return gbt.fit_sequence(stages, spec['parameters'])
    kind = spec['kind']
    expected = plan['lexical_parameters'] if kind == 'lexical' else plan['head_parameters'] if kind == 'head' else {} if kind == 'gate' else None
    if expected is None or expected != spec['parameters']: raise ValueError('unregistered estimator parameters')
    matrix = read_matrix(folder, spec)
    estimator, model = fit_one(kind, matrix, expected)
    if estimator is not None:
        import numpy as np
        ix = np.unique(np.linspace(0, len(matrix['vectors'])-1, min(1000, len(matrix['vectors'])), dtype=int))
        x = matrix['vectors'][ix]
        y = np.clip(estimator.predict(x), 0., 1.) if kind == 'head' else estimator.predict_proba(x)[:, 1]
        predict = gbt.predictor(model)
        error = float(np.max(np.abs(y - np.asarray([predict(v) for v in x]))))
        if error > 1e-10: raise ValueError('sklearn/exported probability parity failed')
    return model, []


def replay(proof_path, out, plan):
    proof = _object(_regular_file(proof_path))
    if (proof.get('schema') != 'v6-oof-independent-refit-v1' or proof['source_sha'] != provenance()['sha']
            or proof['plan_sha256'] != sha256(ROOT / PLAN)):
        raise ValueError('refit source/plan differs')
    models, trace = {'lexical': {}, 'head': {}}, {}
    for key, spec in proof['components'].items():
        model, own = execute_spec(Path(proof_path).parent, spec, plan)
        if key == 'gate': models[key] = model
        else: models[key]['common'] = model
        if own: trace[key] = own
    write_json(Path(out) / 'models.json', models); write_json(Path(out) / 'trace.json', trace)


def exact_refit(folder, specs, models, trace):
    proof = {'schema': 'v6-oof-independent-refit-v1', 'source_sha': provenance()['sha'],
        'plan_sha256': sha256(ROOT / PLAN), 'components': specs}
    write_json(folder / 'refit-proof.json', proof)
    target = folder / 'independent-repeat'
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--mode', 'repeat', '--proof',
                    str((folder / 'refit-proof.json').resolve()), '--out', str(target.resolve())], check=True)
    if canonical(models) != canonical(_object(target / 'models.json')) or canonical(trace) != canonical(_object(target / 'trace.json')):
        raise ValueError('independent-process exact fit/trace mismatch')
    return {'independent_process_exact_match': True, 'proof_sha256': sha256(folder / 'refit-proof.json'),
            'components': specs}


def matrix_stats(matrix):
    return {'rows': len(matrix['labels']), 'active_rows': int((matrix['weights'] > 0).sum()),
        'positive_rows': int((matrix['labels'] == 1).sum()), 'effective_weight': float(matrix['weights'].sum()),
        'features': int(matrix['vectors'].shape[1])}


def fit_bundle(folder, recipe, pools, cache, plan):
    """Every call is fresh. Shared pure input matrices are not shared models."""
    import numpy as np
    folder.mkdir(parents=True, exist_ok=False)
    models, specs, trace = {'lexical': {}, 'head': {}}, {}, {}
    common = recipe['architecture'] == 'common_control'
    gold = pools['gold_corrected' if recipe.get('endpoint_corrected_training', True) else 'gold_before']
    fit_pool = pools['control'] if common else gold
    head_pool = pools['control_head'] if common else gold
    if common:
        lm, _ = candidate_matrix([fit_pool], ())
        spec = spec_matrix(folder, 'lexical', lm, 'lexical', plan['lexical_parameters'])
    else:
        gm, _ = candidate_matrix([gold], ()); gm['weights'] *= recipe['gold_finetune_weight']
        pm, _ = candidate_matrix([pools['weak']], (), weak_weight=.2)
        if recipe['filtered800_in_pretraining']:
            sm, _ = candidate_matrix([pools['filtered']], ())
            sm['weights'] *= .25 * pm['weights'].sum() / sm['weights'].sum()
            pm = {k: np.concatenate((pm[k], sm[k])) for k in pm}
        before = spec_matrix(folder, 'pretraining', pm, 'numeric', {})
        final = spec_matrix(folder, 'gold-only', gm, 'numeric', {})
        spec = {'kind': 'sequential', 'parameters': plan['sequential_parameters'],
            'stages': [dict(before, stage='RuFacts_plus_filtered800' if recipe['filtered800_in_pretraining'] else 'RuFacts', trees=120, update_existing=False)] +
                [dict(final, stage=f'gold_only_{i+1}', trees=40, update_existing=True) for i in range(3)]}
    models['lexical']['common'], own = execute_spec(folder, spec, plan); specs['lexical'] = spec
    if own: trace['lexical'] = own
    lex_probs = shared.lexical_probabilities(fit_pool, {}, models['lexical'], architecture='common_base')
    gate = gate_matrix([fit_pool], lex_probs)
    if not common: gate['weights'] *= recipe['gold_finetune_weight']
    spec = spec_matrix(folder, 'gate', gate, 'gate', {})
    models['gate'], _ = execute_spec(folder, spec, plan); specs['gate'] = spec
    head = shared.head_matrix(head_pool, {}, cache, models['lexical'], architecture='common_base')
    if not common: head['weights'] *= recipe['gold_finetune_weight']
    spec = spec_matrix(folder, 'head', head, 'head', plan['head_parameters'])
    models['head']['common'], _ = execute_spec(folder, spec, plan); specs['head'] = spec
    refit = exact_refit(folder, specs, models, trace)
    write_json(folder / 'models.json', models); write_json(folder / 'trace.json', trace)
    write_json(folder / 'matrix-row-identities.json', {'lexical_pair_ids': [p['pair_id'] for p in fit_pool.pairs],
        'head_pair_ids': [p['pair_id'] for p in head_pool.pairs], 'lexical_intervals': fit_pool.offsets,
        'head_intervals': head_pool.offsets, 'pretraining_pair_ids': [] if common else
            [p['pair_id'] for p in pools['weak'].pairs] + ([p['pair_id'] for p in pools['filtered'].pairs] if recipe['filtered800_in_pretraining'] else [])})
    result = {'recipe': copy.deepcopy(recipe), 'refit': refit, 'training_trace': trace,
        'model_sha256': sha256(folder / 'models.json'), 'gate_matrix': matrix_stats(gate), 'head_matrix': matrix_stats(head),
        'gold_pairs': len(gold.pairs), 'control_pairs': len(fit_pool.pairs) if common else None,
        'final_silver_or_synthetic_pairs': None if common else 0,
        'pretraining_pairs': None if common else len(pools['weak'].pairs) + (len(pools['filtered'].pairs) if recipe['filtered800_in_pretraining'] else 0)}
    if not common: result['gold_matrix'] = matrix_stats(gm); result['pretraining_matrix'] = matrix_stats(pm)
    write_json(folder / 'fit-result.json', result)
    return models, result


class Population:
    def __init__(self, parent_before, front, prepared, cache):
        self.gold = prepared['gold-only.jsonl']; gold_ids = {p['pair_id'] for p in self.gold}
        self.before = [p for p in parent_before if p['pair_id'] in gold_ids]
        if [oof.identity(p) for p in self.before] != [oof.identity(p) for p in self.gold]:
            raise ValueError('coordinate ablation changed gold membership/inputs/order')
        if len(self.gold) != 551 or sum(len(p['spans']) for p in self.gold) != 213:
            raise ValueError('existing corrected551/213 gold-only population differs')
        self.parent, self.excluded = oof.eligible_parent(front['train.jsonl'])
        if not gold_ids <= {p['pair_id'] for p in self.parent}: raise ValueError('OOF safety exclusion removed gold')
        self.weak, self.filtered = front['rufactsweak.jsonl'], prepared['filtered800.jsonl']
        if len(self.filtered) != 800: raise ValueError('fixed800 registry required')
        self.lineage = oof.lineage_index(self.parent + self.weak + self.filtered)
        self.cache = cache; self.memo = {}

    def fit_pools(self, excluded_ids):
        key = tuple(sorted(excluded_ids))
        if key in self.memo: return self.memo[key]
        excluded = [p for p in self.gold if p['pair_id'] in excluded_ids]
        ledger = {}
        def safe(name, rows):
            kept, ledger[name] = oof.isolated(rows, excluded, self.lineage)
            return kept
        parent = safe('parent', self.parent); weak = safe('RuFacts', self.weak); filtered = safe('filtered800', self.filtered)
        if len(filtered) != 800: raise ValueError('fixed independent filtered800 overlaps an excluded gold source')
        gold = safe('gold', self.gold); ids = {p['pair_id'] for p in gold}
        before = [p for p in self.before if p['pair_id'] in ids]
        # BOTH unit selection and replacement vocabulary/donors are regenerated
        # exclusively from this fit population, never all TRAIN then filtered.
        micro, aug = generate(parent, limit=1400)
        lineage = oof.lineage_index(parent + micro)
        if oof.isolated(micro, excluded, lineage)[0] != micro: raise ValueError('fold microclaim lineage leakage')
        # NO globally generated head augmentation. Even cache availability
        # must not select a fold-dependent synthetic head population using
        # full-TRAIN vocabulary/units. Parent channels are input-only; freshly
        # regenerated lexical microclaims always get pure fresh extraction.
        parent_cache = {p['pair_id']: self.cache[p['pair_id']] for p in parent}
        ledger['head_generated_microclaims_used'] = 0
        ledger['microclaims'] = aug
        pools = {name: build_pool(rows, None, cached=parent_cache if name == 'control' else
                                  self.cache if name in {'control_head','gold_corrected','gold_before'} else None,
                                  extended=False) for name, rows in (
            ('control', parent+micro), ('control_head', parent),
            ('gold_corrected', gold), ('gold_before', before), ('weak', weak), ('filtered', filtered))}
        self.memo[key] = pools, ledger
        return pools, ledger


def load_inputs(args, plan):
    parent, val0, data = load_registry(args.registry, with_provenance=True)
    front, fprov = load_front(args.front_registry, parent, val0)
    prepared, pprov = load_prepared(args.prepared_registry, front)
    raw, cprov = load_cache(args.feature_cache, data, plan['encoder_sha256'])
    if (int(cprov['provenance']['run_id']) != plan['feature_source_run'] or cprov['feature_cache_sha256'] != plan['feature_cache_sha256']
            or cprov['feature_matrix_sha256'] != plan['feature_matrix_sha256']):
        raise ValueError('frozen input-only five-channel cache identity differs')
    return parent, front, prepared, {s: oof.sanitized_cache(rows) for s, rows in raw.items()}, {
        'front_manifest_sha256': fprov['manifest_sha256'], 'preparation_manifest_sha256': pprov['manifest_sha256'],
        'cache_sha256': cprov['feature_cache_sha256'], 'encoder_sha256': cprov['encoder_sha256'],
        'old_task_risks_heads_gates_configs_discarded': True, 'IDF_fitted_or_used': False,
        'cache_limit': 'frozen input-only pretrained encoder summaries; upstream pretraining exposure is not proven absent'}


def validate_inputs(args, plan):
    """Read-only integration preflight. Never fit, score or select a policy.

    Exercise every distinct full/outer/inner input population and frozen cache
    coordinate check BEFORE permission for the first model fit. These are source
    mechanics, not OOF metrics or evidence that the eventual models will work.
    """
    import numpy as np
    parent, front, prepared, cache, sources = load_inputs(args,plan)
    pop = Population(parent,front,prepared,cache['train'])
    folds, groups, summary = oof.fold_assignment(pop.gold)
    exclusions = [('full',set())]
    for f in range(3):
        outer = {pid for pid,j in folds.items() if j == f}
        inner = {pid for pid,j in folds.items() if j == (f+1)%3}
        exclusions.extend(((f'outer-{f}',outer),(f'outer-{f}-inner',outer|inner)))
    populations = {}
    for name,excluded in exclusions:
        pools,ledger = pop.fit_pools(excluded)
        own = {}
        for kind,pool in pools.items():
            active = pool.weights > 0
            if (not len(pool.pairs) or any(p.get('split') != 'train' for p in pool.pairs)
                    or set(np.unique(pool.labels[active])) != {0,1}
                    or not all(np.isfinite(a).all() for a in (pool.base,pool.weights,pool.quality))):
                raise ValueError('invalid pre-fit TRAIN population: '+name+'/'+kind)
            if kind in {'control_head','gold_corrected','gold_before'}:
                shared.token_channels(pool,cache['train'])
            own[kind] = {'pairs':len(pool.pairs),'candidate_rows':len(pool.labels),
                'active_rows':int(active.sum()),'input_order_sha256':digest([oof.identity(p) for p in pool.pairs])}
        populations[name] = {'pools':own,'isolation':ledger}
        print('INPUTS ONLY, NO FIT OR MODEL INFERENCE',name,own,flush=True)
    out = Path(args.out); out.mkdir(parents=True,exist_ok=False)
    write_json(out/'v6-oof-inputs.json',{'schema':'v6-gold551-oof-input-preflight-v1',
        'provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),'sources':sources,'folds':summary,
        'gold_pairs':len(pop.gold),'gold_spans':sum(len(p['spans']) for p in pop.gold),
        'parent_sources_excluded_for_incomplete_lineage':pop.excluded,'populations':populations,
        'all_input_pools_validated':True,'model_fits_performed':False,'model_inference_performed':False,
        'OOF_metrics_or_bootstrap_performed':False,'VAL_inference_performed':False,
        'human_labels_received':0,'human_AB_agreement':None,'held_opened':False,'runtime_promoted':False,
        'all_pass':True,'warning':'Source/pool/cache mechanics ONLY; no model result, OOF estimate, CI or allocation approval.'})


def summarize_comparisons(gold, all_pred, groups, comparisons, plan, out):
    import numpy as np
    matrices = {n: pair_counts(gold, p) for n, p in all_pred.items()}
    w = boot.weights(len(gold), plan['resamples'], plan['seed'])
    cw = boot.weights(len(groups), plan['resamples'], plan['seed']+1)
    clustered = {n: np.asarray([m[g].sum(axis=0) for g in groups]) for n, m in matrices.items()}
    def analyze(mats, weights):
        stats = {n: boot.control_summary(m, weights) for n, m in mats.items()}
        comps = {a+'__vs__'+b: boot.paired_summary(mats[a], mats[b], weights, family_size=len(comparisons)) for a,b in comparisons}
        for level in boot.LEVELS:
            adjusted = boot.holm({n: r[level]['centered_bootstrap_p_two_sided'] for n,r in comps.items()})
            for n,p in adjusted.items(): comps[n][level]['Holm_p'] = p
        return {'arms': stats, 'comparisons': comps}
    np.savez_compressed(out / 'pair-counts.npz', **matrices)
    np.savez_compressed(out / 'draw-weights.npz', pairs=w, document_components=cw)
    write_json(out / 'pair-order.json', {'pair_ids': [p['pair_id'] for p in gold], 'count_fields': list(boot.FIELDS), 'groups': groups})
    return {'resamples': plan['resamples'], 'seed': plan['seed'], 'family_size': len(comparisons),
        'primary_document_source_components': analyze(clustered, cw), 'whole_pair_sensitivity': analyze(matrices, w),
        'component_count': len(groups), 'limits': 'conditional on fitted outer/inner models, policies and observed labels; overlapping fold training and recipe selection not re-fit in bootstrap. NOT annotation noise, independent evaluation, equivalence or full selection-corrected uncertainty.'}


def select(args, plan):
    import numpy as np, scipy, sklearn
    parent, front, prepared, cache, sources = load_inputs(args, plan)
    pop = Population(parent, front, prepared, cache['train'])
    folds, groups, fold_summary = oof.fold_assignment(pop.gold)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=False)
    write_json(out / 'gold-folds.json', {'assignment': folds, 'groups': groups})
    # Loaders verify immutable VAL bytes/membership, but no VAL pool, scores,
    # policy search or model inference is constructed anywhere in this phase.
    report = {'schema': 'v6-gold551-oof-selection-v1', 'protocol_version': '1.0.0', 'selection_protocol_version': 'gold551-oof-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'sources': sources, 'folds': fold_summary, 'gold_pairs': len(pop.gold), 'gold_spans': 213,
        'parent_sources_excluded_for_incomplete_lineage': pop.excluded,
        'changed_TRAIN_pairs_in_coordinate_ablation': sum(oof.signatures(a) != oof.signatures(b) for a,b in zip(pop.before,pop.gold)),
        'control_is_old_full_parent_control': False,
        'control_difference': 'conservative exclusion of historical rows without complete donor lineage; fold-only augmentation; no globally generated head augmentation. Historical VAL point is an additional non-regression guard.',
        'OOF_arms': {}, 'layer_decisions': [], 'all_pass': False, 'VAL_inference_performed': False,
        'VAL_used_for_selection': False, 'held_opened': False, 'runtime_promoted': False, 'new_human_labels_used': 0,
        'human_AB_agreement': None}
    all_pred, tables_by_arm = {}, {}
    def measure(name, recipe):
        pred, all_tables, runs = {}, {}, []
        for f in range(3):
            outer_ids = {pid for pid,j in folds.items() if j == f}
            cal_ids = {pid for pid,j in folds.items() if j == (f+1)%3}
            inner_pools, inner_ledger = pop.fit_pools(outer_ids | cal_ids)
            inner_models, inner_fit = fit_bundle(out / 'fits' / name / f'outer-{f}-inner', recipe, inner_pools, cache['train'], plan)
            cal = [p for p in pop.gold if p['pair_id'] in cal_ids]
            cal_pool = build_pool(cal, None, cached=cache['train'], extended=False)
            cal_tables = shared.score(cal_pool, {}, cache['train'], inner_models, architecture='common_base')
            policy, _, curve = oof.select_policy(cal, cal_tables, plan)
            write_json(out / 'policies' / name / f'outer-{f}.json', policy)
            write_json(out / 'policies' / name / f'outer-{f}-calibration-search.json', curve)
            del inner_models, cal_tables, cal_pool; gc.collect()
            outer_pools, outer_ledger = pop.fit_pools(outer_ids)
            model, outer_fit = fit_bundle(out / 'fits' / name / f'outer-{f}', recipe, outer_pools, cache['train'], plan)
            evaluation = [p for p in pop.gold if p['pair_id'] in outer_ids]
            eval_pool = build_pool(evaluation, None, cached=cache['train'], extended=False)
            scored = shared.score(eval_pool, {}, cache['train'], model, architecture='common_base')
            own = predictions(evaluation, scored, policy)
            if set(pred) & set(own): raise ValueError('outer OOF pair repeated')
            pred.update(own); all_tables.update(scored)
            runs.append({'outer_fold': f, 'inner_calibration_fold': (f+1)%3,
                'outer_evaluation_pairs': len(evaluation), 'inner_calibration_pairs': len(cal),
                'policy': policy, 'policy_sha256': digest(policy), 'inner_fit': inner_fit, 'outer_fit': outer_fit,
                'inner_isolation': inner_ledger, 'outer_isolation': outer_ledger,
                'outer_gold_used_for_fitting_or_policy': False})
            del model, scored, eval_pool; gc.collect()
        if set(pred) != set(folds): raise ValueError('every gold551 pair must have exactly one outer OOF prediction')
        raw = metrics(pop.gold, lambda p: pred[p['pair_id']])
        result = {'recipe': copy.deepcopy(recipe), 'OOF': raw, 'fits': runs}
        report['OOF_arms'][name] = result; all_pred[name] = pred; tables_by_arm[name] = all_tables
        write_json(out / 'predictions' / (name+'.json'), pred)
        write_json(out / 'v6-oof-selection.json', report)
        print('GOLD551 NESTED-CALIBRATION OOF', name, raw['span_level'], 'tokenFPR', raw['token_level']['fpr'], flush=True)
        return raw
    measure(oof.ARMS[0], {'architecture': 'common_control'})
    measure(oof.ARMS[1], oof.recipe())
    corrected = oof.recipe(corrected=True)
    measure(oof.ARMS[2], corrected)
    # Correct annotations are not reversed to chase a metric. This step is an
    # explicit training ablation, not an optional label/reference selection.
    selected_name, selected_recipe = oof.ARMS[2], corrected
    report['layer_decisions'].append({'layer': 'endpoint_corrections', 'retained': True,
        'basis': 'mandatory independently evidenced data-quality correction, regardless of OOF direction',
        'delta_OOF_F1': report['OOF_arms'][oof.ARMS[2]]['OOF']['span_level']['f1']-report['OOF_arms'][oof.ARMS[1]]['OOF']['span_level']['f1']})
    comparisons = [(n,oof.ARMS[0]) for n in oof.ARMS[1:]] + [(oof.ARMS[2],oof.ARMS[1])]
    for name, field, value in ((oof.ARMS[3], 'filtered800_in_pretraining', True), (oof.ARMS[4], 'gold_finetune_weight', 4.)):
        proposal = dict(selected_recipe, **{field: value}); previous = selected_name
        current = measure(name, proposal)
        selected_recipe, keep = oof.retain(selected_recipe, proposal, report['OOF_arms'][previous]['OOF'], current)
        report['layer_decisions'].append({'layer': name, 'compared_to_previous_retained_arm': previous, 'retained': keep,
            'delta_OOF_F1': current['span_level']['f1']-report['OOF_arms'][previous]['OOF']['span_level']['f1'],
            'rule': 'strict OOF F1 improvement and OOF tokenFPR<=.35; ties retain simpler recipe'})
        comparisons.append((name,previous))
        if keep: selected_name = name
    if len(comparisons) != 7: raise ValueError('registered comparison family changed')
    report['uncertainty'] = summarize_comparisons(pop.gold, all_pred, groups, comparisons, plan, out)
    selected_raw, control_raw = (report['OOF_arms'][n]['OOF'] for n in (selected_name,oof.ARMS[0]))
    delta = selected_raw['span_level']['f1']-control_raw['span_level']['f1']
    report['selected_arm'] = selected_name; report['selected_recipe'] = selected_recipe
    report['selected_OOF_delta_vs_control'] = delta; report['OOF_gain_at_least_01'] = delta >= plan['min_oof_gain']
    # Only these TWO full-data fits/policies can later be confirmed. Other arms
    # have no full-data model and are never evaluated on VAL in this study.
    full_pools, ledger = pop.fit_pools(set()); frozen = {}
    for role, name, recipe in (('control',oof.ARMS[0],{'architecture':'common_control'}), ('selected',selected_name,selected_recipe)):
        policy, selected_on_oof, curve = oof.select_policy(pop.gold, tables_by_arm[name], plan)
        write_json(out / 'full' / role / 'policy.json', policy)
        write_json(out / 'full' / role / 'TRAIN-OOF-policy-search.json', curve)
        models, fit = fit_bundle(out / 'full' / role / 'fit', recipe, full_pools, cache['train'], plan)
        frozen[role] = {'arm': name, 'recipe': recipe, 'fit': fit, 'policy': policy,
            'policy_sha256': sha256(out / 'full' / role / 'policy.json'), 'model_sha256': fit['model_sha256'],
            'TRAIN_OOF_policy_selection_metrics_NOT_primary_honest_OOF': selected_on_oof}
        del models; gc.collect()
    report['frozen_for_single_VAL'] = frozen; report['full_fit_isolation'] = ledger
    report['all_refits_exact'] = True; report['independent_fit_bundles'] = 32
    report['environment'] = {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__, 'sklearn': sklearn.__version__}
    report['warning'] = 'OOF improves selection separation, not annotation truth. Primary OOF uses disjoint inner calibration; final policy tuned on TRAIN OOF is a separate optimistic development result. Historical decoder/pretraining and repeatedly used VAL are not fresh independence. No favorable retries or promotion.'
    report['all_pass'] = True; write_json(out / 'v6-oof-selection.json', report)


def confirmation_source(directory, receipt):
    path = _regular_file(Path(directory) / 'v6-oof-selection.json')
    if sha256(path) != receipt['report_sha256']: raise ValueError('sealed OOF report bytes differ')
    d = _object(path)
    if (d.get('all_pass') is not True or d.get('all_refits_exact') is not True
            or d.get('VAL_inference_performed') is not False or int(d['provenance']['run_id']) != receipt['run_id']
            or d['provenance']['sha'] != receipt['head_sha'] or d['plan_sha256'] != receipt['plan_sha256']
            or d['selected_arm'] != receipt['selected_arm'] or d['selected_recipe'] != receipt['selected_recipe']):
        raise ValueError('sealed OOF choice/provenance differs')
    return d


def confirm(args, plan):
    receipt = _object(ROOT / SELECTION); source = Path(args.oof_source)
    d = confirmation_source(source, receipt)
    _, front, _, cache, sources = load_inputs(args, plan)
    val = front['val.jsonl']; pool = build_pool(val, None, cached=cache['val'], extended=False)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=False)
    results, pred = {}, {}
    for role in ('control','selected'):
        frozen = d['frozen_for_single_VAL'][role]; folder = source / 'full' / role
        mp, pp = _regular_file(folder / 'fit/models.json'), _regular_file(folder / 'policy.json')
        if sha256(mp) != frozen['model_sha256'] or sha256(pp) != frozen['policy_sha256']:
            raise ValueError('full TRAIN model/policy changed after OOF selection')
        model, policy = _object(mp), _object(pp)
        if policy != frozen['policy']: raise ValueError('frozen policy report mismatch')
        scored = shared.score(pool, {}, cache['val'], model, architecture='common_base')
        pred[role] = predictions(val, scored, policy)
        results[role] = {'arm': frozen['arm'], 'recipe': frozen['recipe'], 'policy': policy,
            'model_sha256': frozen['model_sha256'], 'policy_sha256': frozen['policy_sha256'],
            'VAL': metrics(val, lambda p: pred[role][p['pair_id']])}
        write_json(out / (role+'-predictions.json'), pred[role])
    uncertainty = summarize_comparisons(val, pred, components(val), [('selected','control')], plan, out)
    new_not_worse = results['selected']['VAL']['span_level']['f1'] >= results['control']['VAL']['span_level']['f1']
    historical_not_worse = results['selected']['VAL']['span_level']['f1'] >= plan['historical_VAL_control_F1']
    v2 = d['OOF_gain_at_least_01'] and new_not_worse and historical_not_worse
    report = {'schema':'v6-gold551-oof-confirmation-v1', 'protocol_version':'1.0.0', 'selection_protocol_version':'gold551-oof-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'OOF_selection_run': receipt['run_id'], 'OOF_selection_report_sha256': receipt['report_sha256'], 'sources': sources,
        'selected_arm': d['selected_arm'], 'selected_recipe': d['selected_recipe'], 'arms': results, 'uncertainty': uncertainty,
        'OOF_selected_delta_vs_control': d['selected_OOF_delta_vs_control'], 'OOF_gain_at_least_01': d['OOF_gain_at_least_01'],
        'VAL_not_worse_than_new_control': new_not_worse, 'VAL_not_worse_than_historical_control': historical_not_worse,
        'historical_VAL_control_F1': plan['historical_VAL_control_F1'], 'research_candidate_v2': bool(v2),
        'status': 'research_candidate_v2_NOT_product' if v2 else 'v2_gate_NOT_met_no_rescue_or_promotion',
        'VAL_policy_search_or_fits': False, 'candidate_arms_evaluated_on_VAL': 1, 'comparators_evaluated_on_VAL': 1,
        'VAL_reference_changed': False, 'held_opened': False, 'runtime_promoted': False,
        'new_human_labels_used': 0, 'human_AB_agreement': None, 'all_pass': True,
        'warning': 'Repeatedly used unchanged VAL is descriptive confirmation, not a fresh independent test. Point gate is not statistical proof; CIs are conditional and exclude annotation/training/selection/domain uncertainty.'}
    write_json(out / 'v6-oof-confirmation.json', report)
    print(json.dumps({'status':report['status'], 'OOF_delta':report['OOF_selected_delta_vs_control'], 'VAL':results}, ensure_ascii=False), flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('inputs-only','select','confirm','repeat'), required=True); p.add_argument('--proof')
    p.add_argument('--registry', default='out/data'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source'); p.add_argument('--feature-cache', default='out/feature-source')
    p.add_argument('--oof-source', default='out/oof-source'); p.add_argument('--out', default='out/v6-oof')
    args = p.parse_args(argv); context()
    stage = {'repeat':'select','inputs-only':'prepare-only'}.get(args.mode,args.mode)
    plan = check_plan(stage)
    try:
        if args.mode == 'repeat': replay(args.proof, args.out, plan)
        elif args.mode == 'inputs-only': validate_inputs(args,plan)
        elif args.mode == 'select': select(args, plan)
        else: confirm(args, plan)
    except Exception as e:
        write_json(Path(args.out) / 'v6-oof-failure.json', {'provenance': provenance(), 'phase': args.mode,
            'error_type': type(e).__name__, 'error': str(e), 'all_pass': False, 'retry_authorized': False})
        raise
    return 0


if __name__ == '__main__':
    main()
