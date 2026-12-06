"""TRAIN-only ordinary-file adapter for the already registered QC ablation.

Original four complete plaintexts have matched. No dataset reconstruction,
key exchange, encrypted evidence or original numerical-rule changes here.
Actual no-fit + independent oracle first; only its successful receipt unlocks
18 fresh +18 exact-process OOF refits. SELECT is not reopened. No VAL/held.
"""
import argparse
import ast
from contextlib import contextmanager
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.evaluate import metrics
from tools import auto_v6_evidence as j, complete_qc_targets_v6 as target
from tools import contract40_v6 as contract, qc_ablation_inputs_v6 as inputs
from tools import qc_target_audit_v6 as targets, run_contract40_v6 as numeric
from tools import qc_ordinary_evidence_v6 as evidence, rebuild_qc_plaintext_v6 as rebuilt
from tools.audit_qc_transport_feasibility_v6 import verify_pins, histories
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import digest
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file

PLAN = target.PLAN
TECH_PLAN = 'data/v6_qc_ordinary_plan.json'
FIXTURES = 'data/v6_qc_ordinary_fixtures_receipt.json'
REBUILD = 'data/v6_qc_plaintext_rebuild_receipt.json'
PREFLIGHT = 'data/v6_qc_ablation_target_preflight_receipt.json'
TERMINAL = 'data/v6_qc_ablation_receipt.json'
WORKFLOW = 'v6-qc-ordinary.yml'
BUNDLES, COMPARISONS = target.BUNDLES, target.COMPARISONS
pools_for, signature, replay = target.pools_for, target.signature, target.replay


def numerical_identity(*, root=ROOT):
    root = Path(root); target.numerical_identity(root=root)
    def functions(name):
        return {n.name: n for n in ast.parse(j.regular(root / name).read_text()).body if isinstance(n, ast.FunctionDef)}
    before, after = functions('tools/complete_qc_targets_v6.py'), functions('tools/run_qc_ordinary_v6.py')
    for name in ('preflight', 'fit_bundle', 'selection'):
        if ast.dump(before[name], include_attributes=False) != ast.dump(after[name], include_attributes=False):
            raise ValueError('ordinary adapter cannot change any target-aware preflight/fit/selection AST')
    return True


def archived_receipt(name, *, root=ROOT):
    root = Path(root); r = j.strict_json(j.regular(root / name).read_bytes())
    path = Path(r['report_path'])
    if (path.is_absolute() or '..' in path.parts or not path.as_posix().startswith('docs/reports/v6-qc-evidence/')
            or r['conclusion'] != 'success' or r['run_attempt'] != 1
            or r['event'] not in ({'push', 'workflow_dispatch'} if name == FIXTURES else {'workflow_dispatch'})
            or r['all_pass'] is not True or sha256(j.regular(root / path)) != r['report_sha256']):
        raise ValueError('exact successful source-bound ordinary prerequisite required')
    body = j.strict_json((root / path).read_bytes())
    if (body['provenance']['sha'] != r['head_sha'] or str(body['provenance']['run_id']) != str(r['run_id'])
            or body['all_pass'] is not True):
        raise ValueError('ordinary prerequisite report source/status differs')
    return r, body


