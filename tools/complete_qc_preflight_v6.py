"""Separate, authorized completion of the failed QC input preflight.

The frozen numerical plan and EVERY original source/failure marker stay exact.
Only the proven artifact prefix changes. Completion has its own one-shot identity,
fixtures and receipt. Registered QC OOF is gated on that successful no-fit receipt.
No VAL/held, full-TRAIN, SELECT repeat, silver or stacking is authorized here.
"""
import argparse
import ast
import gc
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.evaluate import metrics
from tools import auto_v6_evidence as transport, contract40_v6 as contract
from tools import qc_ablation_inputs_v6 as inputs, run_qc_ablation_v6 as frozen
from tools import run_contract40_v6 as numeric
from tools.protocol_common import provenance, sha256, write_json
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file

PLAN = frozen.PLAN  # Original numerical registration, NEVER repinned/replaced.
TECH_PLAN = 'data/v6_qc_preflight_completion_plan.json'
FIXTURES = 'data/v6_qc_ablation_path_completion_fixtures_receipt.json'
PREFLIGHT = 'data/v6_qc_ablation_preflight_completion_receipt.json'
WORKFLOW = 'v6-qc-preflight-completion.yml'
QC_ROOT = 'out/qc-source/v6-auto-public'
ORIGINAL_PLAN_SHA = '976e7f74259b1983d218d5e9de8518df18e24ceacfc7deff146b24630e9cc276'
BUNDLES, COMPARISONS = frozen.BUNDLES, frozen.COMPARISONS
pools_for, signature, preflight = frozen.pools_for, frozen.signature, frozen.preflight
replay, seal_private = frozen.replay, frozen.seal_private


