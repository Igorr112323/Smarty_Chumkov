# SPDX-License-Identifier: MIT
"""Next authorized decision-layer wave: fixed frozen policy, saved gate, no fits.

The WAVE7 verdict stays negative. Only a whole-answer gate threshold is selected
on original own-C; all frozen base threshold/decoder fields are immutable. Native
source/head journals/C/T raw counts are audited; no raw payload is opened locally.
"""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_wave7_selection_continue as parent
from tools import v7_wave7_selection as old, v7_legal_prepare as a
from tools.protocol_common import provenance, sha256, write_json, _append_access_record
from spanver.v7_inputs import digest, nested_graph, decode_gold, opaque_isolation

PLAN = 'data/v7_wave8_fixed_policy_gate_plan.json'
WORKFLOW = '.github/workflows/v7-wave8-fixed-policy-gate.yml'
TITLE = 'V7 WAVE8 fixed frozen policy plus saved gate / zero fits / VAL CLOSED'
OUT = ROOT / 'out/v7-wave8-fixed-policy-gate'
RESULT = 'v7-wave8-fixed-policy-gate-FULL5'
ARM = 'fixed-frozen-policy-plus-saved-gate__fpr_budget'
CONTROLS = ('frozen-TV0-e6', 'GBM-plus-small-fusion-FULL5', 'W7-joint-frozen-plus-gate')
PARENT_REPORT = 'docs/reports/v7-evidence/wave7-selection/fixture-continuation/selection-result.json'
ADDED = {'tools/v7_wave8_fixed_policy_gate.py', 'tests/test_v7_wave8_fixed_policy_gate.py', WORKFLOW,
         'docs/protocol/v7-wave8-fixed-policy-gate.md', PARENT_REPORT}
CONFIG = {'gate_thresholds': [None, .1, .2, .3, .4, .5, .6, .7, .8, .9],
          'C_budget': .40, 'C_equal_F1_preference': .38, 'FULL5': list(range(5)),
          'original_base_policy_may_change': False, 'new_fits_or_encoder_inference': False,
          'bootstrap': {'resamples': 20000, 'seed': 20261203, 'unit': 'whole source components', 'paired_contrasts': 3}}


def validate(plan, *, root=ROOT):
    root = Path(root); source = a.read(root / parent.PLAN); parent.validate(source, root=root)
    inherited = {**source['inherited_files_sha256'], **source['files_sha256'], parent.PLAN: sha256(root / parent.PLAN)}
    if (plan.get('schema') != 'v7-wave8-fixed-policy-gate-plan-v1' or plan.get('workflow') != WORKFLOW
            or plan.get('run_title') != TITLE or plan.get('branch') != a.BRANCH or plan.get('configuration') != CONFIG
            or plan.get('inherited_files_sha256') != inherited or set(plan.get('files_sha256', {})) != ADDED
            or plan.get('direct_user_authority_sha256') != sha256(root / parent.AUTHORITY)
            or plan.get('parent_plan_sha256') != sha256(root / parent.PLAN)
            or plan.get('parent_result_sha256') != sha256(root / PARENT_REPORT)
            or any(plan.get(k) is not False for k in ('VAL_authorized', 'held_authorized', 'new_fits_authorized'))):
        raise ValueError('exact fixed-policy-only new decision wave, all inherited sources and CLOSED data required')
    for name, expected in {**inherited, **plan['files_sha256']}.items():
        if sha256(a.regular(root / a.policy.safe_path(name))) != expected:
            raise ValueError('immutable source or new decision-wave pin differs: ' + name)
    previous = a.read(root / PARENT_REPORT); identity = plan['parent_run']
    if (identity['id'] != 49262227885 or identity['head_sha'] != '749166a9ae0a29ca1f3b2ee45af86a45306c3669'
            or identity['path'] != parent.WORKFLOW or identity['display_title'] != parent.TITLE
            or identity['head_branch'] != a.BRANCH or identity['run_attempt'] != 1 or identity['event'] != 'workflow_dispatch'
            or identity['status'] != 'completed' or identity['conclusion'] != 'success'
            or previous['complete_selection_FULL5'] is not True or previous['completed_folds'] != list(range(5))
            or previous['strictly_above_0_372_at_actual_FPR_le_0_40'] is not False
            or set(plan['parent_artifacts']) != {old.RESULT_NAME, *{old.fold_name(i) for i in range(5)}}):
        raise ValueError('actually completed negative WAVE7 required, no favorable scientific retry')
    for name, artifact in plan['parent_artifacts'].items():
        old.c.artifact_identity(artifact, run_id=identity['id'], source_sha=identity['head_sha'])
        if artifact['name'] != name: raise ValueError('exact native parent artifact names required')
    return source


