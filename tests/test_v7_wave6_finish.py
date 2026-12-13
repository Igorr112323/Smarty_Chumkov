"""Authored final-run admission, independent-DAG and truthful-closure regressions."""
from copy import deepcopy
import json
from pathlib import Path

import pytest
import yaml

from tools import v7_wave6_finish as r, v7_wave6_finish_successor as successor
from tools.protocol_common import sha256
from tools.auto_v6_evidence import no_plaintext
from tests.test_v7_wave6_recovery import ci

ROOT = Path(__file__).resolve().parent.parent


def plan(): return json.loads((ROOT / r.PLAN).read_text())


def raw_report():
    aggregates = json.loads((ROOT / 'docs/reports/v7-evidence/learning-wave6-recovery/actual-recovery-aggregates.json').read_text())
    return deepcopy(next(x['report'] for x in aggregates['payloads'] if x['report']['schema'] == 'v7-wave6-three-branch-common-OOF-v1'))


def test_final_registration_leaves_all219_old_pins_and_original_numerical_recipes_intact():
    p = plan(); inherited, authority = r.validate_registration(p)
    assert len({**inherited['files_sha256'], **inherited['recovery_files_sha256']}) == 219
    assert p['recipe'] == inherited['recipe'] and p['self_training'] == inherited['self_training']
    assert p['legal_generation_parameters'] == inherited['legal_generation_parameters']
    assert len(p['original_self_failures']) == 16 and p['allowed_self_label_retry_shards'] == []
    assert p['newly_scheduled_encoder_fits_NOT_completed']['self_training'] == 20
    assert authority['maximum_finishing_scientific_dispatches'] == 1


@pytest.mark.parametrize('field', ['recipe', 'self_training', 'matched_schedule', 'source_runs', 'external_artifacts',
                                    'legal_generation_parameters', 'finish_files_sha256', 'original_self_failures', 'input_admissibility_policy'])
def test_no_silent_data_logic_minimum_source_or_frozen_reader_change(field):
    p = plan(); p[field] = {}
    with pytest.raises(ValueError): r.validate_registration(p)


@pytest.mark.parametrize('field', ['VAL_authorized', 'held_authorized'])
def test_final_closure_and_assembly_never_authorize_closed_data(field):
    p = plan(); p[field] = True
    with pytest.raises(ValueError): r.validate_registration(p)


def test_local_guard_refuses_before_API_or_source_access(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='first-attempt'):
        r.scope(api=lambda *_: (_ for _ in ()).throw(AssertionError('API forbidden')))


def test_one_exact_final_dispatch_is_required_not_a_favorable_retry(monkeypatch):
    p = plan(); ci(monkeypatch, 123, 'a'*40)
    monkeypatch.setenv('SPANVER_FINISH_PLAN_SHA256', sha256(ROOT / r.PLAN))
    current = {'id': 123, 'path': r.WORKFLOW, 'display_title': r.TITLE, 'head_sha': 'a'*40,
        'head_branch': r.a.BRANCH, 'run_attempt': 1, 'event': 'workflow_dispatch'}
    def api(path):
        if '/runs?' in path: return {'total_count': 1, 'workflow_runs': [current]}
        if path.endswith('/123'): return current
        head = p['parent_head_sha'] if path.endswith('/'+str(p['parent_run_id'])) else p['terminal_recovery_head_sha']
        return {'head_sha': head, 'head_branch': r.a.BRANCH, 'run_attempt': 1, 'status': 'completed'}
    assert r.scope(api=api)[1]['registration'] == p['registration']
    def duplicate(path):
        return {'total_count': 2, 'workflow_runs': [current, current]} if '/runs?' in path else api(path)
    with pytest.raises(ValueError, match='ONE finishing'): r.scope(api=duplicate)


