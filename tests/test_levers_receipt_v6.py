"""Integrity of already-public terminal CI receipts, not new quality measurements.

No corpus, model, network, fitting, prediction, operating-point search or held
file is accessed. Numerical assertions only reconcile frozen public aggregates.
"""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / 'docs/reports/v6-parallel-evidence'
RUN = 47513062018
HEAD = '6291d025bf4965187bb300bbef4372c37b6bfc1a'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope='module')
def bundle():
    return {
        'receipt': read(ROOT / 'data/levers_v6_study_receipt.json'),
        'study': read(EVIDENCE / 'v6-front-study.json'),
        'mining': read(EVIDENCE / 'v6-front-mining.json'),
        'freeze': read(EVIDENCE / 'v6-front-freeze.json'),
        'semantics': read(EVIDENCE / 'feature-semantics.json'),
    }


def test_public_evidence_index_binds_original_preparation_and_terminal_study_bytes():
    index = read(EVIDENCE / 'index.json')
    assert len(index['reports']) == len({r['file'] for r in index['reports']}) == 7
    assert {r['source_run'] for r in index['reports']} == {47511311367, RUN}
    for report in index['reports']:
        path = EVIDENCE / report['file']
        assert path.is_file() and not path.is_symlink()
        assert sha(path) == report['sha256']
        assert path.stat().st_size == report['bytes']
        if report['source_run'] == RUN:
            assert report['source_sha'] == HEAD and report['run_attempt'] == 1
            assert report['source_job'] == 145652499374


def test_terminal_receipt_closes_actual_first_attempt_and_keeps_original_pins(bundle):
    receipt = bundle['receipt']
    assert receipt['run_id'] == RUN and receipt['head_sha'] == HEAD and receipt['run_attempt'] == 1
    assert receipt['conclusion'] == 'success' and receipt['execution_protocol_completed'] is True
    assert receipt['study_plan_sha256'] == sha(ROOT / 'data/levers_v6_study_plan.json')
    assert receipt['registry_approval_sha256'] == sha(ROOT / 'data/levers_v6_registry_approval.json')
    assert receipt['artifact_id'] == 15930378851 and receipt['artifact_size_in_bytes'] == 266142748
    assert receipt['artifact_bytes_downloaded_locally_for_closure'] is False
    assert receipt['repeat_same_study_authorized'] is False
    for name, digest in receipt['reports_sha256'].items():
        assert sha(EVIDENCE / name) == digest


def test_real_terminal_receipt_refuses_repeat_before_plan_or_corpus_open(monkeypatch):
    from tools import run_levers_v6 as run
    monkeypatch.setattr(run, '_object', lambda *a: pytest.fail('closed study must fail before plan/model/corpus read'))
    with pytest.raises(ValueError, match='cannot be repeated'):
        run.check_plan()


def test_successful_engineering_receipt_is_not_quality_AB_or_held_acceptance(bundle):
    receipt, study, semantics = (bundle[k] for k in ('receipt', 'study', 'semantics'))
    assert semantics['all_pass'] is True and study['all_pass'] is True
    assert semantics['unit_regressions'] == receipt['CI_mechanical_regressions']
    assert semantics['unit_regressions']['passed'] == 1036
    assert semantics['unit_regressions']['skipped'] == 0
    assert all(semantics['meaning_tests'].values())
    assert len(semantics['features']) == 5 and study['five_token_channels_preserved'] is True
    assert receipt['combined_target_0.46_met'] is False
    assert receipt['human_AB_agreement'] is None and receipt['AB_review_completed'] is False
    assert receipt['held_opened'] is False and study['held_inference_performed'] is False
    assert receipt['runtime_promoted'] is False and study['runtime_promoted'] is False


def test_all_fresh_arms_and_exact_refits_reconcile_with_terminal_contribution_map(bundle):
    study, receipt = bundle['study'], bundle['receipt']
    assert len(study['arms']) == receipt['full_arms_completed'] == 13
    assert receipt['independent_exact_full_arm_refits'] == 13
    assert study['original_fresh_control_exact'] is True
    base = study['arms']['coordinate_control']['val']['span_level']
    assert base['f1'] == receipt['corrected_control_F1'] == receipt['historical_reference_F1']
    for name, arm in study['arms'].items():
        archived = receipt['arms'][name]
        assert arm['refit']['independent_process_exact_match'] is True
        assert {m['kind'] for m in arm['refit']['matrices']} == {'lexical', 'gate', 'head'}
        assert arm['head_rows'] == 79989
        assert arm['lexical_stdlib_parity_max_abs'] <= 1e-10 and arm['head_stdlib_parity_max_abs'] == 0.
        span = arm['val']['span_level']
        assert archived['span_TP_FP_FN'] == [span[k] for k in ('tp', 'fp', 'fn')]
        assert archived['span_F1'] == span['f1']
        if name != 'original_reference':
            c = arm['contribution_vs_coordinate_control']
            assert span['tp'] - base['tp'] == c['FN_recovered'] - c['TP_lost']
            assert span['fp'] - base['fp'] == c['FP_added'] - c['FP_removed']
            assert arm['delta_vs_coordinate_control'] == span['f1'] - base['f1']


