# SPDX-License-Identifier: MIT
"""Prospective NEXT-wave token/answer sweep; no science before complete wave6.

The preregistration is intentionally NOT execution-sealed while wave6 is
incomplete. Actual native collector/table/verdict identities must be bound
before dispatch. No source substitute, model/decoder fit, inference or VAL path.
"""
import argparse
from copy import deepcopy
import csv
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools import v7_legal_prepare as a, v7_next_common_wave as c
from spanver import v7_product_sweep as sweep
from spanver.v7_inputs import digest, nested_graph, valid_sha
from spanver.evaluate import metrics

PLAN = 'data/v7_next_wave_token_product_plan.json'
OUT = ROOT / 'out/v7-next-token-product-sweep'
REGISTRATION = 'v7-next-wave-token-answer-product-sweep-001'
WORKFLOW = '.github/workflows/v7-next-token-product-sweep.yml'
RUN_TITLE = 'V7 NEXT token-answer product sweep / original FULL5 only / no fits or VAL'
IMMUTABLE_PLANS = {'data/v7_learning_wave5_close_plan.json', 'data/v7_wave6_common_plan.json',
                   'data/v7_wave6_recovery_plan.json'}
PROFILE_ORDER = ('frozen-TV0-e6', 'lexical-native-frozen', 'mixed-gbm-small-base-boundary', 'mixed-gbm-base-boundary')
_DOWNLOADS = {}


def guard(plan, *, root=ROOT, api=a.gh):
    # Deliberately BEFORE any API/payload access. An old control meeting the
    # product target does not remove the user's complete-common-wave boundary.
    if plan.get('execution_sealed') is not True or not isinstance(plan.get('actual_complete_wave6'), dict):
        raise ValueError('next product sweep awaits actual complete three-branch wave6; no payload IO authorized')
    if (plan.get('schema') != 'v7-next-wave-token-answer-product-plan-v1'
            or plan.get('registration') != REGISTRATION
            or plan.get('targets') != sweep.TARGETS or plan.get('branch') != a.BRANCH
            or plan.get('workflow') != WORKFLOW or plan.get('run_title') != RUN_TITLE
            or set(plan.get('immutable_plans_sha256', {})) != IMMUTABLE_PLANS
            or any(plan.get(k) is not False for k in ('VAL_authorized', 'held_authorized', 'new_fits_authorized'))
            or plan.get('profile_order') != list(PROFILE_ORDER) or set(plan.get('profiles', {})) != set(PROFILE_ORDER)):
        raise ValueError('fixed separate token/answer objectives, sources and closed-data scope required')
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('GITHUB_REPOSITORY') != a.REPOSITORY
            or os.environ.get('GITHUB_REF') != 'refs/heads/' + a.BRANCH
            or not re.fullmatch('[0-9a-f]{40}', os.environ.get('GITHUB_SHA', ''))
            or os.environ.get('SPANVER_SOURCE_SHA') != os.environ.get('GITHUB_SHA')
            or os.environ.get('SPANVER_ACCEPTANCE') != '1'
            or os.environ.get('SPANVER_PRODUCT_PLAN_SHA256') != sha256(Path(root) / PLAN)):
        raise ValueError('registered first-attempt TRAIN-only product-sweep CI required')
    root = Path(root)
    inherited = {}
    for name, expected in plan['immutable_plans_sha256'].items():
        path = a.regular(root / a.policy.safe_path(name))
        if sha256(path) != expected:
            raise ValueError('executed scientific registrations may not be rewritten')
        p = a.read(path)
        inherited.update(p['files_sha256'])
        inherited.update(p.get('frozen_verification_files_sha256', {}))
        inherited.update(p.get('recovery_files_sha256', {}))
    if inherited != plan['frozen_source_files_sha256']:
        raise ValueError('complete original202/146+7 and recovery inventories required, no omitted pin')
    required = {'tools/v7_next_product_sweep.py', 'spanver/v7_product_sweep.py',
                'tests/test_v7_next_product_sweep.py', 'tests/test_v7_product_sweep.py',
                '.github/workflows/v7-next-token-product-sweep.yml',
                'docs/protocol/v7-next-wave-token-product-sweep.md', 'requirements-v7-product-sweep.txt'}
    if not required <= set(plan['files_sha256']):
        raise ValueError('complete prospective execution/test/preregistration inventory required')
    for name, h in {**inherited, **plan['files_sha256']}.items():
        if not valid_sha(h) or sha256(a.regular(root / a.policy.safe_path(name))) != h:
            raise ValueError('frozen or product execution pin changed')
    current = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (current['path'] != plan['workflow'] or current['display_title'] != plan['run_title']
            or current['head_sha'] != os.environ['GITHUB_SHA'] or current['head_branch'] != a.BRANCH
            or current['run_attempt'] != 1 or current['event'] != 'workflow_dispatch'):
        raise ValueError('registered next-wave source and title required')
    history = api('actions/workflows/' + Path(plan['workflow']).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == a.BRANCH and r['display_title'] == plan['run_title']]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('one prospective product sweep only, never favorable metric retries')
    predecessor = plan['actual_complete_wave6']
    run = api('actions/runs/' + str(predecessor['run_id']))
    if (run['status'] != 'completed' or run['conclusion'] != 'success' or run['run_attempt'] != 1
            or run['head_sha'] != predecessor['head_sha'] or run['head_branch'] != a.BRANCH):
        raise ValueError('actual terminal complete wave6, not an incomplete source/QC failure')
    verdict = a.read(root / predecessor['verdict_path'])
    if (sha256(root / predecessor['verdict_path']) != predecessor['verdict_sha256']
            or verdict['complete_wave6'] is not True
            or verdict['native_collector_sha256'] != predecessor['native_result_sha256']
            or verdict['VAL_authorized'] is not False or verdict['held_authorized'] is not False):
        raise ValueError('actual complete table/verdict before the already-authorized successor, never new VAL consent')


