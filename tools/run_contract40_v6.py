"""Separately preregistered CI-only contract40 historical rebaseline/factorial.

Old closed runners are never invoked. Their pure input-isolation/export helpers
are reused with pinned bytes, not their selection rules or terminal receipts.
No VAL inference before selection receipt; at most one winner plus comparator.
"""
import argparse
import copy
import gc
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, fresh_ranker, lexical_v6, multispan, precision
from spanver.evaluate import metrics
from spanver.local_ranker import logistic
from tools import contract40_v6 as c, oof_v6 as oof, run_oof_v6 as old
from tools import boosting_v6_next as gbt, type_scorers_v6_next as shared
from tools.levers_learning_v6 import build_pool, candidate_matrix, gate_matrix, predictions, vectors
from tools.noise_v6 import components
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import digest
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file, load_auxiliary_registry

PLAN = 'data/v6_contract40_plan.json'
PREFLIGHT = 'data/v6_contract40_preflight_receipt.json'
SELECTION = 'data/v6_contract40_selection_receipt.json'
CONFIRMATION = 'data/v6_contract40_confirmation_receipt.json'
INVENTORY = 'data/v6_historical_rebaseline_inventory.json'
REPORTS = {'preflight': 'v6-contract40-inputs.json', 'select': 'v6-contract40-selection.json',
           'confirm': 'v6-contract40-confirmation.json'}


def context():
    # This helper only establishes CI/open isolation, not permission to reopen
    # gold551-oof-v1. In particular old.check_plan/main are NEVER called.
    old.context()


def check_plan(mode='fixtures', root=ROOT):
    root = Path(root)
    if mode not in {'fixtures', 'preflight', 'select', 'confirm'}: raise ValueError('explicit new contract40 stage required')
    terminal = root / (CONFIRMATION if mode == 'confirm' else PREFLIGHT if mode == 'preflight' else SELECTION)
    if mode != 'fixtures' and (terminal.exists() or terminal.is_symlink()):
        raise ValueError('closed contract40 stage cannot be repeated')
    p = _object(_regular_file(root / PLAN))
    if (p.get('schema') != 'v6-contract40-plan-v1' or p.get('arms') != list(c.ARMS)
            or p.get('recipes') != c.recipes() or p.get('comparisons') != [list(x) for x in c.comparisons()]
            or p.get('outer_folds') != 3 or p.get('inner_calibration') != 'cyclic_disjoint_one_of_other_two_folds'
            or p.get('selector', {}).get('FPR_limit') != .40 or p['selector'].get('soft_preference') != .35
            or p.get('target_F1') != .50 or p.get('min_oof_gain') != .01
            or p.get('filtered_pairs') != 800 or p.get('resamples') != 20000 or p.get('seed') != 20261203
            or p.get('independent_outer_inner_bundles') != 6*len(c.ARMS)
            or any(p.get(k) is not False for k in ('held_authorized', 'product_promotion_authorized', 'favorable_retry_authorized',
                'historical_study_repeat_authorized', 'human_TRAIN_admission_authorized', 'specialist_experiments_authorized'))):
        raise ValueError('unregistered contract40 scope, grid, selection or uncertainty')
    initial = _object(root/'docs/reports/v6-contract40-evidence/initial-preregistration-plan.json')
    numerical = lambda q: {k:v for k,v in q.items() if k != 'files_sha256'}
    if numerical(p) != numerical(initial):
        raise ValueError('authored/pre-fit repair cannot change registered numerical contract40 rules')
    required = {PLAN.replace('v6_contract40_plan.json','v6_historical_rebaseline_inventory.json'),
        'tools/run_contract40_v6.py','tools/contract40_v6.py','tools/operating_point_contract40_v6.py',
        'tools/historical_rebaseline_v6.py','tools/run_oof_v6.py','tools/oof_v6.py',
        '.github/workflows/v6-contract40.yml','.github/workflows/train.yml',
        'tools/new_human_v6.py','tools/new_human_v6_followup.py','tools/human_handback_observability_v6.py'}
    if not required <= set(p.get('files_sha256', {})):
        raise ValueError('complete prospective source pins required')
    for name, expected in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError('contained prospective source path required')
        if sha256(_regular_file(root / rel)) != expected: raise ValueError('contract40 prospective source pin changed: ' + name)
    inventory = _object(root / INVENTORY)
    for name, expected in inventory['source_reports_sha256'].items():
        if not name.startswith('docs/reports/') or '..' in Path(name).parts or sha256(_regular_file(root/name)) != expected:
            raise ValueError('historical public evidence pin differs')
    for name in ('data/v6_oof_selection_receipt.json', 'data/v6_oof_confirmation_receipt.json'):
        receipt = _object(_regular_file(root / name))
        if receipt.get('conclusion') != 'success' or receipt.get('repeat_authorized') is not False:
            raise ValueError('old successful phases must remain closed')
    if mode in {'select', 'confirm'}:
        r = _object(_regular_file(root / PREFLIGHT))
        if (r.get('schema') != 'v6-contract40-preflight-receipt-v1' or r.get('conclusion') != 'success'
                or r.get('run_attempt') != 1 or r.get('event') != 'workflow_dispatch'
                or r.get('plan_sha256') != sha256(root / PLAN) or r.get('all_input_pools_validated') is not True
                or any(r.get(k) is not False for k in ('model_fits_performed', 'model_inference_performed',
                    'OOF_metrics_or_bootstrap_performed', 'VAL_inference_performed', 'held_opened', 'repeat_authorized'))):
            raise ValueError('same-plan no-fit successful preflight required')
        if sha256(_regular_file(root / r['report_path'])) != r['report_sha256']:
            raise ValueError('preflight report bytes changed')
    if mode == 'confirm':
        r = _object(_regular_file(root / SELECTION))
        if (r.get('conclusion') != 'success' or r.get('run_attempt') != 1 or r.get('event') != 'workflow_dispatch'
                or r.get('plan_sha256') != sha256(root / PLAN) or r.get('VAL_inference_performed') is not False
                or r.get('repeat_authorized') is not False or r.get('all_refits_exact') is not True
                or r.get('winner') not in c.ARMS):
            raise ValueError('committed successful OOF freeze with feasible winner required before VAL')
        if sha256(_regular_file(root / r['report_path'])) != r['report_sha256']:
            raise ValueError('selection report bytes changed')
    return p