def guard(plan, *, api=a.gh):
    from tools.v7_wave6_common import context
    context()
    if os.environ.get('SPANVER_WAVE8_FIXED_GATE_PLAN_SHA256') != sha256(ROOT / PLAN):
        raise ValueError('exact new decision plan binding BEFORE API/payload IO')
    validate(plan)
    run = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (run['path'] != WORKFLOW or run['display_title'] != TITLE or run['head_sha'] != os.environ['GITHUB_SHA']
            or run['head_branch'] != a.BRANCH or run['run_attempt'] != 1 or run['event'] != 'workflow_dispatch'):
        raise ValueError('one source-bound first-attempt decision-only wave required')
    history = api('actions/workflows/' + Path(WORKFLOW).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == a.BRANCH and r['display_title'] == TITLE]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('no favorable repeat of this fixed-policy hypothesis')
    previous = api('actions/runs/' + str(plan['parent_run']['id']))
    if any(previous.get(k) != v for k, v in plan['parent_run'].items()):
        raise ValueError('exact actual completed WAVE7 parent required')


def activate():
    old.PLAN = PLAN; old.OUT = OUT
    old.c.PLAN = old.saved.PLAN = PLAN; old.c.OUT = old.saved.OUT = OUT


def source_spec(plan, name):
    return {'run_id': plan['parent_run']['id'], 'head_sha': plan['parent_run']['head_sha'],
            'plan_sha256': plan['parent_plan_sha256'], 'artifact': plan['parent_artifacts'][name]}


def load_gold(plan):
    from tools.v7_train_inputs import GOLD_SOURCE, GOLD_CONTRACT, authenticate_source, _read_gold_bytes
    source = authenticate_source(); directory = OUT / 'original-TRAIN'; directory.mkdir(parents=True, exist_ok=False)
    journal = directory / 'access.jsonl'; archive = directory / 'source.zip'
    _append_access_record(journal, {'phase': 'intent_before_artifact_download', 'provenance': provenance(),
        'operation': 'authorized-WAVE8-fixed-original-decoder-saved-gate-C-only-choice-and-T-measurement-ZERO-FITS',
        'source': source, 'member': 'registry/gold-qc.json', 'VAL_or_held_to_be_opened': False})
    with archive.open('xb') as handle:
        os.chmod(archive, 0o600)
        subprocess.run(['gh', 'api', f"repos/{a.REPOSITORY}/actions/artifacts/{GOLD_SOURCE['artifact_id']}/zip"], stdout=handle, check=True, timeout=180)
    if archive.stat().st_size != GOLD_SOURCE['size_in_bytes'] or 'sha256:' + sha256(archive) != GOLD_SOURCE['artifact_digest']:
        raise ValueError('exact unchanged approved TRAIN artifact required')
    path = directory / 'gold-qc.json'
    with zipfile.ZipFile(archive) as packet:
        entries = [e for e in packet.infolist() if e.filename == 'registry/gold-qc.json']
        if len(entries) != 1 or entries[0].file_size != GOLD_CONTRACT['bytes']: raise ValueError('one original TRAIN member only')
        with packet.open(entries[0]) as incoming, path.open('xb') as outgoing:
            os.chmod(path, 0o600); outgoing.write(incoming.read(GOLD_CONTRACT['bytes'] + 1))
    archive.unlink()
    raw = _read_gold_bytes(path, journal, source_pins={**plan['inherited_files_sha256'], **plan['files_sha256']},
        reason='Direct automatic next-wave command: fixed frozen policy plus existing own-A gate, C-only decision, no fit/inference/VAL/held',
        operation='v7-WAVE8-fixed-policy-gate-decision-only')
    gold, _ = decode_gold(raw, GOLD_CONTRACT); opaque_isolation(gold, a.read(ROOT / 'data/protected_fingerprints.json'))
    return gold


