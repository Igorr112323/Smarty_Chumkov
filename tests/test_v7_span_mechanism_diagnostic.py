# SPDX-License-Identifier: MIT
"""P1: authored IoU tables, count arithmetic and public aggregate/source reads.

No corpus, saved score/head, scientific collector, evaluator or runtime import.
"""
import ast
import json
from pathlib import Path

import pytest

from tools import v7_span_mechanism_diagnostic as diagnostic


@pytest.mark.parametrize('quality,labels,anchors,both', [
    ([[1.], [.7], [.1]], [True, True, False], [0], 0),
    ([[.5, .5], [.2, .1]], [True, False], [0, 0], 0),
    ([[1., 0.], [.5, .5], [0., 0.]], [True, True, False], [0, 1], 1),
])
def test_authored_assignment_witness_not_empirical_rate(quality, labels, anchors, both):
    roles = diagnostic.assignment_roles(quality)
    assert roles['positive_labels'] == labels
    assert roles['anchors'] == anchors
    assert roles['preferred_and_localization_lower'] == both


@pytest.mark.parametrize('invalid', [[], [[]], [[.5], [.5, .7]], [[1.1]], [[-.1]]])
def test_witness_rejects_non_iou_tables(invalid):
    with pytest.raises(ValueError):
        diagnostic.assignment_roles(invalid)


def test_sensitivity_is_only_count_arithmetic():
    cases = diagnostic.sensitivity()['cases']
    assert [(r['TP'], r['FP'], r['FN']) for r in cases] == [
        (72, 105, 141), (72, 65, 141), (93, 105, 120), (93, 65, 120)]
    assert [r['SpanF1'] for r in cases] == pytest.approx([144/390, 144/350, 186/411, 186/371])
    assert all(r['actual_tokenFPR'] is None for r in cases)


def test_only_committed_public_aggregates_and_static_sources_are_read(monkeypatch):
    original = diagnostic.read; seen = set()
    fixed = {f'{d}/{n}' for d in (diagnostic.W7, diagnostic.W8)
             for n in ('authentication.json', 'evidence-validation.json')}
    fixed |= {f'{diagnostic.ERROR}/{n}' for n in ('authentication.json', 'aggregate-validation.json', 'result.json')}

    def bounded_read(root, name):
        publication = any(name.startswith(d + '/publications/v7-wave') for d in (diagnostic.W7, diagnostic.W8))
        assert name in diagnostic.CODE or name in fixed or publication
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        seen.add(name)
        return original(root, name)

    monkeypatch.setattr(diagnostic, 'read', bounded_read)
    report = diagnostic.build()
    assert set(diagnostic.CODE) <= seen
    assert not any(name.endswith(('.npz', '.jsonl', '.pt', '.zip', '.safetensors')) for name in seen)
    assert report['decision'] == 'EVIDENCE-BLOCKED / NO NEW FIT AUTHORIZED'
    assert report['experiment_proposed'] is None and not report['promoted']
    assert all(v == 0 for v in report['safety'].values())

    # Both stdlib tuple-target spellings must preserve every static fact.
    # Extend this existing case: historical collected counts stay unchanged.
    facts = diagnostic.source_facts(diagnostic.ROOT)
    original_unparse = diagnostic.ast.unparse
    for target in ('pid, f', '(pid, f)'):
        def tuple_style(node):
            text = original_unparse(node).replace('for (pid, f) in outer.items()', 'for pid, f in outer.items()')
            return text.replace('for pid, f in outer.items()', f'for {target} in outer.items()')

        with monkeypatch.context() as patch:
            patch.setattr(diagnostic.ast, 'unparse', tuple_style)
            assert diagnostic.source_facts(diagnostic.ROOT) == facts

    # Formatting compatibility must not accept a different A/C assignment.
    assignment = b'calibration = {pid for pid, f in outer.items() if f == (fold + 1) % 5}'
    for before, after in ((b'fold + 1', b'fold + 2'), (b'% 5', b'% 6'),
                          (b'f ==', b'f !='), (b'outer.items()', b'outer.values()'),
                          (b'for pid, f', b'for f, pid'), (b'calibration =', b'other =')):
        def changed_source(root, name):
            raw = bounded_read(root, name)
            if name == 'spanver/v7_inputs.py':
                assert raw.count(assignment) == 1
                return raw.replace(assignment, assignment.replace(before, after))
            return raw

        with monkeypatch.context() as patch:
            patch.setattr(diagnostic, 'read', changed_source)
            with pytest.raises(AssertionError):
                diagnostic.source_facts(diagnostic.ROOT)


