# SPDX-License-Identifier: MIT
"""Automatic next-wave saved-prediction audit after the closed ONE final wave6.

The final-run successor was skipped by Actions' transitive success() default.
This separately registered successor has no upstream job dependencies, and no
fit, inference, source-intake or threshold-search entry. Executed registrations,
readers, evaluators and both completed scientific runs stay byte-for-byte.
"""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_legal_prepare as a, v7_next_common_wave as c
from tools import v7_wave6_finish as finish, v7_parallel_product_sweep as product
from tools import v7_next_product_sweep as saved, v7_wave6_finish_successor as error_audit
from tools.protocol_common import provenance, sha256, write_json, _append_access_record
from tools.auto_v6_evidence import no_plaintext
from spanver.v7_inputs import decode_gold, digest, nested_graph, opaque_isolation, valid_sha
from spanver.evaluate import iou, match_spans, metrics

PLAN = 'data/v7_wave7_error_navigation_plan.json'
WORKFLOW = '.github/workflows/v7-wave7-error-navigation.yml'
TITLE = 'V7 wave7 automatic saved-prediction error navigation / no replay or VAL'
REGISTRATION = 'v7-wave7-error-navigation-after-terminal-001'
AUTHORITY = finish.AUTHORITY
OUT = ROOT / 'out/v7-wave7-error-navigation'
ARTIFACT = 'v7-wave7-actual-error-navigation'
FINAL_RUN = 49178696806
FINAL_HEAD = '70788cc03fb6556db094b442e959bd3d15f09982'
FINAL_COLLECTOR = 151288052762
SKIPPED_SUCCESSOR = 151288842125
CLOSED_REPORT = 'docs/reports/v7-evidence/learning-wave6-final/terminal-verdict.json'
AUTH_REPORT = 'docs/reports/v7-evidence/learning-wave6-final/terminal-authentication.json'
DISALLOWED = ('new_fits_authorized', 'new_model_inference_authorized', 'new_threshold_search_authorized',
              'source_reintake_authorized', 'VAL_authorized', 'held_authorized', 'completed_science_replay_authorized')
FP_CLASSES = ('FP_gold_clean_answer', 'FP_duplicate_of_already_matched_gold',
              'FP_boundary_overlap_below_IoU_0_5', 'FP_no_overlap_with_any_gold')


def inherited_inventory(final_plan, product_plan):
    pins = {}
    for inventory in (final_plan['files_sha256'], product_plan['frozen_source_files_sha256'],
                      product_plan['original_product_files_sha256'], product_plan['files_sha256']):
        for name, h in inventory.items():
            if name in pins and pins[name] != h:
                raise ValueError('contradictory executed inventories cannot be repinned')
            pins[name] = h
    return pins