class Population(old.Population):
    def __init__(self, parent, front, prepared, cache, mt):
        super().__init__(parent, front, prepared, cache)
        if len(mt) != 750 or any(p.get('split') != 'train' or
                p.get('supervision_role') != 'MT_weak_TRAIN_only_never_evaluation_gold' for p in mt):
            raise ValueError('exact approved750 weak MT TRAIN population required')
        self.mt = mt
        self.lineage = oof.lineage_index(self.parent+self.weak+self.filtered+mt)
        self.extended = {}; self.idfs = {}

    def fit_pools(self, excluded_ids, extended=False):
        key = tuple(sorted(excluded_ids))
        pools, ledger = super().fit_pools(excluded_ids)
        if 'MT750' not in pools:
            excluded = [p for p in self.gold if p['pair_id'] in excluded_ids]
            mt, audit = oof.isolated(self.mt, excluded, self.lineage)
            # Never silently resize a registered auxiliary layer.
            if len(mt) != 750: raise ValueError('fixed750 MT overlaps excluded gold lineage')
            pools['MT750'] = build_pool(mt, None, extended=False); ledger['MT750'] = audit
        if not extended: return pools, ledger, None
        if key not in self.extended:
            idf = lexical_v6.fit_idf(pools['control_head'].pairs)
            needed = ('control', 'control_head')
            self.extended[key] = {name: build_pool(pools[name].pairs, idf, cached=self.cache, extended=True) for name in needed}
            self.idfs[key] = idf
        return dict(pools, **self.extended[key]), ledger, self.idfs[key]


