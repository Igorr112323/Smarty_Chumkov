# SPDX-License-Identifier: MIT
"""Raw-bound common collector. Frozen journal/decoder/evaluation code is reused.

No training, dataset repair, favorable threshold fallback, VAL or held entry.
All source texts, matrices, row predictions and review keys stay in CI artifacts.
"""
from copy import deepcopy
import os
from pathlib import Path
import shutil

from tools import v7_next_common_wave as c, v7_legal_prepare as a
from tools import v7_wave5_finish as raw, v7_learning as l
from tools.protocol_common import provenance, sha256, write_json
from spanver import v7_common_schedule as slots, v7_common_meta as meta
from spanver import v7_candidate_stacking as native, v7_system_fusion as fusion
from spanver.v7_inputs import digest, nested_graph, valid_sha
from spanver.v7_budget_selection import bounded_candidates, winner_key, select_policy

HISTORY_FILES = ('fit.json', 'fit-journal.jsonl', 'membership.json', 'consumed-ids.json', 'actual-LR-trace.json', 'checkpoint/manifest.json')


def inherit_history(previous, directory, previous_section):
    """Carry every original raw journal/manifest, not every tensor copy, forward.

    Original tensor states also remain in their native section artifacts. The
    final current tensor is hashed independently with the frozen reader.
    """
    previous, directory = Path(previous), Path(directory)
    if (previous / 'history').exists(): shutil.copytree(previous / 'history', directory / 'history')
    target = directory / 'history' / str(previous_section) / 'fit'
    for file in HISTORY_FILES:
        source = a.regular(previous / 'fit' / file); out = target / file
        out.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, out)


def completed_fit(plan, lane, outer, name, directory):
    available = c.artifacts(os.environ['GITHUB_RUN_ID'])
    indices = [i for i in range(c.SECTIONS) if c.fit_name(lane, outer, name, i) in available]
    if not indices or indices != list(range(indices[-1] + 1)):
        raise ValueError('all actually committed contiguous sections required; missing prefix cannot be refitted')
    path = c.current_artifact(plan, c.fit_name(lane, outer, name, indices[-1]), directory)
    report = a.read(path / 'stage-result.json')
    if not report['complete_schedule'] or report['section'] != indices[-1]:
        raise ValueError('completed schedules only; a last available checkpoint is not a full fit')
    return path


def _manifest_only(path, fit):
    manifest = a.read(path / 'fit/checkpoint/manifest.json')
    if sha256(path / 'fit/checkpoint/manifest.json') != fit['checkpoint']['manifest_sha256'] or manifest != fit['checkpoint']['manifest']:
        raise ValueError('unaltered prefix checkpoint manifest required, not a repinned history')