def test_failed_branches_are_explicitly_closed_with_null_metrics_not_fabricated_negatives(monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '123'); monkeypatch.setenv('GITHUB_SHA', 'a'*40)
    result = r.terminal_result(raw_report(), [{'stage': 'legal-source', 'reason_code': 'AUTHORED_ALTERNATIVE_READER_FAIL'},
                                            {'stage': 'self-admit', 'reason_code': 'AUTHORED_QC_INFEASIBLE'}])
    assert result['wave6_closed'] and not result['complete_wave6'] and not result['all_scientific_branches_complete']
    assert result['branches']['legal']['status'] == result['branches']['self_training']['status'] == 'FAILED'
    assert result['branches']['legal']['failure_kind'] == 'TECHNICAL_FAIL'
    assert all(branch['failed_or_missing_lane_metrics'] is None for branch in result['branches'].values())
    assert len(result['accepted_FULL5_summaries']) == 2 and result['raw_missing_entries_retained']
    assert not result['strictly_above_0_372']
    assert 'START_NEXT_LEVERS' in result['one_line_verdict']
    assert result['human_human_agreement'] is result['proven_annotation_ceiling'] is None
    no_plaintext(result)
    assert '|legal|—|—|—|FAILED TECHNICAL_FAIL' in r.table(result)


@pytest.mark.parametrize('span,fpr,passed', [(.372, .4, False), (.372000001, .4, True), (.4, .4000000001, False)])
def test_independent_complete_self_arm_can_trigger_assembly_while_legal_FAILS(monkeypatch, span, fpr, passed):
    monkeypatch.setenv('GITHUB_RUN_ID', '123'); monkeypatch.setenv('GITHUB_SHA', 'a'*40)
    raw = raw_report(); lane = next(s for s in raw['summaries'] if s['lane'] == 'self_training')
    actual = deepcopy(next(s for s in raw['summaries'] if s['lane'] == 'mixed-gbm-base-boundary'))
    lane.update(actual); lane['lane'] = 'self_training'
    for point in lane['arms'].values(): point.update(SpanF1=span, tokenFPR=fpr)
    raw['actual_completed_encoder_fits']['self_training'] = 20
    result = r.terminal_result(raw, [{'stage': 'legal-source', 'reason_code': 'AUTHORED_FAIL'}])
    assert result['strictly_above_0_372'] is passed
    assert result['branches']['legal']['status'] == 'FAILED'
    assert result['branches']['self_training']['status'] == 'COMPLETE_FULL5'
    assert not result['VAL_authorized'] and not result['held_authorized']
    assert ('ASSEMBLE_EXISTING' in result['next_step']) is passed


