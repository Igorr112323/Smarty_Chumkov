"""Stage2 only: matched all6000/1300fix OOF ablation, after valid SELECT closure.

Corpus-free CI fixtures -> one TRAIN-only no-fit preflight -> one OOF run. No
old SELECT rerun, full-TRAIN fit, VAL reference/inference, held, silver, nested
stacking or promotion. The inherited original FAIL stays immutable.
"""
import argparse
import copy
import gc
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.evaluate import metrics
from tools import auto_v6_evidence as transport, contract40_v6 as contract
from tools import qc_ablation_inputs_v6 as inputs, qc_train_key_transport_v6 as keys
from tools import run_contract40_v6 as numeric
from tools.audit_contract40_failure_v6 import check_pins
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import digest
from tools.train_model_head import canonical
from tools.training_registry import _object, _regular_file

PLAN = 'data/v6_qc_ablation_plan.json'
FIXTURES = 'data/v6_qc_ablation_fixtures_receipt.json'
PREFLIGHT = 'data/v6_qc_ablation_preflight_receipt.json'
TERMINAL = 'data/v6_qc_ablation_receipt.json'
WORKFLOW = 'v6-qc-ablation.yml'
BUNDLES = tuple(f'outer-{f}{suffix}' for f in range(3) for suffix in ('-inner', ''))
COMPARISONS = ((inputs.ENDPOINT, inputs.RETAINED), (inputs.AFTER, inputs.BEFORE),
    (inputs.BEFORE, inputs.RETAINED), (inputs.AFTER, inputs.RETAINED),
    (inputs.BEFORE, inputs.ENDPOINT), (inputs.AFTER, inputs.ENDPOINT))

REQUIRED = {'tools/run_qc_ablation_v6.py', 'tools/qc_ablation_inputs_v6.py', 'tools/qc_train_key_transport_v6.py',
                'tests/test_qc_ablation_v6.py', 'tests/test_qc_train_transport_v6.py',
                '.github/workflows/v6-qc-ablation.yml', 'docs/protocol/v6-qc-ablation.md',
                'data/v6_contract40_completion_receipt.json', 'docs/reports/v6-contract40-evidence/completed-selection.json',
                'data/v6_auto_label_qc_receipt.json', 'docs/reports/v6-auto-evidence/qc.json'}


def recipes(old_plan):
    winner = copy.deepcopy(old_plan['recipes']['lexical_fuzzy_entities'])
    synthetic = copy.deepcopy(old_plan['recipes']['synthetic800_gold_w1'])
    synthetic['pretraining_sources'] = ['authored6000']
    return {inputs.ENDPOINT: winner, inputs.BEFORE: copy.deepcopy(synthetic), inputs.AFTER: copy.deepcopy(synthetic)}


def receipt(path, plan_sha, *, preflight=False, root=ROOT):
    root = Path(root); r = _object(_regular_file(root / path))
    if (r.get('conclusion') != 'success' or r.get('run_attempt') != 1 or r.get('plan_sha256') != plan_sha
            or r.get('all_pass') is not True or r.get('repeat_authorized') is not False
            or r.get('model_fits_performed') is not False or r.get('VAL_inference_performed') is not False
            or r.get('held_opened') is not False or r.get('skipped', 0) != 0):
        raise ValueError('same-plan successful zero-skip authored/no-fit prerequisite required')
    rel = Path(r['report_path'])
    if rel.is_absolute() or '..' in rel.parts or not rel.as_posix().startswith('docs/reports/v6-qc-evidence/'):
        raise ValueError('contained public prerequisite evidence required')
    if sha256(_regular_file(root / rel)) != r['report_sha256']:
        raise ValueError('prerequisite report bytes differ')
    body = _object(root / rel)
    if (body.get('all_pass') is not True or body.get('plan_sha256') != plan_sha
            or body.get('provenance', {}).get('sha') != r['head_sha']
            or str(body['provenance']['run_id']) != str(r['run_id'])):
        raise ValueError('prerequisite body/source/plan differs')
    if not preflight and (r.get('event') != 'push' or r.get('corpus_opened') is not False
            or type(r.get('tests')) is not int or r['tests'] < 1
            or r.get('failures') != 0 or r.get('errors') != 0):
        raise ValueError('successful source-bound corpus-free authored fixture counts required')
    if preflight and (r.get('event') != 'workflow_dispatch' or r.get('model_inference_performed') is not False
            or r.get('OOF_metrics_or_bootstrap_performed') is not False or r.get('all_input_pools_validated') is not True):
        raise ValueError('no-fit no-metrics input preflight required')
    return r