def validate(plan, *, root=ROOT):
    root = Path(root)
    final_plan, product_plan = a.read(root / finish.PLAN), a.read(root / product.PLAN)
    finish.validate_registration(final_plan, root=root); product.validate(product_plan, root=root)
    authority = a.read(root / AUTHORITY)
    if (plan.get('schema') != 'v7-wave7-saved-error-navigation-plan-v1' or plan.get('registration') != REGISTRATION
            or plan.get('execution_sealed') is not True or plan.get('workflow') != WORKFLOW
            or plan.get('run_title') != TITLE or plan.get('branch') != a.BRANCH
            or plan.get('authority_sha256') != sha256(root / AUTHORITY)
            or authority['successor_without_renewed_consultations'] is not True
            or authority['FULL5_wave6_administrative_closure_with_explicit_failed_branches_authorized'] is not True
            or any(plan.get(k) is not False for k in DISALLOWED)
            or plan.get('original_FULL5_only') is not True or plan.get('complete_expected_population') != [551, 213]
            or plan.get('new_dispatch_is_wave6_science') is not False):
        raise ValueError('exact already-authorized read-only successor scope required')
    if plan['immutable_plans_sha256'] != {finish.PLAN: sha256(root / finish.PLAN), product.PLAN: sha256(root / product.PLAN)}:
        raise ValueError('both actually executed registrations must remain unchanged')
    inherited = inherited_inventory(final_plan, product_plan)
    if plan['inherited_files_sha256'] != inherited:
        raise ValueError('complete executed numerical, reader and verification inventories required')
    required = {WORKFLOW, 'tools/v7_wave7_error_navigation.py', 'tests/test_v7_wave7_error_navigation.py',
                'docs/protocol/v7-wave7-error-navigation.md', CLOSED_REPORT, AUTH_REPORT,
                'docs/reports/v7-evidence/learning-wave6-final/actual-self-input-QC.json'}
    if not required <= set(plan['files_sha256']):
        raise ValueError('complete successor code/test/workflow and terminal evidence pins required')
    for name, h in {**inherited, **plan['files_sha256']}.items():
        if not valid_sha(h) or sha256(a.regular(root / a.policy.safe_path(name))) != h:
            raise ValueError('an executed or new read-only source pin differs: ' + name)
    native = a.read(root / AUTH_REPORT)
    bound = native['run']
    if (bound['id'] != FINAL_RUN or bound['head_sha'] != FINAL_HEAD or bound['status'] != 'completed'
            or bound['run_attempt'] != 1 or bound['event'] != 'workflow_dispatch' or bound['path'] != finish.WORKFLOW
            or bound['display_title'] != finish.TITLE or bound['head_branch'] != a.BRANCH
            or plan['predecessor_run_id'] != FINAL_RUN or plan['predecessor_head_sha'] != FINAL_HEAD):
        raise ValueError('actual closed final run identity required, not another wave6 dispatch')
    expected = next(x for x in native['artifacts'] if x['name'] == finish.TERMINAL_NAME)
    spec = plan['actual_terminal_artifact']
    if spec != {'run_id': FINAL_RUN, 'head_sha': FINAL_HEAD, 'plan_sha256': sha256(root / finish.PLAN), 'artifact': expected}:
        raise ValueError('same original final terminal handoff required')
    diagnosis = next(x for x in native['artifacts'] if x['name'] == 'v7-finish-legal-alternative-transport-evidence')
    if plan['native_legal_transport_observation'] != {'run_id': FINAL_RUN, 'head_sha': FINAL_HEAD, 'artifact': diagnosis}:
        raise ValueError('only saved small diagnostic artifact, never source reintake, authorized')
    closed = a.read(root / CLOSED_REPORT)
    check_terminal(closed, root=root)
    return final_plan, product_plan, closed


def check_terminal(closed, *, root=ROOT):
    c.provenance_check(closed, run_id=FINAL_RUN, source_sha=FINAL_HEAD)
    if (closed.get('schema') != 'v7-wave6-final-truthful-terminal-verdict-v1'
            or closed.get('wave6_closed') is not True or closed.get('all_pass') is not True
            or closed.get('strictly_above_0_372') is not False
            or closed.get('plan_sha256') != sha256(Path(root) / finish.PLAN)
            or any(closed.get(k) is not False for k in ('VAL_authorized', 'VAL_opened', 'held_authorized', 'held_opened'))):
        raise ValueError('closed actual no-winner verdict with no VAL authority required')
    return closed


def guard(plan, *, root=ROOT, api=a.gh):
    # Context first: even metadata API access is forbidden outside authorized CI.
    from tools.v7_wave6_common import context
    context()
    if os.environ.get('SPANVER_WAVE7_AUDIT_PLAN_SHA256') != sha256(Path(root) / PLAN):
        raise ValueError('actual committed next-wave audit plan binding required')
    validate(plan, root=root)
    current = api('actions/runs/' + os.environ['GITHUB_RUN_ID'])
    if (current['path'] != WORKFLOW or current['display_title'] != TITLE or current['head_sha'] != os.environ['GITHUB_SHA']
            or current['head_branch'] != a.BRANCH or current['event'] != 'workflow_dispatch' or current['run_attempt'] != 1):
        raise ValueError('one exact first-attempt successor workflow required')
    history = api('actions/workflows/' + Path(WORKFLOW).name + '/runs?event=workflow_dispatch&per_page=100')
    own = [r for r in history['workflow_runs'] if r['head_branch'] == a.BRANCH and r['display_title'] == TITLE]
    if history['total_count'] > 100 or len(own) != 1 or str(own[0]['id']) != os.environ['GITHUB_RUN_ID']:
        raise ValueError('one saved-prediction audit, no favorable metric reruns')
    old = api('actions/runs/' + str(FINAL_RUN))
    if (old['head_sha'] != FINAL_HEAD or old['status'] != 'completed' or old['run_attempt'] != 1
            or old['path'] != finish.WORKFLOW or old['display_title'] != finish.TITLE or old['head_branch'] != a.BRANCH):
        raise ValueError('exact completed final run required; branch failures are not overwritten')
    for job_id, conclusion in ((FINAL_COLLECTOR, 'success'), (SKIPPED_SUCCESSOR, 'skipped')):
        job = api('actions/jobs/' + str(job_id))
        if (job['id'] != job_id or job['run_id'] != FINAL_RUN or job['head_sha'] != FINAL_HEAD
                or job['status'] != 'completed' or job['conclusion'] != conclusion):
            raise ValueError('actual successful collector and skipped, never completed, successor required')