def test_partial_folds_or_unfinished_raw_fit_count_cannot_be_accepted_as_complete(monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID', '123'); monkeypatch.setenv('GITHUB_SHA', 'a'*40)
    raw = raw_report(); raw['actual_completed_encoder_fits']['self_training'] = 19
    lane = next(s for s in raw['summaries'] if s['lane'] == 'self_training')
    lane.update(deepcopy(next(s for s in raw['summaries'] if s['lane'] == 'mixed-gbm-base-boundary')))
    lane['lane'] = 'self_training'
    for point in lane['arms'].values(): point.update(SpanF1=.9, tokenFPR=.1)
    result = r.terminal_result(raw, [])
    assert result['branches']['self_training']['status'] == 'FAILED'
    assert not result['strictly_above_0_372']
    assert all(s['lane'] != 'self_training' for s in result['accepted_FULL5_summaries'])


@pytest.mark.parametrize('mutation', ['mixed_partial', 'missing_diagnostic', 'changed_gold_count'])
def test_even_failed_branch_closure_must_retain_actual_accepted_FULL5_and_all_gold(mutation):
    raw = raw_report()
    if mutation == 'mixed_partial': next(s for s in raw['summaries'] if s['lane'].startswith('mixed-'))['completed_folds'] = [0, 1, 2, 3]
    elif mutation == 'missing_diagnostic': raw['diagnostic_completed_folds'] = [0, 1, 2, 3]
    else: raw['annotation_consistency_diagnostic']['original_gold_spans_retained'] = 212
    with pytest.raises(ValueError, match='accepted actual FULL5'): r.terminal_result(raw, [])


def test_frozen_matcher_error_decomposition_is_exhaustive_and_does_not_claim_causality():
    rows = [{'pair_id': 'a', 'split': 'train', 'spans': [{'start': 0, 'end': 4, 'type': 'x'}, {'start': 10, 'end': 14, 'type': 'y'}]},
            {'pair_id': 'b', 'split': 'train', 'spans': []}]
    predictions = {'a': [], 'b': [{'start': 1, 'end': 2}]}
    result, journal = successor.decomposition(rows, predictions, {'a': [[0, 4]], 'b': [[1, 2]]})
    assert result['counts']['FN'] == 2 and result['counts']['FP'] == 1
    assert result['counts']['FN_no_native_candidate_reaches_IoU_0_5'] == 1
    assert result['counts']['FN_candidate_representable_but_not_matched'] == 1
    assert result['counts']['FP_spans_on_gold_clean_answers'] == 1
    assert len(journal) == 2 and not result['causal_data_bottleneck_or_human_ceiling_claimed']
    no_plaintext(result)
    decision = successor.choose_levers(result['counts'])
    assert 'CANDIDATE_BOUNDARY' in decision['prioritized_new_levers'][0]
    counts = dict(result['counts']); counts['FN_candidate_representable_but_not_matched'] = 5
    assert 'LOCALIZATION_AND_HARD_NEGATIVE' in successor.choose_levers(counts)['prioritized_new_levers'][0]


def test_workflow_legal_and_self_independent_collector_always_and_automatic_successor():
    workflow = yaml.safe_load((ROOT / r.WORKFLOW).read_text()); jobs = workflow['jobs']
    assert jobs['registration_only']['if'] == "github.event_name == 'push'"
    assert jobs['admit']['if'] == "github.event_name == 'workflow_dispatch'"
    assert jobs['legal_source']['needs'] == jobs['self_admit']['needs'] == ['admit']
    assert jobs['collect']['if'] == "always() && github.event_name == 'workflow_dispatch'"
    assert jobs['self_labels']['needs'] == ['self_admit'] and jobs['self_labels']['strategy']['matrix']['shard'] == list(range(16))
    assert {'legal_meta', 'self_meta', 'self_admit', 'self_labels', 'legal_source'} <= set(jobs['collect']['needs'])
    assert jobs['assemble']['needs'] == jobs['successor']['needs'] == ['collect']
    assert "outputs.assemble == 'true'" in jobs['assemble']['if']
    assert "outputs.assemble != 'true'" in jobs['successor']['if']
    assert 'self_pool' not in jobs and 'diagnostics' not in jobs and 'combinations' not in jobs
    assert workflow['concurrency']['cancel-in-progress'] is False
    for name, job in jobs.items():
        if name == 'registration_only' or 'uses' in job: continue
        commands = [s['run'] for s in job['steps'] if 'run' in s]
        guard = next(i for i, command in enumerate(commands) if command.endswith('--stage guard'))
        pip = next(i for i, command in enumerate(commands) if 'pip install' in command)
        assert guard < pip
        assert not any(x in '\n'.join(commands) for x in ('--stage self-pool', '--stage combinations', '--stage diagnostics', 'v7_frozen_val'))


def test_all19_fit_sections_use_same_stateful_reader_and_have_unique_small_status_artifacts():
    workflow = yaml.safe_load((ROOT / r.FIT_WORKFLOW).read_text())
    assert len(workflow['jobs']) == 19
    status_names = set()
    for section in range(19):
        job = workflow['jobs'][f's{section:02}']
        commands = [s['run'] for s in job['steps'] if 'run' in s]
        assert any(cmd.endswith(f'--section {section}') and 'v7_wave6_finish.py --stage fit ' in cmd for cmd in commands)
        assert next(i for i,c in enumerate(commands) if c.endswith('--stage guard')) < next(i for i,c in enumerate(commands) if 'pip install' in c)
        status = next(s for s in job['steps'] if s.get('with', {}).get('name', '').startswith('v7-finish-status-'))
        assert '${{ inputs.outer }}' in status['with']['name'] and '${{ inputs.lane }}' in status['with']['name']
        status_names.add(status['with']['name'])
        if section: assert job['needs'] == [f's{section-1:02}']
    assert len(status_names) == 19


def test_alternative_activation_is_only_in_new_process_and_never_edits_old_sources(monkeypatch):
    from tools import v7_legal_transport as transport, v7_legal_python_archive as alternative
    from tools import v7_wave6_readonly_trace as safe
    before = sha256(ROOT/'tools/v7_legal_transport.py')
    monkeypatch.setattr(r.recovery, 'activate', lambda plan: None)
    for obj, name in [(r.c, 'PLAN'), (r.a, 'COMMON_PLAN'), (r.a, 'approved_scope'),
                       (transport, 'source_job'), (safe, 'SOURCES')]:
        monkeypatch.setattr(obj, name, getattr(obj, name))
    r.activate(plan())
    assert transport.source_job is alternative.source_job and r.a.approved_scope is r.scope
    assert r.c.PLAN == r.PLAN and sha256(ROOT/'tools/v7_legal_transport.py') == before