def check_plan(stage='fixtures', *, root=ROOT):
    root = Path(root)
    if stage not in {'fixtures', 'preflight', 'select', 'repeat'}: raise ValueError('explicit ordinary QC stage required')
    registration, numerical = target.check_plan('fixtures', root=root)
    rebuilt.check_plan(root=root)  # Source verification only; never executes/repeats the closed replay.
    numerical_identity(root=root)
    p = j.strict_json(j.regular(root / TECH_PLAN).read_bytes())
    required = {'tools/run_qc_ordinary_v6.py', 'tools/qc_ordinary_evidence_v6.py',
                'tests/test_qc_ordinary_v6.py', '.github/workflows/' + WORKFLOW,
                rebuilt.AUTHORITY, REBUILD, 'data/v6_qc_plaintext_plan.json',
                'docs/reports/v6-qc-evidence/plaintext-exact-rebuild.json',
                PLAN, target.TECH_PLAN, 'tools/complete_qc_targets_v6.py', 'tools/qc_target_audit_v6.py'}
    if (p.get('schema') != 'v6-QC-ordinary-adapter-plan-v1' or p.get('authority') != 'curator_cancel_TRAIN_QC_transport_and_finish_V6'
            or p.get('frozen_numerical_plan_sha256') != target.ORIGINAL_PLAN_SHA
            or p.get('corpus_stages') != ['preflight', 'select'] or p.get('dispatches_per_stage') != 1
            or p.get('new_fresh_bundles') != 18 or p.get('new_exact_refits') != 18
            or p.get('label_only_reporting_family_size') != 4
            or any(p.get(k) is not False for k in ('numerical_fit_or_selection_changes', 'reconstruction_repeated',
                'VAL_or_held_authorized', 'original_SELECT_repeat_authorized', 'intermediate_CONFIRM_authorized'))
            or not required <= set(p.get('files_sha256', {}))):
        raise ValueError('ordinary files only; exact registered QC numerical scope required')
    verify_pins(p['files_sha256'], root=root)
    authority = j.strict_json(j.regular(root / rebuilt.AUTHORITY).read_bytes())
    if authority['ordinary_branch_files_or_CI_artifacts_authorized'] is not True:
        raise ValueError('ordinary TRAIN/raw evidence authority required')
    rr, rb = archived_receipt(REBUILD, root=root)
    if (rr['all_four_complete_original_canonical_payloads_match'] is not True
            or rr['plan_sha256'] != sha256(root / rebuilt.PLAN)
            or rr['source_admitted_for_next_no_fit_preflight'] is not True
            or rb['source_admitted_for_next_no_fit_preflight'] is not True
            or rb['provenance_replay']['full_TRAIN_row_roundtrip_equal'] is not True
            or any(not c['entire_canonical_payload_matches'] for c in rb['original_payload_contracts'].values())
            or {n: c['expected'] for n, c in rb['original_payload_contracts'].items()} != rebuilt.original_contracts(root=root)):
        raise ValueError('all four entire original plaintext SHA/byte contracts must match first')
    operation = 'select' if stage == 'repeat' else stage
    if operation != 'fixtures':
        marker, terminal = (('data/v6_qc_ablation_target_preflight_execution.json', PREFLIGHT)
                            if operation == 'preflight' else ('data/v6_qc_ablation_execution.json', TERMINAL))
        if any((root / n).exists() or (root / n).is_symlink() for n in (marker, terminal)):
            raise ValueError('ordinary QC stage already dispatched/terminal; no implicit repeat')
        f, body = archived_receipt(FIXTURES, root=root)
        if (f['ordinary_plan_sha256'] != sha256(root / TECH_PLAN) or body['ordinary_plan_sha256'] != sha256(root / TECH_PLAN)
                or f['tests'] < 1 or any(f[k] for k in ('failures', 'errors', 'skipped')) or f['corpus_opened'] is not False):
            raise ValueError('same-plan zero-skip authored ordinary adapter receipt required')
    if operation == 'select': preflight_prerequisite(root=root)
    return registration, numerical


def preflight_prerequisite(*, root=ROOT):
    root = Path(root); r, body = archived_receipt(PREFLIGHT, root=root)
    audit = body.get('synthetic_target_audit', {})
    if (r.get('plan_sha256') != target.ORIGINAL_PLAN_SHA
            or r.get('ordinary_plan_sha256') != sha256(root / TECH_PLAN)
            or body.get('ordinary_plan_sha256') != sha256(root / TECH_PLAN)
            or body.get('all_input_pools_validated') is not True
            or body.get('model_fits_performed') is not False or body.get('model_inference_performed') is not False
            or body.get('OOF_metrics_or_bootstrap_performed') is not False
            or body.get('VAL_reference_opened') is not False or body.get('held_opened') is not False
            or set(body.get('populations', {})) != set(inputs.NEW_ARMS)
            or any(set(v) != set(BUNDLES) for v in body.get('populations', {}).values())
            or audit.get('all_pass') is not True or audit.get('controlled_pairs') != 6000
            or audit.get('proof_bound_span_changed_pairs') != 1300
            or audit.get('independent_binary_and_quality_oracles_match_both_arms') is not True
            or audit.get('exact_pre_QC_numerical_weight_oracle_matches_both_arms') is not True
            or audit.get('feature_weight_coordinate_order_identity_preserved') is not True
            or audit.get('input_pools_mutated') is not False
            or body.get('ordinary_raw_evidence', {}).get('file_count', 0) < 1):
        raise ValueError('successful actual no-fit/all18/raw-matrix/independent-target receipt required before any fit')
    return r, body


