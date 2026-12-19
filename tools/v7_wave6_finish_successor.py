# SPDX-License-Identifier: MIT
"""Automatic verdict successor: actual assembly or saved-prediction error audit.

No VAL/held entry, no consent prompt. A negative tested configuration does not
prove a data bottleneck or human ceiling. The next-lever decision is explicitly
a TRAIN-development hypothesis; future fitting keeps original own-A/C/T gates.
"""
from collections import Counter
import os
from pathlib import Path
import shutil

from tools import v7_next_common_wave as c, v7_legal_prepare as a
from tools.protocol_common import provenance, sha256, write_json
from spanver.v7_inputs import digest, nested_graph
from spanver.evaluate import iou, match_spans


def decomposition(rows, predictions, coordinates):
    if (not rows or any(r.get('split') != 'train' for r in rows)
            or set(predictions) != {r['pair_id'] for r in rows} or set(coordinates) != set(predictions)):
        raise ValueError('complete unique original TRAIN own-T predictions and native candidates required')
    counts, missed_types, journal = Counter(), Counter(), []
    for row in rows:
        pid = row['pair_id']; gold, predicted = row['spans'], predictions[pid]
        tp, used, _ = match_spans(predicted, gold)
        counts.update(TP=tp, FP=len(predicted)-tp, FN=len(gold)-tp, gold_spans=len(gold), pairs=1)
        if not gold: counts['FP_spans_on_gold_clean_answers'] += len(predicted)
        for index, span in enumerate(gold):
            if index in used: continue
            best = max((iou(a, b, span['start'], span['end']) for a, b in coordinates[pid]), default=0.)
            category = 'FN_no_native_candidate_reaches_IoU_0_5' if best < .5 else 'FN_candidate_representable_but_not_matched'
            counts[category] += 1; missed_types[span['type']] += 1
            journal.append({'input_id': pid, 'gold_index': index, 'category': category,
                            'best_native_candidate_IoU': best, 'gold_span': span})
    for key in ('FN_no_native_candidate_reaches_IoU_0_5', 'FN_candidate_representable_but_not_matched', 'FP_spans_on_gold_clean_answers'):
        counts.setdefault(key, 0)
    if counts['FN'] != counts['FN_no_native_candidate_reaches_IoU_0_5']+counts['FN_candidate_representable_but_not_matched']:
        raise ValueError('every frozen-matcher FN must have an explicit error class')
    return {'counts': dict(counts), 'missed_gold_type_counts': dict(missed_types),
            'classification_uses_saved_native_coordinates_and_frozen_IoU_matching': True,
            'causal_data_bottleneck_or_human_ceiling_claimed': False}, journal


def choose_levers(counts):
    geometry, represented = counts['FN_no_native_candidate_reaches_IoU_0_5'], counts['FN_candidate_representable_but_not_matched']
    if geometry >= represented and geometry:
        first = 'OWN_A_CANDIDATE_BOUNDARY_LATTICE_AFTER_MEASURED_REPRESENTABILITY_AUDIT'
        reason = 'more unmatched gold lacks any original candidate at IoU>=.5 than has a representable candidate'
    else:
        first = 'OWN_A_LOCALIZATION_AND_HARD_NEGATIVE_HEAD_OBJECTIVE_ON_SAVED_EXCLUDED_FEATURES'
        reason = 'most observed unmatched gold is candidate-representable; examine A-only ranking/localization rather than replaying finished encoders'
    levers = [first]
    if counts['FP_spans_on_gold_clean_answers']:
        levers.append('OWN_A_CLEAN_ANSWER_GATE_FROM_INNER_CROSSFITTED_FEATURES')
    return {'prioritized_new_levers': levers, 'observed_basis_NOT_causal_proof': reason,
        'same_tested_encoder_fusion_or_favorable_seed_replay': False,
        'source_of_lever_choice': 'explicit TRAIN-development error analysis, NOT new blind evidence',
        'future_threshold_and_model_selection_only_on_own_A_C': True,
        'future_new_fits_require_complete_source_bound_execution_registration_NOT_renewed_user_consent': True}


def terminal(plan):
    from tools.v7_wave6_finish import TERMINAL_NAME
    path = c.current_artifact(plan, TERMINAL_NAME, c.OUT / 'terminal-input')
    report = a.read(path / 'VERDICT.json'); c.provenance_check(report)
    if (report['wave6_closed'] is not True or report['plan_sha256'] != sha256(c.ROOT / c.PLAN)
            or report['VAL_authorized'] is not False or report['held_authorized'] is not False):
        raise ValueError('actual same-run closed wave6 verdict with no VAL permission required')
    return path, report


