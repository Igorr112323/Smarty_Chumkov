"""Technical completion of SELECT47545219874, not a new experiment or rerun.

Only six uncompleted common_union_features bundles may be fitted. Original108
completed bundles/policies/predictions remain immutable. First re-export one
retained ordinary bundle without fitting and prove semantic parity. Then apply
the sole model change: declare exported head width from its actual matrix.
No full-TRAIN model, new recipe, QC labels, VAL, held or runtime promotion.
"""
import argparse
import copy
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble
from spanver.evaluate import metrics
from tools import audit_contract40_failure_v6 as audit
from tools import contract40_v6 as c, run_contract40_v6 as original
from tools import contract40_completion_inputs_v6 as train_inputs
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import digest
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file

PLAN = 'data/v6_contract40_completion_plan.json'
FIXTURES = 'data/v6_contract40_completion_fixtures_receipt.json'
TERMINAL = 'data/v6_contract40_completion_receipt.json'
EXECUTION = 'data/v6_contract40_completion_execution.json'
AUDIT = 'data/v6_contract40_failure_audit_receipt.json'
ARM = 'common_union_features'
BUNDLES = tuple(f'outer-{f}{suffix}' for f in range(3) for suffix in ('-inner', ''))
PARITY_BUNDLE = 'fits/common_control/outer-0-inner'
REPORT = 'v6-contract40-selection.json'


def check_plan(mode='fixtures', root=ROOT):
    root = Path(root)
    if mode not in {'fixtures', 'complete', 'repeat'}:
        raise ValueError('explicit technical-completion stage required')
    if mode != 'fixtures' and any((root / p).exists() or (root / p).is_symlink() for p in (TERMINAL, EXECUTION)):
        raise ValueError('technical SELECT completion already dispatched or terminal; no repeat')
    failed, old_plan = audit.check_pins(root)
    p = _object(root / PLAN)
    if (p.get('schema') != 'v6-contract40-technical-completion-plan-v1'
            or p.get('technical_completion_of_SELECT_run') != audit.SOURCE_RUN
            or p.get('original_plan_sha256') != sha256(root / original.PLAN)
            or p.get('missing_arm') != ARM or p.get('missing_bundles') != list(BUNDLES)
            or p.get('parity_bundle_before_first_fit') != PARITY_BUNDLE
            or p.get('completed_fresh_bundles_to_reuse_without_fitting') != 108
            or p.get('new_fresh_bundles_authorized') != 6 or p.get('new_independent_refit_bundles_authorized') != 6
            or p.get('original_arms_order') != list(c.ARMS)
            or p.get('original_comparisons') != [list(x) for x in c.comparisons()]
            or p.get('original_selector') != old_plan['selector']
            or any(p.get(k) is not False for k in ('original_completed_bundle_refitting_authorized',
                'full_TRAIN_fit_authorized', 'new_recipe_or_numerical_parameter_authorized', 'new_QC_labels_authorized',
                'VAL_reference_read_authorized', 'VAL_inference_authorized', 'held_authorized',
                'product_promotion_authorized', 'favorable_retry_authorized'))):
        raise ValueError('unregistered completion-only scope or numerical change')
    initial = _object(root / 'docs/reports/v6-contract40-evidence/completion-initial-preregistration-plan.json')
    numerical = lambda value: {k: v for k, v in value.items() if k not in {'files_sha256', 'authored_revision'}}
    if numerical(initial) != numerical(p):
        raise ValueError('authored-only repair changed registered completion numerical rules')
    for name, expected in p['files_sha256'].items():
        if Path(name).is_absolute() or '..' in Path(name).parts or sha256(_regular_file(root / name)) != expected:
            raise ValueError('prospective technical-completion source pin differs: ' + name)
    a = _object(root / AUDIT)
    report = _object(root / a['report_path'])
    if (a.get('conclusion') != 'success' or a.get('source_SELECT_run') != audit.SOURCE_RUN
            or a.get('complete_fresh_bundles_retained') != 108
            or a.get('complete_independent_exact_refit_bundles_retained') != 108
            or sha256(root / a['report_path']) != a['report_sha256'] or report.get('all_pass') is not True
            or a['source_artifact_file_manifest_sha256'] != p['original_artifact_file_manifest_sha256']):
        raise ValueError('successful exact original-artifact audit required')
    if mode != 'fixtures':
        f = _object(_regular_file(root / FIXTURES))
        if (f.get('conclusion') != 'success' or f.get('plan_sha256') != sha256(root / PLAN)
                or f.get('all_pass') is not True or f.get('corpus_opened') is not False
                or f.get('model_operations_on_corpus') is not False or f.get('run_attempt') != 1
                or sha256(root / f['report_path']) != f['report_sha256']):
            raise ValueError('successful same-plan authored parity/isolation fixtures required')
    return p, old_plan, failed, report