def inputs(args, plan):
    parent, front, prepared, cache, sources = old.load_inputs(args, plan)
    aux, meta = load_auxiliary_registry(Path(args.auxiliary_registry)/'registry', purpose='isolated_silver_experiment')
    sources = dict(sources, auxiliary_manifest_sha256=meta['auxiliary_manifest_sha256'],
        IDF_fitted_or_used=True, IDF_scope='fit-local retained parent documents only, in lexical-family/common-union arms',
        full_TRAIN_IDF_used_for_fold_models=False)
    return Population(parent, front, prepared, cache['train'], aux['silver_train.jsonl']), front, cache, sources


def fit_features(pool, recipe):
    return shared.extract(pool) if recipe['architecture'] == 'common_union' else {}


def lexical_vectors(pool, recipe, typed):
    return typed['vectors'] if recipe['architecture'] == 'common_union' else vectors(pool, tuple(recipe['families']))


def probabilities(pool, recipe, typed, model):
    import numpy as np
    predict = gbt.predictor(model)
    return np.asarray([predict(v) for v in lexical_vectors(pool, recipe, typed)])


def head_matrix(pool, recipe, typed, cached, lexical):
    import numpy as np
    m, _ = candidate_matrix([pool], ())
    # As in the historic lexical-family arms, the ordinary head keeps the
    # unchanged57+20+1 schema; only the lexical-risk channel is refreshed.
    base = typed['vectors'] if recipe['architecture'] == 'common_union' else pool.base
    m['vectors'] = np.concatenate((base, shared.token_channels(pool, cached),
        probabilities(pool, recipe, typed, lexical)[:, None]), axis=1)
    return m


def score(pool, recipe, cached, models):
    typed = fit_features(pool, recipe)
    lex = probabilities(pool, recipe, typed, models['lexical'])
    channels = shared.token_channels(pool, cached); hp = gbt.predictor(models['head'])
    base = typed['vectors'] if recipe['architecture'] == 'common_union' else pool.base
    tables = {}
    for pair, (left, right) in zip(pool.pairs, pool.offsets):
        source = cached[pair['pair_id']]; rows = []
        for j, original in zip(range(left, right), source['rows']):
            hv = list(base[j])+list(channels[j])+[float(lex[j])]; risk = hp(hv)
            rows.append(dict(original, head_vector=hv, lexical_risk=float(lex[j]), model_risk=risk,
                             risk=(1.-recipe['alpha'])*float(lex[j])+recipe['alpha']*risk))
        gate_rows = [dict(r, risk=r['lexical_risk']) for r in rows]
        gate = logistic(fresh_ranker.pair_features(gate_rows, pair['model_output'], pair['document_text']),
                        models['gate'], len(fresh_ranker.PAIR_FEATURE_NAMES))
        table = precision.apply(dict(source, rows=rows, gate_probability=gate), pair['model_output'], pair['document_text'])
        tables[pair['pair_id']] = multispan.with_units(table, pair['model_output'])
    return tables


def execute(folder, spec, plan):
    # Pure numeric/export helper, not the closed runner's entrypoint/selector.
    return old.execute_spec(folder, spec, plan)


def replay(path, out, plan):
    p = _object(_regular_file(path))
    if (p.get('schema') != 'v6-contract40-exact-refit-v1' or p.get('source_sha') != provenance()['sha']
            or p.get('plan_sha256') != sha256(ROOT/PLAN)):
        raise ValueError('independent refit source/plan mismatch')
    models, trace = {}, {}
    for name, spec in p['components'].items():
        models[name], own = execute(Path(path).parent, spec, plan)
        if own: trace[name] = own
    write_json(Path(out)/'models.json', models); write_json(Path(out)/'trace.json', trace)