def choose(rows, values, gate, original, C_ids):
    """Original C only; ten gate choices and NO base-policy recalibration."""
    import numpy as np
    from tools.v7_diagnostics import fast_counts
    from spanver import v7_selection_repair as repair
    from spanver.v7_budget_selection import select_policy
    if [r['pair_id'] for r in rows] != C_ids or len(set(C_ids)) != len(C_ids):
        raise ValueError('exact registered own-C order only, never T')
    candidates = [{'threshold': original['threshold'], 'decoder': deepcopy(original['decoder']),
                   'gate_threshold': t, 'original_policy_sha256': digest(original)} for t in CONFIG['gate_thresholds']]
    counts = np.asarray([[fast_counts(r, repair.decode(r['model_output'], values[r['pair_id']], gate[r['pair_id']], p))
                          for r in rows] for p in candidates], dtype=np.int64)
    policy = select_policy(candidates, counts.sum(axis=1), geometry='native', family='no_unit_merge', budget=.40)
    return policy, candidates, counts


def predict(rows, values, gate, policy, original):
    from spanver import v7_selection_repair as repair
    from spanver.v7_candidate_stacking import decode_policy
    if policy['threshold'] != original['threshold'] or policy['decoder'] != original['decoder']:
        raise ValueError('frozen base threshold/NMS/count/min-length policy cannot change')
    result = {}
    for r in rows:
        pid = r['pair_id']; baseline = decode_policy(r['model_output'], values[pid], original)
        predicted = repair.decode(r['model_output'], values[pid], gate[pid], policy)
        if predicted not in ([], baseline): raise ValueError('only whole-answer abstention, no candidate/coordinate edits')
        result[pid] = predicted
    return result


def gate_from_committed_parent(plan, base, path, outer, gold):
    import numpy as np
    from tools import v7_selection_fit as fitting
    from tools.v7_common_collect import audit_fold
    from spanver import v7_selection_repair as repair
    from spanver.v7_stacking import validate_exclusions
    chain = nested_graph(gold)['chains'][outer]; by_id = {r['pair_id']: r for r in gold}
    report = a.read(path / 'fold-result.json')
    old.c.provenance_check(report, run_id=plan['parent_run']['id'], source_sha=plan['parent_run']['head_sha'])
    if report['outer_fold'] != outer or not report['all_pass'] or report['plan_sha256'] != plan['parent_plan_sha256']:
        raise ValueError('actual original own-A gate parent fold required')
    spec = base['saved_mixed_emissions'][str(outer)]; source = old.saved.downloaded(spec)
    audit_fold(source, old.MIXED, outer, gold, run_id=spec['run_id'], source_sha=spec['head_sha'])
    records = a.read(source / 'raw-view-records.json')['small']; inner = [records[f'inner-{i}'] for i in range(3)]; refit = records['refit-A']
    validate_exclusions(gold, chain, inner, {k: refit[k] for k in ('fit_gold_ids', 'shared_pretrain_gold_labels_used', 'scores')})
    if refit['node'] != chain['refit_A'] or any(inner[i]['node'] != chain['inner_OOF'][i] for i in range(3)):
        raise ValueError('unchanged original excluded source graph required')
    A = [by_id[i] for i in chain['A_fit_ids']]; matrix, anchors = repair.design(A, inner)
    if a.read(path / 'A-pair-order.json') != chain['A_fit_ids'] or a.read(path / 'A-hard-positive-and-competitor-design.json') != anchors:
        raise ValueError('unchanged actual original own-A design required')
    with np.load(path / 'A-inner-matrix.npz', allow_pickle=False) as saved:
        if any(not np.array_equal(saved[k], v) for k, v in matrix.items()): raise ValueError('original own-A matrix differs')
    binding = {'plan_sha256': plan['parent_plan_sha256'], 'outer_fold': outer, 'original_graph_sha256': digest(chain),
        'A_pair_order_sha256': digest(chain['A_fit_ids']), 'A_matrix_file_sha256': sha256(path / 'A-inner-matrix.npz'),
        'A_anchor_file_sha256': sha256(path / 'A-hard-positive-and-competitor-design.json'), 'source_artifact_id': spec['artifact']['id'],
        'source_report_sha256': sha256(source / 'fold-result.json'), 'C_or_T_used_for_fit': False, 'encoder_updated': False, 'kind': 'gate'}
    fit, events = fitting.audit(path / 'gate-fit', binding=binding)
    head = a.read(path / 'gate-fit/head.json')
    _, stats = repair.standardize(repair.gate_features(matrix))
    if (fit != report['actual_new_head_fits']['gate'] or len(events) != 400
            or head['standardization'] != stats or fit['configuration_sha256'] != digest(repair.CONFIG)):
        raise ValueError('actual adopted 400-update gate and original own-A statistics required')
    CT = [by_id[i] for i in chain['refit_A']['predict_ids']]
    design = repair.prediction_design(CT, refit['scores']['encoder'], refit['native_lexical'])
    gate = {r['pair_id']: float(p) for r, p in zip(CT, repair.probabilities(design, head))}
    original = a.read(path / 'C-T-gate-probabilities.json')
    if set(gate) != set(original) or not np.allclose(list(gate.values()), [original[i] for i in gate], rtol=0, atol=1e-12):
        raise ValueError('adopted gate must reconstruct exact original C/T scores')
    return gate, head, {'outer_fold': outer, 'original_gate_updates_audited': 400,
        'head_file_sha256': fit['head_file_sha256'], 'final_tensor_sha256': fit['final_tensor_sha256'],
        'new_optimizer_updates': 0, 'all_pass': True}