def audit_own_fit(plan, path, lane, outer, name, *, gold):
    path = Path(path); report = a.read(path / 'stage-result.json'); c.provenance_check(report)
    node = c.graph_node(nested_graph(gold), outer, name)
    fit, journal = raw.fit_journal(path); raw.checkpoint_files(path, fit)
    if (report['schema'] != 'v7-common-own-A-fit-section-v1' or report['lane'] != lane or report['outer'] != outer
            or report['name'] != name or report['node'] != node or report['fit'] != fit or not fit['complete_schedule']
            or report['actual_section_raw_journal'] != journal or report['complete_schedule'] is not True
            or fit['actual_completed_baseline_gold_passes'] != 6 or fit['recipe'] != plan['recipe']):
        raise ValueError('actual complete own-A fit/journal/node required, not a green matrix job')
    from tools import v7_wave6_self as self_data
    from spanver import v7_self_training as pseudo
    packet_dir, packet_report, packet_gold, population, replay, schedule, expected_node = (
        self_data.open_packet(plan, outer, name) if lane == 'self_training' else c.open_packet(plan, outer, name))
    aliases, alias_audit = (pseudo.materialize(schedule, population, excluded_ids=node['excluded_gold_ids']) if lane == 'self_training'
        else slots.materialize(schedule, lane, population, excluded_ids=node['excluded_gold_ids']))
    if (packet_gold != gold or expected_node != node or a.read(path / 'slot-plan.json') != schedule
            or a.read(path / 'packet-result.json') != packet_report
            or report['packet_sha256'] != sha256(packet_dir / 'packet-result.json') or report['alias_audit'] != alias_audit
            or fit['supplemental_presentations'] != schedule['supplemental_presentations']
            or fit['schedule'] != schedule['schedule'] or report['slot_plan_sha256'] != digest(schedule)):
        raise ValueError('actual raw schedules/alias ancestors and original source packets must agree')
    members = a.read(path / 'fit/membership.json')
    expected_members = {'node': {'name': f'common-{lane}-{outer}-{name}', **node}, 'phases': schedule['phases']}
    if (members != expected_members or fit['binding']['fit_membership_sha256'] != digest(members['phases'])
            or fit['binding']['graph_node_sha256'] != digest(members['node'])
            or fit['binding']['source_inventory_sha256'] != digest(plan['files_sha256'])
            or fit['binding']['numerical_plan_sha256'] != digest(plan['recipe'])):
        raise ValueError('raw model fit binding must match exactly this own-A schedule/source')
    section = report['section']; lineage = report['sections']
    if [x['section'] for x in lineage] != list(range(section + 1)): raise ValueError('one contiguous actually committed fit lifecycle required')
    previous = None; chain = []
    for index in range(section + 1):
        source = path if index == section else path / 'history' / str(index)
        fitted, proof = raw.fit_journal(source); _manifest_only(source, fitted)
        if (fitted['binding'] != fit['binding'] or fitted['node'] != fit['node']
                or fitted['section_start_batch'] != index * c.SECTION_UPDATES
                or fitted['optimizer_updates'] != min((index + 1) * c.SECTION_UPDATES, fit['schedule']['total_optimizer_updates'])
                or sha256(source / 'fit/fit.json') != lineage[index]['fit_sha256']
                or proof['journal_sha256'] != lineage[index]['raw_journal_sha256']
                or fitted['checkpoint']['manifest_sha256'] != lineage[index]['checkpoint_manifest_sha256']
                or lineage[index]['private_artifact'] != c.fit_name(lane, outer, name, index)):
            raise ValueError('a raw original section or checkpoint binding changed')
        if previous is not None: raw.link_journals(previous[1], proof, checkpoint=previous[0]['checkpoint'])
        previous = fitted, proof
        chain.append({'section': index, 'start': proof['start_update'], 'finish': proof['last_update'],
                      'raw_journal_sha256': proof['journal_sha256'], 'checkpoint_manifest_sha256': fitted['checkpoint']['manifest_sha256']})
    record = a.read(path / 'base-emissions-and-membership.json')
    if (sha256(path / 'base-emissions-and-membership.json') != report['emissions_sha256'] or record['node'] != node
            or record['fit_gold_ids'] != {k: node['fit_gold_ids'] for k in ('encoder', 'lexical', 'idf')}
            or set(record['scores']['encoder']) != set(node['predict_ids'])
            or record['new_lexical_or_IDF_fits'] != 0 or record['shared_pretrain_gold_labels_used']):
        raise ValueError('saved exact excluded emissions required, not a refitted substitute')
    if name == 'refit-A':
        from safetensors.torch import load_file
        if l.tensor_sha(load_file(str(path / 'refit-model.safetensors'), device='cpu')) != fit['final_model_sha256']:
            raise ValueError('actual saved final refit tensor state differs from the raw fit')
    return record, {'schema': 'v7-common-complete-own-A-raw-audit-v1', 'lane': lane, 'outer': outer, 'node_name': name,
        'actual_complete_fit': fit, 'raw_sections': chain, 'actual_total_updates': fit['optimizer_updates'],
        'emissions_sha256': report['emissions_sha256'], 'fit_sha256': sha256(path / 'fit/fit.json'),
        'source_packet_sha256': report['packet_sha256'], 'all_pass': True}