def exact_refit(folder, specs, models, trace):
    proof = folder/'refit-proof.json'; target = folder/'independent-repeat'
    write_json(proof, {'schema':'v6-contract40-exact-refit-v1', 'source_sha':provenance()['sha'],
                      'plan_sha256':sha256(ROOT/PLAN), 'components':specs})
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--mode', 'repeat', '--proof', str(proof.resolve()),
                    '--out', str(target.resolve())], check=True)
    if canonical(models) != canonical(_object(target/'models.json')) or canonical(trace) != canonical(_object(target/'trace.json')):
        raise ValueError('independent-process exact refit mismatch')
    return {'independent_process_exact_match':True, 'proof_sha256':sha256(proof), 'components':specs}


def training_matrices(pools, recipe, cached, folder):
    """No fits. Return all explicit source/weight choices before estimation."""
    import numpy as np
    parent = recipe['training'] == 'parent_hgb'
    pool = pools['control'] if parent else pools['gold_corrected']
    hp = pools['control_head'] if parent else pools['gold_corrected']
    typed = fit_features(pool, recipe)
    lm, _ = candidate_matrix([pool], tuple(recipe['families']))
    if recipe['architecture'] == 'common_union': lm['vectors'] = typed['vectors']
    if not parent: lm['weights'] *= recipe['gold_weight']
    stage_matrices, ledger = [], {'final_training_pair_ids_sha256':digest([p['pair_id'] for p in pool.pairs]),
        'final_gold_only':not parent, 'final_silver_or_synthetic_pairs':0 if not parent else None,
        'gold_weight':recipe['gold_weight'], 'pretraining_sources':[], 'synthetic_pairs_if_used':0}
    if recipe['training'] == 'gold_gbt':
        initial = []
        for name in recipe['pretraining_sources']:
            own, _ = candidate_matrix([pools[{'RuFacts':'weak', 'filtered800':'filtered'}.get(name,name)]], (), weak_weight=.2)
            if name == 'MT750': own['weights'] *= .2
            if name == 'filtered800' and initial:
                own['weights'] *= .25*sum(float(m['weights'].sum()) for m in initial)/own['weights'].sum()
            initial.append(own)
            ledger['pretraining_sources'].append({'name':name, **old.matrix_stats(own)})
            if name == 'filtered800': ledger['synthetic_pairs_if_used'] = len(pools['filtered'].pairs)
        pm = {k:np.concatenate([m[k] for m in initial]) for k in lm} if initial else copy.deepcopy(lm)
        stage_matrices = [('pretraining' if initial else 'gold_initial', pm, 120, False)] + [
            (f'gold_only_{i+1}', lm, 40, True) for i in range(3)]
        ledger['gold_only_passes'] = 3; ledger['checkpoint_selection'] = False
    return pool, hp, typed, lm, stage_matrices, ledger


def fit_bundle(folder, recipe, pools, cached, plan, idf=None):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    pool, hp, typed, lm, stages, ledger = training_matrices(pools, recipe, cached, folder)
    if recipe['training'] == 'gold_gbt':
        entries = [dict(old.spec_matrix(folder, name, matrix, 'numeric', {}), stage=name, trees=trees,
                        update_existing=update) for name,matrix,trees,update in stages]
        spec = {'kind':'sequential', 'parameters':plan['sequential_parameters'], 'stages':entries}
    else: spec = old.spec_matrix(folder, 'lexical', lm, 'lexical', plan['lexical_parameters'])
    models, specs, trace = {}, {'lexical':spec}, {}
    models['lexical'], own = execute(folder, spec, plan)
    if own: trace['lexical'] = own
    lp = probabilities(pool, recipe, typed, models['lexical'])
    gm = gate_matrix([pool], lp)
    if recipe['training'] != 'parent_hgb': gm['weights'] *= recipe['gold_weight']
    spec = old.spec_matrix(folder, 'gate', gm, 'gate', {}); specs['gate'] = spec
    models['gate'], _ = execute(folder, spec, plan)
    hm = head_matrix(hp, recipe, fit_features(hp, recipe), cached, models['lexical'])
    if recipe['training'] != 'parent_hgb': hm['weights'] *= recipe['gold_weight']
    spec = old.spec_matrix(folder, 'head', hm, 'head', plan['head_parameters']); specs['head'] = spec
    models['head'], _ = execute(folder, spec, plan)
    refit = exact_refit(folder, specs, models, trace)
    write_json(folder/'models.json', models); write_json(folder/'trace.json', trace)
    write_json(folder/'idf.json', idf)
    write_json(folder/'matrix-row-identities.json', {'lexical_pair_ids':[p['pair_id'] for p in pool.pairs],
        'lexical_intervals':pool.offsets, 'head_pair_ids':[p['pair_id'] for p in hp.pairs], 'head_intervals':hp.offsets,
        'pretraining_pair_ids':{n:[p['pair_id'] for p in pools[{'RuFacts':'weak','filtered800':'filtered'}.get(n,n)].pairs]
                                for n in recipe['pretraining_sources']}})
    result = {'recipe':recipe, 'refit':refit, 'model_sha256':sha256(folder/'models.json'),
        'idf_sha256':sha256(folder/'idf.json'), 'training_ledger':ledger,
        'lexical_matrix':old.matrix_stats(lm), 'gate_matrix':old.matrix_stats(gm), 'head_matrix':old.matrix_stats(hm),
        'head_generated_microclaims_used':0, 'head_channels_are_actual_frozen_input_statistics':True}
    write_json(folder/'fit-result.json', result)
    return models, result