def run(plan):
    import numpy as np
    from tools.v7_wave3_budget40 import measure
    from tools.v7_diagnostics import fast_counts
    from tools.bootstrap_v6 import paired_summary, holm
    base = a.read(ROOT / parent.PLAN); gold = load_gold(plan); graph = nested_graph(gold); by_id = {r['pair_id']: r for r in gold}
    previous_path = old.saved.downloaded(source_spec(plan, old.RESULT_NAME)); previous = a.read(previous_path / 'result.json')
    if previous != a.read(ROOT / PARENT_REPORT): raise ValueError('exact actually completed WAVE7 FULL5 required')
    old_predictions = a.read(previous_path / 'OOF-predictions.json')
    labels = {CONTROLS[0]: CONTROLS[0], CONTROLS[1]: CONTROLS[1], CONTROLS[2]: 'frozen-plus-clean-gate__fpr_budget'}
    predictions = {name: old_predictions[original] for name, original in labels.items()}; predictions[ARM] = {}
    target = OUT / 'FULL5'; target.mkdir(parents=True, exist_ok=False)
    folds = {}; coordinates = {}
    for outer in range(5):
        chain = graph['chains'][outer]; C, T = ([by_id[i] for i in chain[k]] for k in ('C_calibration_ids', 'outer_target_ids'))
        path = old.saved.downloaded(source_spec(plan, old.fold_name(outer)))
        gate, head, gate_audit = gate_from_committed_parent(plan, base, path, outer, gold)
        frozen = base['frozen_profiles']['frozen-TV0-e6'][str(outer)]
        values, _, lineage, baseline_T = old.saved.fold_inputs(frozen, chain, by_id)
        cal = old.saved.downloaded(frozen['policy_artifact']); original = a.read(cal / 'C-selected-policies.json')[frozen['policy_arm']]
        policy, candidates, counts = choose(C, values, gate, original, chain['C_calibration_ids'])
        predicted = predict(T, values, gate, policy, original)
        if baseline_T != {i: predictions[CONTROLS[0]][i] for i in chain['outer_target_ids']}:
            raise ValueError('same original frozen control predictions required')
        if set(predictions[ARM]) & set(predicted): raise ValueError('disjoint original T folds only')
        predictions[ARM].update(predicted)
        directory = target / 'folds' / str(outer); directory.mkdir(parents=True, exist_ok=False)
        np.savez_compressed(directory / 'C-all-gate-seven-counts.npz', counts=counts)
        for name, value in [('C-order.json', chain['C_calibration_ids']), ('C-gate-grid.json', candidates), ('C-policy.json', policy),
                ('original-frozen-policy.json', original), ('C-T-gate-probabilities.json', gate), ('adopted-gate-head.json', head),
                ('T-predictions.json', predicted), ('T-order.json', chain['outer_target_ids'])]: write_json(directory / name, value)
        # Independent saved-file audit: all ten C policies/count vectors, exact
        # C-only choice, copied actual gate parameters and original T decisions.
        saved_policy = a.read(directory / 'C-policy.json')
        check, grid, vectors = choose(C, values, gate, original, chain['C_calibration_ids'])
        with np.load(directory / 'C-all-gate-seven-counts.npz', allow_pickle=False) as packet:
            if not np.array_equal(packet['counts'], vectors): raise ValueError('saved raw C seven-count audit failed')
        if (saved_policy != check or a.read(directory / 'C-gate-grid.json') != grid
                or a.read(directory / 'C-order.json') != chain['C_calibration_ids']
                or a.read(directory / 'T-order.json') != chain['outer_target_ids']
                or a.read(directory / 'original-frozen-policy.json') != original
                or a.read(directory / 'C-T-gate-probabilities.json') != gate
                or a.read(directory / 'adopted-gate-head.json') != head
                or a.read(directory / 'T-predictions.json') != predict(T, values, gate, saved_policy, original)):
            raise ValueError('saved own-C choice/head/T decision audit failed')
        folds[str(outer)] = {'gate_audit': gate_audit, 'original_frozen_policy_sha256': digest(original),
            'C_selected_gate_threshold': policy['gate_threshold'], 'all_ten_C_policies_reconstructed': True,
            'original_base_policy_unchanged': True, 'T_prediction_whole_answer_subset_proved': True,
            'frozen_lineage': lineage, 'all_pass': True}
        coordinates.update({r['pair_id']: values[r['pair_id']]['coordinates'] for r in T})
    if any(set(p) != set(by_id) for p in predictions.values()) or len(gold) != 551 or sum(len(r['spans']) for r in gold) != 213:
        raise ValueError('complete original551/213 FULL5 required')
    specs = {name: {'source': name, 'geometry': 'native', 'objective': 'fpr_budget', 'calibration_budget': .40,
             'eligible_for_final_ensemble': name == ARM, 'selection_role': 'primary' if name == ARM else 'control_only'} for name in predictions}
    points = measure(gold, predictions, specs, target / 'metrics', bootstrap=True)
    for label, original in labels.items():
        if points[label]['metrics'] != previous['arms'][original]['metrics']: raise ValueError('adopted control raw count parity failed')
    with np.load(target / 'metrics/seven-counts.npz', allow_pickle=False) as packet: matrices = {k: packet[k] for k in packet.files}
    for name, predicted in predictions.items():
        if not np.array_equal(matrices[name], np.asarray([fast_counts(r, predicted[r['pair_id']]) for r in gold])):
            raise ValueError('all original T per-pair count vectors must reconstruct')
    if (matrices[ARM][:, 0] > matrices[CONTROLS[0]][:, 0]).any() or (matrices[ARM][:, 1] > matrices[CONTROLS[0]][:, 1]).any() or (matrices[ARM][:, 4] > matrices[CONTROLS[0]][:, 4]).any():
        raise ValueError('fixed base whole-answer gate cannot add true/false positives')
    with np.load(target / 'metrics/bootstrap-weights.npz', allow_pickle=False) as packet: draws = packet['weights']
    groups = a.read(target / 'metrics/row-order.json')['source_components']
    grouped = {k: np.asarray([v[g].sum(axis=0) for g in groups]) for k, v in matrices.items()}
    contrasts = {k: paired_summary(grouped[ARM], grouped[k], draws, family_size=3) for k in CONTROLS}
    for name, p in holm({k: v['SpanF1']['centered_bootstrap_p_two_sided'] for k, v in contrasts.items()}).items(): contrasts[name]['SpanF1']['Holm_p'] = p
    error, native_errors = old.audit.detailed_decomposition(gold, predictions[ARM], coordinates)
    passed = points[ARM]['SpanF1'] > .372 and points[ARM]['tokenFPR'] <= .40
    report = {'schema': 'v7-wave8-fixed-policy-gate-FULL5-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'configuration': CONFIG, 'complete_FULL5': True, 'OOF_pairs': 551, 'OOF_gold_spans': 213,
        'arms': points, 'paired_contrasts': contrasts, 'fold_audits': folds, 'actual_error_decomposition': error,
        'strictly_above_0_372_at_actual_FPR_le_0_40': passed, 'new_fits': 0, 'new_optimizer_updates': 0,
        'new_encoder_inference': 0, 'adopted_completed_gate_fits': 5, 'adopted_gate_updates_audited': 2000,
        'original_base_policy_fixed': True, 'actual_FPR_and_FP_nonincreasing_vs_frozen': True,
        'WAVE7_negative_verdict_not_rewritten': True, 'historical_GBM_is_unpaired_reference': previous['historical_GBM_reference_DIFFERENT_3_FOLD_NOT_PAIRED'],
        'uncertainty_conditional_NOT_selection_corrected_or_blind': True,
        'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False,
        'next_step': 'ASSEMBLE_SAVED_FIXED_POLICY_GATE_WINNER_VAL_PENDING_NEW_COMMAND' if passed else 'ACTUAL_ERROR_ANALYSIS_NO_FAVORABLE_REPEAT_OF_FINISHED_OBJECTIVES',
        'all_pass': True, 'PASS_means': 'actual completed fixed-policy decision experiment, not positive quality or VAL permission'}
    write_json(target / 'predictions.json', predictions); write_json(target / 'native-errors.json', native_errors)
    assembly_error = None; report['parameter_assembly_status'] = 'NOT_ELIGIBLE_NO_ASSEMBLY'
    if passed:
        try:
            assemble(plan, base, target); report['parameter_assembly_status'] = 'COMPLETE_SAVED_PARAMETERS_VAL_CLOSED'
        except BaseException as error:
            assembly_error = error; report['parameter_assembly_status'] = 'TECHNICAL_FAIL_QUALITY_RESULT_PRESERVED'
            (target / 'native-assembly-traceback.txt').write_text(traceback.format_exc())
            report['native_assembly_traceback_sha256'] = sha256(target / 'native-assembly-traceback.txt')
    write_json(target / 'result.json', report)
    shutil.copyfile(OUT / 'original-TRAIN/access.jsonl', target / 'native-TRAIN-access.jsonl')
    old.retain_access(target); old.c.seal(plan, target, RESULT); old.c.publish(report, 'wave8-fixed-original-policy-gate-FULL5')
    if assembly_error is not None:
        raise RuntimeError('actual complete quality result published and retained; saved-parameter assembly failed') from assembly_error
    return report