def verify_existing_mixed(path, variant, outer, *, complete):
    import numpy as np
    path = Path(path)
    if (path / 'fold-result.json').is_file() != complete:
        raise ValueError('completed mixed fold must be adopted as complete, never declared head-only')
    witness = a.read(path / 'actual-meta-fit.json'); head = a.read(path / 'head.json')
    if (head.get('variant') != variant or head.get('iterations_completed') != 240
            or head.get('features') != fusion.feature_names(variant) or head.get('parameters') != fusion.PARAMETERS
            or witness.get('outer_fold') != outer or witness.get('phase') != 'actual_meta_fit_completed'
            or witness.get('iterations_completed') != 240 or witness.get('C_or_T_used_for_fit') is not False
            or witness.get('head_sha256') != sha256(path / 'head.json')
            or witness.get('matrix_sha256') != sha256(path / 'A-inner-matrix.npz')):
        raise ValueError('source-bound completed mixed240 head/matrix required; never refit saved head')
    with np.load(path / 'A-inner-matrix.npz', allow_pickle=False) as values:
        if set(values.files) != {'vectors', 'labels', 'weights', 'coordinates', 'pair_offsets'} or values['vectors'].shape[1] != len(fusion.feature_names(variant)):
            raise ValueError('saved mixed raw design schema changed')
    if complete:
        report = a.read(path / 'fold-result.json')
        if not report['all_pass'] or report['outer_fold'] != outer or report.get('lane') != variant or not (path / 'T-predictions.json').is_file():
            raise ValueError('saved complete fold must be adopted with its actual predictions')
    return witness, head


def _raw_files(path, report):
    for name, spec in report['raw_evidence_files'].items():
        file = a.regular(path / a.policy.safe_path(name))
        if sha256(file) != spec['sha256'] or file.stat().st_size != spec['bytes']:
            raise ValueError('raw matrix, emissions, predictions, policy or review evidence bytes differ')


def audit_fold(path, lane, outer, gold, *, run_id=None, source_sha=None):
    import numpy as np
    from tools import v7_wave3_budget40 as budget
    path = Path(path); report = a.read(path / 'fold-result.json'); c.provenance_check(report, run_id=run_id, source_sha=source_sha); _raw_files(path, report)
    chain = nested_graph(gold)['chains'][outer]; by_id = {r['pair_id']: r for r in gold}
    if report['lane'] != lane or report['outer_fold'] != outer or not report['all_pass'] or a.read(path / 'executed-DAG.json') != chain:
        raise ValueError('exact own-A/C/T fold with all raw files required')
    if lane in meta.LANES:
        head = a.read(path / 'head.json')
        expected = meta.design([by_id[i] for i in chain['A_fit_ids']], a.read(path / 'A-inner-records.json'))
        if (head['lane'] != lane or head['iterations_completed'] != 240 or head['parameters'] != meta.PARAMETERS
                or head['features'] != list(meta.FEATURES) or head['C_or_T_used_for_fit'] is not False
                or head['meta_fit_pair_order_sha256'] != digest(chain['A_fit_ids'])
                or sha256(path / 'head.json') != report['head_sha256']
                or sha256(path / 'A-inner-matrix.npz') != report['matrix_sha256']):
            raise ValueError('actual original own-A inner OOF240 head required')
    else:
        verify_existing_mixed(path, lane, outer, complete=True)
        from tools.v7_common_science import fusion_design
        expected = fusion_design([by_id[i] for i in chain['A_fit_ids']], a.read(path / 'raw-view-records.json'),
                                 a.read(path / 'raw-system-records.json'), lane)
    with np.load(path / 'A-inner-matrix.npz', allow_pickle=False) as actual:
        if set(actual.files) != set(expected) or any(not np.array_equal(actual[k], v) for k, v in expected.items()):
            raise ValueError('independently rebuilt original excluded A matrix differs')
    policies = a.read(path / 'C-selected-policies.json'); scores = a.read(path / 'C-T-emissions.json')
    predictions = a.read(path / 'T-predictions.json'); descriptions = {k: v['specification'] for k, v in report['arms'].items()}
    if set(predictions) != set(descriptions) or set(policies) != set(descriptions): raise ValueError('all registered C-selected arms required')
    grids = {}
    for arm, spec in descriptions.items():
        source = spec['source']
        if source not in grids:
            candidates, totals, order, hashes = budget.cached_grid(path, source, 'native')
            if order != chain['C_calibration_ids'] or hashes != report['C_grid_files'][source]: raise ValueError('frozen own-C grid binding differs')
            grids[source] = candidates, totals
        chosen = select_policy(*grids[source], geometry='native', family='no_unit_merge', budget=spec['calibration_budget'])
        if policies[arm] != chosen or set(predictions[arm]) != set(chain['outer_target_ids']): raise ValueError('no T-selected threshold fallback allowed')
        actual_predictions = {pid: native.decode_policy(by_id[pid]['model_output'], scores[source][pid], chosen) for pid in chain['outer_target_ids']}
        if actual_predictions != predictions[arm]: raise ValueError('actual saved own-T predictions differ from the frozen selected policy')
    return report, predictions, descriptions, policies