def downloaded(spec):
    key = spec['artifact']['id']
    identity = digest({k: spec[k] for k in ('artifact', 'run_id', 'head_sha', 'plan_sha256') if k in spec})
    if key in _DOWNLOADS:
        original, path = _DOWNLOADS[key]
        if original != identity:
            raise ValueError('same artifact cannot be adopted under a different source/plan identity')
        return path
    actual = a.gh('actions/artifacts/' + str(key))
    path = c.fetch(actual, OUT / 'sources' / str(key), run_id=spec['run_id'],
                   source_sha=spec['head_sha'], registered=spec['artifact'])
    if 'plan_sha256' in spec:
        # The unchanged same-run handoff reader is NOT weakened or supplied a
        # forged old CI environment. Reuse the explicit cross-run adoption guard.
        from tools.v7_wave6_recovery import open_registered_parent
        path = open_registered_parent(path, OUT / 'adopted' / str(key), spec=spec, name=spec['artifact']['name'])
    _DOWNLOADS[key] = identity, path
    return path


def check_complete_wave6(report, audits):
    lanes = {'legal', 'gold_repeat_control', 'legal_clean_control', 'self_training'}
    node_keys = {f'{outer}/{name}' for outer in range(5) for name in c.NODES}
    summary_lanes = lanes | {'mixed-gbm-small-base-boundary', 'mixed-gbm-base-boundary'}
    if (report.get('schema') != 'v7-wave6-three-branch-common-OOF-v1'
            or report.get('complete_wave6') is not True or report.get('all_pass') is not True
            or report['missing'] != [] or report['branches'] != ['legal', 'self_training', 'annotation_consistency_diagnostic']
            or report['diagnostic_completed_folds'] != list(range(5))
            or report['actual_completed_encoder_fits'] != {lane: 20 for lane in lanes}
            or set(report['actual_legal_control_matching']) != node_keys
            or len(report['summaries']) != 6 or {x['lane'] for x in report['summaries']} != summary_lanes
            or any(not x['complete_five_fold_OOF'] or x['completed_folds'] != list(range(5))
                   or x['OOF_pairs'] != 551 or x['OOF_spans'] != 213 for x in report['summaries'])
            or any(report[k] is not False for k in ('VAL_authorized', 'VAL_opened', 'held_opened'))):
        raise ValueError('all three branches actual FULL5/raw-complete before next wave, never scheduled counts')
    if set(audits) != lanes:
        raise ValueError('all four actual raw own-A fit audit lanes required')
    for lane in lanes:
        if set(audits[lane]) != node_keys:
            raise ValueError('all20 actual raw own-A audits per fit lane required')
        for key, proof in audits[lane].items():
            outer, node = key.split('/')
            fitted, sections = proof['actual_complete_fit'], proof['raw_sections']
            if (proof['all_pass'] is not True or proof['schema'] != 'v7-common-complete-own-A-raw-audit-v1'
                    or proof['lane'] != lane or proof['outer'] != int(outer) or proof['node_name'] != node
                    or fitted['complete_schedule'] is not True or fitted['actual_completed_baseline_gold_passes'] != 6
                    or proof['actual_total_updates'] != fitted['optimizer_updates']
                    or fitted['optimizer_updates'] != fitted['schedule']['total_optimizer_updates']
                    or not sections or [x['section'] for x in sections] != list(range(len(sections)))
                    or sections[0]['start'] != 0 or sections[-1]['finish'] != proof['actual_total_updates']
                    or any(x['finish'] != y['start'] for x, y in zip(sections, sections[1:]))
                    or any(not valid_sha(x[k]) for x in sections for k in ('raw_journal_sha256', 'checkpoint_manifest_sha256'))
                    or any(not valid_sha(proof[k]) for k in ('fit_sha256', 'emissions_sha256', 'source_packet_sha256'))):
                raise ValueError('authenticated collector must contain real complete contiguous raw fit audits, not scheduled counters')
    return True