def test_no_runtime_training_network_or_subprocess_imports():
    tree = ast.parse((diagnostic.ROOT / 'tools/v7_span_mechanism_diagnostic.py').read_text())
    modules = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    modules |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert modules == {'ast', 'hashlib', 'json', 'pathlib'}
    forbidden = {'eval', 'exec', '__import__', 'compile'}
    assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in forbidden for n in ast.walk(tree))


def test_saved_aggregate_tampering_fails_before_a_decision(monkeypatch):
    original = diagnostic.read

    def changed_publication(root, name):
        raw = original(root, name)
        return raw + b' ' if '/publications/v7-wave7-targeted-selection-fold-v1--' in name else raw

    monkeypatch.setattr(diagnostic, 'read', changed_publication)
    with pytest.raises(ValueError, match='aggregate bytes differ'):
        diagnostic.build()


def test_missing_measurements_stay_null_and_anchors_are_not_pair_counts():
    report = diagnostic.build(); folds = report['published_A_C_fold_metadata']
    assert sum(f['own_A_pairs'] for f in folds) == 3 * 551
    oracle = report['A_derived_label_free_universe_oracle']
    assert (oracle['representable_gold_spans'], oracle['exact_gold_spans'], oracle['gold_spans_without_candidate_IoU_ge_half']) == (210, 201, 3)
    assert [f['existing_W8_C_gate_threshold'] for f in folds] == [.4, .4, .4, .4, None]
    assert [f['existing_W8_gate_disabled'] for f in folds] == [False] * 4 + [True]
    assert all(f['C_selected_gate_reason'] is None for f in folds)
    meta = report['dataset_metadata_context']
    assert (meta['pairs'], meta['positive_pairs'], meta['clean_pairs']) == (551, 195, 356)
    assert all(meta[k] is None for k in ('multi_span_positive_pairs', 'clean_emission_multiplicity_histogram', 'FN_exact_representable_distinct_pair_counts'))
    historical = report['historical_FULL5_context_ONLY_NOT_decision_evidence']
    assert historical['distinct_clean_emitting_pairs_from_independent_pair_existence_FP_field_NOT_span_FP'] == {
        'frozen': 81, 'W7_ranker': 82, 'W7_frozen_gate': 79, 'W8_fixed_gate': 77}
    for row in report['A_C_stage_loss']:
        assert row['score_threshold_loss'] is row['NMS_count_min_length_loss'] is row['pair_gate_loss'] is None
    assert all(r['IoU_ge_half_and_exact_rank_stats'] is None for r in report['A_C_rank_margin_statistics'])
    assert report['A_C_clean_vs_positive_score_quantiles_AUROC_AUPRC_high_score_candidate_rates'] is None
    assert report['unsupported_addition_exact_vs_hard_negative_feature_profiles'] is None


def test_bounded_aggregate_is_reproducible_without_scoring():
    raw = diagnostic.encode(diagnostic.build())
    assert len(raw) <= 65536
    assert raw == (diagnostic.ROOT / diagnostic.OUT).read_bytes()
    parsed = json.loads(raw)
    assert all(not a['payload_opened'] for a in parsed['native_artifact_lineage_metadata_NOT_consumed_payloads'])

    def aggregate_only(value):
        if isinstance(value, dict):
            assert not {'pair_id', 'model_output', 'document_text', 'coordinates', 'probabilities', 'spans'} & value.keys()
            for child in value.values(): aggregate_only(child)
        elif isinstance(value, list):
            for child in value: aggregate_only(child)

    aggregate_only(parsed)
    assert len((diagnostic.ROOT / 'docs/reports/p1-span-mechanism-diagnosis.md').read_text().splitlines()) <= 250
    with pytest.raises(ValueError):
        diagnostic.encode({'not_a_valid_metric': float('nan')})