def result_table(report):
    lines = ['# V7 wave6 — общий результат трёх ветвей', '', '## 1. Факты',
        f"Полная общая волна: {report['complete_wave6']}. TRAIN551 / gold213; original5×3 A/C/T. VAL/held закрыты.",
        'Legal: 8k+8k, восемь типов, TV≤.05; human review не выполнен. Self-training: только прошедшие заранее зафиксированные confidence/agreement/drift gates, не human gold.',
        'Диагностика — автоматическая согласованность, не human-human agreement и не доказанный потолок качества.', '',
        '## 2. Таблица — primary C.40, actual tokenFPR≤.40', '|Arm|SpanF1|actual tokenFPR|TP / FP / FN|Статус|', '|---|---:|---:|---|---|']
    reference = report['historical_GBM_reference']; tp, fp, fn = reference['span_TP_FP_FN']
    lines.append(f"|GBM historical (не paired)|{reference['SpanF1']:.6f}|{reference['tokenFPR']:.6f}|{tp} / {fp} / {fn}|reference|")
    for name, point in report['frozen_controls'].items():
        s = point['metrics']['span_level']
        lines.append(f"|{name}|{point['SpanF1']:.6f}|{point['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|adopted FULL5|")
    for summary in report['summaries']:
        for arm, point in summary['arms'].items():
            spec = point['specification']
            if spec['calibration_budget'] != .40 or spec['objective'] != 'fpr_budget': continue
            s = point['metrics']['span_level']; status = 'FULL5' if summary['complete_five_fold_OOF'] else 'PARTIAL'
            if point['tokenFPR'] > .40: status += ', INELIGIBLE overshoot'
            lines.append(f"|{arm}|{point['SpanF1']:.6f}|{point['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|{status}|")
    best = report['best_bounded_arm']
    if best:
        lines += ['', '### Чувствительности того же лучшего arm, не T-fallback', '|C-budget|SpanF1|actual tokenFPR|TP / FP / FN|', '|---|---:|---:|---|']
        summary = next(s for s in report['summaries'] if s['lane'] == best['lane'])
        for point in summary['arms'].values():
            spec = point['specification']
            if spec['objective'] != 'fpr_budget': continue
            s = point['metrics']['span_level']
            lines.append(f"|{spec['calibration_budget']}|{point['SpanF1']:.6f}|{point['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|")
    lines += ['', '### Unrestricted — отдельно, не допускается как rescue', '|Arm|SpanF1|actual tokenFPR|TP / FP / FN|', '|---|---:|---:|---|']
    for summary in report['summaries']:
        for arm, point in summary['arms'].items():
            if point['specification']['objective'] != 'max_span_f1': continue
            s = point['metrics']['span_level']
            lines.append(f"|{arm}|{point['SpanF1']:.6f}|{point['tokenFPR']:.6f}|{s['tp']} / {s['fp']} / {s['fn']}|")
    lines += ['', '## 3. Вердикт', report['next_step'],
        f"Выше .372: {report['strictly_above_0_372']}; выше .45: {report['above_0_45']}. Неполная волна не считается отрицательным научным результатом.",
        '', '## 4. Статус wave6', f"Run {os.environ['GITHUB_RUN_ID']}; недостающие результаты: {len(report['missing'])}. VAL — только по новой команде."]
    return '\n'.join(lines) + '\n'