def verify_complete_wave6(plan):
    spec = plan['actual_complete_wave6']
    path = downloaded(spec)
    for name, key in (('result.json', 'native_result_sha256'), ('RESULTS.md', 'native_table_sha256'),
                      ('actual-raw-fit-audits.json', 'native_raw_fit_audits_sha256')):
        if sha256(a.regular(path / name)) != spec[key]:
            raise ValueError('exact native complete-wave6 collector/table/raw-audit bytes required')
    report = a.read(path / 'result.json')
    c.provenance_check(report, run_id=spec['run_id'], source_sha=spec['head_sha'])
    check_complete_wave6(report, a.read(path / 'actual-raw-fit-audits.json'))
    return report


def load_train_gold(plan):
    """One exact TRAIN member, correct no-fit intent, unchanged byte reader."""
    from tools.v7_train_inputs import GOLD_SOURCE, GOLD_CONTRACT, authenticate_source, _read_gold_bytes
    from tools.protocol_common import _append_access_record
    from spanver.v7_inputs import decode_gold, opaque_isolation
    source = authenticate_source()
    directory = OUT / 'inputs-gold'
    directory.mkdir(parents=True, exist_ok=False)
    journal = directory / 'gold-access.jsonl'
    _append_access_record(journal, {'phase': 'artifact_intent_before_download', 'provenance': provenance(),
        'operation': 'user-authorized-next-wave-token-answer-product-threshold-sweep-no-fit',
        'source': source, 'member': 'registry/gold-qc.json', 'other_TRAIN_members_to_be_parsed': False,
        'VAL_or_held_to_be_opened': False, 'new_model_inference_or_fit': False,
        'plan_sha256': sha256(ROOT / PLAN)})
    archive = directory / 'approved-TRAIN.zip'
    with archive.open('xb') as handle:
        os.chmod(archive, 0o600)
        subprocess.run(['gh', 'api', f"repos/{a.REPOSITORY}/actions/artifacts/{GOLD_SOURCE['artifact_id']}/zip"],
                       stdout=handle, check=True, timeout=180)
    if archive.stat().st_size != GOLD_SOURCE['size_in_bytes'] or 'sha256:' + sha256(archive) != GOLD_SOURCE['artifact_digest']:
        raise ValueError('exact original TRAIN archive bytes required before any member parse')
    target = directory / 'gold-qc.json'
    with zipfile.ZipFile(archive) as packet:
        entries = [item for item in packet.infolist() if item.filename == 'registry/gold-qc.json']
        if len(entries) != 1 or entries[0].file_size != GOLD_CONTRACT['bytes']:
            raise ValueError('one exact original TRAIN member only; no broad registry or VAL route')
        with packet.open(entries[0]) as incoming, target.open('xb') as outgoing:
            os.chmod(target, 0o600)
            outgoing.write(incoming.read(GOLD_CONTRACT['bytes'] + 1))
    archive.unlink()
    raw = _read_gold_bytes(target, journal, source_pins={**plan['frozen_source_files_sha256'], **plan['files_sha256']},
        reason='Already-authorized next-wave token/answer product threshold study; TRAIN only, no fit/inference, VAL/held closed',
        operation='v7-TRAIN551-token-answer-product-sweep-no-fit')
    gold, qc = decode_gold(raw, GOLD_CONTRACT)
    isolation = opaque_isolation(gold, a.read(ROOT / 'data/protected_fingerprints.json'))
    return gold, {'source': source, 'contract': GOLD_CONTRACT, 'isolation': isolation,
                  'QC': {k: v for k, v in qc.items() if k not in {'examples', 'repeated_pair_ids'}}}