def context(stage):
    if (stage not in {'preflight', 'select'} or os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch' or os.environ.get('GITHUB_RUN_ATTEMPT') != '1'
            or os.environ.get('GITHUB_REPOSITORY') != j.REPO or os.environ.get('SPANVER_ACCEPTANCE')
            or os.environ.get('GITHUB_REF') != 'refs/heads/' + evidence.BRANCH
            or os.environ.get('SPANVER_QC_STAGE') != stage):
        raise ValueError('explicit first-attempt source-bound manual TRAIN-only CI stage required')


def verify_sources(stage):
    names = [REBUILD, FIXTURES, 'data/v6_contract40_completion_receipt.json',
        'data/v6_contract40_selection_receipt.json', 'data/levers_v6_registry_approval.json',
        'data/v6_next_preparation_approval.json']
    if stage == 'select': names.append(PREFLIGHT)
    qc_plan = _object(ROOT / 'data/v6_auto_label_qc_plan.json')
    for name in names:
        r = _object(ROOT / name); run = j.gh('actions/runs/' + str(r['run_id'])); a = j.gh('actions/artifacts/' + str(r['artifact_id']))
        expected = r.get('artifact_digest_from_GitHub') or qc_plan['source_artifact_digests'].get(str(r['artifact_id']))
        if (run['id'] != r['run_id'] or run['head_sha'] != r['head_sha'] or run['event'] != r['event']
                or run['run_attempt'] != 1 or run['conclusion'] != r['conclusion'] or run['status'] != 'completed'
                or a['id'] != r['artifact_id'] or a['expired'] or a['name'] != r['artifact_name']
                or a['workflow_run']['id'] != r['run_id'] or a['workflow_run']['head_sha'] != r['head_sha']
                or (expected is not None and a['digest'] != expected)):
            raise ValueError('ordinary adapter source/prerequisite run or artifact identity differs')
    feature = j.gh('actions/runs/47240687476')
    if feature['status'] != 'completed' or feature['conclusion'] != 'success' or feature['run_attempt'] != 1:
        raise ValueError('original successful feature-cache run required')
    histories()  # Preserve both old failed preflights, no old target/SELECT dispatch.
    current = j.gh('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    history = j.gh('actions/workflows/' + WORKFLOW + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == evidence.BRANCH
           and r['display_title'] == 'V6 QC ordinary / ' + stage]
    if (history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']
            or current['path'] != evidence.WORKFLOW or current['head_branch'] != evidence.BRANCH
            or current['head_sha'] != os.environ['SPANVER_SOURCE_SHA'] or current['run_attempt'] != 1
            or current['event'] != 'workflow_dispatch' or current['repository']['full_name'] != j.REPO):
        raise ValueError('exact one first-attempt ordinary QC dispatch per stage required')


def read_plain_TRAIN(directory):
    directory = Path(directory); r, manifest = archived_receipt(REBUILD)
    if j.canonical(j.strict_json(j.regular(directory / 'manifest.json').read_bytes())) != j.canonical(manifest):
        raise ValueError('exact successfully reconstructed plaintext artifact manifest required')
    datasets = {}
    for name, contract in rebuilt.original_contracts().items():
        raw = j.regular(directory / 'registry' / (name + '.json')).read_bytes()
        if len(raw) != contract['bytes'] or j.sha(raw) != contract['sha256']:
            raise ValueError('original entire plaintext SHA/bytes mismatch: STOP ' + name)
        value = j.strict_json(raw)
        if (set(value) != {'schema', 'dataset_name', 'items'} or value['schema'] != 'v6-auto-QC-candidate-dataset-v1'
                or value['dataset_name'] != name or not value['items']
                or any(x.get('split') != 'train' for x in value['items']) or j.canonical(value) != raw):
            raise ValueError('exact canonical original TRAIN payload required')
        datasets[name] = value['items']
    return datasets


@contextmanager
def no_fit_guard():
    def refuse(*args, **kwargs): raise AssertionError('no-fit stage attempted estimator/inference/metrics/search/bootstrap')
    bindings = [(numeric, n) for n in ('execute', 'score', 'probabilities', 'fit_bundle', 'exact_refit')]
    bindings += [(contract, 'select_policy'), (numeric.old, 'summarize_comparisons')]
    saved = [(module, name, getattr(module, name)) for module, name in bindings]
    old_metrics = globals()['metrics']; globals()['metrics'] = refuse
    for module, name, value in saved: setattr(module, name, refuse)
    try: yield
    finally:
        globals()['metrics'] = old_metrics
        for module, name, value in saved: setattr(module, name, value)