def verify_source_metadata(root=ROOT):
    root = Path(root)
    def api(path):
        return json.loads(subprocess.check_output(['gh', 'api', 'repos/Igorr112323/Smarty_Chumkov/' + path]))
    receipts = [audit.RECEIPT, AUDIT, FIXTURES, original.PREFLIGHT,
                'data/levers_v6_registry_approval.json', 'data/v6_next_preparation_approval.json',
                'data/auxiliary_registry_v6_approval.json']
    for name in receipts:
        receipt = _object(root / name)
        run = api('actions/runs/' + str(receipt['run_id']))
        if (run['status'] != 'completed' or run['conclusion'] != receipt['conclusion']
                or run['head_sha'] != receipt['head_sha'] or run['run_attempt'] != 1
                or run['event'] != receipt['event']):
            raise ValueError('original/fixture source run identity differs')
        artifact = api('actions/artifacts/' + str(receipt['artifact_id']))
        if (artifact['expired'] or artifact['workflow_run']['id'] != receipt['run_id']
                or artifact['name'] != receipt['artifact_name']
                or ('artifact_digest_from_GitHub' in receipt and artifact['digest'] != receipt['artifact_digest_from_GitHub'])):
            raise ValueError('original/fixture source artifact identity differs')
    # A second first-attempt dispatch must not act as a favorable retry while
    # a terminal receipt is not yet committed. The original SELECT is never
    # dispatched; this is one narrowly named technical-completion run only.
    runs = api('actions/workflows/v6-contract40-completion.yml/runs?event=workflow_dispatch&per_page=100')['workflow_runs']
    numerical = [r for r in runs if r['head_branch'] == 'arena/a09b0669-smarty-chumkov'
                 and r['display_title'] == 'Technical completion SELECT47545219874 / complete']
    if len(numerical) != 1 or str(numerical[0]['id']) != os.environ.get('GITHUB_RUN_ID'):
        raise ValueError('exactly one technical-completion dispatch permitted; no numerical retry')


def declare_head_width(model, width):
    """Re-emit the legacy numeric forest, modifying exactly its width header."""
    if (type(width) is not int or not 1 <= width <= 4096 or model.get('kind') != 'hgb'
            or model.get('link') != 'identity' or model.get('n_features') != len(ensemble.FEATURE_NAMES)):
        raise ValueError('registered legacy quality-head export and actual bounded width required')
    result = copy.deepcopy(model)
    result['n_features'] = width
    before = {k: v for k, v in model.items() if k != 'n_features'}
    after = {k: v for k, v in result.items() if k != 'n_features'}
    if canonical(before) != canonical(after) or set(result) != set(model):
        raise AssertionError('declaration repair changed numeric forest')
    # Never weaken the original index/topology/finite-constant checks.
    original.gbt.predictor(result)
    return result