def inherited_sources(root):
    check_pins(root)
    from tools.complete_contract40_select_v6 import check_plan as completion_pins
    from tools.run_auto_label_qc_v6 import check_plan as QC_pins
    completion_pins('fixtures', root=root)
    QC_pins('fixtures', root=root)


def check_plan(stage='fixtures', *, root=ROOT):
    root = Path(root)
    if stage not in {'fixtures', 'preflight', 'select', 'repeat'}:
        raise ValueError('explicit sequential QC stage required')
    inherited_sources(root)  # All old493/completion/proof-only QC pins remain exact.
    p = _object(_regular_file(root / PLAN))
    old = _object(root / numeric.PLAN)
    if (p.get('schema') != 'v6-isolated-QC-OOF-ablation-plan-v1'
            or p.get('new_arms') != list(inputs.NEW_ARMS) or p.get('all_reported_arms') != list(inputs.ALL_ARMS)
            or p.get('selection_candidates') != list(inputs.CANDIDATES) or p.get('recipes') != recipes(old)
            or p.get('comparisons') != [list(c) for c in COMPARISONS]
            or p.get('new_fresh_bundles') != 18 or p.get('new_independent_refit_bundles') != 18
            or p.get('synthetic_pairs') != 6000 or p.get('synthetic_label_changed_pairs') != 1300
            or p.get('endpoint_changed_TRAIN_pairs') != 9 or p.get('frozen800_changed_pairs') != 200
            or p.get('outer_folds') != 3 or p.get('inner_calibration') != 'cyclic_disjoint_one_of_other_two_folds'
            or p.get('resamples') != 20000 or p.get('seed') != 20261206 or p.get('family_size') != 6
            or p.get('selector') != old['selector']
            or p.get('primary_reference') != 'sealed gold-qc, same551identities/213spans'
            or any(p.get(k) is not False for k in ('full_TRAIN_fit_authorized', 'VAL_reference_read_authorized',
                'VAL_inference_authorized', 'held_authorized', 'silver_annotation_or_admission_authorized',
                'stacking_authorized', 'product_promotion_authorized', 'favorable_retry_authorized',
                'old_SELECT_or_completion_repeat_authorized', 'protected_source_reconstruction_authorized'))):
        raise ValueError('unregistered isolated QC numerical scope')
    initial = _object(root / 'docs/reports/v6-qc-evidence/initial-preregistration-plan.json')
    numerical_fields = lambda value: {k: v for k, v in value.items() if k not in {'files_sha256', 'authored_revision'}}
    if numerical_fields(p) != numerical_fields(initial):
        raise ValueError('authored-only repair cannot change registered QC numerical rules')
    if not REQUIRED <= set(p.get('files_sha256', {})):
        raise ValueError('complete prospective QC source/test/closure pins required')
    for name, expected in p['files_sha256'].items():
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(_regular_file(root / rel)) != expected:
            raise ValueError('prospective QC source pin differs: ' + name)
    closed = _object(root / 'data/v6_contract40_completion_receipt.json')
    if (closed.get('conclusion') != 'success' or closed.get('all_pass') is not True
            or closed.get('winner') != 'lexical_fuzzy_entities' or closed.get('original_completed_bundles_refitted') != 0
            or closed.get('all19_arm_points_and_conditional_CIs_available') is not True
            or closed.get('full_TRAIN_fit_performed') is not False or closed.get('VAL_inference_performed') is not False
            or sha256(root / closed['report_path']) != closed['report_sha256']):
        raise ValueError('stage1 complete valid19arm SELECT closure required before QC')
    operation = 'select' if stage == 'repeat' else stage
    if operation != 'fixtures':
        pending = 'data/v6_qc_ablation_' + ('preflight_execution.json' if operation == 'preflight' else 'execution.json')
        terminal = PREFLIGHT if operation == 'preflight' else TERMINAL
        if any((root / f).exists() or (root / f).is_symlink() for f in (pending, terminal)):
            raise ValueError('QC stage already dispatched/terminal; no repeat, even failed or dangling marker')
        receipt(FIXTURES, sha256(root / PLAN), root=root)
    if operation == 'select':
        receipt(PREFLIGHT, sha256(root / PLAN), preflight=True, root=root)
    numerical = copy.deepcopy(old)
    numerical.update({k: p[k] for k in ('resamples', 'seed', 'selector')})
    return p, numerical