def load_gold(plan):
    from tools.v7_train_inputs import GOLD_SOURCE, GOLD_CONTRACT, authenticate_source, _read_gold_bytes
    source = authenticate_source()
    directory = OUT / 'inputs-gold'; directory.mkdir(parents=True, exist_ok=False)
    journal = directory / 'gold-access.jsonl'
    _append_access_record(journal, {'phase': 'artifact_intent_before_download', 'provenance': provenance(),
        'operation': 'automatic-next-wave-saved-prediction-error-audit-no-fit-no-threshold-search',
        'source': source, 'member': 'registry/gold-qc.json', 'other_TRAIN_members_to_be_parsed': False,
        'VAL_or_held_to_be_opened': False, 'new_model_inference_or_fit': False, 'plan_sha256': sha256(ROOT / PLAN)})
    archive = directory / 'approved-TRAIN.zip'
    with archive.open('xb') as handle:
        os.chmod(archive, 0o600)
        subprocess.run(['gh', 'api', f"repos/{a.REPOSITORY}/actions/artifacts/{GOLD_SOURCE['artifact_id']}/zip"],
                       stdout=handle, check=True, timeout=180)
    if archive.stat().st_size != GOLD_SOURCE['size_in_bytes'] or 'sha256:' + sha256(archive) != GOLD_SOURCE['artifact_digest']:
        raise ValueError('exact original TRAIN ZIP bytes required before parsing')
    target = directory / 'gold-qc.json'
    with zipfile.ZipFile(archive) as packet:
        entries = [item for item in packet.infolist() if item.filename == 'registry/gold-qc.json']
        if len(entries) != 1 or entries[0].file_size != GOLD_CONTRACT['bytes']:
            raise ValueError('one exact original TRAIN member only')
        with packet.open(entries[0]) as incoming, target.open('xb') as outgoing:
            os.chmod(target, 0o600); outgoing.write(incoming.read(GOLD_CONTRACT['bytes']+1))
    archive.unlink()
    raw = _read_gold_bytes(target, journal, source_pins={**plan['inherited_files_sha256'], **plan['files_sha256']},
        reason='User-authorized automatic next wave after actual final verdict; saved-prediction error analysis of TRAIN only; no fit/inference or VAL',
        operation='v7-TRAIN551-automatic-next-wave-error-audit-no-fit')
    rows, qc = decode_gold(raw, GOLD_CONTRACT)
    isolation = opaque_isolation(rows, a.read(ROOT / 'data/protected_fingerprints.json'))
    return rows, {'source': source, 'contract': GOLD_CONTRACT, 'isolation': isolation,
                  'QC': {k: v for k, v in qc.items() if k not in {'examples', 'repeated_pair_ids'}}}


def bucket(value):
    if value == 0: return 'IoU_0'
    if value < .25: return 'IoU_gt0_lt0_25'
    if value < .50: return 'IoU_ge0_25_lt0_50'
    if value < .75: return 'IoU_ge0_50_lt0_75'
    if value < 1: return 'IoU_ge0_75_lt1'
    return 'IoU_1'