def evaluation_pool(rows, recipe, cached, idf):
    extended = bool(recipe['families']) or recipe['architecture'] == 'common_union'
    return build_pool(rows, idf, cached=cached, extended=extended)


def preflight(args, plan):
    import numpy as np
    pop, _, cache, sources = inputs(args, plan)
    folds, groups, info = oof.fold_assignment(pop.gold)
    exclusions = [('full', set())]
    for f in range(3):
        outer = {pid for pid,j in folds.items() if j == f}
        inner = {pid for pid,j in folds.items() if j == (f+1)%3}
        exclusions += [(f'outer-{f}',outer), (f'outer-{f}-inner',outer|inner)]
    populations = {}
    for name, excluded in exclusions:
        pools, ledger, idf = pop.fit_pools(excluded, extended=True)
        checks = {}
        for arm, recipe in plan['recipes'].items():
            pool, hp, typed, lm, stages, own = training_matrices(pools, recipe, cache['train'], None)
            for m in [lm]+[x[1] for x in stages]:
                if (not np.isfinite(m['vectors']).all() or not np.isfinite(m['weights']).all()
                        or (m['weights'] < 0).any() or set(np.unique(m['labels'][m['weights'] > 0])) != {0,1}):
                    raise ValueError('invalid pre-fit numeric population: '+name+'/'+arm)
            shared.token_channels(hp, cache['train'])
            checks[arm] = {'lexical_matrix':old.matrix_stats(lm), 'head_pairs':len(hp.pairs),
                           'training_ledger':own, 'fit_pair_order_sha256':digest([p['pair_id'] for p in pool.pairs])}
        populations[name] = {'arms':checks, 'isolation':ledger, 'fit_local_IDF_sha256':digest(idf)}
        print('CONTRACT40 INPUTS ONLY, NO FIT', name, flush=True)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=False)
    write_json(out/REPORTS['preflight'], {'schema':'v6-contract40-input-preflight-v1', 'provenance':provenance(),
        'plan_sha256':sha256(ROOT/PLAN), 'sources':sources, 'folds':info, 'populations':populations,
        'all_input_pools_validated':True, 'model_fits_performed':False, 'model_inference_performed':False,
        'OOF_metrics_or_bootstrap_performed':False, 'VAL_inference_performed':False, 'held_opened':False,
        'new_human_labels_used':0, 'TRAIN_admission_authorized':False, 'all_pass':True})