def verify_sources(stage, *, root=ROOT):
    root = Path(root)
    names = [FIXTURES, 'data/v6_contract40_completion_receipt.json',
        'data/v6_auto_label_qc_receipt.json', 'data/v6_contract40_selection_receipt.json',
        'data/levers_v6_registry_approval.json', 'data/v6_next_preparation_approval.json']
    if stage == 'select': names.append(PREFLIGHT)
    for name in names:
        r = _object(root / name); run = keys.api('actions/runs/' + str(r['run_id']))
        if (run['status'] != 'completed' or run['conclusion'] != r['conclusion'] or run['head_sha'] != r['head_sha']
                or run['event'] != r['event'] or run['run_attempt'] != 1):
            raise ValueError('approved prerequisite/source run identity differs')
        artifact = keys.api('actions/artifacts/' + str(r['artifact_id']))
        if (artifact['expired'] or artifact['workflow_run']['id'] != r['run_id'] or artifact['name'] != r['artifact_name']
                or ('artifact_digest_from_GitHub' in r and artifact['digest'] != r['artifact_digest_from_GitHub'])):
            raise ValueError('approved source artifact identity differs')
    feature = keys.api('actions/runs/47240687476')
    if feature['conclusion'] != 'success' or feature['run_attempt'] != 1:
        raise ValueError('original feature source first successful run required')
    runs = keys.api('actions/workflows/' + WORKFLOW + '/runs?event=workflow_dispatch&per_page=100')
    if runs['total_count'] > 100:
        raise ValueError('explicit extended no-repeat history audit required')
    relevant = [r for r in runs['workflow_runs'] if r['head_branch'] == keys.BRANCH
                and r['display_title'] == 'V6 QC OOF ablation / ' + stage]
    if len(relevant) != 1 or str(relevant[0]['id']) != os.environ.get('GITHUB_RUN_ID'):
        raise ValueError('exactly one dispatch per registered QC corpus stage required; no implicit retry')
    keys.check_run(keys.api('actions/runs/' + os.environ['GITHUB_RUN_ID']), stage)


def pools_for(pop, excluded, arm):
    if arm not in inputs.NEW_ARMS:
        raise ValueError('cannot refit a retained SELECT arm')
    return pop.fit_pools(excluded, extended=arm == inputs.ENDPOINT,
                         synthetic_state='before' if arm == inputs.BEFORE else 'after' if arm == inputs.AFTER else None)


def signature(pools, recipe, cached, idf):
    pool, hp, typed, lm, stages, ledger = numeric.training_matrices(pools, recipe, cached, None)
    matrices = [('lexical', lm)] + [(name, matrix) for name, matrix, trees, update in stages]
    import numpy as np
    for name, m in matrices:
        if (not np.isfinite(m['vectors']).all() or not np.isfinite(m['weights']).all()
                or not np.isfinite(m['quality']).all() or (m['weights'] < 0).any()
                or set(np.unique(m['labels'][m['weights'] > 0])) != {0, 1}):
            raise ValueError('invalid registered pre-fit QC numeric population')
    numeric.shared.token_channels(hp, cached)
    return {'matrices': {name: inputs.matrix_fingerprint(matrix) for name, matrix in matrices},
            'matrix_stats': {name: numeric.old.matrix_stats(matrix) for name, matrix in matrices},
            'fit_pair_order_sha256': digest([p['pair_id'] for p in pool.pairs]),
            'head_pair_order_sha256': digest([p['pair_id'] for p in hp.pairs]),
            'fit_local_IDF_sha256': digest(idf), 'training_ledger': ledger}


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
        if a['matrices']['pretraining']['labels'] == b['matrices']['pretraining']['labels']:
            raise ValueError('all6000 R4b changed labels must actually reach pretraining')
    return populations


