"""Authored-only tests of the new direct authority; no source IO or fitting."""
from copy import deepcopy
import csv
import io
import json

import pytest
import yaml

from tools import v7_parallel_product_sweep as r
from tools.protocol_common import sha256, write_json
from tools.auto_v6_evidence import no_plaintext
from spanver import v7_product_sweep as s
from tests.test_v7_product_sweep import data


def plan():
    return json.loads((r.ROOT / r.PLAN).read_text())


def test_sealed_parallel_amendment_preserves_every_original_pin_and_scientific_choice():
    p = plan()
    assert r.validate(p)['parallel_token_answer_sweep_without_complete_wave6_authorized']
    original = json.loads((r.ROOT / p['original_preregistration_path']).read_text())
    assert original['execution_sealed'] is False and original['actual_complete_wave6'] is None
    assert p['actual_complete_wave6'] is None
    assert p['new_fits_authorized'] is False
    assert len(p['frozen_source_files_sha256']) == 219
    assert sha256(r.ROOT / p['original_preregistration_path']) == p['original_preregistration_sha256']


@pytest.mark.parametrize('field', ['profiles', 'threshold_grid', 'bootstrap', 'selection_tie_order',
                                    'required_pairs', 'geometry', 'answer_positive_negative_denominators'])
def test_parallel_authority_never_changes_saved_sources_or_registered_objective(field):
    p = plan()
    p[field] = None
    with pytest.raises(ValueError, match='same preregistered'):
        r.validate(p)


def test_unsealed_or_unrelated_run_rejected_before_any_api_or_payload_io(monkeypatch):
    def forbidden(*_a, **_k):
        raise AssertionError('no API or payload permitted')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='first-attempt'):
        r.guard(plan(), api=forbidden)
    p = plan(); p['execution_sealed'] = False
    with pytest.raises(ValueError, match='explicit sealed'):
        r.validate(p)


def env(monkeypatch):
    for key, value in {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
        'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_REPOSITORY': r.a.REPOSITORY,
        'GITHUB_REF': 'refs/heads/' + r.a.BRANCH, 'GITHUB_RUN_ID': '111',
        'GITHUB_SHA': 'a'*40, 'SPANVER_SOURCE_SHA': 'a'*40, 'SPANVER_ACCEPTANCE': '1',
        'SPANVER_PRODUCT_PARALLEL_PLAN_SHA256': sha256(r.ROOT / r.PLAN)}.items():
        monkeypatch.setenv(key, value)


def test_actual_native_full_wave_success_not_required_but_one_exact_dispatch_is(monkeypatch):
    env(monkeypatch)
    current = {'id': 111, 'path': r.WORKFLOW, 'display_title': r.TITLE, 'head_sha': 'a'*40,
               'head_branch': r.a.BRANCH, 'event': 'workflow_dispatch', 'run_attempt': 1}
    calls = []
    def api(path):
        calls.append(path)
        return {'total_count': 1, 'workflow_runs': [current]} if '/runs?' in path else current
    r.guard(plan(), api=api)
    assert len(calls) == 2 and not any('49164061914' in x for x in calls)
    duplicate = lambda path: {'total_count': 2, 'workflow_runs': [current, current]} if '/runs?' in path else current
    with pytest.raises(ValueError, match='one parallel'):
        r.guard(plan(), api=duplicate)


def test_exact_aggregate_csv_all_thresholds_and_every_FPR_eligible_point():
    rows, scores = data()
    ds = {row['pair_id']: deepcopy(s.native.CONFIGS[0]) for row in rows}
    curve = s.exact_curve(rows, scores, ds)['curve']
    files = r.public_tables([p['threshold'] for p in curve], [p['counts'] for p in curve], profile=r.base.PROFILE_ORDER[0])
    all_rows = list(csv.DictReader(io.StringIO(files['all-thresholds.csv'])))
    assert len(all_rows) == len(curve) and all_rows[0]['threshold'] == 'abstain'
    for level in s.TARGETS:
        filtered = list(csv.DictReader(io.StringIO(files[level + '-all-FPR-le-0_40.csv'])))
        expected = [p for p in curve if p['metrics'][level]['fpr'] <= .40]
        assert len(filtered) == len(expected)
        for row, point in zip(filtered, expected):
            assert row['threshold'] == ('abstain' if point['threshold'] is None else repr(point['threshold']))
            assert float(row[level + '_fpr']) <= .40
            assert int(row['token_level_tp']) == point['metrics']['token_level']['tp']
        assert files[level + '-F1-FPR.svg'].startswith('<svg ')
    joined = ''.join(files.values())
    assert not any(row['model_output'] in joined for row in rows)
    assert not any(row['pair_id'] in joined for row in rows)


def test_curve_publication_contains_aggregate_counts_but_no_row_order_or_raw_matrix(tmp_path, monkeypatch):
    rows, scores = data()
    ds = {row['pair_id']: deepcopy(s.native.CONFIGS[0]) for row in rows}
    curve = s.exact_curve(rows, scores, ds)['curve']
    profile = r.base.PROFILE_ORDER[0]
    write_json(tmp_path / profile / 'pooled-OOF-development/curve.json', curve)
    monkeypatch.setattr(r, 'OUT', tmp_path)
    from tools import stage1_evidence
    captured = []
    monkeypatch.setattr(stage1_evidence, 'publish', captured.append)
    r.publish_curve(profile)
    report = captured[0]
    no_plaintext(report)
    assert report['aggregate_curve_totals'] == [p['counts'] for p in curve]
    assert len(report['public_files']) == 5
    assert not any(k in report for k in ('pair_id_order', 'raw_matrix', 'predictions'))
    assert all((tmp_path / 'aggregate-curves' / profile / k).is_file() for k in report['public_files'])


def test_native_adopted_audit_must_be_exact_completed_full5_and_structurally_identical(tmp_path, monkeypatch):
    p = plan()
    evidence = json.loads((r.ROOT / p['adopted_report_path']).read_text())
    monkeypatch.setattr(r.base, 'downloaded', lambda spec: tmp_path)
    monkeypatch.setattr(r, 'OUT', tmp_path / 'out')
    monkeypatch.setattr(r, '_PUBLISH', lambda *_a: None)
    write_json(tmp_path / 'adopted-audit.json', evidence)
    assert r.verify_adopted(p)['complete_wave6'] is False
    evidence['diagnostic_completed_folds'] = [0, 1, 2, 3]
    write_json(tmp_path / 'adopted-audit.json', evidence)
    with pytest.raises(ValueError, match='actual raw-audited'):
        r.verify_adopted(p)


def test_workflow_parallel_dispatch_without_legal_or_self_dependencies():
    workflow = yaml.safe_load((r.ROOT / r.WORKFLOW).read_text())
    jobs = workflow['jobs']
    assert jobs['registration_only']['if'] == "github.event_name == 'push'"
    assert len(jobs['registration_only']['steps']) == 1
    assert jobs['saved_FULL5_scores']['if'] == "github.event_name == 'workflow_dispatch'"
    assert 'needs' not in jobs['saved_FULL5_scores']
    commands = [step['run'] for step in jobs['saved_FULL5_scores']['steps'] if 'run' in step]
    guard = next(i for i, cmd in enumerate(commands) if cmd.endswith('--guard'))
    pip = next(i for i, cmd in enumerate(commands) if 'pip install' in cmd)
    assert guard < pip and workflow['concurrency']['cancel-in-progress'] is False
    assert not any(x in '\n'.join(commands) for x in ('--rerun', 'v7_frozen_val', 'v7_wave5_val', 'torch', 'fit --'))