def fold_inputs(spec, chain, by_id):
    from tools.v7_wave3_budget40 import cached_grid
    from spanver.v7_budget_selection import select_policy
    from spanver.claims import candidate_spans
    source, cal = downloaded(spec['emissions_artifact']), downloaded(spec['policy_artifact'])
    source_report, cal_report = a.read(source / 'fold-result.json'), a.read(cal / 'fold-result.json')
    for report, identity in ((source_report, spec['emissions_artifact']), (cal_report, spec['policy_artifact'])):
        c.provenance_check(report, run_id=identity['run_id'], source_sha=identity['head_sha'])
        if (report['all_pass'] is not True or report['outer_fold'] != chain['outer_fold']
                or report['lane'] != spec['original_lane']):
            raise ValueError('exact saved completed fold provenance/lane required')
    if a.read(source / 'executed-DAG.json') != chain:
        raise ValueError('same original full5x3 A/C/T only')
    values = a.read(source / spec['emissions_file'])[spec['score_source']]
    if set(values) != set(chain['refit_A']['predict_ids']):
        raise ValueError('all and only original excluded C/T emissions required')
    for pid, scored in values.items():
        if scored['coordinates'] != [[x, y] for x, y, _ in candidate_spans(by_id[pid]['model_output'])]:
            raise ValueError('complete original label-free native candidate universe required, no omitted negatives')
    chosen = a.read(cal / 'C-selected-policies.json')[spec['policy_arm']]
    candidates, totals, order, hashes = cached_grid(source, spec['score_source'], 'native')
    description = cal_report['arms'][spec['policy_arm']]['specification']
    if (description['source'] != spec['score_source'] or description['geometry'] != 'native'
            or description['calibration_budget'] != .40 or description['objective'] != 'fpr_budget'
            or order != chain['C_calibration_ids'] or hashes != cal_report['C_grid_files'][spec['score_source']]):
        raise ValueError('unchanged own-C native grid/row-order/source bindings required')
    check = select_policy(candidates, totals, geometry='native', family=description.get('decoder_family', 'joint'), budget=.40)
    if check != chosen:
        raise ValueError('frozen original policy differs; no new geometry/count/NMS search')
    C, T = ([by_id[pid] for pid in chain[key]] for key in ('C_calibration_ids', 'outer_target_ids'))
    C_actual = metrics(C, lambda r: sweep.native.decode_policy(r['model_output'], values[r['pair_id']], chosen))
    if sweep.counts(C_actual)[:7] != totals[chosen['grid_index']].tolist():
        raise ValueError('original native C scores/counts differ from the frozen evaluator')
    original_T = a.read(cal / 'T-predictions.json')[spec['policy_arm']]
    T_actual = sweep.predict(T, {r['pair_id']: values[r['pair_id']] for r in T},
                            {r['pair_id']: chosen['decoder'] for r in T}, chosen['threshold'])
    if original_T != T_actual or metrics(T, lambda r: T_actual[r['pair_id']]) != cal_report['arms'][spec['policy_arm']]['metrics']:
        raise ValueError('unchanged original policy must reconstruct exact saved own-T predictions and all metrics')
    return values, deepcopy(chosen['decoder']), {
        'emissions_file_sha256': sha256(source / spec['emissions_file']),
        'original_policy_file_sha256': sha256(cal / 'C-selected-policies.json'),
        'original_policy_sha256': digest(chosen), 'source_raw_C_grid_files': hashes,
        'original_T_exact_reconstruction_passed': True}, original_T