def raw_manifest(directory):
    directory = Path(directory); files = []
    if directory.exists():
        for path in sorted(directory.rglob('*')):
            if path.is_symlink(): raise ValueError('ordinary evidence refuses linked files')
            if path.is_file():
                files.append({'file': path.relative_to(directory).as_posix(), 'sha256': sha256(j.regular(path)),
                              'bytes': path.stat().st_size})
    return {'format': 'ordinary unencrypted CI files, npz matrices and JSON row-order/models/policies/predictions',
            'files': files, 'file_count': len(files), 'total_bytes': sum(f['bytes'] for f in files)}


def export_prefit_inputs(pop, cached, folds, registration, populations, directory):
    """Evidence-only extraction. Never estimates, scores or changes any matrix."""
    import numpy as np
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    instances, stored = {}, {}
    def store(matrix):
        fingerprints = inputs.matrix_fingerprint(matrix); ident = digest(fingerprints)
        if ident not in stored:
            path = directory / (ident + '.npz'); np.savez_compressed(path, **matrix)
            stored[ident] = {'file': path.name, 'sha256': sha256(path), 'array_fingerprints': fingerprints}
        return ident
    for arm in inputs.NEW_ARMS:
        instances[arm] = {}
        for f in range(3):
            outer = {pid for pid, fold in folds.items() if fold == f}
            inner = {pid for pid, fold in folds.items() if fold == (f + 1) % 3}
            for suffix, excluded in (('-inner', outer | inner), ('', outer)):
                bundle = f'outer-{f}{suffix}'; recipe = registration['recipes'][arm]
                pools, _, idf = pools_for(pop, excluded, arm)
                expected = populations[arm][bundle]
                if signature(pools, recipe, cached, idf) != expected:
                    raise ValueError('no-fit evidence extraction changed registered input signatures')
                pool, hp, _, lm, stages, _ = numeric.training_matrices(pools, recipe, cached, None)
                matrices = [('lexical', lm)] + [(name, matrix) for name, matrix, trees, update in stages]
                own = {}
                for name, matrix in matrices:
                    if inputs.matrix_fingerprint(matrix) != expected['matrices'][name]:
                        raise ValueError('raw pre-fit matrix differs from verified population')
                    own[name] = store(matrix)
                own['unfitted_head_inputs'] = store({'base': hp.base, 'extra': hp.extra, 'labels': hp.labels,
                    'quality': hp.quality, 'weights': hp.weights, 'coords': hp.coords,
                    'offsets': np.asarray(hp.offsets, dtype=np.int64), 'frozen_token_statistics': numeric.shared.token_channels(hp, cached)})
                instances[arm][bundle] = {'matrices': own,
                    'fit_pair_ids': [p['pair_id'] for p in pool.pairs], 'fit_offsets': pool.offsets,
                    'head_pair_ids': [p['pair_id'] for p in hp.pairs], 'head_offsets': hp.offsets,
                    'synthetic_pretraining_pair_ids': [p['pair_id'] for p in pop.synthetic_before] if arm != inputs.ENDPOINT else [],
                    'fit_local_IDF': idf}
    write_json(directory / 'matrix-instances-and-row-order.json', {'stored_arrays': stored, 'instances': instances})
    return {'all18_lexical_and_sequential_stage_inputs_archived': True, 'unique_matrix_files': len(stored),
            'repeated_arrays_content_addressed_without_changing_instances': True,
            'gate_and_head_model_dependent_matrices': 'available only in later fits; no model was estimated here'}


# BEGIN VERBATIM TARGET-AWARE NUMERICAL FUNCTIONS. Only __file__ resolves to this
# adapter so independent refits return through its ordinary-file CLI, not keys.