def select(args, plan):
    import numpy as np, scipy, sklearn
    pop, _, cache, sources = inputs(args, plan)
    folds, groups, info = oof.fold_assignment(pop.gold)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=False)
    write_json(out/'gold-folds.json', {'assignment':folds, 'groups':groups})
    report = {'schema':'v6-contract40-selection-v1', 'selection_protocol_version':'contract40-v1',
        'protocol_version':'1.0.0', 'provenance':provenance(), 'plan_sha256':sha256(ROOT/PLAN),
        'sources':sources, 'folds':info, 'gold_pairs':len(pop.gold), 'gold_spans':sum(len(p['spans']) for p in pop.gold),
        'parent_sources_excluded_for_incomplete_lineage':pop.excluded, 'OOF_arms':{},
        'historical_inventory_sha256':sha256(ROOT/INVENTORY), 'VAL_inference_performed':False,
        'VAL_used_for_selection':False, 'held_opened':False, 'runtime_promoted':False, 'new_human_labels_used':0,
        'human_AB_agreement':None, 'all_pass':False}
    all_pred, tables_by_arm = {}, {}
    for name in c.ARMS:
        recipe = plan['recipes'][name]; pred, tables, runs = {}, {}, []
        extended = bool(recipe['families']) or recipe['architecture'] == 'common_union'
        for f in range(3):
            outer = {pid for pid,j in folds.items() if j == f}; inner = {pid for pid,j in folds.items() if j == (f+1)%3}
            pools, ledger, idf = pop.fit_pools(outer|inner, extended)
            model, fit = fit_bundle(out/'fits'/name/f'outer-{f}-inner', recipe, pools, cache['train'], plan, idf)
            cal = [p for p in pop.gold if p['pair_id'] in inner]
            cal_pool = evaluation_pool(cal, recipe, cache['train'], idf)
            calibrated = score(cal_pool, recipe, cache['train'], model)
            policy, _, curve = c.select_policy(cal, calibrated, plan, recipe['alpha'])
            write_json(out/'policies'/name/f'outer-{f}.json', policy)
            write_json(out/'policies'/name/f'outer-{f}-TRAIN-calibration-search.json', curve)
            del model, calibrated, cal_pool; gc.collect()
            op, ol, oi = pop.fit_pools(outer, extended)
            model, outer_fit = fit_bundle(out/'fits'/name/f'outer-{f}', recipe, op, cache['train'], plan, oi)
            rows = [p for p in pop.gold if p['pair_id'] in outer]
            pool = evaluation_pool(rows, recipe, cache['train'], oi)
            scored = score(pool, recipe, cache['train'], model); own = predictions(rows, scored, policy)
            if set(pred)&set(own): raise ValueError('repeated outer prediction')
            pred.update(own); tables.update(scored)
            runs.append({'outer_fold':f, 'inner_calibration_fold':(f+1)%3, 'policy':policy,
                'policy_sha256':digest(policy), 'inner_fit':fit, 'outer_fit':outer_fit,
                'inner_isolation':ledger, 'outer_isolation':ol, 'outer_labels_used_for_fit_or_policy':False})
            del model, scored, pool; gc.collect()
        if set(pred) != set(folds): raise ValueError('exactly one outer prediction per gold551 input required')
        raw = metrics(pop.gold, lambda p:pred[p['pair_id']])
        report['OOF_arms'][name] = {'recipe':recipe, 'OOF':raw, 'fits':runs}
        all_pred[name] = pred; tables_by_arm[name] = tables
        write_json(out/'predictions'/(name+'.json'), pred)
        write_json(out/REPORTS['select'], report)
        print('CONTRACT40 HONEST OUTER OOF', name, raw['span_level'], 'tokenFPR', raw['token_level']['fpr'], flush=True)
    measured = {n:r['OOF'] for n,r in report['OOF_arms'].items()}
    choice = c.choose_arm(measured); report['selection'] = choice; winner = choice['winner']
    report['uncertainty'] = old.summarize_comparisons(pop.gold, all_pred, groups, c.comparisons(), plan, out)
    frozen = {}
    if winner is not None:
        for name in dict.fromkeys(('common_control', winner)):
            recipe = plan['recipes'][name]
            policy, development, curve = c.select_policy(pop.gold, tables_by_arm[name], plan, recipe['alpha'])
            folder = out/'full'/name
            write_json(folder/'policy.json', policy); write_json(folder/'TRAIN-OOF-policy-search.json', curve)
            pools, ledger, idf = pop.fit_pools(set(), bool(recipe['families']) or recipe['architecture']=='common_union')
            model, fit = fit_bundle(folder/'fit', recipe, pools, cache['train'], plan, idf)
            frozen[name] = {'arm':name, 'recipe':recipe, 'policy':policy, 'policy_sha256':sha256(folder/'policy.json'),
                'model_sha256':fit['model_sha256'], 'idf_sha256':fit['idf_sha256'], 'fit':fit,
                'TRAIN_OOF_policy_selection_metrics_NOT_honest_outer_OOF':development, 'isolation':ledger}
            del model; gc.collect()
    report['winner'] = winner; report['frozen_for_single_VAL'] = frozen
    delta = measured[winner]['span_level']['f1']-measured['common_control']['span_level']['f1'] if winner else None
    report['OOF_selected_delta_vs_control'] = delta
    report['OOF_gain_at_least_01'] = delta is not None and delta >= .01
    report['all_refits_exact'] = True; report['independent_fit_bundles'] = 6*len(c.ARMS)+len(frozen)
    report['independent_refit_bundles'] = report['independent_fit_bundles']
    report['environment'] = {'python':platform.python_version(), 'numpy':np.__version__, 'scipy':scipy.__version__, 'sklearn':sklearn.__version__}
    report['warning'] = ('Honest means no outer-label threshold fitting, not independence from historical research. '
        'The maximum over19 outer-OOF recipes remains selection-optimistic; CIs condition on fixed fits/policies/labels. '
        'Historical decoder/blend and reused VAL are exposed. Historical rebaseline is a conservative reconstruction, not a matched threshold-only bias estimate.')
    from tools.historical_rebaseline_v6 import join, markdown
    historical = join(_object(ROOT/INVENTORY), report)
    write_json(out/'v6-contract40-historical.json', historical)
    (out/'historical-rebaseline.md').write_text(markdown(historical), encoding='utf-8')
    report['historical_rebaseline_report_sha256'] = sha256(out/'v6-contract40-historical.json')
    report['all_requested_historical_candidates_honestly_rebaselined'] = historical['all_requested_historical_candidates_honestly_rebaselined']
    report['all_pass'] = True; write_json(out/REPORTS['select'], report)