def export_curve(directory, data, title, *, scope='pooled-TRAIN-OOF-development'):
    """Aggregate CSV/SVG plus raw native matrices, no public corpus strings."""
    import numpy as np
    if not re.fullmatch('[A-Za-z0-9-]{1,100}', title) or scope not in ('own-C-calibration', 'pooled-TRAIN-OOF-development'):
        raise ValueError('static registry title and explicit curve population required')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    write_json(directory / 'curve.json', data['curve'])
    raw = data['raw_matrix']
    np.savez_compressed(directory / 'raw-event-matrices.npz',
        empty_per_pair=np.asarray(raw['empty_per_pair'], dtype=np.int64),
        event_pair_indices=np.asarray(raw['event_pair_indices'], dtype=np.int64),
        event_thresholds=np.asarray(raw['event_thresholds'], dtype=np.float64),
        event_deltas=np.asarray(raw['event_deltas'], dtype=np.int64).reshape(-1, len(sweep.COLUMNS)),
        curve_thresholds=np.asarray([np.inf if t is None else t for t in raw['curve_thresholds']], dtype=np.float64),
        curve_totals=np.asarray(raw['curve_totals'], dtype=np.int64))
    write_json(directory / 'raw-row-order.json', {'pair_id_order': raw['pair_id_order'], 'count_columns': raw['count_columns'],
                                               'infinite_threshold_in_NPZ_is_explicit_abstain': True})
    write_json(directory / 'curve-binding.json', {k: v for k, v in data.items() if k not in ('curve', 'raw_matrix')})
    with (directory / 'curve.csv').open('w', newline='') as handle:
        fields = ['threshold', *[level + '_' + key for level in sweep.LEVELS for key in ('tp', 'fp', 'fn', 'tn', 'f1', 'fpr')]]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for point in data['curve']:
            writer.writerow({'threshold': 'abstain' if point['threshold'] is None else repr(point['threshold']),
                **{level + '_' + key: point['metrics'][level][key] for level in sweep.LEVELS for key in ('tp', 'fp', 'fn', 'tn', 'f1', 'fpr')}})
    for level in sweep.TARGETS:
        points = ' '.join(f"{70+720*p['metrics'][level]['fpr']:.3f},{420-360*p['metrics'][level]['f1']:.3f}" for p in data['curve'])
        ticks = ''.join(f'<text x="{70+720*v:.0f}" y="440" font-size="12">{v:g}</text>'
                        f'<text x="35" y="{425-360*v:.0f}" font-size="12">{v:g}</text>' for v in (0., .2, .4, .6, .8, 1.))
        (directory / (level + '-F1-FPR.svg')).write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="530" viewBox="0 0 900 530">'
            '<rect width="100%" height="100%" fill="white"/><rect x="70" y="60" width="288" height="180" fill="#d5f5e3"/>'
            '<path d="M70 60 V420 H790" stroke="#111" fill="none"/>' + ticks +
            f'<polyline points="{points}" fill="none" stroke="#1769aa" stroke-width="2"/>'
            f'<text x="70" y="30" font-family="sans-serif">{title}: {level} F1 versus FPR</text>'
            '<text x="70" y="470" font-family="sans-serif">X: actual FPR; Y: micro F1; green: FPR&lt;=.40, F1&gt;=.50</text>'
            f'<text x="70" y="495" font-family="sans-serif">{scope}; not blind confirmation or a SpanF1 rescue</text>'
            '<text x="70" y="520" font-family="sans-serif">Lines join exact measured thresholds; no interpolated point passes a gate.</text></svg>\n')
    return {f.name: {'sha256': sha256(f), 'bytes': f.stat().st_size} for f in sorted(directory.iterdir())}


def save_intervals(rows, predicted, directory, *, control_predictions=None):
    import numpy as np
    ci = sweep.conditional_intervals(rows, predicted, control_predictions=control_predictions)
    groups = ci.pop('source_components')
    arrays = {key: ci.pop(key) for key in ('per_pair_count_matrix', 'resample_weights', 'control_per_pair_count_matrix') if key in ci}
    matrix_file = directory / 'conditional-bootstrap.npz'
    order_file = directory / 'bootstrap-row-order.json'
    np.savez_compressed(matrix_file, **arrays)
    write_json(order_file, {'pair_id_order': [r['pair_id'] for r in rows], 'source_components': groups})
    ci['raw_matrix_and_weight_file_sha256'] = sha256(matrix_file)
    ci['raw_row_order_and_components_sha256'] = sha256(order_file)
    return ci