def scoped_transport():
    """Isolated instance of the pinned engine, NOT a patch of its old module.

    Exactly two explicit identity constants differ: new workflow and completion
    plan SHA binding. The crypto, four-key allowlist, actor/bot checks, nonce,
    expiration and source-ciphertext verification functions remain unchanged.
    """
    path = ROOT / 'tools/qc_train_key_transport_v6.py'
    spec = importlib.util.spec_from_file_location('v6_QC_path_completion_bound_transport', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.WORKFLOW = '.github/workflows/' + WORKFLOW
    module.PLAN = TECH_PLAN
    return module


keys = scoped_transport()


def numerical_identity(*, root=ROOT):
    """The two self-spawning entrypoints below are verbatim frozen functions.

    Their __file__ resolves to this separate completion identity so independent
    refits use this receipt gate. No numerical statement or call is edited.
    Other numerical functions above are direct aliases of the frozen functions.
    """
    root = Path(root)
    def functions(path):
        return {n.name: ast.dump(n, include_attributes=False)
                for n in ast.parse(_regular_file(path).read_text()).body if isinstance(n, ast.FunctionDef)}
    old = functions(root / 'tools/run_qc_ablation_v6.py')
    new = functions(root / 'tools/complete_qc_preflight_v6.py')
    if any(old[name] != new[name] for name in ('fit_bundle', 'selection')):
        raise ValueError('path-only completion cannot edit any numerical entrypoint AST')


def prerequisite(path, *, preflight=False, root=ROOT):
    root = Path(root)
    r = frozen.receipt(path, sha256(root / PLAN), preflight=preflight, root=root)
    body = _object(root / r['report_path'])
    if (r.get('completion_plan_sha256') != sha256(root / TECH_PLAN)
            or body.get('completion_plan_sha256') != sha256(root / TECH_PLAN)):
        raise ValueError('same completion-plan source-bound successful prerequisite required')
    if preflight and (body.get('verified_QC_reader_root') != QC_ROOT
            or body.get('original_preflight_failure_preserved') is not True
            or r.get('original_failed_preflight_run') != 47564905803):
        raise ValueError('separate successful path-only no-fit completion required, not original FAIL')
    return r


def check_plan(stage='fixtures', *, root=ROOT):
    root = Path(root)
    if stage not in {'fixtures', 'preflight', 'select', 'repeat'}:
        raise ValueError('explicit sequential completion stage required')
    registration, numerical = frozen.check_plan('fixtures', root=root)
    if sha256(root / PLAN) != ORIGINAL_PLAN_SHA:
        raise ValueError('original QC numerical registration must remain byte-identical')
    p = _object(_regular_file(root / TECH_PLAN))
    if (p.get('schema') != 'v6-QC-preflight-path-only-completion-plan-v1'
            or p.get('frozen_numerical_plan_sha256') != ORIGINAL_PLAN_SHA
            or p.get('source_failed_preflight_run') != 47564905803
            or p.get('source_readonly_diagnosis_run') != 47567374088
            or p.get('verified_QC_reader_root') != QC_ROOT
            or p.get('registered_QC_OOF_only_after_successful_completion_receipt') is not True
            or any(p.get(k) is not False for k in ('numerical_rules_change_authorized', 'original_preflight_repeat_authorized',
                'source_reconstruction_authorized', 'full_TRAIN_fit_authorized', 'VAL_reference_read_authorized',
                'VAL_inference_authorized', 'held_authorized', 'SELECT_repeat_authorized',
                'silver_or_stacking_authorized', 'favorable_retry_authorized'))):
        raise ValueError('authorized path-only completion scope required')
    required = {'tools/complete_qc_preflight_v6.py', 'tests/test_qc_preflight_completion_v6.py',
        '.github/workflows/v6-qc-preflight-completion.yml', 'docs/protocol/v6-qc-preflight-path-completion.md',
        PLAN, 'data/v6_qc_preflight_path_repair.json', 'data/v6_qc_preflight_diagnosis_receipt.json',
        'docs/reports/v6-qc-evidence/preflight-readonly-diagnosis.json', frozen.PREFLIGHT,
        'data/v6_qc_ablation_preflight_execution.json', frozen.FIXTURES,
        'docs/reports/v6-qc-evidence/authored-success.json'}
    if not required <= set(p.get('files_sha256', {})):
        raise ValueError('complete path-only scope/cause/source/regression pins required')
    for name, expected in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(_regular_file(root / rel)) != expected:
            raise ValueError('path-only completion source pin differs: ' + name)
    numerical_identity(root=root)
    diag = _object(root / 'data/v6_qc_preflight_diagnosis_receipt.json')
    failed = _object(root / frozen.PREFLIGHT)
    if (diag.get('run_id') != 47567374088 or diag.get('conclusion') != 'success' or diag.get('all_pass') is not True
            or diag.get('actual_QC_artifact_prefix') != 'v6-auto-public'
            or diag.get('exact_error_trace_privately_recovered') is not True
            or failed.get('run_id') != 47564905803 or failed.get('conclusion') != 'failure'
            or failed.get('all_pass') is not False):
        raise ValueError('confirmed read-only cause and immutable original FAIL required')
    operation = 'select' if stage == 'repeat' else stage
    if operation != 'fixtures':
        pending, terminal = (
            ('data/v6_qc_ablation_preflight_completion_execution.json', PREFLIGHT) if operation == 'preflight'
            else ('data/v6_qc_ablation_execution.json', frozen.TERMINAL))
        if any((root / f).exists() or (root / f).is_symlink() for f in (pending, terminal)):
            raise ValueError('completion/registered OOF already dispatched or terminal; no retry')
        frozen.receipt(frozen.FIXTURES, ORIGINAL_PLAN_SHA, root=root)
        prerequisite(FIXTURES, root=root)
    if operation == 'select': prerequisite(PREFLIGHT, preflight=True, root=root)
    return registration, numerical


def verify_sources(stage, *, root=ROOT):
    root = Path(root)
    names = [FIXTURES, frozen.FIXTURES, 'data/v6_contract40_completion_receipt.json',
        'data/v6_auto_label_qc_receipt.json', 'data/v6_contract40_selection_receipt.json',
        'data/levers_v6_registry_approval.json', 'data/v6_next_preparation_approval.json',
        frozen.PREFLIGHT, 'data/v6_qc_preflight_diagnosis_receipt.json']
    if stage == 'select': names.append(PREFLIGHT)
    for name in names:
        r = _object(root / name); run = keys.api('actions/runs/' + str(r['run_id']))
        if (run['status'] != 'completed' or run['conclusion'] != r['conclusion'] or run['head_sha'] != r['head_sha']
                or run['event'] != r['event'] or run['run_attempt'] != 1):
            raise ValueError('completion prerequisite/source run identity differs')
        artifact = keys.api('actions/artifacts/' + str(r['artifact_id']))
        if (artifact['expired'] or artifact['workflow_run']['id'] != r['run_id'] or artifact['name'] != r['artifact_name']
                or ('artifact_digest_from_GitHub' in r and artifact['digest'] != r['artifact_digest_from_GitHub'])):
            raise ValueError('completion source artifact identity differs')
    feature = keys.api('actions/runs/47240687476')
    if feature['conclusion'] != 'success' or feature['run_attempt'] != 1:
        raise ValueError('original first-attempt feature source required')
    old = keys.api('actions/workflows/v6-qc-ablation.yml/runs?event=workflow_dispatch&per_page=100')
    old_pre = [r for r in old['workflow_runs'] if r['head_branch'] == keys.BRANCH
               and r['display_title'] == 'V6 QC OOF ablation / preflight']
    old_select = [r for r in old['workflow_runs'] if r['head_branch'] == keys.BRANCH
                  and r['display_title'] == 'V6 QC OOF ablation / select']
    if (old['total_count'] > 100 or len(old_pre) != 1 or old_pre[0]['id'] != 47564905803 or old_select):
        raise ValueError('original failed preflight must never be redispatched; no duplicate registered OOF')
    runs = keys.api('actions/workflows/' + WORKFLOW + '/runs?event=workflow_dispatch&per_page=100')
    relevant = [r for r in runs['workflow_runs'] if r['head_branch'] == keys.BRANCH
                and r['display_title'] == 'V6 QC OOF ablation / ' + stage]
    if runs['total_count'] > 100 or len(relevant) != 1 or str(relevant[0]['id']) != os.environ.get('GITHUB_RUN_ID'):
        raise ValueError('one separately registered completion/OOF dispatch per stage only')
    keys.check_run(keys.api('actions/runs/' + os.environ['GITHUB_RUN_ID']), stage)


# BEGIN VERBATIM FROZEN NUMERICAL ENTRYPOINTS (AST equality is a blocking guard).


def fit_bundle(folder, bundle, arm, recipe, pools, cached, numerical, idf):
    if bundle not in BUNDLES or arm not in inputs.NEW_ARMS:
        raise ValueError('only18new QC OOF bundles; no retained/full-TRAIN fits')
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    pool, hp, typed, lm, stages, ledger = numeric.training_matrices(pools, recipe, cached, folder)
    if recipe['training'] == 'gold_gbt':
        entries = [dict(numeric.old.spec_matrix(folder, name, m, 'numeric', {}), stage=name,
                        trees=trees, update_existing=update) for name, m, trees, update in stages]
        spec = {'kind': 'sequential', 'parameters': numerical['sequential_parameters'], 'stages': entries}
    else:
        spec = numeric.old.spec_matrix(folder, 'lexical', lm, 'lexical', numerical['lexical_parameters'])
    specs, models, trace = {'lexical': spec}, {}, {}
    models['lexical'], own = numeric.execute(folder, spec, numerical)
    if own: trace['lexical'] = own
    lp = numeric.probabilities(pool, recipe, typed, models['lexical'])
    gm = numeric.gate_matrix([pool], lp)
    hm = numeric.head_matrix(hp, recipe, numeric.fit_features(hp, recipe), cached, models['lexical'])
    for name, matrix, params in (('gate', gm, {}), ('head', hm, numerical['head_parameters'])):
        specs[name] = numeric.old.spec_matrix(folder, name, matrix, name, params)
        models[name], _ = numeric.execute(folder, specs[name], numerical)
    proof = folder / 'refit-proof.json'; repeat = folder / 'independent-repeat'
    write_json(proof, {'schema': 'v6-QC-ablation-independent-refit-v1', 'source_sha': provenance()['sha'],
                       'plan_sha256': sha256(ROOT / PLAN), 'components': specs})
    subprocess.run([sys.executable, str(Path(__file__).resolve()), '--mode', 'repeat', '--proof', str(proof.resolve()),
                    '--private-out', str(repeat.resolve())], check=True)
    if canonical(models) != canonical(_object(repeat / 'models.json')) or canonical(trace) != canonical(_object(repeat / 'trace.json')):
        raise ValueError('QC independent-process exact model/trace refit mismatch')
    write_json(folder / 'models.json', models); write_json(folder / 'trace.json', trace); write_json(folder / 'idf.json', idf)
    write_json(folder / 'matrix-row-identities.json', {'lexical_pair_ids': [p['pair_id'] for p in pool.pairs],
        'head_pair_ids': [p['pair_id'] for p in hp.pairs], 'lexical_offsets': pool.offsets, 'head_offsets': hp.offsets,
        'pretraining_pair_ids': [p['pair_id'] for p in pools['authored6000'].pairs] if arm != inputs.ENDPOINT else []})
    result = {'independent_process_exact_match': True, 'model_sha256': sha256(folder / 'models.json'),
        'refit_proof_sha256': sha256(proof), 'lexical_matrix': numeric.old.matrix_stats(lm),
        'gate_matrix': numeric.old.matrix_stats(gm), 'head_matrix': numeric.old.matrix_stats(hm),
        'synthetic_pretraining_pairs': 6000 if arm != inputs.ENDPOINT else 0,
        'gold_only_final_stages': 3 if arm != inputs.ENDPOINT else None,
        'head_microclaims_used': 0, 'training_ledger': ledger}
    write_json(folder / 'fit-result.json', result)
    return models, result


def selection(args, pop, cached, folds, groups, retained, registration, numerical, preflight_report):
    private, public = Path(args.private_out), Path(args.out)
    closed = _object(ROOT / 'docs/reports/v6-contract40-evidence/completed-selection.json')
    if canonical(metrics(pop.old_gold, lambda p: retained[p['pair_id']])) != canonical(closed['OOF_arms']['lexical_fuzzy_entities']['OOF']):
        raise ValueError('retained original all-level raw matrices changed')
    all_pred = {inputs.RETAINED: retained}; fits = {}
    for arm in inputs.NEW_ARMS:
        pred, runs = {}, []; recipe = registration['recipes'][arm]
        for f in range(3):
            outer = {pid for pid, j in folds.items() if j == f}
            inner = {pid for pid, j in folds.items() if j == (f + 1) % 3}
            for suffix, excluded in (('-inner', outer | inner), ('', outer)):
                bundle = f'outer-{f}{suffix}'
                pools, isolation, idf = pools_for(pop, excluded, arm)
                if signature(pools, recipe, cached, idf) != preflight_report['populations'][arm][bundle]:
                    raise ValueError('registered preflight matrix/pool drift before fit; stop, no rescue')
                model, fit = fit_bundle(private / 'fits' / arm / bundle, bundle, arm, recipe, pools, cached, numerical, idf)
                if suffix:
                    rows = [p for p in pop.gold if p['pair_id'] in inner]
                    scored = numeric.score(numeric.evaluation_pool(rows, recipe, cached, idf), recipe, cached, model)
                    policy, _, curve = contract.select_policy(rows, scored, numerical, recipe['alpha'])
                    write_json(private / 'policies' / arm / (bundle + '.json'), {'policy': policy, 'search': curve})
                    inner_fit = fit
                else:
                    rows = [p for p in pop.gold if p['pair_id'] in outer]
                    scored = numeric.score(numeric.evaluation_pool(rows, recipe, cached, idf), recipe, cached, model)
                    own = numeric.predictions(rows, scored, policy)
                    if set(pred) & set(own): raise ValueError('duplicate outer QC score rows')
                    pred.update(own)
                    runs.append({'outer_fold': f, 'inner_calibration_fold': (f + 1) % 3,
                                 'policy': policy, 'inner_fit': inner_fit, 'outer_fit': fit,
                                 'outer_labels_used_for_fits_or_policy': False})
                print('QC new bundle+exact independent refit complete:', arm, bundle, flush=True)
                del model, scored; gc.collect()
        if set(pred) != set(folds): raise ValueError('one honest outer prediction per original gold pair required')
        all_pred[arm] = pred; fits[arm] = runs
        write_json(private / 'predictions' / (arm + '.json'), pred)
    measured = {name: metrics(pop.gold, lambda p, predictions=pred: predictions[p['pair_id']])
                for name, pred in all_pred.items()}
    old_reference = {name: metrics(pop.old_gold, lambda p, predictions=pred: predictions[p['pair_id']])
                     for name, pred in all_pred.items()}
    chosen = contract.choose_arm({n: measured[n] for n in inputs.CANDIDATES}, order=inputs.CANDIDATES)
    (private / 'primary').mkdir(parents=True, exist_ok=False)
    (private / 'old-reference-sensitivity').mkdir(parents=True, exist_ok=False)
    uncertainty = numeric.old.summarize_comparisons(pop.gold, all_pred, groups, COMPARISONS, numerical, private / 'primary')
    sensitivity = numeric.old.summarize_comparisons(pop.old_gold, all_pred, groups, COMPARISONS, numerical, private / 'old-reference-sensitivity')
    return {'schema': 'v6-isolated-QC-OOF-ablation-selection-v1', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'all_pass': True,
        'OOF_arms': {n: {'OOF': measured[n], 'old_reference_sensitivity_same_frozen_predictions': old_reference[n],
                        'new_fits': fits.get(n, []), 'retained_original_models_refitted': False} for n in inputs.ALL_ARMS},
        'selection': chosen, 'winner': chosen['winner'], 'primary_uncertainty': uncertainty,
        'old_reference_sensitivity_uncertainty': sensitivity,
        'primary_isolated_synthetic_contrast': inputs.AFTER + '__vs__' + inputs.BEFORE,
        'source_synthetic_corrected_pairs': 1300, 'all6000_reached_each_pretraining_pool': True,
        'matched_synthetic_weights': 'exact pre-QC numerical candidate weights frozen in BOTH arms; only labels/quality change',
        'endpoint_only_contrast': inputs.ENDPOINT + '__vs__' + inputs.RETAINED,
        'original_completed_models_refitted': 0, 'new_fresh_bundles': 18, 'new_independent_refit_bundles': 18,
        'all_refits_exact': True, 'full_TRAIN_fit_performed': False, 'VAL_reference_opened': False,
        'VAL_inference_performed': False, 'held_opened': False, 'runtime_promoted': False,
        'AI_annotation_or_stacking_performed': False,
        'QC_proof_independent_of_model_gain': True,
        'warning': 'Matched before/after6000 isolates target correction, not human semantic truth or all historical synthetic recipes. Original800subset contains200changes only. BEFORE is a faulty-label diagnostic, never an admission candidate. Primary reference is fixed QC gold for EVERY arm; old-reference metrics use the same predictions, not another fit. CIs conditional on fixed fits/labels/policies, not annotation/reselection variance. Reused historical VAL is not independent. No fullTRAIN/freeze/VAL/held/promotion.'}

# END VERBATIM FROZEN NUMERICAL ENTRYPOINTS.


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('guard', 'preflight', 'select', 'repeat', 'publish', 'fetch', 'forward'), required=True)
    p.add_argument('--stage', choices=('preflight', 'select'))
    p.add_argument('--proof'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source'); p.add_argument('--feature-cache', default='out/feature-source')
    p.add_argument('--original-select', default='out/original-select'); p.add_argument('--qc-source', default=QC_ROOT)
    p.add_argument('--private-out', default='out/qc-private-numerical'); p.add_argument('--out', default='out/v6-qc-public')
    p.add_argument('--run', type=int); p.add_argument('--challenge-comment', type=int); p.add_argument('--scratch')
    p.add_argument('--private-key', default='.private/v6-auto/transport-private.pem')
    args = p.parse_args(argv)
    if args.mode == 'fetch':
        if not args.run: p.error('--fetch requires --run')
        keys.fetch_aggregates(args.run, args.out); return 0
    if args.mode == 'publish': keys.publish_aggregates(args.out); return 0
    if args.mode == 'forward':
        if not (args.run and args.challenge_comment and args.stage and args.scratch):
            p.error('--forward requires --run/--challenge-comment/--stage/--scratch')
        check_plan('fixtures'); prerequisite(FIXTURES)
        if args.stage == 'select': prerequisite(PREFLIGHT, preflight=True)
        keys.forward(args.run, args.challenge_comment, args.stage, private_key=args.private_key, scratch=args.scratch)
        return 0
    numeric.old.context()
    stage = args.stage if args.mode == 'guard' else 'select' if args.mode == 'repeat' else args.mode
    if stage not in {'preflight', 'select'}: p.error('--guard requires --stage')
    if args.qc_source != QC_ROOT: raise ValueError('only exact verified QC artifact prefix authorized')
    registration, numerical = check_plan('repeat' if args.mode == 'repeat' else stage)
    if args.mode == 'repeat': replay(args.proof, args.private_out, numerical); return 0
    verify_sources(stage)
    if args.mode == 'guard':
        print('Separate path-only identity/source/no-repeat guards passed; original FAIL preserved, no corpus access.')
        return 0
    public = Path(args.out); public.mkdir(parents=True, exist_ok=False)
    result, code = None, 0
    try:
        datasets, exchange = keys.serve(args.qc_source, stage, scratch='out/QC-path-completion-ephemeral-' + stage)
        pop, cached, folds, groups, info, retained, admission = inputs.load(args, numerical, datasets)
        if stage == 'preflight':
            result = {'schema': 'v6-isolated-QC-OOF-ablation-preflight-v1', 'provenance': provenance(),
                'plan_sha256': sha256(ROOT / PLAN), 'all_pass': True,
                'populations': preflight(pop, cached, folds, registration, numerical), 'folds': info,
                'admission': admission, 'TRAIN_transport': exchange, 'all_input_pools_validated': True,
                'model_fits_performed': False, 'model_inference_performed': False,
                'OOF_metrics_or_bootstrap_performed': False, 'VAL_reference_opened': False,
                'VAL_inference_performed': False, 'held_opened': False, 'full_TRAIN_fit_performed': False}
        else:
            pre = _object(ROOT / PREFLIGHT); verified = _object(ROOT / pre['report_path'])
            result = selection(args, pop, cached, folds, groups, retained, registration, numerical, verified)
            result.update(TRAIN_transport=exchange, admission=admission, folds=info)
    except Exception as error:
        import traceback
        Path(args.private_out).mkdir(parents=True, exist_ok=True)
        (Path(args.private_out) / 'failure-trace.txt').write_text(traceback.format_exc())
        result = {'schema': 'v6-isolated-QC-OOF-ablation-failure-v1', 'provenance': provenance(),
                  'plan_sha256': sha256(ROOT / PLAN), 'all_pass': False, 'phase': stage,
                  'error_type': type(error).__name__, 'private_trace_encrypted_only': True,
                  'retry_authorized': False, 'VAL_inference_performed': False, 'held_opened': False}
        code = 1
    result.update(completion_plan_sha256=sha256(ROOT / TECH_PLAN), verified_QC_reader_root=QC_ROOT,
                  original_failed_preflight_run=47564905803, original_preflight_failure_preserved=True,
                  numerical_entrypoint_ASTs_unchanged=True)
    result['encrypted_numerical_evidence'] = seal_private(args.private_out, public)
    transport.no_plaintext(result)
    write_json(public / ('v6-qc-' + ('failure' if code else stage) + '.json'), result)
    print('Separate QC path-only', stage, 'SUCCESS' if not code else 'FAIL; encrypted trace, no implicit retry', flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