def confirmation_source(directory, receipt):
    path = _regular_file(Path(directory)/REPORTS['select'])
    if sha256(path) != receipt['report_sha256']: raise ValueError('sealed selection bytes differ')
    d = _object(path)
    if (d.get('all_pass') is not True or d.get('all_refits_exact') is not True or d.get('VAL_inference_performed') is not False
            or d.get('winner') != receipt['winner'] or d.get('plan_sha256') != receipt['plan_sha256']
            or int(d['provenance']['run_id']) != receipt['run_id'] or d['provenance']['sha'] != receipt['head_sha']):
        raise ValueError('sealed selection choice/source differs')
    return d


def confirm(args, plan):
    receipt = _object(ROOT/SELECTION); source = Path(args.oof_source)
    d = confirmation_source(source, receipt); winner = d['winner']
    # No Population, TRAIN fit matrices or training code invoked in confirmation.
    _, front, _, cache, sources = old.load_inputs(args, plan)
    val = front['val.jsonl']; out = Path(args.out); out.mkdir(parents=True, exist_ok=False)
    results, pred = {}, {}
    for name in dict.fromkeys(('common_control',winner)):
        frozen = d['frozen_for_single_VAL'][name]; folder = source/'full'/name
        mp, pp, ip = (_regular_file(folder/p) for p in ('fit/models.json','policy.json','fit/idf.json'))
        if (sha256(mp) != frozen['model_sha256'] or sha256(pp) != frozen['policy_sha256']
                or sha256(ip) != frozen['idf_sha256'] or _object(pp) != frozen['policy']):
            raise ValueError('frozen full TRAIN model/policy/IDF changed')
        recipe = frozen['recipe']; idf = _object(ip) if ip.read_text().strip() != 'null' else None
        pool = evaluation_pool(val, recipe, cache['val'], idf)
        tables = score(pool, recipe, cache['val'], _object(mp))
        pred[name] = predictions(val, tables, frozen['policy'])
        results[name] = {'VAL':metrics(val, lambda p:pred[name][p['pair_id']]), 'recipe':recipe,
            **{k:frozen[k] for k in ('model_sha256','policy_sha256','idf_sha256')}}
        write_json(out/(name+'-predictions.json'), pred[name])
    contrasts = [(winner,'common_control')]
    uncertainty = old.summarize_comparisons(val, pred, components(val), contrasts, plan, out)
    not_worse = results[winner]['VAL']['span_level']['f1'] >= results['common_control']['VAL']['span_level']['f1']
    historical = results[winner]['VAL']['span_level']['f1'] >= plan['historical_VAL_control_F1']
    val_contract = (results[winner]['VAL']['span_level']['f1'] >= .50 and results[winner]['VAL']['token_level']['fpr'] <= .40)
    basic_gates = d['OOF_gain_at_least_01'] and not_worse
    v2 = basic_gates and historical
    write_json(out/REPORTS['confirm'], {'schema':'v6-contract40-confirmation-v1', 'selection_protocol_version':'contract40-v1',
        'protocol_version':'1.0.0', 'provenance':provenance(), 'plan_sha256':sha256(ROOT/PLAN), 'sources':sources,
        'OOF_selection_run':receipt['run_id'], 'OOF_selection_report_sha256':receipt['report_sha256'],
        'winner':winner, 'arms':results, 'uncertainty':uncertainty, 'OOF_selected_delta_vs_control':d['OOF_selected_delta_vs_control'],
        'OOF_gain_at_least_01':d['OOF_gain_at_least_01'], 'VAL_not_worse_than_new_control':not_worse,
        'VAL_not_worse_than_selection_inflated_historical_control':historical, 'historical_comparison_is_descriptive_not_matched':True,
        'matched_OOF_VAL_point_gates':bool(basic_gates), 'research_candidate_v2_point_gates':bool(v2),
        'historical_nonregression_guard_retained':True, 'VAL_contract_point_targets_met':val_contract,
        'product_acceptance':False, 'VAL_policy_search_or_fits':False,
        'candidate_arms_evaluated_on_VAL':1 if winner!='common_control' else 0,
        'comparators_evaluated_on_VAL':1, 'distinct_VAL_models':len(results), 'VAL_reference_changed':False,
        'held_opened':False, 'runtime_promoted':False, 'new_human_labels_used':0, 'human_AB_agreement':None,
        'all_pass':True, 'warning':'Once-only frozen confirmation on reused VAL, not fresh independent evaluation. No rescue, fit, policy search, held access or promotion. Point gates are not population guarantees.'})


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('preflight','select','confirm','repeat'), required=True); p.add_argument('--proof')
    p.add_argument('--registry',default='out/data'); p.add_argument('--front-registry',default='out/front-source')
    p.add_argument('--prepared-registry',default='out/next-source'); p.add_argument('--feature-cache',default='out/feature-source')
    p.add_argument('--auxiliary-registry',default='out/auxiliary-source'); p.add_argument('--oof-source',default='out/contract40-source')
    p.add_argument('--out',default='out/v6-contract40'); args = p.parse_args(argv)
    context(); plan = check_plan('select' if args.mode=='repeat' else args.mode)
    try:
        if args.mode == 'repeat': replay(args.proof, args.out, plan)
        else: {'preflight':preflight, 'select':select, 'confirm':confirm}[args.mode](args, plan)
    except Exception as error:
        write_json(Path(args.out)/'v6-contract40-failure.json', {'schema':'v6-contract40-failure-v1',
            'provenance':provenance(), 'phase':args.mode, 'error_type':type(error).__name__, 'error':str(error),
            'all_pass':False, 'retry_authorized':False})
        raise
    return 0


if __name__ == '__main__':
    main()