def detailed_decomposition(rows, predictions, coordinates):
    if len({r['pair_id'] for r in rows}) != len(rows):
        raise ValueError('unique full original target membership required')
    report, journal = error_audit.decomposition(rows, predictions, coordinates)
    counts, fp_counts, matched_hist, fn_hist = report['counts'], Counter(), Counter(), Counter()
    for record in journal: fn_hist[bucket(record['best_native_candidate_IoU'])] += 1
    for row in rows:
        pid, gold, pred = row['pair_id'], row['spans'], predictions[row['pair_id']]
        previous_tp, previous_used = 0, set()
        for index, span in enumerate(pred):
            tp, used, _ = match_spans(pred[:index+1], gold)  # Actual frozen matcher, not a replacement.
            if tp > previous_tp:
                new = used-previous_used
                if len(new) != 1: raise ValueError('one deterministic frozen match per prediction required')
                truth = gold[next(iter(new))]
                matched_hist[bucket(iou(span['start'], span['end'], truth['start'], truth['end']))] += 1
            else:
                best = max((iou(span['start'], span['end'], g['start'], g['end']) for g in gold), default=0.)
                cls = (FP_CLASSES[0] if not gold else FP_CLASSES[1] if best >= .5
                       else FP_CLASSES[2] if best > 0 else FP_CLASSES[3])
                fp_counts[cls] += 1
                journal.append({'input_id': pid, 'predicted_index': index, 'category': cls,
                                'best_gold_IoU': best, 'predicted_span': span})
            previous_tp, previous_used = tp, used
    for key in FP_CLASSES: fp_counts.setdefault(key, 0)
    if sum(fp_counts.values()) != counts['FP'] or sum(matched_hist.values()) != counts['TP'] or sum(fn_hist.values()) != counts['FN']:
        raise ValueError('error classes must exhaust the exact frozen TP/FP/FN')
    report.update(FP_classes=dict(fp_counts), matched_prediction_IoU_histogram=dict(matched_hist),
                  unmatched_gold_best_native_candidate_IoU_histogram=dict(fn_hist))
    no_plaintext(report)
    return report, journal


def best_primary_points(original_metrics):
    candidates = [{'profile': key, 'SpanF1': m['span_level']['f1'], 'tokenFPR': m['token_level']['fpr'],
                   'span_TP_FP_FN': [m['span_level'][k] for k in ('tp', 'fp', 'fn')]}
                  for key, m in original_metrics.items() if m['token_level']['fpr'] <= .40]
    best = max(candidates, key=lambda x: (x['SpanF1'], -x['tokenFPR'], x['profile']), default=None)
    return best, candidates


def native_legal_observation(plan):
    path = saved.downloaded(plan['native_legal_transport_observation'])
    files = list(path.rglob('alternative-reader-observation.json'))
    if len(files) != 1: raise ValueError('one native pre-parse original-volume observation required')
    report = a.read(files[0])
    if (report['schema'] != 'v7-legal-alternative-format-observation-before-parse-v1'
            or any(report[k] is not False for k in ('XML_parsed', 'source_bytes_mutated', 'CLI_7z_called'))
            or len(report['observed_original_volume_sha256']) != 5):
        raise ValueError('actual five-volume Python-reader preparse observation required')
    return {'original_observation_file_sha256': sha256(files[0]),
            'first_six_archive_bytes_hex': report['first_six_archive_bytes_hex'],
            'observed_original_volume_sha256': report['observed_original_volume_sha256'],
            'XML_parsed': False, 'source_bytes_mutated': False, 'CLI_7z_called': False,
            'exact_violated_shared_guard': '1<=XML_bytes<=33554432 AND preceding_XML_count<400000',
            'which_disjunct_failed_not_recorded_in_native_observation': True,
            'new_source_intake_extraction_or_retry': False,
            'same_content_output_SHA_not_reached': True, 'observed_volume_SHA_is_NOT_upstream_authentication': True}