def reexport_ready_bundle(source, out):
    """No fit: same numeric bundle, header re-emitted, all head rows compared."""
    import numpy as np
    folder = Path(source) / PARITY_BUNDLE
    models = _object(folder / 'models.json')
    proof = _object(folder / 'refit-proof.json')
    head = original.old.read_matrix(folder, proof['components']['head'])
    exported = copy.deepcopy(models)
    exported['head'] = declare_head_width(models['head'], int(head['vectors'].shape[1]))
    before, after = original.gbt.predictor(models['head']), original.gbt.predictor(exported['head'])
    expected = np.asarray([ensemble.model_risk(x, {'model': models['head']}) for x in head['vectors']])
    previous = np.asarray([before(x) for x in head['vectors']])
    actual = np.asarray([after(x) for x in head['vectors']])
    same = canonical(models) == canonical(exported)
    if not same or not np.array_equal(previous, actual) or not np.array_equal(expected, actual):
        raise ValueError('existing bundle re-export changed numeric structure or semantic predictions')
    out = Path(out)
    write_json(out / 'reexported-models.json', exported)
    result = {'source_bundle': PARITY_BUNDLE, 'source_model_sha256': sha256(folder / 'models.json'),
              'reexported_model_sha256': sha256(out / 'reexported-models.json'),
              'rows_compared': len(actual), 'actual_head_width': int(head['vectors'].shape[1]),
              'whole_bundle_semantically_and_numerically_identical': same,
              'all_head_predictions_exactly_equal_before_after_and_original_interpreter': True,
              'maximum_absolute_prediction_difference': float(np.max(np.abs(previous - actual))),
              'fitting_performed': False, 'full_TRAIN_or_VAL_used': False, 'all_pass': True}
    write_json(out / 'parity-proof.json', result)
    return result


def require_parity(parity):
    if (parity.get('all_pass') is not True or parity.get('fitting_performed') is not False
            or parity.get('source_bundle') != PARITY_BUNDLE
            or parity.get('whole_bundle_semantically_and_numerically_identical') is not True
            or parity.get('all_head_predictions_exactly_equal_before_after_and_original_interpreter') is not True
            or parity.get('maximum_absolute_prediction_difference') != 0.):
        raise ValueError('ready-bundle re-export semantic parity must pass before any new fit')


def execute(folder, spec, old_plan):
    if spec['kind'] not in {'lexical', 'gate', 'head'}:
        raise ValueError('only original union HGB/gate/head components allowed')
    if spec['kind'] != 'head':
        return original.execute(folder, spec, old_plan)
    if spec['parameters'] != old_plan['head_parameters']:
        raise ValueError('original head parameters cannot change')
    import numpy as np
    m = original.old.read_matrix(folder, spec)
    estimator, legacy = original.old.fit_one('head', m, spec['parameters'])
    model = declare_head_width(legacy, int(m['vectors'].shape[1]))
    positions = np.unique(np.linspace(0, len(m['vectors']) - 1, min(1000, len(m['vectors'])), dtype=int))
    x = m['vectors'][positions]
    expected = np.clip(estimator.predict(x), 0., 1.)
    predict = original.gbt.predictor(model)
    actual = np.asarray([predict(row) for row in x])
    if float(np.max(np.abs(expected - actual))) > 1e-10:
        raise ValueError('same original sklearn/exported head parity failed after width declaration')
    write_json(Path(folder) / 'head-width-declaration.json', {
        'only_model_key_changed': 'n_features', 'legacy_width': legacy['n_features'],
        'actual_matrix_width': model['n_features'], 'nonheader_numeric_payload_sha256':
            hashlib.sha256(canonical({k: v for k, v in model.items() if k != 'n_features'})).hexdigest(),
        'sklearn_export_parity_max_abs': float(np.max(np.abs(expected - actual)))})
    return model, []


def assert_same_matrix(path, matrix):
    import numpy as np
    old = original.old.load_matrix(_regular_file(path))
    if set(old) != set(matrix) or any(not np.array_equal(old[k], matrix[k]) for k in old):
        raise ValueError('abandoned original numeric matrix not reproduced exactly; stop, no rescue')
    return {'original_matrix_sha256': sha256(path), 'all_arrays_exactly_equal': True,
            'rows': int(matrix['vectors'].shape[0]), 'features': int(matrix['vectors'].shape[1])}