def preflight(pop, cached, folds, registration, numerical):
    populations = {}
    for arm in inputs.NEW_ARMS:
        populations[arm] = {}
        for f in range(3):
            outer = {pid for pid, j in folds.items() if j == f}
            inner = {pid for pid, j in folds.items() if j == (f + 1) % 3}
            for suffix, excluded in (('-inner', outer | inner), ('', outer)):
                pools, ledger, idf = pools_for(pop, excluded, arm)
                populations[arm][f'outer-{f}{suffix}'] = signature(pools, registration['recipes'][arm], cached, idf)
                print('QC preflight ONLY, no fits/inference/quality:', arm, f'outer-{f}{suffix}', flush=True)
    # This is the primary formal matched-contrast invariant: only target-derived
    # labels/quality/weights may differ, never feature values or row identities.
    for bundle in BUNDLES:
        a, b = (populations[n][bundle] for n in (inputs.BEFORE, inputs.AFTER))
        for field in ('fit_pair_order_sha256', 'head_pair_order_sha256', 'fit_local_IDF_sha256'):
            if a[field] != b[field]:
                raise ValueError('synthetic before/after fit membership or recipe confounded')
        if set(a['matrices']) != set(b['matrices']) or any(
                a['matrices'][name][field] != b['matrices'][name][field]
                for name in a['matrices'] for field in ('vectors', 'weights')):
            raise ValueError('R4b contrast changed candidate inputs/weights instead of targets only')
    return populations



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


# END VERBATIM TARGET-AWARE NUMERICAL FUNCTIONS.