def result_table(report):
    lines = ['# NEXT wave — token / answer product curves', '',
        'Original TRAIN FULL5 only:551 pairs/213 gold spans. No new model fit/inference. VAL/held closed.',
        'Original C40 anchors, own-C threshold estimates and pooled TRAIN-OOF development selections are distinct.',
        'Development rows are NOT blind confirmation or a rescue of the primary SpanF1 verdict.', '',
        '|Profile / scope / objective|Token F1|Token FPR|Token TP/FP/FN/TN|Answer-existence F1|Answer FPR|Answer TP/FP/FN/TN|Objective target met|',
        '|---|---:|---:|---|---:|---:|---|---|']
    honest_exists = {level: False for level in sweep.TARGETS}
    development_exists = {level: False for level in sweep.TARGETS}
    for profile, result in report['profiles'].items():
        rows = [(profile + ' / ORIGINAL C40', result['original_frozen_policy_FULL5'], None)]
        for level, point in result['honest_C_only_FULL5'].items():
            rows.append((profile + ' / honest own-C / ' + level, point['metrics'], point['target_met_on_actual_FULL5']))
            honest_exists[level] |= point['target_met_on_actual_FULL5']
        for level, point in result['product_development_profiles'].items():
            rows.append((profile + ' / DEVELOPMENT selected / ' + level, point['point']['metrics'], point['target_met_on_observed_population']))
            development_exists[level] |= point['target_met_on_observed_population']
        for label, point, target in rows:
            token, pair = point['token_level'], point['pair_existence']
            tcounts = '/'.join(str(token[k]) for k in ('tp', 'fp', 'fn', 'tn'))
            pcounts = '/'.join(str(pair[k]) for k in ('tp', 'fp', 'fn', 'tn'))
            flag = 'not selected for new objective' if target is None else str(target)
            lines.append(f"|{label}|{token['f1']:.9f}|{token['fpr']:.9f}|{tcounts}|{pair['f1']:.9f}|{pair['fpr']:.9f}|{pcounts}|{flag}|")
    lines += ['', 'Existence on actual measured FULL5 (not a population guarantee):',
        'Honest own-C: ' + str(honest_exists), 'Pooled development-selected: ' + str(development_exists), '',
        'Exact thresholds per fold, source/decoder/policy/file SHAs, curves CSV/JSON/SVG, raw event matrices and paired conditional bootstrap draws are in this native artifact.',
        'CI are marginal, conditional on fixed selected models/policies; NOT selection corrected or independent blind confirmation.',
        'No threshold retuning on T is substituted for the honest rows. No M1–M8 or primary SpanF1 gate changed.',
        'VAL still requires complete eligible SpanF1>.372 at actual tokenFPR<=.40 AND a new direct user command; held closed.']
    return '\n'.join(lines) + '\n'