def replay(path, out, numerical):
    p = _object(_regular_file(path))
    if (p.get('schema') != 'v6-QC-ablation-independent-refit-v1' or p['source_sha'] != provenance()['sha']
            or p['plan_sha256'] != sha256(ROOT / PLAN)):
        raise ValueError('QC refit source/plan identity differs')
    models, trace = {}, {}
    for name, spec in p['components'].items():
        models[name], own = numeric.execute(Path(path).parent, spec, numerical)
        if own: trace[name] = own
    write_json(Path(out) / 'models.json', models); write_json(Path(out) / 'trace.json', trace)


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


def seal_private(directory, public):
    directory, public = Path(directory), Path(public)
    files = sorted(p for p in directory.rglob('*') if p.is_file())
    if not files: return None
    # No source text, row identity, prediction or private key is an upload path.
    # Only ciphertext chunks of this numerical archive leave the private folder.
    tarpath = directory.parent / (directory.name + '.tar.gz')
    with tarfile.open(tarpath, 'w:gz') as archive:
        for path in files:
            if path.is_symlink(): raise ValueError('no linked private numerical artifact')
            archive.add(path, arcname=path.relative_to(directory).as_posix(), recursive=False)
    chunks = []; index = 0
    with tarpath.open('rb') as f:
        while raw := f.read(8 * 1024 * 1024):
            index += 1
            payload = {'schema': 'v6-QC-private-numerical-chunk-v1', 'index': index,
                       'archive_bytes': tarpath.stat().st_size, 'chunk_sha256': transport.sha(raw),
                       'data_base64': transport.b64(raw)}
            path = public / 'encrypted-numerical' / f'chunk-{index:04d}.json'
            write_json(path, transport.encrypt(payload, ROOT / 'data/v6_auto_transport.pub.pem'))
            chunks.append({'file': path.relative_to(public).as_posix(), 'sha256': sha256(path)})
    return {'format': 'ordered encrypted chunks of tar.gz; original transport key retained privately',
            'archive_sha256': sha256(tarpath), 'archive_bytes': tarpath.stat().st_size,
            'chunks': chunks, 'per_pair_matrices_draw_weights_models_row_order_predictions': 'inside ciphertext, not public plaintext'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', choices=('guard', 'preflight', 'select', 'repeat'), required=True)
    p.add_argument('--stage', choices=('preflight', 'select'))
    p.add_argument('--proof'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--prepared-registry', default='out/next-source'); p.add_argument('--feature-cache', default='out/feature-source')
    p.add_argument('--original-select', default='out/original-select'); p.add_argument('--qc-source', default='out/qc-source')
    p.add_argument('--private-out', default='out/qc-private-numerical'); p.add_argument('--out', default='out/v6-qc-public')
    args = p.parse_args(argv); numeric.old.context()
    stage = args.stage if args.mode == 'guard' else 'select' if args.mode == 'repeat' else args.mode
    if stage not in {'preflight', 'select'}: p.error('--guard requires --stage')
    registration, numerical = check_plan('repeat' if args.mode == 'repeat' else stage)
    if args.mode == 'repeat': replay(args.proof, args.private_out, numerical); return 0
    verify_sources(stage)
    if args.mode == 'guard':
        print('Sequential stage1 closure/QC scope/source/no-repeat guards passed, no corpus access.'); return 0
    public = Path(args.out); public.mkdir(parents=True, exist_ok=False)
    result, code = None, 0
    try:
        datasets, exchange = keys.serve(args.qc_source, stage, scratch='out/QC-ephemeral-' + stage)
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
    result['encrypted_numerical_evidence'] = seal_private(args.private_out, public)
    transport.no_plaintext(result)
    write_json(public / ('v6-qc-' + ('failure' if code else stage) + '.json'), result)
    print('QC stage', stage, 'SUCCESS' if not code else 'FAILED; encrypted trace retained, no retry', flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
