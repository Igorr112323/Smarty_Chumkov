# SPDX-License-Identifier: MIT
"""P1 zero-fit development diagnostic: committed aggregates + static code only.

Never loads a corpus, native archive, saved head/tensor, score matrix or policy
payload. No imports of runtime/evaluator/training modules, network or subprocess.
Missing A/C measurements remain null; historical FULL5 context cannot justify a
new experiment. Authored assignment witnesses are NOT measured campaign rates.
"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = '3c5cdd1e752ba21d10cac53e3299579b04e87799'
OUT = 'docs/reports/v7-evidence/p1-span-mechanism-diagnostic.json'
W7 = 'docs/reports/v7-evidence/wave7-selection/fixture-continuation'
W8 = 'docs/reports/v7-evidence/wave8-fixed-policy-gate'
ERROR = 'docs/reports/v7-evidence/wave7-error-navigation'
IDENTITIES = {W7: (49262227885, '749166a9ae0a29ca1f3b2ee45af86a45306c3669'),
              W8: (49266076106, 'd1d5a1c303bad4e02bbd9ac28a6f8595116880ad')}
CODE = ('spanver/claims.py', 'spanver/module.py', 'spanver/v7_candidate_stacking.py',
        'spanver/v7_selection_repair.py', 'spanver/v7_inputs.py', 'spanver/v7_budget_selection.py',
        'tools/v7_selection_fit.py', 'tools/v7_selection_calibration.py', 'tools/v7_wave7_selection.py',
        'tools/v7_wave8_fixed_policy_gate.py', 'tools/v7_next_product_sweep.py', 'tools/v7_learning.py',
        'tools/v7_common_artifacts.py', 'tools/v7_next_common_wave.py', 'tools/v7_wave6_recovery.py',
        'spanver/fresh_ranker.py', 'spanver/claim_evidence.py', 'spanver/lexical_v6.py',
        'spanver/evaluate.py')


def read(root, name):
    path = Path(root) / name
    if path.is_symlink() or not path.is_file():
        raise ValueError('regular committed diagnostic input required')
    return path.read_bytes()


def sha(raw): return hashlib.sha256(raw).hexdigest()
def load(root, name): return json.loads(read(root, name))


def verified(root, directory, schema):
    """Reuse already authenticated stored-publication hashes; no new transport."""
    run_id, head = IDENTITIES[directory]
    proof = load(root, directory + '/evidence-validation.json')
    auth = load(root, directory + '/authentication.json')
    run = auth['run']
    if (not proof['all_pass'] or proof['run_id'] != run_id or proof['head_sha'] != head
            or run['id'] != run_id or run['head_sha'] != head or run['run_attempt'] != 1
            or run['status'] != 'completed' or run['conclusion'] != 'success'):
        raise ValueError('existing successful source-bound evidence required')
    reports = []; inputs = {directory + '/' + n: sha(read(root, directory + '/' + n))
                            for n in ('authentication.json', 'evidence-validation.json')}
    for entry in proof['verified_publications']:
        name = entry['report_path']
        if not name.startswith('publications/' + schema + '--'):
            continue
        if Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('bounded publication path required')
        raw = read(root, directory + '/' + name)
        if sha(raw) != entry['stored_report_file_sha256']:
            raise ValueError('authenticated stored aggregate bytes differ')
        report = json.loads(raw); p = report['provenance']
        if (report['schema'] != schema or not report['all_pass'] or p['sha'] != head
                or str(p['run_id']) != str(run_id) or str(p['run_attempt']) != '1'):
            raise ValueError('aggregate schema/run/source differs')
        reports.append(report); inputs[directory + '/' + name] = sha(raw)
    if not reports: raise ValueError('required existing aggregate unavailable')
    return reports, auth, inputs


def assignment_roles(q):
    """Authored IoU-table witness of design(), NOT corpus scores or evaluation."""
    if not q or not q[0] or any(len(row) != len(q[0]) for row in q):
        raise ValueError('nonempty rectangular authored IoU table required')
    if any(not 0 <= value <= 1 for row in q for value in row): raise ValueError('IoU range')
    best = [max(row) for row in q]; anchors = []; preferred = set(); lower = set()
    for j in range(len(q[0])):
        winner = max(range(len(q)), key=lambda i: q[i][j])
        if q[winner][j] < .5: continue
        negative = [k for k in range(len(q)) if best[k] < .5]
        local = [k for k in range(len(q)) if k != winner and q[k][j] < q[winner][j]
                 and (best[k] < .5 or max(range(len(q[k])), key=lambda g: q[k][g]) == j)] if q[winner][j] == 1 else []
        anchors.append(winner); preferred.add(winner); lower.update(local)
        if any(best[k] >= .5 for k in negative): raise AssertionError('positive hard negative')
    return {'positive_labels': [v >= .5 for v in best], 'anchors': anchors,
            'preferred_and_localization_lower': len(preferred & lower)}


def source_facts(root):
    trees = {name: ast.parse(read(root, name)) for name in CODE if name.endswith('.py')}
    def fn(name, function):
        return ast.unparse(next(n for n in trees[name].body if isinstance(n, ast.FunctionDef) and n.name == function))
    def literal(name, symbol):
        return ast.literal_eval(next(n.value for n in trees[name].body if isinstance(n, ast.Assign)
                                     and any(isinstance(t, ast.Name) and t.id == symbol for t in n.targets)))
    repair = 'spanver/v7_selection_repair.py'; native = 'spanver/v7_candidate_stacking.py'
    design, loss = fn(repair, 'design'), fn(repair, 'rank_loss')
    features = literal(native, 'BASE_FEATURES') + literal(native, 'DL_FEATURES')
    assert 'np.where(best < 0.5)' in design and 'q[:, j].argmax()' in design
    assert "int(q[k].argmax()) == j" in design and 'binary_cross_entropy_with_logits' in loss
    assert 'softmax' not in loss and 'linear_sum_assignment' not in design
    assert "candidate_spans(answer)" in fn(native, 'candidate_features')
    assert "row['spans']" not in fn(native, 'candidate_features')
    assert [a.arg for a in next(n for n in trees['spanver/claims.py'].body if isinstance(n, ast.FunctionDef) and n.name == 'candidate_spans').args.args] == ['answer']
    # 3.10 unparse writes ``for (pid, f)``; 3.11 writes ``for pid, f``.
    # Compare the complete assignment AST, not version-specific formatting.
    calibration = ast.dump(ast.parse('calibration = {pid for pid, f in outer.items() if f == (fold + 1) % 5}').body[0], include_attributes=False)
    assert any(ast.dump(n, include_attributes=False) == calibration
               for n in ast.walk(ast.parse(fn('spanver/v7_inputs.py', 'nested_graph'))) if isinstance(n, ast.Assign))
    assert 'a = universe - target - calibration' in fn('spanver/v7_inputs.py', 'nested_graph')
    coverage = ['aligned_content_recall', 'global_content_missing', 'exact_normalized_fragment',
                'idf_global_recall', 'idf_aligned_recall']
    assert set(coverage) <= set(literal('spanver/claim_evidence.py', 'FEATURE_NAMES')) | set(literal('spanver/lexical_v6.py', 'FEATURES')['idf_overlap'])
    config = literal(repair, 'CONFIG')
    assert not config['gate']['fitted_ranker_output_used_as_gate_training_feature']
    assert 'repair.gate_features(matrix)' in fn('tools/v7_selection_fit.py', 'fit')
    return {'code_file_sha256': {p: sha(read(root, p)) for p in CODE}, 'candidate_features': list(features),
            'native_generation_label_free': True, 'candidate_feature_dimension': len(features),
            'gate_feature_dimension': len(features) * 4 + 2, 'exclusive_assignment': False,
            'candidate_BCE_plus_pairwise_plus_exact_localization_plus_clean_penalty': True,
            'normalized_set_loss_with_empty_set_competitor': False, 'empty_output_still_possible_via_existing_threshold': True,
            'gate_target': 'bool(supplied own-A gold spans), positive=nonclean; not IoU-matched-TP target',
            'gate_inputs': 'pooled excluded base features, NOT fitted ranker maxima',
            'A_base_features_inner_OOF_but_fitted_meta_head_A_scores_NOT_second_level_OOF': True,
            'same_candidate_feature_function_A_and_C': True, 'empirical_feature_shift_checked_here': False,
            'direct_document_coverage_in_16_features': False,
            'document_information_indirectly_present_in_saved_lexical_and_encoder_risks': True,
            'existing_deterministic_coverage_NOT_recomputed': coverage,
            'joint_C_choice': 'Cartesian candidate/gate thresholds and whole-answer count masks, not arithmetic mixing of raw score scales; empirical cross-fold comparability unmeasured',
            'evaluator_assignment': 'exclusive predicted-order greedy max-IoU then original gold index; NOT optimal Hungarian matching',
            'authored_witness_only': {'multiple_positive_candidates_per_gold': sum(assignment_roles([[1.], [.7], [.1]])['positive_labels']) == 2,
                'anchor_can_be_reused_for_two_gold': assignment_roles([[.5, .5], [.2, .1]])['anchors'] == [0, 0],
                'positive_can_be_both_preferred_and_localization_lower': assignment_roles([[1., 0.], [.5, .5], [0., 0.]])['preferred_and_localization_lower'] > 0},
            'opposite_hard_negative_labels_or_empirical_preference_cycles_proved': False}


def sensitivity():
    rows = []
    for name, tp, fp, fn in (('baseline', 72, 105, 141), ('remove_40_FP_only', 72, 65, 141),
                            ('recover_21_FN_only', 93, 105, 120), ('combined', 93, 65, 120)):
        rows.append({'case': name, 'TP': tp, 'FP': fp, 'FN': fn, 'SpanF1': 2 * tp / (2 * tp + fp + fn), 'actual_tokenFPR': None})
    return {'scope': 'count arithmetic only; NOT prediction, experiment, T selection or contractual PASS', 'cases': rows}


def build(root=ROOT):
    facts = source_facts(root)
    folds, auth7, inputs = verified(root, W7, 'v7-wave7-targeted-selection-fold-v1')
    totals, _, used = verified(root, W7, 'v7-wave7-targeted-selection-FULL5-v1'); inputs.update(used)
    fixed, auth8, used = verified(root, W8, 'v7-wave8-fixed-policy-gate-FULL5-v1'); inputs.update(used)
    assert len(totals) == len(fixed) == 1 and sorted(f['outer_fold'] for f in folds) == list(range(5))
    total, fixed = totals[0], fixed[0]; available = []
    population = total['arms']['frozen-TV0-e6']['metrics']  # Published population units, NOT lever selection.
    clean_pairs = {label: report['arms'][arm]['metrics']['pair_existence']['fp'] for label, report, arm in (
        ('frozen', total, 'frozen-TV0-e6'), ('W7_ranker', total, 'pairwise-localization__fpr_budget'),
        ('W7_frozen_gate', total, 'frozen-plus-clean-gate__fpr_budget'),
        ('W8_fixed_gate', fixed, 'fixed-frozen-policy-plus-saved-gate__fpr_budget'))}
    for f in sorted(folds, key=lambda f: f['outer_fold']):
        i = str(f['outer_fold']); rank, gate = (f['actual_new_head_fits'][k] for k in ('ranker', 'gate'))
        audit = total['independent_actual_source_A_heads_C_grid_T_count_audits'][i]
        assert audit['all_own_A_matrix_labels_anchors_weights_and_gate_statistics_rebuilt'] and audit['C_grid_audit']['all_original_C_counts_reconstructed']
        assert f['gate_inputs_are_base_excluded_A_inner_OOF_NOT_in_sample_meta_scores']
        assert rank['complete_schedule'] and gate['complete_schedule'] and rank['actual_updates'] == gate['actual_updates'] == 400
        assert f['gold_contract']['pairs'] == 551 and f['gold_contract']['spans'] == 213
        available.append({'outer_fold': int(i), 'own_A_pairs': rank['all_supplied_own_A_rows_retained'],
                          'A_representable_gold_anchors': rank['positive_anchors'], 'A_exact_gold_anchors': rank['exact_anchors'],
                          'own_C_pairs': audit['C_grid_audit']['own_C_pair_count'],
                          'existing_W8_C_gate_threshold': fixed['fold_audits'][i]['C_selected_gate_threshold'],
                          'existing_W8_gate_disabled': fixed['fold_audits'][i]['C_selected_gate_threshold'] is None,
                          'C_selected_candidate_threshold': None, 'C_selected_gate_reason': None,
                          'candidate_gate_quantiles_emission_rates': None})
    # Label-free universe is invariant across each row's THREE own-A roles.
    # These are A-anchor totals, not a new analysis of T predictions or T errors.
    assert sum(f['own_A_pairs'] for f in available) == 3 * 551
    represented = sum(f['A_representable_gold_anchors'] for f in available)
    exact = sum(f['A_exact_gold_anchors'] for f in available)
    assert represented % 3 == exact % 3 == 0
    universe = {'basis': 'three own-A appearances per TRAIN row by immutable 5-fold DAG; input-only candidate universe',
                'representable_gold_spans': represented // 3, 'exact_gold_spans': exact // 3,
                'gold_spans_without_candidate_IoU_ge_half': 213 - represented // 3,
                'pair_unit_counts_not_inferred_from_span_anchors': True}
    stage = []
    for scope in ('own_A_base_inner_OOF', 'own_C_fixed_existing_policy'):
        for scorer in ('frozen_TV0_e6', 'W7_pairwise_ranker', 'W7_frozen_joint_gate', 'W8_fixed_frozen_gate'):
            stage.append({'scope': scope, 'scorer': scorer, 'status': 'UNAVAILABLE_NOT_ZERO',
                          'below_explicit_topk_shortlist': None, 'score_threshold_loss': None,
                          'NMS_count_min_length_loss': None, 'pair_gate_loss': None, 'universe_missing_gold': None,
                          'explicit_topk_shortlist_in_decoder': False,
                          'unit_merge': False if scorer in ('W7_pairwise_ranker', 'W7_frozen_joint_gate') else None,
                          'separate_pair_gate_in_this_arm': scorer.endswith('_gate')})
    ranks = [{'scope': s, 'scorer': r, 'gold_type': t, 'IoU_ge_half_and_exact_rank_stats': None,
              'required_stats': ['top1', 'top3', 'top5', 'median_rank', 'MRR', 'margin_quantiles']}
             for s in ('own_A_base_inner_OOF', 'own_C_fixed_existing_policy')
             for r in ('frozen_TV0_e6', 'W7_pairwise_ranker')
             for t in ('unsupported_addition', 'number', 'contradiction', 'other')]
    eauth = load(root, ERROR + '/authentication.json'); eproof = load(root, ERROR + '/aggregate-validation.json')
    assert eauth['run']['id'] == eproof['actual_next_audit_run_id'] == 49180295461 and eauth['run']['conclusion'] == 'success'
    assert eauth['run']['head_sha'] == eproof['actual_next_audit_head_sha'] == 'f22e3d77d9f69e50590e25756297770a2fabbe89'
    assert eauth['run']['run_attempt'] == 1 and eauth['run']['status'] == 'completed'
    assert sha(read(root, ERROR + '/result.json')) == eproof['actual_next_audit_report_sha256']
    inputs.update({ERROR + '/' + n: sha(read(root, ERROR + '/' + n)) for n in ('authentication.json', 'aggregate-validation.json', 'result.json')})
    artifacts = [{**{k: a[k] for k in ('id', 'name', 'size_in_bytes', 'digest')}, 'payload_opened': False}
                 for auth in (eauth, auth7, auth8) for a in auth['artifacts']
                 if 'selection-fold-' in a['name'] or a['name'] in ('v7-wave7-actual-error-navigation', 'v7-wave7-targeted-selection-FULL5', 'v7-wave8-fixed-policy-gate-FULL5')]
    return {'schema': 'p1-zero-fit-span-mechanism-development-diagnostic-v1', 'audited_baseline': BASE,
            'decision': 'EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED', 'experiment_proposed': None, 'promoted': False,
            'decision_basis': ['source inspection', 'published own-A anchors and C audit metadata', 'missing A/C score and stage-loss evidence'],
            'safety': {k: 0 for k in ('new_fits', 'optimizer_updates', 'encoder_generator_teacher_inference', 'threshold_searches',
                                      'outer_T_per_pair_per_type_mining', 'VAL_held_opens', 'raw_artifact_downloads', 'new_workflows', 'new_transports', 'watchers', 'successors')},
            'source_runs': [{k: a['run'][k] for k in ('id', 'head_sha', 'html_url', 'run_attempt')} for a in (eauth, auth7, auth8)],
            'native_artifact_lineage_metadata_NOT_consumed_payloads': artifacts,
            'public_input_file_sha256': dict(sorted(inputs.items())), 'source_findings': facts,
            'baseline_governance_context_NOT_mechanistic_input': {'path': '.github/workflows/metrics.yml',
                'sha256_at_P1_baseline': 'fc129d73800c7816b063ac15f6a727ebc7f59b0895113d94a8d28ac629604b77',
                'scope': 'Historical reason for no P1 push; future metrics governance is not an immutable scientific input.'},
            'dataset_metadata_context': {'source': 'published FULL5 population metadata only, NOT new T mining or lever evidence',
                'pairs': population['n_pairs'], 'clean_pairs': population['n_neg_pairs'], 'positive_pairs': population['n_pairs_with_spans'], 'gold_spans': 213,
                'multi_span_positive_pairs': None, 'multi_span_pair_bounds_NOT_measurement': [1, 18],
                'clean_emission_multiplicity_histogram': None, 'FN_exact_representable_distinct_pair_counts': None},
            'published_A_C_fold_metadata': available, 'A_derived_label_free_universe_oracle': universe,
            'A_C_stage_loss': stage, 'A_C_rank_margin_statistics': ranks,
            'A_C_clean_vs_positive_score_quantiles_AUROC_AUPRC_high_score_candidate_rates': None,
            'unsupported_addition_exact_vs_hard_negative_feature_profiles': None,
            'historical_FULL5_context_ONLY_NOT_decision_evidence': {
                'source': 'previously published aggregates and curator-supplied counts; no new per-pair/per-type T work',
                'distinct_clean_emitting_pairs_from_independent_pair_existence_FP_field_NOT_span_FP': clean_pairs,
                'frozen': {'TP': 72, 'FP': 105, 'FN': 141, 'exact_TP': 50, 'FN_representable_spans': 138,
                           'FN_exact_candidate_spans': 129, 'FN_no_candidate': 3, 'clean_FP_spans_NOT_pairs': 81,
                           'boundary_FP': 22, 'no_overlap_FP': 2, 'duplicates': 0, 'unsupported_addition_FN': 74},
                'W7_ranker': {'TP': 57, 'FP': 106, 'FN': 156, 'exact_TP': 54, 'clean_FP_spans_NOT_pairs': 82, 'no_overlap_FP': 0},
                'W7_frozen_gate': {'TP': 65, 'FP': 119, 'FN': 148, 'clean_FP_spans_NOT_pairs': 86},
                'W8_fixed_gate': {'TP': 69, 'FP': 101, 'FN': 144, 'clean_FP_spans_NOT_pairs': 77},
                'ranker_net_count_changes_NOT_paired_recovery_identities': {'TP': -15, 'exact_TP': 4, 'nonexact_TP': -19, 'FP': 1}},
            'count_sensitivity_NOT_predictions': sensitivity(),
            'missing_for_possible_future_read_only_collector_NOT_authorized': [
                'A/C-only source-bound members; no T members/large weights; no new scorer calls',
                'A ranker/frozen meta-score OOF status; base-inner-OOF is not head-inner-OOF',
                'pair/span/multi-span counts, distinct erroneous clean pairs, emitted-span histogram',
                'per-gold consistent/exact rank and same-answer margin aggregates by four gold-type groups',
                'fixed-policy staged matches and exclusive first-loss attribution with multi-span matching',
                'clean/positive score quantiles, saved-score AUROC/AUPRC, all-candidate-high rates',
                'five-fold immutable thresholds/calibration and C-only ten-choice counts/tie reason from SAVED diagnostics, not reselection',
                'existing 16-feature and already legitimate document-coverage summaries for exact gold vs hard negative'],
            'blocker': 'Public A/C summaries omit scores, staged decisions and C tie diagnostics; native consumers use mixed A/C/T packets. No bypass, raw packet read or new collector is authorized.',
            'next_phase_recommendation': 'Separate P0B/product/contract work: CI collection/full diagnostics, runtime lineage, model speed, five per-token feature interface, NTO; no new head/WAVE9.'}


def encode(report):
    raw = (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()
    if len(raw) > 65536: raise ValueError('bounded aggregate exceeds64KiB')
    return raw


def main():
    raw = encode(build()); path = ROOT / OUT
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    print('EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED; aggregate bytes', len(raw), '; zero fits/inference/T mining/VAL/held')


if __name__ == '__main__': main()
