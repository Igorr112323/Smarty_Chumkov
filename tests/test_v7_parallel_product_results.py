"""Reconstruct actual aggregate curves; never open corpus or raw CI matrices."""
import csv
from hashlib import sha256 as sha
import json
from pathlib import Path

import pytest

from tools import v7_parallel_product_sweep as r
from tools.auto_v6_evidence import no_plaintext

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / 'docs/reports/v7-evidence/parallel-token-answer-sweep'


def test_actual_run_is_manual_success_attempt1_not_registration_echo():
    proof = json.loads((EVIDENCE / 'authentication.json').read_text())
    run = proof['run']
    assert (run['id'], run['head_sha'], run['event'], run['status'], run['conclusion'], run['run_attempt']) == (
        49176255194, '0b77a6928666095b2fa75ef42e7247cee60a4f35', 'workflow_dispatch', 'completed', 'success', 1)
    assert run['path'] == r.WORKFLOW
    assert len(proof['source_bound_payloads']) == 6
    assert proof['raw_text_or_per_pair_matrices_downloaded'] is False


@pytest.mark.parametrize('profile,total,tokens,answers', [
    ('frozen-TV0-e6', 9106, 315, 531), ('lexical-native-frozen', 7759, 263, 445),
    ('mixed-gbm-small-base-boundary', 9932, 316, 564), ('mixed-gbm-base-boundary', 9874, 309, 494)])
def test_entire_actual_curve_and_every_eligible_point_reconstructs_native_SHA(profile, total, tokens, answers):
    path = EVIDENCE / profile
    report = json.loads((path / 'aggregate-curve.json').read_text())
    no_plaintext(report)
    assert len(report['thresholds']) == total
    points = [{'threshold': t, 'metrics': r.s.measured(c), 'counts': c}
              for t, c in zip(report['thresholds'], report['aggregate_curve_totals'])]
    native = (json.dumps(points, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
    assert sha(native).hexdigest() == report['native_full_curve_json_sha256']
    files = r.public_tables(report['thresholds'], report['aggregate_curve_totals'], profile=profile)
    for name, value in files.items():
        raw = (path / name).read_bytes()
        assert raw == value.encode('utf-8')
        assert {'sha256': sha(raw).hexdigest(), 'bytes': len(raw)} == report['public_files'][name]
    for level, count in [('token_level', tokens), ('pair_existence', answers)]:
        with (path / (level+'-all-FPR-le-0_40.csv')).open(newline='') as source:
            filtered = list(csv.DictReader(source))
        assert len(filtered) == count == sum(p['metrics'][level]['fpr'] <= .40 for p in points)
        assert all(float(row[level+'_fpr']) <= .40 for row in filtered)
    assert all(c[3]+c[5] == 7396 and c[4]+c[6] == 13440 and c[7]+c[9] == 195 and c[8]+c[10] == 356
               for c in report['aggregate_curve_totals'])


def test_original_honest_and_development_are_separate_and_answer_budget_is_not_token_budget():
    report = json.loads((EVIDENCE / 'result.json').read_text())
    assert report['new_encoder_lexical_IDF_or_meta_fits'] == report['model_or_generator_inference_calls'] == 0
    assert report['VAL_authorized'] is report['VAL_opened'] is report['held_opened'] is False
    f = report['profiles']['frozen-TV0-e6']
    original = f['original_frozen_policy_FULL5']['token_level']
    assert (original['tp'], original['fp'], original['fn'], original['tn']) == (4431, 4211, 2965, 9229)
    honest = f['honest_C_only_FULL5']
    assert set(honest['token_level']['C_selected_thresholds_by_fold']) == set(map(str, range(5)))
    assert honest['token_level']['target_met_on_actual_FULL5'] is True
    assert honest['pair_existence']['metrics']['token_level']['fpr'] > .40
    assert honest['pair_existence']['metrics']['pair_existence']['fpr'] <= .40
    mixed = report['profiles']['mixed-gbm-base-boundary']['honest_C_only_FULL5']['token_level']
    assert mixed['metrics']['token_level']['f1'] < .50 and mixed['target_met_on_actual_FULL5'] is False
    assert report['profiles']['mixed-gbm-small-base-boundary']['product_development_profiles']['token_level']['target_met_on_observed_population'] is False