def assemble(plan, base, target):
    """Copy actual saved encoder/lexical/native-head/gate/policy; zero fitting."""
    from safetensors.torch import load_file
    from tools import v7_learning as learning
    directory = target / 'saved-parameters-VAL-CLOSED'
    for outer in range(5):
        source = old.saved.downloaded(base['saved_small_refits'][str(outer)]); fit = a.read(source / 'fit/fit.json')
        if not fit['complete_schedule'] or learning.tensor_sha(load_file(str(source / 'refit-model.safetensors'), device='cpu')) != fit['final_model_sha256']:
            raise ValueError('actual unchanged completed encoder weights required')
        dest = directory / str(outer); dest.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(source / 'refit-model.safetensors', dest / 'model.safetensors'); shutil.copytree(source / 'lexical', dest / 'lexical')
        frozen = old.saved.downloaded(base['frozen_profiles']['frozen-TV0-e6'][str(outer)]['emissions_artifact'])
        shutil.copyfile(frozen / 'stronger-native-head.json', dest / 'frozen-native-head.json')
        for old_name, new_name in [('adopted-gate-head.json', 'gate-head.json'), ('C-policy.json', 'policy.json')]:
            shutil.copyfile(target / 'folds' / str(outer) / old_name, dest / new_name)
    write_json(directory / 'VAL-CLOSED.json', {'original_measured_five_way_partition_only': True, 'new_updates': 0,
        'VAL_authorized': False, 'held_authorized': False, 'new_direct_command_required_for_VAL': True})


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--stage', choices=('guard', 'run'), required=True)
    args = parser.parse_args(); plan = a.read(ROOT / PLAN); guard(plan)
    if args.stage == 'guard': return
    activate()
    try: return run(plan)
    except BaseException as error:
        directory = OUT / 'failure'; directory.mkdir(parents=True, exist_ok=True)
        (directory / 'traceback.txt').write_text(traceback.format_exc())
        report = {'schema': 'v7-wave8-fixed-policy-stage-failure-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
            'exception_class': type(error).__name__, 'traceback_sha256': sha256(directory / 'traceback.txt'),
            'unknown_message_published': False, 'quality': None,
            'complete_quality_result_may_already_be_retained_in_FULL5_artifact': (OUT / 'FULL5/result.json').is_file(),
            'all_pass': False, 'VAL_opened': False, 'held_opened': False}
        write_json(directory / 'context.json', report); old.c.publish(report, 'wave8-fixed-policy-failure')
        raise SystemExit('Decision-only wave failed; native exact context retained, no scientific replay.') from None


if __name__ == '__main__': main()