def error_navigation(plan):
    from tools import v7_learning as l
    from tools.v7_common_collect import audit_fold
    _, closed = terminal(plan)
    if closed['strictly_above_0_372']: raise ValueError('winner goes to assembly, not an alternative negative successor')
    gold, _ = l.load_gold(c.OUT / 'inputs-gold'); graph = nested_graph(gold); by_id = {r['pair_id']: r for r in gold}
    directory = c.OUT / 'wave7-error-navigation'; directory.mkdir(parents=True, exist_ok=False)
    summaries, lineage = {}, []
    for summary in closed['accepted_FULL5_summaries']:
        lane = summary['lane']; totals, missed_types, raw_rows = Counter(), Counter(), []
        for outer in range(5):
            saved = plan['mixed_sources'].get(f'{lane}/{outer}', {})
            source = plan['external_artifacts'][saved['source']] if saved else None
            path = (c.external(plan, saved['source'], c.OUT / 'successor-fold') if source else
                    c.current_artifact(plan, c.meta_name(lane, outer), c.OUT / 'successor-fold'))
            fold, predictions, descriptions, _ = audit_fold(path, lane, outer, gold,
                run_id=source['run_id'] if source else None, source_sha=source['head_sha'] if source else None)
            primary = [k for k, spec in descriptions.items() if spec['objective'] == 'fpr_budget' and spec['calibration_budget'] == .40]
            if len(primary) != 1: raise ValueError('one original primary C40 arm per audited source only')
            primary = primary[0]; ids = graph['chains'][outer]['outer_target_ids']
            emissions = a.read(path / 'C-T-emissions.json')[descriptions[primary]['source']]
            result, detail = decomposition([by_id[pid] for pid in ids], predictions[primary], {pid: emissions[pid]['coordinates'] for pid in ids})
            totals.update(result['counts']); missed_types.update(result['missed_gold_type_counts']); raw_rows.extend(detail)
            lineage.append({'lane': lane, 'outer': outer, 'fold_report_sha256': sha256(path / 'fold-result.json'),
                            'native_emissions_sha256': sha256(path / 'C-T-emissions.json'), 'primary_arm': primary})
            shutil.rmtree(path)
        if totals['pairs'] != 551 or totals['gold_spans'] != 213: raise ValueError('next-lever audit retains all original FULL5 gold')
        point = summary['arms'][primary]['metrics']['span_level']
        if [totals[k] for k in ('TP', 'FP', 'FN')] != [point[k] for k in ('tp', 'fp', 'fn')]:
            raise ValueError('error-navigation counts must reproduce the actual frozen FULL5 matcher')
        summaries[lane] = {'counts': dict(totals), 'missed_gold_type_counts': dict(missed_types)}
        c.write_jsonl(directory / (lane+'-native-only-error-journal.jsonl'), raw_rows)
    best = closed['best_eligible_arm']
    if best is None or best['lane'] not in summaries: raise ValueError('an actual eligible accepted FULL5 source is required for lever analysis')
    decision = choose_levers(summaries[best['lane']]['counts'])
    report = {'schema': 'v7-wave7-actual-error-navigation-and-next-levers-v1', 'provenance': provenance(),
        'actual_wave6_one_line_verdict': closed['one_line_verdict'], 'analysis_source_arm': best,
        'complete_original_FULL5_error_decomposition': summaries, 'source_lineage': lineage, 'next_lever_decision': decision,
        'next_wave_started_without_consultation': True, 'actual_stage': 'SAVED_PREDICTION_ERROR_AUDIT_COMPLETE',
        'new_model_fit_executed': False, 'new_model_fit_implementation_and_sealing_still_required': True,
        'new_encoder_teacher_lexical_IDF_or_meta_fits': 0, 'model_inference_calls': 0,
        'new_human_annotations_or_review_performed': False, 'proven_annotation_ceiling': None,
        'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'result.json', report)
    write_json(directory / 'NEXT-LEVER-PLAN.json', {**decision, 'actual_error_report_sha256': sha256(directory / 'result.json'),
        'execution_sealed': False, 'future_training_ALREADY_user_authorized_but_NOT_yet_executed': True,
        'VAL_authorized': False, 'held_authorized': False})
    c.seal(plan, directory, 'v7-finish-automatic-next-error-analysis')
    c.publish(report, 'finish-automatic-next-error-analysis')
    return report


def freeze_winner(plan, closed, directory):
    best = closed['best_eligible_arm']; lane = best['lane']
    if (best['SpanF1'] <= .372 or best['tokenFPR'] > .40 or lane not in ('legal', 'self_training')
            or closed['branches'][lane]['status'] != 'COMPLETE_FULL5'):
        raise ValueError('new complete eligible treatment/student winner required before assembly')
    folds = {}
    for outer in range(5):
        name = c.meta_name(lane, outer)
        path = c.current_artifact(plan, name, c.OUT / f'freeze-meta-{outer}')
        report = a.read(path / 'fold-result.json'); c.provenance_check(report)
        policy = a.read(path / 'C-selected-policies.json')[best['arm']]
        folds[str(outer)] = {'meta_artifact': c.artifacts(os.environ['GITHUB_RUN_ID'])[name],
            'meta_head_sha256': sha256(path / 'head.json'), 'policy': policy, 'fold_report_sha256': sha256(path / 'fold-result.json')}
    write_json(Path(directory) / 'BEST-CONFIGURATION-VAL-PENDING.json', {
        'schema': 'v7-wave6-independent-complete-winner-freeze-v1', 'provenance': provenance(), 'winner': best, 'folds': folds,
        'original_five_own_T_allocation_measured_NOT_arbitrary_production_route': True,
        'new_fits_or_full551_refit': 0, 'VAL_authorized': False, 'held_authorized': False,
        'new_direct_user_command_required_for_VAL': True})


def assemble(plan, outer):
    from safetensors.torch import load_file
    from spanver.exact_forests import compile_forest
    from tools import v7_wave5 as w, v7_learning as l
    from tools.v7_common_collect import completed_fit
    path, closed = terminal(plan)
    if not closed['strictly_above_0_372']: raise ValueError('no assembly without a complete eligible primary winner')
    freeze = a.read(path / 'BEST-CONFIGURATION-VAL-PENDING.json'); c.provenance_check(freeze)
    best, spec = freeze['winner'], freeze['folds'][str(outer)]
    if best != closed['best_eligible_arm']: raise ValueError('same frozen complete winner only')
    lane = best['lane']; meta = c.current_artifact(plan, c.meta_name(lane, outer), c.OUT / 'assembly-meta')
    if sha256(meta / 'head.json') != spec['meta_head_sha256']: raise ValueError('same actually fitted meta head required')
    head = a.read(meta / 'head.json'); compile_forest(head['forest'])
    saved = completed_fit(plan, lane, outer, 'refit-A', c.OUT / 'assembly-refit')
    fitted = a.read(saved / 'fit/fit.json')
    if not fitted['complete_schedule']: raise ValueError('complete saved refit, never retraining, required')
    model, tokenizer, upstream = w.provision('small')
    model.load_state_dict(load_file(str(saved / 'refit-model.safetensors'), device='cpu'), strict=True)
    if l.tensor_sha(model.state_dict()) != fitted['final_model_sha256']: raise ValueError('actual saved refit tensor state differs')
    lexical = c.external(plan, f'small/{outer}/refit-A', c.OUT / 'assembly-lexical')
    compile_forest(a.read(lexical / 'lexical/model.json'))
    if not isinstance(a.read(lexical / 'lexical/idf.json'), dict): raise ValueError('original own-A IDF required')
    directory = c.OUT / f'assembled-winner-{outer}'; directory.mkdir(parents=True, exist_ok=False)
    for source, name in [(meta/'head.json', 'meta-head.json'), (saved/'refit-model.safetensors', 'refit-model.safetensors'),
            (lexical/'lexical/model.json', 'lexical/model.json'), (lexical/'lexical/idf.json', 'lexical/idf.json')]:
        target = directory / name; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, target)
    write_json(directory / 'policy.json', spec['policy']); write_json(directory / 'immutable-upstream.json', upstream)
    for name in ('config.json', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json'):
        target = directory / 'tokenizer' / name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(c.OUT / 'upstream-small' / name, target)
    report = {'schema': 'v7-wave6-actual-complete-winner-assembly-VAL-CLOSED-v1', 'provenance': provenance(),
        'outer': outer, 'winner': best, 'fold_meta_artifact_id': spec['meta_artifact']['id'],
        'model_state_sha256': fitted['final_model_sha256'], 'all_saved_parameters_loaded_strictly': True,
        'fitted_parts_actually_bundled': True, 'new_encoder_lexical_IDF_meta_or_teacher_fits': 0,
        'production_route_or_new_population_performance_NOT_measured': True,
        'files': {f.relative_to(directory).as_posix(): {'sha256': sha256(f), 'bytes': f.stat().st_size} for f in directory.rglob('*') if f.is_file()},
        'human_legal_review_completed': False, 'warnings': [c.WARNING, 'PSEUDO_LABELS_NOT_HUMAN_GOLD' if lane == 'self_training' else c.WARNING],
        'VAL_authorized': False, 'VAL_opened': False, 'held_authorized': False, 'held_opened': False, 'all_pass': True}
    write_json(directory / 'assembled-configuration.json', report)
    c.seal(plan, directory, f'v7-finish-assembled-winner-{outer}')
    c.publish({k: v for k, v in report.items() if k != 'files'}, f'finish-assembled-winner-{outer}')
    return report
