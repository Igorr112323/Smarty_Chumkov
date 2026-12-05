"""Frozen public numerical receipts only: no fit, corpus, inference or bootstrap."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / 'docs/reports/v6-next-evidence'


def load(path): return json.loads(path.read_text())


def study(): return load(EVIDENCE / 'v6-next-experiment.json')


def test_terminal_single_manual_run_actual_job_artifact_and_archived_bytes():
    receipt = load(ROOT / 'data/v6_next_experiment_receipt.json')
    assert receipt['run_id'] == 47521087736 and receipt['job_id'] == 145677383941
    assert receipt['head_sha'] == 'a838d57ed92c284fb28fa7543d99e57d625d6ec0'
    assert receipt['run_attempt'] == 1 and receipt['event'] == 'workflow_dispatch' and receipt['conclusion'] == 'success'
    assert receipt['artifact_id'] == 15934316910 and receipt['artifact_bytes'] == 99506453
    assert receipt['artifact_digest_from_GitHub'] == 'sha256:bf886425f6bacdd3c5ac8595e1a8d2f4671d04910b20f58e54a00e109d9e5268'
    assert receipt['prospective_source_pins'] == 119
    assert hashlib.sha256((EVIDENCE/'v6-next-experiment.json').read_bytes()).hexdigest() == receipt['report_sha256']
    assert receipt['report_sha256'] == '86403995c7e49444db5890f1913059cd1e4af91fb160b50b9cc9e3a1ec14bff2'
    assert hashlib.sha256((ROOT/'data/v6_next_experiment_plan.json').read_bytes()).hexdigest() == receipt['plan_sha256']
    assert not any(receipt[k] for k in ('repeat_authorized', 'held_opened', 'product_changed', 'runtime_promoted', 'campaign_ceiling_established', 'new_model_inference_or_fitting_locally'))


def test_all_ten_independent_refits_all_four_matrices_and_own_operating_points():
    d = study(); plan = load(ROOT/'data/v6_next_experiment_plan.json')
    assert list(d['arms']) == plan['arms'] and len(d['arms']) == 10 and d['all_pass'] is True
    assert d['fresh_control_fixed_policy_reproduces_PhaseS'] is True
    count = 0
    for name, arm in d['arms'].items():
        assert arm['refit']['independent_process_exact_match'] is True
        assert arm['selected_policy']['alpha'] == .1 and arm['selected_policy']['decoder'] == 'structured-independent-v4'
        assert arm['val']['n_pairs'] == 150 and arm['val']['token_level']['fpr'] <= .35
        raw = arm['val']
        for level in ('span_level','token_level','pair_existence','fragment_candidate_level'):
            assert {'tp','fp','fn','tn','denominators','f1','fpr'} <= set(raw[level])
        assert raw['span_level']['tn'] is None and raw['span_level']['fpr'] is None
        assert raw['span_level']['tp']+raw['span_level']['fn'] == 49
        assert raw['token_level']['tp']+raw['token_level']['fn'] == 1519
        assert raw['token_level']['fp']+raw['token_level']['tn'] == 3445
        count += sum(len(v) for v in arm['refit']['components'].values())
    assert count == 36
    # Generator limits are SOURCE UNITS, not +400/+1400 output pairs.
    for name in ('fresh_common_control','common_union_features','separate_type_scorers'):
        assert d['arms'][name]['training_pair_pools'] == [9557]
        assert d['arms'][name]['head_training_pairs'] == 4585


def test_real_three_gold_only_continuation_passes_not_a_simultaneous_mixture():
    arms = study()['arms']; hashes = set()
    for name in ('matched_gold_only_GBT','curriculum_synthetic6000','curriculum_MT750','curriculum_RuFacts','curriculum_all_sources'):
        arm = arms[name]; trace = arm['sequential_training_trace']['common']
        assert arm['gold_only_final_training'] is True and arm['head_training_pairs'] == 551
        assert arm['weight_ledger']['silver_or_synthetic_rows_in_gold_continuation'] == 0
        assert [t['new_trees'] for t in trace] == [120,40,40,40]
        assert [t['total_trees'] for t in trace] == [120,160,200,240]
        stages = arm['refit']['components']['lexical']['common']['stages']
        for i, t in enumerate(trace[1:], 1):
            assert t['gold_leaf_recalibration'] is True and t['old_leaf_values_changed'] > 0
            assert t['active_rows'] == 10085 and t['active_weight'] == pytest.approx(9939.723239337634)
            assert t['before_model_sha256'] != t['after_existing_leaf_updates_sha256']
            assert t['before_model_sha256'] == trace[i-1]['after_model_sha256']
            assert not t['stage_checkpoint_selected_on_VAL'] and t['stdlib_probability_parity_max_abs'] <= 1e-10
            assert stages[i]['matrix'] == 'gold-only-continuation.npz' and stages[i]['update_existing_gold_leaves'] is True
            hashes.add(stages[i]['sha256'])
    assert hashes == {'df71ee6096923dbdfb306992d8e05bf2c5edbd66d94b9f65a26cd15cd8f46b94'}


def test_filtered800_is_a_separate_gold_heavy_recipe_not_new_human_annotation():
    arm = study()['arms']['gold_heavy_filtered800']; ledger = arm['weight_ledger']
    assert arm['training_pair_pools'] == [551,800] and arm['head_training_pairs'] == 551
    assert ledger['gold_fraction_effective_candidate_mass'] == pytest.approx(.8)
    assert ledger['gold_only_head'] is True and ledger['boundary_type_quality_filter_is_human_review'] is False
    assert arm['val']['span_level']['f1'] == .36363636363636365 and arm['point_gain_at_least_005'] is False


def test_four_genuine_projected_models_and_heads_plus_untested_contradiction_route_disclosure():
    d = study(); arm = d['arms']['separate_type_scorers']; families = ('number','entity','unsupported_addition','contradiction')
    assert arm['separate_models'] == {'lexical':4,'quality_head':4,'gate':1}
    assert set(arm['refit']['components']['lexical']) == set(arm['refit']['components']['head']) == set(families)
    assert [len(d['type_architecture']['projections'][f]) for f in families] == [66,71,77,78]
    assert [arm['head_matrices'][f]['features'] for f in families] == [87,92,98,99]
    assert d['arms']['common_union_features']['head_matrices']['common']['features'] == 123
    routes = d['type_architecture']['VAL_route_counts_without_labels']
    assert routes == {'unsupported_addition':1574,'number':646,'entity':247}
    assert routes.get('contradiction',0) == 0 and sum(routes.values()) == 2467
    assert arm['head_matrices']['contradiction']['candidate_rows'] == 3623
    assert arm['head_matrices']['contradiction']['positive_rows'] == 1043
    for result in d['arms'].values():
        for f, gold in zip(families, (12,5,22,10)):
            typed = result['per_type'][f]['val']
            assert typed['n_pairs'] == 150 and typed['span_level']['tp']+typed['span_level']['fn'] == gold
            assert typed['span_level']['tn'] is None


def test_one_point_candidate_is_not_misreported_as_all_negative_or_proven_product_gain():
    d = study(); arm = d['arms']['curriculum_RuFacts']; comp = d['uncertainty']['paired_comparisons']['curriculum_RuFacts__vs__fresh_common_control']
    assert d['practical_inclusion_candidates_NOT_promotion'] == ['curriculum_RuFacts']
    assert arm['point_gain_at_least_005'] is True and arm['delta_vs_control'] == .007469654528478031
    assert arm['val']['span_level']['f1'] == .4444444444444444
    assert comp['SpanF1']['paired_delta_CI95_percentile'][0] < 0 < comp['SpanF1']['paired_delta_CI95_percentile'][1]
    assert comp['SpanF1']['Holm_p_family15'] == 1.
    assert comp['tokenFPR']['CI95_percentile'][1] > .35
    ledger = arm['contribution_vs_control']
    assert [ledger[k] for k in ('FN_recovered','TP_lost','FP_added','FP_removed')] == [6,8,25,34]
    assert not d['runtime_promoted'] and not d['held_opened'] and d['new_human_labels_used'] == 0 and d['human_AB_agreement'] is None


def test_uncertainty_exact_fifteen_prespecified_comparisons_and_document_sensitivity():
    d = study(); names = list(d['arms']); u = d['uncertainty']
    pairs = [(n,names[0]) for n in names[1:]] + [(n,'matched_gold_only_GBT') for n in names[3:7]]
    pairs += [('gold_heavy_filtered800','matched_gold_only_HGB'),('separate_type_scorers','common_union_features')]
    assert u['resamples'] == 20000 and u['seed'] == 20261203 and u['comparison_family_size'] == len(pairs) == 15
    assert u['document_component_sensitivity']['components'] == 131
    for table in (u['paired_comparisons'],u['document_component_sensitivity']['comparisons']):
        assert set(table) == {a+'__vs__'+b for a,b in pairs}
        for comparison in table.values():
            for level in ('SpanF1','tokenFPR'):
                assert comparison[level]['Holm_p_family15'] >= .05
                assert comparison[level]['bootstrap_zero_denominator_draws'] == 0
    nominal = u['paired_comparisons']['curriculum_RuFacts__vs__matched_gold_only_GBT']['SpanF1']
    assert nominal['centered_bootstrap_p_two_sided'] < .05 < nominal['Holm_p_family15']


def test_mechanical_feature_semantics_receipt_and_study_no_repeat_before_any_plan_or_corpus(monkeypatch):
    receipt = load(ROOT/'data/v6_next_experiment_receipt.json')
    file = EVIDENCE/'v6-next-experiment-feature-semantics.json'; d = load(file)
    assert hashlib.sha256(file.read_bytes()).hexdigest() == receipt['feature_semantics_report_sha256']
    assert d['unit_regressions']['passed'] == 1082 and d['unit_regressions']['skipped'] == 0
    assert all(d['meaning_tests'].values()) and d['all_pass'] is True
    from tools import run_v6_next
    monkeypatch.setattr(run_v6_next, '_object', lambda *a: pytest.fail('closed study must reject before source/plan/data access'))
    with pytest.raises(ValueError, match='cannot be repeated'): run_v6_next.check_plan()
