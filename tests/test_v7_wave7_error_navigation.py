"""Authored-only next-wave audit and authenticated terminal-evidence regressions."""
from copy import deepcopy
import json
from pathlib import Path

import pytest
import yaml

from tools import v7_wave7_error_navigation as r
from tools.protocol_common import sha256, write_json
from tools.auto_v6_evidence import no_plaintext


def plan(): return json.loads((r.ROOT / r.PLAN).read_text())


def test_sealed_successor_preserves_every_executed_source_and_no_new_fit_or_replay():
    p = plan(); final, product, closed = r.validate(p)
    assert len(p['inherited_files_sha256']) == 245
    assert p['inherited_files_sha256'] == r.inherited_inventory(final, product)
    assert closed['wave6_closed'] and not closed['complete_wave6']
    assert all(p[k] is False for k in r.DISALLOWED)
    assert not closed['VAL_authorized'] and not closed['held_authorized']
    assert sha256(r.ROOT / r.finish.PLAN) == '5664ba527940c53e8bb4aed2bd96fcf714257923d961cb9884a06bef9df296cf'


@pytest.mark.parametrize('field', list(r.DISALLOWED))
def test_saved_analysis_cannot_be_reinterpreted_as_fit_or_closed_data_permission(field):
    p = plan(); p[field] = True
    with pytest.raises(ValueError, match='read-only successor'): r.validate(p)


@pytest.mark.parametrize('field', ['files_sha256', 'inherited_files_sha256', 'actual_terminal_artifact',
                                    'native_legal_transport_observation', 'immutable_plans_sha256'])
def test_cannot_omit_immutable_evidence_or_substitute_sources(field):
    p = plan(); p[field] = {}
    with pytest.raises(ValueError): r.validate(p)


def test_no_context_or_unbound_plan_means_no_API_or_payload_IO(monkeypatch):
    forbidden = lambda *_: (_ for _ in ()).throw(AssertionError('no API'))
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='first-attempt'): r.guard(plan(), api=forbidden)
    env(monkeypatch); monkeypatch.setenv('SPANVER_WAVE7_AUDIT_PLAN_SHA256', 'b'*64)
    with pytest.raises(ValueError, match='plan binding'): r.guard(plan(), api=forbidden)


def env(monkeypatch):
    for key, value in {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
        'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_REPOSITORY': r.a.REPOSITORY,
        'GITHUB_REF': 'refs/heads/' + r.a.BRANCH, 'GITHUB_RUN_ID': '111',
        'GITHUB_SHA': 'a'*40, 'SPANVER_SOURCE_SHA': 'a'*40, 'SPANVER_ACCEPTANCE': '1',
        'SPANVER_WAVE7_AUDIT_PLAN_SHA256': sha256(r.ROOT / r.PLAN)}.items(): monkeypatch.setenv(key, value)


def actual_api():
    p = json.loads((r.ROOT / r.AUTH_REPORT).read_text()); old = p['run']
    jobs = {job['id']: job for job in p['jobs']}
    current = {'id': 111, 'path': r.WORKFLOW, 'display_title': r.TITLE, 'head_sha': 'a'*40,
               'head_branch': r.a.BRANCH, 'event': 'workflow_dispatch', 'run_attempt': 1}
    def api(path):
        if '/runs?' in path: return {'total_count': 1, 'workflow_runs': [current]}
        if path == 'actions/runs/111': return current
        if path == 'actions/runs/'+str(r.FINAL_RUN): return old
        if path.startswith('actions/jobs/'): return jobs[int(path.rsplit('/', 1)[-1])]
        raise AssertionError(path)
    return api


def test_actual_failed_predecessor_is_allowed_but_successful_collector_and_skipped_successor_are_required(monkeypatch):
    env(monkeypatch); api = actual_api(); r.guard(plan(), api=api)
    def wrong(path):
        value = deepcopy(api(path))
        if path == 'actions/jobs/'+str(r.FINAL_COLLECTOR): value['conclusion'] = 'failure'
        return value
    with pytest.raises(ValueError, match='successful collector'): r.guard(plan(), api=wrong)
    def already_executed(path):
        value = deepcopy(api(path))
        if path == 'actions/jobs/'+str(r.SKIPPED_SUCCESSOR): value['conclusion'] = 'success'
        return value
    with pytest.raises(ValueError, match='never completed'): r.guard(plan(), api=already_executed)


def test_duplicate_dispatch_is_not_a_mechanical_successor(monkeypatch):
    env(monkeypatch); api = actual_api()
    def duplicate(path):
        value = api(path)
        if '/runs?' in path: return {'total_count': 2, 'workflow_runs': value['workflow_runs']*2}
        return value
    with pytest.raises(ValueError, match='one saved-prediction'): r.guard(plan(), api=duplicate)


def data():
    return [
        {'pair_id': 'authored-match', 'split': 'train', 'spans': [{'start': 0, 'end': 4, 'type': 'x'}]},
        {'pair_id': 'authored-FN', 'split': 'train', 'spans': [{'start': 0, 'end': 4, 'type': 'x'}, {'start': 10, 'end': 19, 'type': 'y'}]},
        {'pair_id': 'authored-clean', 'split': 'train', 'spans': []},
    ], {
        'authored-match': [{'start': 0, 'end': 4}, {'start': 0, 'end': 4}, {'start': 4, 'end': 8}, {'start': 10, 'end': 13}],
        'authored-FN': [], 'authored-clean': [{'start': 0, 'end': 2}],
    }, {'authored-match': [[0, 4]], 'authored-FN': [[0, 4]], 'authored-clean': [[0, 2]]}