def run(plan):
    _, product_plan, expected_terminal = validate(plan)
    saved.PLAN = c.PLAN = PLAN
    saved.OUT = c.OUT = OUT
    native_path = saved.downloaded(plan['actual_terminal_artifact'])
    terminal = check_terminal(a.read(native_path / 'VERDICT.json'))
    if terminal != expected_terminal: raise ValueError('native final terminal report and published aggregate must be structurally identical')
    gold, gold_receipt = load_gold(plan)
    graph, by_id = nested_graph(gold), {r['pair_id']: r for r in gold}
    directory = OUT / 'actual-error-navigation'; directory.mkdir(parents=True, exist_ok=False)
    summaries, lineage = {}, []
    for profile in product_plan['profile_order']:
        merged_predictions, merged_coordinates, fold_lineage = {}, {}, []
        for outer in range(5):
            chain, spec = graph['chains'][outer], product_plan['profiles'][profile][str(outer)]
            scores, _, proof, predictions = saved.fold_inputs(spec, chain, by_id)
            ids = chain['outer_target_ids']
            if set(merged_predictions) & set(ids): raise ValueError('no duplicate target row across original folds')
            merged_predictions.update(predictions)
            merged_coordinates.update({pid: scores[pid]['coordinates'] for pid in ids})
            fold_lineage.append({'outer': outer, 'saved_original_policy_arm': spec['policy_arm'], **proof})
        actual_metrics = metrics(gold, lambda r: merged_predictions[r['pair_id']])
        if actual_metrics != product_plan['original_FULL5_metrics'][profile]:
            raise ValueError('all original FULL5 metrics and denominators must reconstruct exactly before interpretation')
        report, journal = detailed_decomposition(gold, merged_predictions, merged_coordinates)
        if (report['counts']['pairs'] != 551 or report['counts']['gold_spans'] != 213
                or [report['counts'][k] for k in ('TP', 'FP', 'FN')] != [actual_metrics['span_level'][k] for k in ('tp', 'fp', 'fn')]):
            raise ValueError('complete 551/213 and frozen TP/FP/FN required, not partial analysis')
        summaries[profile] = {**report, 'SpanF1': actual_metrics['span_level']['f1'],
                              'actual_tokenFPR': actual_metrics['token_level']['fpr'], 'complete_folds': list(range(5))}
        c.write_jsonl(directory / (profile+'-native-only-error-journal.jsonl'), journal)
        lineage.append({'profile': profile, 'folds': fold_lineage})
    best, primary = best_primary_points(product_plan['original_FULL5_metrics'])
    if best is None or best['SpanF1'] > .372: raise ValueError('this actual no-winner successor is not an assembly or VAL route')
    decision = error_audit.choose_levers(summaries[best['profile']]['counts'])
    report = {'schema': 'v7-wave7-actual-error-navigation-and-next-levers-v2', 'provenance': provenance(),
        'plan_sha256': sha256(ROOT / PLAN), 'actual_wave6_one_line_verdict': terminal['one_line_verdict'],
        'terminal_best_field_scope': 'new wave6 treatment/mixed arms only; frozen controls are a separate field in unchanged native verdict',
        'best_new_wave6_arm': terminal['best_eligible_arm'],
        'best_same_partition_primary_FULL5_including_frozen_controls': best,
        'all_four_original_primary_points': primary, 'historical_3fold_GBM_is_not_paired_or_part_of_this_ranking': True,
        'complete_original_FULL5_error_decomposition': summaries, 'source_lineage': lineage,
        'next_lever_decision': decision, 'actual_native_legal_reader_observation': native_legal_observation(plan),
        'gold_source_and_isolation': gold_receipt, 'original_frozen_matcher_and_reader_bytes_unchanged': True,
        'successor_without_renewed_consultation': True,
        'skipped_final_successor_job_id': SKIPPED_SUCCESSOR,
        'separate_successor_dispatch_is_NOT_a_second_final_wave6_run': True,
        'actual_stage': 'SAVED_PREDICTION_ERROR_AUDIT_COMPLETE',
        'new_model_fit_executed': False, 'new_model_fit_implementation_and_sealing_still_required': True,
        'new_encoder_teacher_lexical_IDF_or_meta_fits': 0, 'new_model_or_generator_inference_calls': 0,
        'new_curve_or_threshold_search': False, 'new_source_intake_or_QC_retry': False,
        'observed_TRAIN_development_analysis_NOT_blind_evidence': True,
        'causal_data_bottleneck_or_human_ceiling_claimed': False, 'proven_annotation_ceiling': None,
        'new_human_annotations_or_review_performed': False,
        'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False, 'all_pass': True}
    no_plaintext(report); write_json(directory / 'result.json', report)
    write_json(directory / 'NEXT-LEVER-PLAN.json', {**decision, 'actual_error_report_sha256': sha256(directory / 'result.json'),
        'execution_sealed': False, 'future_fitting_requires_implementation_and_sealing_NOT_renewed_consent': True,
        'completed_fits_to_replay': 0, 'VAL_authorized': False, 'held_authorized': False})
    c.seal(plan, directory, ARTIFACT); c.publish(report, 'wave7-actual-error-navigation')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--guard', action='store_true')
    args = parser.parse_args(); plan = a.read(ROOT / PLAN)
    guard(plan)
    if not args.guard: run(plan)


if __name__ == '__main__': main()