def replay(proof_path, out, old_plan):
    proof_path = _regular_file(proof_path)
    proof = _object(proof_path)
    if (proof.get('schema') != 'v6-contract40-completion-refit-v1'
            or proof.get('source_sha') != provenance()['sha']
            or proof.get('completion_plan_sha256') != sha256(ROOT / PLAN)
            or proof.get('original_plan_sha256') != sha256(ROOT / original.PLAN)
            or proof.get('technical_completion_of_SELECT_run') != audit.SOURCE_RUN
            or proof.get('bundle_key') not in BUNDLES
            or set(proof.get('components', {})) != {'lexical', 'gate', 'head'}):
        raise ValueError('technical-completion independent-refit proof/source differs')
    models, trace = {}, {}
    for key, spec in proof['components'].items():
        if spec['kind'] != key:
            raise ValueError('original component kind/order differs')
        models[key], own = execute(proof_path.parent, spec, old_plan)
        if own:
            trace[key] = own
    write_json(Path(out) / 'models.json', models)
    write_json(Path(out) / 'trace.json', trace)


def exact_refit(folder, key, specs, models, trace):
    path = folder / 'refit-proof.json'
    write_json(path, {'schema': 'v6-contract40-completion-refit-v1', 'source_sha': provenance()['sha'],
                     'completion_plan_sha256': sha256(ROOT / PLAN), 'original_plan_sha256': sha256(ROOT / original.PLAN),
                     'technical_completion_of_SELECT_run': audit.SOURCE_RUN, 'bundle_key': key, 'components': specs})
    target = folder / 'independent-repeat'
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--mode', 'repeat', '--proof', str(path.resolve()),
                    '--out', str(target.resolve())], check=True)
    if canonical(models) != canonical(_object(target / 'models.json')) or canonical(trace) != canonical(_object(target / 'trace.json')):
        raise ValueError('technical-completion independent-process exact refit differs')
    return {'independent_process_exact_match': True, 'proof_sha256': sha256(path), 'components': specs,
            'technical_completion_of_SELECT_run': audit.SOURCE_RUN}


def fit_bundle(folder, key, recipe, pools, cached, old_plan, idf, parity, *, abandoned=None):
    require_parity(parity)
    if key not in BUNDLES or recipe != old_plan['recipes'][ARM]:
        raise ValueError('only the six missing original union bundles may be fitted')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    pool, hp, typed, lm, stages, ledger = original.training_matrices(pools, recipe, cached, folder)
    if stages or recipe['training'] != 'parent_hgb' or recipe['architecture'] != 'common_union':
        raise ValueError('registered missing-arm architecture must not change')
    reproduced = {}
    if abandoned is not None:
        reproduced['lexical'] = assert_same_matrix(Path(abandoned) / 'lexical.npz', lm)
    spec = original.old.spec_matrix(folder, 'lexical', lm, 'lexical', old_plan['lexical_parameters'])
    models, specs, trace = {}, {'lexical': spec}, {}
    models['lexical'], _ = execute(folder, spec, old_plan)
    lp = original.probabilities(pool, recipe, typed, models['lexical'])
    gm = original.gate_matrix([pool], lp)
    if abandoned is not None:
        reproduced['gate'] = assert_same_matrix(Path(abandoned) / 'gate.npz', gm)
    spec = original.old.spec_matrix(folder, 'gate', gm, 'gate', {})
    specs['gate'] = spec
    models['gate'], _ = execute(folder, spec, old_plan)
    hm = original.head_matrix(hp, recipe, original.fit_features(hp, recipe), cached, models['lexical'])
    if abandoned is not None:
        reproduced['head'] = assert_same_matrix(Path(abandoned) / 'head.npz', hm)
        write_json(folder / 'abandoned-matrix-reproduction.json', reproduced)
    spec = original.old.spec_matrix(folder, 'head', hm, 'head', old_plan['head_parameters'])
    specs['head'] = spec
    models['head'], _ = execute(folder, spec, old_plan)
    refit = exact_refit(folder, key, specs, models, trace)
    write_json(folder / 'models.json', models)
    write_json(folder / 'trace.json', trace)
    write_json(folder / 'idf.json', idf)
    write_json(folder / 'matrix-row-identities.json', {
        'lexical_pair_ids': [p['pair_id'] for p in pool.pairs], 'lexical_intervals': pool.offsets,
        'head_pair_ids': [p['pair_id'] for p in hp.pairs], 'head_intervals': hp.offsets, 'pretraining_pair_ids': {}})
    result = {'recipe': recipe, 'refit': refit, 'model_sha256': sha256(folder / 'models.json'),
              'idf_sha256': sha256(folder / 'idf.json'), 'training_ledger': ledger,
              'lexical_matrix': original.old.matrix_stats(lm), 'gate_matrix': original.old.matrix_stats(gm),
              'head_matrix': original.old.matrix_stats(hm), 'head_generated_microclaims_used': 0,
              'head_channels_are_actual_frozen_input_statistics': True,
              'technical_completion_of_SELECT_run': audit.SOURCE_RUN,
              'only_model_change': 'head n_features declaration follows actual matrix width',
              'abandoned_bundle_matrix_reproduction': reproduced or None}
    write_json(folder / 'fit-result.json', result)
    return models, result