def label_only_effects(directory, groups):
    """Same frozen predictions vs BEFORE/AFTER reference, never another fit.

    Reporting-only family of four reference contrasts. Reuse exactly the same
    saved pair/component bootstrap weights, not a new draw or selector search.
    The six registered TRAIN-effect contrasts/selection remain unmodified.
    """
    import numpy as np
    boot = numeric.old.boot
    directory = Path(directory)
    with (np.load(directory / 'primary/pair-counts.npz', allow_pickle=False) as after,
          np.load(directory / 'old-reference-sensitivity/pair-counts.npz', allow_pickle=False) as before,
          np.load(directory / 'primary/draw-weights.npz', allow_pickle=False) as draws,
          np.load(directory / 'old-reference-sensitivity/draw-weights.npz', allow_pickle=False) as old_draws):
        if set(after.files) != set(inputs.ALL_ARMS) or set(before.files) != set(after.files):
            raise ValueError('all four same-prediction reference matrices required')
        if any(not np.array_equal(draws[n], old_draws[n]) for n in ('pairs', 'document_components')):
            raise ValueError('label-only effect must reuse exact paired reference bootstrap draws')
        results = {}
        for arm in inputs.ALL_ARMS:
            a, b = after[arm], before[arm]
            if a.shape != b.shape: raise ValueError('label-only paired row order/shape differs')
            ac = np.asarray([a[g].sum(axis=0) for g in groups]); bc = np.asarray([b[g].sum(axis=0) for g in groups])
            results[arm] = {'primary_document_components': boot.paired_summary(ac, bc, draws['document_components'], family_size=4),
                            'whole_pair_sensitivity': boot.paired_summary(a, b, draws['pairs'], family_size=4)}
        for method in ('primary_document_components', 'whole_pair_sensitivity'):
            for level in boot.LEVELS:
                adjusted = boot.holm({n: v[method][level]['centered_bootstrap_p_two_sided'] for n, v in results.items()})
                for arm, p in adjusted.items(): results[arm][method][level]['Holm_p'] = p
    write_json(directory / 'label-only-reference-effects.json', results)
    return {'same_frozen_predictions_before_after_references': True, 'new_fits_or_policy_search': False,
            'paired_reference_reporting_family_size': 4, 'same_saved_draw_weights_reused': True,
            'arms': results, 'changes_selection': False,
            'limits': 'Reference-only descriptive contrasts, separate from the unchanged six TRAIN-effect comparisons. Conditional fixed-prediction/label uncertainty, not independent semantic verification.'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('guard', 'preflight', 'select', 'repeat'), required=True)
    p.add_argument('--stage', choices=('fixtures', 'preflight', 'select'))
    p.add_argument('--proof'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source'); p.add_argument('--feature-cache', default='out/feature-source')
    p.add_argument('--original-select', default='out/original-select'); p.add_argument('--qc-source', default='out/qc-plain')
    p.add_argument('--private-out', default='out/QC-ordinary-raw'); p.add_argument('--out', default='out/QC-ordinary-public')
    args = p.parse_args(argv)
    stage = args.stage if args.mode == 'guard' else 'select' if args.mode == 'repeat' else args.mode
    if stage == 'fixtures' and args.mode == 'guard':
        check_plan('fixtures'); print('Frozen numerical ASTs, original complete payloads and ordinary source pins verified; no corpus opened.'); return 0
    context(stage)
    registration, numerical = check_plan('repeat' if args.mode == 'repeat' else stage)
    if args.mode == 'repeat':
        proof = j.regular(args.proof)
        # An independent subprocess refit reads only its source-bound numeric
        # proof/matrices, never the old key-serving or paired-data entrypoint.
        if proof.name != 'refit-proof.json' or Path(args.private_out).resolve() != proof.parent / 'independent-repeat':
            raise ValueError('exact independent-repeat proof/output layout required')
        replay(proof, args.private_out, numerical); return 0
    verify_sources(stage)
    if args.mode == 'guard':
        print('Sequential ordinary TRAIN/no-repeat/source gates passed before corpus.'); return 0
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens()
    public, raw = Path(args.out), Path(args.private_out)
    public.mkdir(parents=True, exist_ok=False); raw.mkdir(parents=True, exist_ok=False)
    code = 0
    try:
        if stage == 'preflight':
            with no_fit_guard():
                datasets = read_plain_TRAIN(args.qc_source)
                pop, cached, folds, groups, info, retained, admission = inputs.load(args, numerical, datasets)
                populations = preflight(pop, cached, folds, registration, numerical)
                audit = target.target_audit(pop, folds, raw)
                raw_export = export_prefit_inputs(pop, cached, folds, registration, populations, raw / 'prefit-input-matrices')
            result = {'schema': 'v6-isolated-QC-OOF-ablation-preflight-v1', 'provenance': provenance(),
                'plan_sha256': sha256(ROOT / PLAN), 'all_pass': True, 'populations': populations,
                'folds': info, 'admission': admission, 'synthetic_target_audit': audit,
                'prefit_raw_export': raw_export, 'all_input_pools_validated': True,
                'model_fits_performed': False, 'model_inference_performed': False,
                'OOF_metrics_or_bootstrap_performed': False, 'VAL_reference_opened': False,
                'VAL_cache_payloads_deserialized': False, 'VAL_inference_performed': False,
                'held_opened': False, 'full_TRAIN_fit_performed': False}
        else:
            _, verified = preflight_prerequisite()
            datasets = read_plain_TRAIN(args.qc_source)
            pop, cached, folds, groups, info, retained, admission = inputs.load(args, numerical, datasets)
            audit = target.target_audit(pop, folds, raw)
            if targets.audit_identity(audit) != targets.audit_identity(verified['synthetic_target_audit']):
                raise ValueError('independent actual target audit changed after no-fit; stop before fits')
            result = selection(args, pop, cached, folds, groups, retained, registration, numerical, verified)
            result.update(admission=admission, folds=info, synthetic_target_audit=audit)
            result['label_only_effects_separate_from_training'] = label_only_effects(raw, groups)
    except Exception as error:
        (raw / 'failure-trace.txt').write_text(traceback.format_exc())
        result = {'schema': 'v6-QC-ordinary-stage-failure-v1', 'provenance': provenance(),
            'plan_sha256': sha256(ROOT / PLAN), 'all_pass': False, 'phase': stage,
            'error_type': type(error).__name__, 'error': str(error)[:1600],
            'retry_authorized': False, 'trace_file': 'failure-trace.txt',
            'VAL_reference_opened': False, 'VAL_inference_performed': False, 'held_opened': False}
        code = 1
    result.update(ordinary_plan_sha256=sha256(ROOT / TECH_PLAN), target_completion_plan_sha256=sha256(ROOT / target.TECH_PLAN),
        exact_plaintext_rebuild_run=47636261727, previous_failed_preflight_runs=[47564905803, 47568258964],
        both_previous_preflight_FAILURES_preserved=True, binary_label_inequality_predicate_waived=True,
        numerical_fit_and_selection_ASTs_unchanged=True, encrypted_evidence_layer_used=False,
        source_data_or_EXPECTED_SHA_replaced=False, retry_authorized=False)
    result['ordinary_raw_evidence'] = raw_manifest(raw)
    write_json(raw / '_ordinary-evidence-receipt.json', result)
    j.no_plaintext(result)
    write_json(public / (stage + '.json'), result); evidence.publish(stage, result)
    print('Ordinary TRAIN QC', stage, 'SUCCESS' if code == 0 else 'FAIL; no implicit retry', flush=True)
    return code


if __name__ == '__main__': raise SystemExit(main())