def test_every_FP_and_FN_is_accounted_with_actual_frozen_order_including_duplicate_matches():
    rows, predictions, coordinates = data()
    summary, journal = r.detailed_decomposition(rows, predictions, coordinates)
    counts = summary['counts']; assert [counts[k] for k in ('TP', 'FP', 'FN')] == [1, 4, 2]
    assert list(summary['FP_classes'].values()) == [1, 1, 1, 1]
    assert counts['FN_candidate_representable_but_not_matched'] == counts['FN_no_native_candidate_reaches_IoU_0_5'] == 1
    assert summary['matched_prediction_IoU_histogram'] == {'IoU_1': 1}
    assert summary['unmatched_gold_best_native_candidate_IoU_histogram'] == {'IoU_1': 1, 'IoU_0': 1}
    assert len(journal) == 6
    no_plaintext(summary)
    assert not summary['causal_data_bottleneck_or_human_ceiling_claimed']
    with pytest.raises(ValueError, match='private'): no_plaintext(journal[0]['gold_span'] | {'pair_id': 'private-example'})


@pytest.mark.parametrize('mutation', ['duplicate_row', 'wrong_population', 'protected_split'])
def test_no_duplicate_partial_or_closed_target_rows_in_an_analysis(mutation):
    rows, predictions, coords = data()
    if mutation == 'duplicate_row': rows.append(rows[0])
    elif mutation == 'wrong_population': predictions.pop('authored-match')
    else: rows[0]['split'] = 'held'
    with pytest.raises(ValueError): r.detailed_decomposition(rows, predictions, coords)


def test_both_frozen_and_new_arm_rankings_are_preserved_not_mislabelled_as_global_best():
    _, product, closed = r.validate(plan())
    best, points = r.best_primary_points(product['original_FULL5_metrics'])
    assert best['profile'] == 'frozen-TV0-e6' and best['SpanF1'] == 0.36923076923076925
    assert len(points) == 4 and not any(p['SpanF1'] > .372 for p in points)
    assert closed['best_eligible_arm']['SpanF1'] == 0.35883905013192613
    assert closed['branches']['legal']['status'] == closed['branches']['self_training']['status'] == 'FAILED'
    assert all(b['failed_or_missing_lane_metrics'] is None for b in closed['branches'].values())


def test_actual_QC_all16_causes_and_one_U0306_row_are_not_guessed_or_collapsed_to_coverage():
    q = json.loads((r.ROOT / 'docs/reports/v7-evidence/learning-wave6-final/actual-self-input-QC.json').read_text())
    assert [q[k] for k in ('original_isolated_rows', 'eligible_rows', 'quarantined_rows')] == [2605, 2604, 1]
    assert not q['all16_old_failures_are_diagnosed_coverage_class']
    assert q['omitted_codepoint_occurrence_counts'] == {'base/document_text/U+0306': 2, 'small/document_text/U+0306': 2}
    failures = q['original_shard_failures']
    assert len(failures) == 16
    assert failures['6']['known_constant_error_message'] == 'unmapped nonspace source characters; no silent truncation/normalization'
    other = [failures[str(i)]['known_constant_error_message'] for i in range(16) if i != 6]
    assert other == ['finite ordered untruncated teacher answer-token scores required']*15
    no_plaintext(q)


def test_native_archive_observation_never_invents_missing_guard_disjunct(tmp_path, monkeypatch):
    monkeypatch.setattr(r.saved, 'downloaded', lambda spec: tmp_path)
    write_json(tmp_path/'alternative-reader-observation.json', {
        'schema': 'v7-legal-alternative-format-observation-before-parse-v1',
        'first_six_archive_bytes_hex': '504b0708504b',
        'observed_original_volume_sha256': {str(i): 'a'*64 for i in range(5)},
        'XML_parsed': False, 'source_bytes_mutated': False, 'CLI_7z_called': False})
    report = r.native_legal_observation(plan())
    assert report['which_disjunct_failed_not_recorded_in_native_observation']
    assert report['same_content_output_SHA_not_reached'] and not report['new_source_intake_extraction_or_retry']
    assert not report['XML_parsed']
    no_plaintext(report)


def test_independent_next_wave_job_is_not_transitively_skipped_by_failed_predecessors():
    workflow = yaml.safe_load((r.ROOT / r.WORKFLOW).read_text()); jobs = workflow['jobs']
    assert set(jobs) == {'registration_only', 'error_navigation'}
    job = jobs['error_navigation']; assert 'needs' not in job
    assert job['if'] == "github.event_name == 'workflow_dispatch'"
    assert jobs['registration_only']['if'] == "github.event_name == 'push'"
    commands = [s['run'] for s in job['steps'] if 'run' in s]
    assert next(i for i,c in enumerate(commands) if c.endswith('--guard')) < next(i for i,c in enumerate(commands) if 'pip install' in c)
    assert not any(x in '\n'.join(commands) for x in ('gh run rerun', 'gh workflow run', '--stage fit', '--stage collect', 'v7_parallel_product_sweep.py'))
    assert workflow['concurrency']['cancel-in-progress'] is False
    assert all(s['if'] == 'always()' for s in job['steps'] if s.get('uses') == 'actions/upload-artifact@v4')