def collect(plan):
    from tools import v7_wave3_budget40 as budget
    from spanver import v7_annotation_diagnostics as diag
    gold, _ = l.load_gold(c.OUT / 'inputs-gold'); graph = nested_graph(gold)
    available = c.artifacts(os.environ['GITHUB_RUN_ID']); summaries, missing, all_fit_audits, policies, heads = [], [], {}, {}, {}
    directory = c.OUT / 'OOF'; directory.mkdir(parents=True, exist_ok=False)
    for lane in meta.LANES:
        all_fit_audits[lane] = {}
        for outer in range(5):
            for name in c.NODES:
                key = f'{outer}/{name}'
                try:
                    path = completed_fit(plan, lane, outer, name, c.OUT / 'collector-fit-input')
                    _, proof = audit_own_fit(plan, path, lane, outer, name, gold=gold)
                    all_fit_audits[lane][key] = proof
                    shutil.rmtree(path)
                except (KeyError, FileNotFoundError, ValueError):
                    missing.append('fit/' + lane + '/' + key)
                    if (c.OUT / 'collector-fit-input').exists(): shutil.rmtree(c.OUT / 'collector-fit-input')
    matching = {}
    for outer in range(5):
        for name in c.NODES:
            key = f'{outer}/{name}'
            if all(key in all_fit_audits[lane] for lane in slots.LANES):
                matching[key] = slots.validate_actual_matching({lane: all_fit_audits[lane][key]['actual_complete_fit'] for lane in slots.LANES})
    for lane in (*meta.LANES, *fusion.MIXED_VARIANTS):
        merged, specs, completed, policies[lane], heads[lane] = {}, {}, [], {}, {}
        for outer in range(5):
            name = c.meta_name(lane, outer) if lane in meta.LANES else f'v7-common-{lane}-{outer}'
            status = plan['mixed_sources'].get(f'{lane}/{outer}', {})
            if lane not in meta.LANES and status.get('status') == 'complete_fold':
                path = c.external(plan, status['source'], c.OUT / 'collector-fold-input')
            elif name in available: path = c.current_artifact(plan, name, c.OUT / 'collector-fold-input')
            else: missing.append('fold/' + lane + '/' + str(outer)); continue
            try:
                source = plan['external_artifacts'][status['source']] if status.get('status') == 'complete_fold' else {}
                fold, predictions, own_specs, own_policies = audit_fold(path, lane, outer, gold,
                    run_id=source.get('run_id'), source_sha=source.get('head_sha'))
                if specs and own_specs != specs: raise ValueError('all5fold arm configurations must be identical')
                specs = own_specs
                for arm, values in predictions.items():
                    if set(merged.setdefault(arm, {})) & set(values): raise ValueError('duplicate own-T row across frozen folds')
                    merged[arm].update(values)
                completed.append(outer); policies[lane][str(outer)] = own_policies; heads[lane][str(outer)] = sha256(path / 'head.json')
            finally: shutil.rmtree(path)
        rows = [r for r in gold if merged and r['pair_id'] in next(iter(merged.values()))]
        points = budget.measure(rows, merged, specs, directory / lane / 'metrics', bootstrap=True) if rows else {}
        write_json(directory / lane / 'predictions.json', merged)
        summaries.append({'lane': lane, 'completed_folds': completed, 'OOF_pairs': len(rows),
            'OOF_spans': sum(len(r['spans']) for r in rows), 'complete_five_fold_OOF': completed == list(range(5)) and len(rows) == 551,
            'arms': points})
    diagnostic_rows, original, para, changes, diagnostic_folds = [], {}, {}, {}, []
    for outer in range(5):
        name = f'v7-common-diagnostics-{outer}'
        if name not in available: missing.append('diagnostics/' + str(outer)); continue
        path = c.current_artifact(plan, name, c.OUT / 'diagnostic-input')
        report = a.read(path / 'result.json'); c.provenance_check(report); _raw_files(path, report)
        rows = a.read(path / 'original-gold-rows.json')
        if ({r['pair_id'] for r in rows} != set(graph['chains'][outer]['outer_target_ids'])
                or any(next(g for g in gold if g['pair_id'] == r['pair_id']) != r for r in rows)
                or report['recipe_sha256'] != digest(diag.CONFIG)):
            raise ValueError('all original diagnostic rows/gold annotations must be retained unchanged')
        diagnostic_rows.extend(rows); original.update(a.read(path / 'original-frozen-model-predictions.json'))
        para.update(a.read(path / 'paraphrase-model-predictions.json'))
        changes.update({pid: e['changed'] for pid, e in a.read(path / 'document-rewrite-audit.json').items()})
        diagnostic_folds.append(outer); shutil.rmtree(path)
    diagnostic = diag.summary(diagnostic_rows, original, para, changed=changes) if diagnostic_rows else None
    prior_dir = c.external(plan, 'wave5_closure', c.OUT / 'adopted-wave5-OOF')
    previous = a.read(prior_dir / 'result.json')
    controls = {k: v for k, v in previous['summaries'][0]['arms'].items() if k in ('wave3_best_frozen', 'lexical_native_frozen', 'lexical_projection_frozen')}
    best_candidates = bounded_candidates([s for s in summaries if s['complete_five_fold_OOF']])
    best = max(best_candidates, key=winner_key) if best_candidates else None
    full = not missing and len(matching) == 20 and diagnostic_folds == list(range(5)) and all(s['complete_five_fold_OOF'] for s in summaries)
    passed = bool(full and best and best['SpanF1'] > .372 and best['tokenFPR'] <= .40)
    report = {'schema': 'v7-wave6-three-branch-common-OOF-v1', 'provenance': provenance(), 'complete_wave6': full,
        'branches': plan['branches'], 'summaries': summaries, 'missing': missing,
        'actual_completed_encoder_fits': {lane: len(values) for lane, values in all_fit_audits.items()},
        'actual_legal_control_matching': matching, 'self_training_matched_to_legal_steps_claimed': False,
        'annotation_consistency_diagnostic': diagnostic, 'diagnostic_completed_folds': diagnostic_folds,
        'best_bounded_arm': best, 'strictly_above_0_372': passed, 'above_0_45': bool(full and best and best['SpanF1'] > .45),
        'historical_GBM_reference': previous['historical_GBM_reference'], 'historical_reference_is_NOT_paired': True,
        'frozen_controls': controls, 'actual_tokenFPR_ceiling': .40, 'primary_C_budget': .40,
        'sensitivities_NOT_T_fallback': [.35, .38], 'unrestricted_reported_separately': True,
        'legal_human_review_performed': False, 'independent_human_annotation_performed': False,
        'raw_full_journals_matrices_predictions_and_review_inputs_in_native_CI_artifacts': True,
        'new_encoder_refits_for_combinations': 0, 'VAL_authorized': False, 'VAL_opened': False, 'held_opened': False,
        'next_step': 'assemble_frozen_winner__VAL_ONLY_ON_NEW_USER_COMMAND' if passed else
            'wave7_hypothesis_from_error_and_consistency_diagnostics__NOT_a_proven_human_ceiling' if full else 'FAIL_incomplete_common_wave__adopt_completed_work_no_scientific_conclusion',
        'all_pass': full}
    write_json(directory / 'actual-raw-fit-audits.json', all_fit_audits)
    write_json(directory / 'result.json', report); (directory / 'RESULTS.md').write_text(result_table(report))
    if passed:
        freeze = {'schema': 'v7-wave6-best-configuration-VAL-PENDING-USER-COMMAND-v1', 'provenance': provenance(),
            'winner': best, 'head_sha256_by_fold': heads[best['lane']],
            'policies': {fold: values[best['arm']] for fold, values in policies[best['lane']].items()},
            'plan_sha256': sha256(c.ROOT / c.PLAN), 'routing': 'sha256(document_text) modulo5, no full551 refit',
            'warnings': [c.WARNING, 'PSEUDO_LABELS_NOT_HUMAN_GOLD'],
            'VAL_authorized': False, 'held_authorized': False, 'new_user_command_required_for_VAL': True}
        write_json(directory / 'BEST-CONFIGURATION-VAL-PENDING.json', freeze)
    c.seal(plan, directory, 'v7-common-wave6-OOF'); c.publish(report, 'wave6-common-FULL5-OOF')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as handle: handle.write((directory / 'RESULTS.md').read_text())
    if not full: raise ValueError('FAIL: common wave incomplete; partial results cannot authorize VAL or a negative scientific verdict')
    return report