def preflight_pool(key, pools, recipe, cache, idf, preflight):
    pool, hp, _, lm, stages, ledger = original.training_matrices(pools, recipe, cache, None)
    expected = preflight['populations'][key]
    arm = expected['arms'][ARM]
    if (stages or original.old.matrix_stats(lm) != arm['lexical_matrix']
            or len(hp.pairs) != arm['head_pairs'] or ledger != arm['training_ledger']
            or digest([p['pair_id'] for p in pool.pairs]) != arm['fit_pair_order_sha256']
            or digest(idf) != expected['fit_local_IDF_sha256']):
        raise ValueError('completion pool differs from original successful pre-fit registration: ' + key)
    original.shared.token_channels(hp, cache)


def complete(args, registration, old_plan, failed, audited):
    import numpy as np, scipy, sklearn
    source, out = Path(args.source), Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    checked = audit.audit_archive(source, failed, old_plan)
    if checked['artifact_file_manifest_sha256'] != audited['artifact_file_manifest_sha256']:
        raise ValueError('original retained artifact changed since successful audit')
    parity = reexport_ready_bundle(source, out / 'ready-bundle-parity')
    require_parity(parity)  # Must precede input-pool estimation or any fit.
    report = copy.deepcopy(_object(source / REPORT))
    report.update(original_SELECT_provenance=report['provenance'], provenance=provenance(),
                  technical_completion_of_SELECT_run=audit.SOURCE_RUN,
                  original_SELECT_conclusion_preserved='failure', completion_plan_sha256=sha256(ROOT / PLAN),
                  source_artifact_file_manifest_sha256=checked['artifact_file_manifest_sha256'],
                  original_completed_bundles_refitted=0, ready_bundle_reexport_parity=parity,
                  full_TRAIN_fit_performed=False, frozen_for_single_VAL={}, all_pass=False,
                  new_fresh_bundles_completed=0, new_independent_refit_bundles_completed=0,
                  numerical_experiment_changed=False, technical_completion_progress=[])
    write_json(out / REPORT, report)
    pop, cache, access = train_inputs.load(args, old_plan)
    folds, groups, info = original.oof.fold_assignment(pop.gold)
    retained_folds = _object(source / 'gold-folds.json')
    if folds != retained_folds['assignment'] or groups != retained_folds['groups'] or info != report['folds']:
        raise ValueError('exact original gold folds/order/source components required')
    if len(pop.gold) != report['gold_pairs'] or pop.excluded != report['parent_sources_excluded_for_incomplete_lineage']:
        raise ValueError('original target/source exclusion population differs')
    write_json(out / 'gold-folds.json', retained_folds)
    pre = _object(ROOT / original.PREFLIGHT)
    if sha256(ROOT / pre['report_path']) != pre['report_sha256']:
        raise ValueError('original seven-pool preflight report changed')
    preflight = _object(ROOT / pre['report_path'])
    all_pred = {}
    for name in c.ARMS[:-1]:
        own = _object(source / 'predictions' / (name + '.json'))
        raw = metrics(pop.gold, lambda p: own[p['pair_id']])
        if canonical(raw) != canonical(report['OOF_arms'][name]['OOF']):
            raise ValueError('retained original OOF prediction/reference matrices differ')
        all_pred[name] = own
    recipe = old_plan['recipes'][ARM]
    pred, runs = {}, []
    for f in range(3):
        outer = {pid for pid, j in folds.items() if j == f}
        inner = {pid for pid, j in folds.items() if j == (f + 1) % 3}
        key = f'outer-{f}-inner'
        pools, ledger, idf = pop.fit_pools(outer | inner, True)
        preflight_pool(key, pools, recipe, cache, idf, preflight)
        abandoned = source / 'fits' / ARM / key if f == 0 else None
        model, fit = fit_bundle(out / 'fits' / ARM / key, key, recipe, pools, cache, old_plan, idf, parity, abandoned=abandoned)
        report['technical_completion_progress'].append({'bundle': key, 'independent_refit_exact': True})
        report['new_fresh_bundles_completed'] += 1
        report['new_independent_refit_bundles_completed'] += 1
        write_json(out / REPORT, report)
        cal = [p for p in pop.gold if p['pair_id'] in inner]
        cp = original.evaluation_pool(cal, recipe, cache, idf)
        calibrated = original.score(cp, recipe, cache, model)
        policy, _, curve = c.select_policy(cal, calibrated, old_plan, recipe['alpha'])
        write_json(out / 'policies' / ARM / f'outer-{f}.json', policy)
        write_json(out / 'policies' / ARM / f'outer-{f}-TRAIN-calibration-search.json', curve)
        del model, calibrated, cp
        gc.collect()
        key = f'outer-{f}'
        pools2, ledger2, idf2 = pop.fit_pools(outer, True)
        preflight_pool(key, pools2, recipe, cache, idf2, preflight)
        model, outer_fit = fit_bundle(out / 'fits' / ARM / key, key, recipe, pools2, cache, old_plan, idf2, parity)
        report['technical_completion_progress'].append({'bundle': key, 'independent_refit_exact': True})
        report['new_fresh_bundles_completed'] += 1
        report['new_independent_refit_bundles_completed'] += 1
        write_json(out / REPORT, report)
        rows = [p for p in pop.gold if p['pair_id'] in outer]
        pool = original.evaluation_pool(rows, recipe, cache, idf2)
        scored = original.score(pool, recipe, cache, model)
        own = original.predictions(rows, scored, policy)
        if set(pred) & set(own):
            raise ValueError('repeated technical-completion outer prediction')
        pred.update(own)
        runs.append({'outer_fold': f, 'inner_calibration_fold': (f + 1) % 3, 'policy': policy,
                     'policy_sha256': digest(policy), 'inner_fit': fit, 'outer_fit': outer_fit,
                     'inner_isolation': ledger, 'outer_isolation': ledger2,
                     'outer_labels_used_for_fit_or_policy': False,
                     'technical_completion_of_registered_SELECT_NOT_new_experiment': audit.SOURCE_RUN})
        del model, pool, scored
        gc.collect()
    if set(pred) != set(folds) or report['new_fresh_bundles_completed'] != 6 or report['new_independent_refit_bundles_completed'] != 6:
        raise ValueError('exactly six completed bundles and one outer prediction per original gold pair required')
    all_pred[ARM] = pred
    report['OOF_arms'][ARM] = {'recipe': recipe, 'OOF': metrics(pop.gold, lambda p: pred[p['pair_id']]), 'fits': runs}
    write_json(out / 'predictions' / (ARM + '.json'), pred)
    # Original108 completed bundles and18 prediction files remain the source;
    # none is copied into new fits or overwritten. Recheck the full manifest.
    if audit.audit_archive(source, failed, old_plan)['artifact_file_manifest_sha256'] != checked['artifact_file_manifest_sha256']:
        raise ValueError('original completed fits/policies/predictions were modified')
    for name in c.ARMS[:-1]:
        report['OOF_arms'][name]['fit_origin_SELECT_run'] = audit.SOURCE_RUN
    measured = {n: v['OOF'] for n, v in report['OOF_arms'].items()}
    report['selection'] = c.choose_arm(measured)
    report['winner'] = report['selection']['winner']
    report['uncertainty'] = original.old.summarize_comparisons(pop.gold, all_pred, groups, c.comparisons(), old_plan, out)
    winner = report['winner']
    delta = measured[winner]['span_level']['f1'] - measured['common_control']['span_level']['f1'] if winner else None
    report.update(OOF_selected_delta_vs_control=delta, OOF_gain_at_least_01=delta is not None and delta >= .01,
                  all_refits_exact=True, independent_fit_bundles=114, independent_refit_bundles=114,
                  these_counts_are_assembled_original108_plus_completion6=True,
                  input_access=access, full_TRAIN_fits_deferred_to_final_campaign_step5=True,
                  intermediate_CONFIRM_authorized=False, original_artifact_unchanged=True,
                  original_error_report_sha256=failed['failure_report_sha256'],
                  environment={'python': platform.python_version(), 'numpy': np.__version__,
                               'scipy': scipy.__version__, 'sklearn': sklearn.__version__},
                  warning='Technical completion of registered SELECT47545219874, not a new experiment. Original FAIL preserved;108completed bundles reused without refitting;6previously uncompleted union bundles only. CIs condition on fixed fits/policies/labels, not full recipe/annotation uncertainty. Reused/exposed historical VAL is NOT independent. No full-TRAIN fit, VAL reference/inference, held, promotion or later lever here.')
    from tools.historical_rebaseline_v6 import join, markdown
    history = join(_object(ROOT / original.INVENTORY), report)
    write_json(out / 'v6-contract40-historical.json', history)
    (out / 'historical-rebaseline.md').write_text(markdown(history), encoding='utf-8')
    report['historical_rebaseline_report_sha256'] = sha256(out / 'v6-contract40-historical.json')
    report['all_requested_historical_candidates_honestly_rebaselined'] = history['all_requested_historical_candidates_honestly_rebaselined']
    report['all_pass'] = True
    write_json(out / REPORT, report)
    print('TECHNICAL COMPLETION ONLY:19original arms, original108bundles unchanged,6completed missing bundles; winner', winner, 'NO full-TRAIN/VAL/held', flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('guard', 'verify-sources', 'complete', 'repeat'), required=True)
    p.add_argument('--proof')
    p.add_argument('--source', default='out/original-failed-select')
    p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source')
    p.add_argument('--feature-cache', default='out/feature-source')
    p.add_argument('--auxiliary-registry', default='out/auxiliary-source')
    p.add_argument('--out', default='out/contract40-technical-completion')
    args = p.parse_args(argv)
    original.context()
    registration, old_plan, failed, audited = check_plan('repeat' if args.mode == 'repeat' else 'complete')
    if args.mode == 'guard':
        return 0
    if args.mode == 'verify-sources':
        verify_source_metadata()
        return 0
    try:
        if args.mode == 'repeat':
            replay(args.proof, args.out, old_plan)
        else:
            verify_source_metadata()
            complete(args, registration, old_plan, failed, audited)
    except Exception as error:
        write_json(Path(args.out) / 'v6-contract40-failure.json', {
            'schema': 'v6-contract40-technical-completion-failure-v1', 'provenance': provenance(),
            'technical_completion_of_SELECT_run': audit.SOURCE_RUN, 'original_FAIL_preserved': True,
            'error_type': type(error).__name__, 'error': str(error), 'all_pass': False,
            'retry_authorized': False, 'VAL_inference_performed': False, 'held_opened': False})
        raise
    return 0


if __name__ == '__main__':
    main()