def run(plan):
    guard(plan)
    c.OUT = OUT
    verify_complete_wave6(plan)
    gold, gold_info = load_train_gold(plan)
    graph = nested_graph(gold)
    by_id = {r['pair_id']: r for r in gold}
    if len(gold) != 551 or sum(len(r['spans']) for r in gold) != 213:
        raise ValueError('same551/213 gold reference only')
    profiles, control_predictions = {}, None
    for profile in plan['profile_order']:
        specs = plan['profiles'][profile]
        if set(specs) != set(map(str, range(5))):
            raise ValueError('all five real saved folds required')
        all_scores, all_decoders, original_predictions, all_T = {}, {}, {}, set()
        predictions = {level: {} for level in sweep.TARGETS}
        fold_proofs, curve_files = {}, {}
        for outer in range(5):
            chain = graph['chains'][outer]
            scores, decoder, proof, old_T = fold_inputs(specs[str(outer)], chain, by_id)
            C, T = ([by_id[pid] for pid in chain[key]] for key in ('C_calibration_ids', 'outer_target_ids'))
            if all_T & {r['pair_id'] for r in T}:
                raise ValueError('duplicate own-T rows in FULL5 product study')
            c.journal('product_threshold_fold_begin_no_fit', profile=profile, outer=outer,
                      original_chain_sha256=digest(chain), original_source_files=proof)
            def lock_policy(lock):
                c.journal('product_own_C_policy_locked_before_new_T_measurement', profile=profile, outer=outer, **lock)
            result = sweep.honest_fold(C, {r['pair_id']: scores[r['pair_id']] for r in C},
                                      T, {r['pair_id']: scores[r['pair_id']] for r in T}, decoder,
                                      policy_lock=lock_policy)
            curve_files[f'fold-{outer}-C'] = export_curve(OUT / profile / f'fold-{outer}-C',
                result['C_curve_and_raw_matrix'], profile + '-own-C', scope='own-C-calibration')
            fold_proofs[str(outer)] = {'selected': result['selected'], 'source_files': proof,
                                      'original_chain_sha256': digest(chain), 'frozen_decoder': decoder}
            for level in predictions:
                predictions[level].update(result['T_predictions'][level])
            original_predictions.update(old_T)
            all_scores.update({r['pair_id']: scores[r['pair_id']] for r in T})
            all_decoders.update(result['T_decoders'])
            all_T.update(r['pair_id'] for r in T)
        if all_T != set(by_id):
            raise ValueError('complete original FULL5 target membership required')
        original = metrics(gold, lambda r: original_predictions[r['pair_id']])
        if original != plan['original_FULL5_metrics'][profile]:
            raise ValueError('actual original FULL5 metrics must exactly reproduce the authenticated source anchor')
        if control_predictions is None:
            if profile != 'frozen-TV0-e6':
                raise ValueError('the original frozen control must be evaluated first for paired differences')
            control_predictions = original_predictions
        honest = {}
        for level, predicted in predictions.items():
            actual = metrics(gold, lambda r: predicted[r['pair_id']])
            directory = OUT / profile / (level + '-honest')
            directory.mkdir(parents=True, exist_ok=False)
            ci = save_intervals(gold, predicted, directory, control_predictions=control_predictions)
            honest[level] = {'metrics': actual, 'target_met_on_actual_FULL5': sweep.target_met({'metrics': actual}, level),
                'C_selected_thresholds_by_fold': {fold: proof['selected'][level]['C_selected_threshold']
                                                  for fold, proof in fold_proofs.items()},
                'conditional_bootstrap': ci}
        dev = sweep.development_profile(gold, all_scores, all_decoders)
        directory = OUT / profile / 'pooled-OOF-development'
        curve_files['pooled-OOF-development'] = export_curve(directory, dev['curves'], profile)
        for level, selected in dev['profiles'].items():
            pred = sweep.predict(gold, all_scores, all_decoders, selected['point']['threshold'])
            target = directory / level
            target.mkdir(exist_ok=False)
            selected['conditional_selected_policy_intervals_NOT_selection_corrected'] = save_intervals(
                gold, pred, target, control_predictions=control_predictions)
        write_json(OUT / profile / 'honest-T-predictions.json', predictions)
        write_json(OUT / profile / 'fold-policy-and-source-bindings.json', fold_proofs)
        profiles[profile] = {'original_frozen_policy_FULL5': original, 'honest_C_only_FULL5': honest,
            'product_development_profiles': dev['profiles'], 'curve_files': curve_files,
            'fold_policy_source_binding_sha256': sha256(OUT / profile / 'fold-policy-and-source-bindings.json'),
            'same_original5_folds_551_pairs_213_spans': True}
        write_json(OUT / profile / 'profile-result.json', profiles[profile])
        c.journal('product_profile_completed_no_fit', profile=profile,
                  profile_result_sha256=sha256(OUT / profile / 'profile-result.json'))
    report = {'schema': 'v7-next-wave-token-answer-product-sweep-result-v1', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'gold_source': gold_info, 'profiles': profiles,
        'curve_csv_json_svg_and_raw_matrices_in_native_artifacts': True,
        'token_target': sweep.TARGETS['token_level'], 'pair_existence_target': sweep.TARGETS['pair_existence'],
        'new_encoder_lexical_IDF_or_meta_fits': 0, 'model_or_generator_inference_calls': 0,
        'primary_wave6_SpanF1_verdict_unchanged': True, 'product_selection_is_explicit_separate_objective': True,
        'independent_blind_confirmation_claimed': False, 'VAL_authorized': False, 'VAL_opened': False,
        'held_opened': False, 'all_pass': True}
    write_json(OUT / 'result.json', report)
    table = result_table(report)
    (OUT / 'RESULTS.md').write_text(table)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as handle:
            handle.write(table)
    c.publish(report, 'next-wave-token-product-sweep')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guard', action='store_true')
    args = parser.parse_args()
    plan = a.read(ROOT / PLAN)
    if args.guard:
        guard(plan)
    else:
        run(plan)


if __name__ == '__main__':
    main()