def test_label_only_rescoring_and_all_four_raw_matrix_denominators_are_preserved(bundle):
    study = bundle['study']
    for key in ('label_only_effect_at_original_fixed_policy', 'label_only_effect_at_original_freely_selected_policy'):
        assert study[key]['original_reference'] == study[key]['corrected_reference_same_predictions']
    for arm in study['arms'].values():
        metrics = arm['val']
        assert metrics['n_pairs'] == 150
        span, token, pair, fragment = (metrics[k] for k in ('span_level', 'token_level', 'pair_existence', 'fragment_candidate_level'))
        assert span['tn'] is None and span['tp'] + span['fn'] == 49
        assert token['tp'] + token['fn'] == 1519 and token['fp'] + token['tn'] == 3445
        assert token['fpr'] <= .35
        assert pair['tp'] + pair['fn'] == 46 and pair['fp'] + pair['tn'] == 104
        assert fragment['candidate_universe_size'] == 1374
        assert sum(fragment[k] for k in ('tp', 'fp', 'fn', 'tn')) == 1374
        assert fragment['out_of_universe_predictions'] >= 0


def test_OOF_covers_TRAIN_once_and_never_mines_VAL_or_new_gold(bundle):
    mining = bundle['mining']
    assert mining['fold_sizes'] == [862, 861, 861]
    assert mining['known_document_donor_components'] == 1775
    assert len(mining['missed_gold']) == len({p['pair_id'] for p in mining['missed_gold']}) == 2584
    assert len(mining['rows_coordinates_and_gold_indices_only']) == mining['mined_candidates'] == 1714
    assert mining['counts'] == {'FP_like_negative': 1524, 'missed_gold_positive': 190}
    assert mining['VAL_mined'] is False and mining['VAL_examples_consulted'] == 0
    assert mining['new_boundary_labels_created'] is False and mining['protected_files_opened'] == []
    assert all(f['refit']['independent_process_exact_match'] for f in mining['fold_fit_reports'])
    assert bundle['receipt']['independent_exact_OOF_fold_refits'] == 3


def test_lexical_and_RuFacts_inclusion_rules_were_not_retrofitted(bundle):
    study = bundle['study']
    for name in ('lexical_context_compatibility', 'lexical_fuzzy_entities', 'lexical_phrase_coverage',
                 'lexical_idf_overlap', 'lexical_all_four'):
        assert study['arms'][name]['delta_vs_coordinate_control'] < .005
    assert study['accepted_lexical_families'] == []
    assert 'lexical_accepted_union' not in study['arms']
    assert study['RuFacts_selected_standalone'] == 'RuFacts_weak_0.1'
    for weight in (.1, .2, .3):
        arm = study['arms'][f'RuFacts_weak_{weight:.1f}']
        assert arm['delta_vs_coordinate_control'] < 0.
        assert arm['lexical_matrix']['unknown_ignored_rows'] == 1517
    assert study['RuFacts_in_combined'] == 0.
    assert 'combined_with_selected_RuFacts' not in study['arms']


def test_negative_combination_is_frozen_without_fallback_substitution_or_post_freeze_tuning(bundle):
    study, freeze, receipt = (bundle[k] for k in ('study', 'freeze', 'receipt'))
    name = study['combined_frozen_arm']
    assert name == freeze['combined_arm'] == receipt['combined_frozen_arm'] == 'combined_without_RuFacts'
    assert freeze['manifest'] == study['freeze']['manifest']
    assert freeze['combined_VAL'] == freeze['manifest']['VAL'] == study['arms'][name]['val']
    assert freeze['candidate_sha256'] == receipt['combined_candidate_sha256']
    assert freeze['post_freeze_VAL_runtime_parity'] is True
    assert freeze['tuning_after_freeze'] is False and freeze['blind_or_held_control_performed'] is False
    assert freeze['combined_target_0.46_met'] is False
    assert receipt['best_noncombined_on_corrected_reference'] == 'coordinate_control'
    assert receipt['best_observed_new_intervention'] == 'lexical_phrase_coverage'
    assert receipt['combined_span_F1'] < receipt['corrected_control_F1']
