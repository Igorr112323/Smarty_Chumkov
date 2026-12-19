# SPDX-License-Identifier: MIT
"""Authored policies/packets only; no real corpus, model, artifact or API IO."""
from copy import deepcopy
import json
import os

import numpy as np
import pytest
import yaml

from tools import v7_wave8_fixed_policy_gate as w
from tools.protocol_common import sha256, write_json, provenance
from spanver.v7_inputs import digest, nested_graph
from spanver import v7_selection_repair as repair
from spanver.v7_candidate_stacking import CONFIGS, decode_policy
from tools.v7_diagnostics import fast_counts
from test_v7_wave2 import population, scores


def plan(): return json.loads((w.ROOT / w.PLAN).read_text())


def fixture():
    rows = population()[:2]; rows[1]['spans'] = []
    coordinates = scores(rows[0])[1]['coordinates']; gold = rows[0]['spans'][0]
    values = {r['pair_id']: {'coordinates': coordinates,
        'probabilities': [.9 if c == [gold['start'], gold['end']] else .01 for c in coordinates]} for r in rows}
    gate = {rows[0]['pair_id']: .9, rows[1]['pair_id']: .1}
    original = {'threshold': .5, 'decoder': CONFIGS[0]}
    return rows, values, gate, original


def test_new_wave_is_zero_fit_and_inherits_every_actual_parent_pin():
    p = plan(); source = w.validate(p)
    assert p['configuration'] == w.CONFIG and not p['new_fits_authorized']
    assert p['parent_plan_sha256'] == sha256(w.ROOT / w.parent.PLAN)
    assert all(p['inherited_files_sha256'][k] == v for k, v in source['inherited_files_sha256'].items())
    assert w.CONFIG['bootstrap']['paired_contrasts'] == len(w.CONTROLS) == 3


def test_only_gate_threshold_changes_and_every_C_pair_count_is_retained():
    rows, values, gate, original = fixture(); ids = [r['pair_id'] for r in rows]
    chosen, grid, counts = w.choose(rows, values, gate, original, ids)
    assert len(grid) == 10 and counts.shape == (10, 2, 7)
    assert chosen['gate_threshold'] == .2 and chosen['calibration_SpanF1'] == 1.
    assert all(p['threshold'] == original['threshold'] and p['decoder'] == original['decoder'] for p in grid)
    for i, p in enumerate(grid):
        for j, r in enumerate(rows):
            assert np.array_equal(counts[i, j], fast_counts(r, repair.decode(r['model_output'], values[r['pair_id']], gate[r['pair_id']], p)))


def test_whole_answer_subset_and_per_pair_FP_tokenFP_monotonicity():
    rows, values, gate, original = fixture(); ids = [r['pair_id'] for r in rows]
    chosen, _, _ = w.choose(rows, values, gate, original, ids)
    prediction = w.predict(rows, values, gate, chosen, original)
    for r in rows:
        baseline = decode_policy(r['model_output'], values[r['pair_id']], original)
        assert prediction[r['pair_id']] in ([], baseline)
        assert all(fast_counts(r, prediction[r['pair_id']])[i] <= fast_counts(r, baseline)[i] for i in (0, 1, 4))
    assert prediction[rows[0]['pair_id']] and not prediction[rows[1]['pair_id']]


def test_all_ties_keep_no_gate_and_exact_original_predictions():
    rows, values, gate, original = fixture(); gate = {pid: 1. for pid in gate}
    chosen, _, _ = w.choose(rows, values, gate, original, [r['pair_id'] for r in rows])
    assert chosen['gate_threshold'] is None
    assert w.predict(rows, values, gate, chosen, original) == {r['pair_id']: decode_policy(r['model_output'], values[r['pair_id']], original) for r in rows}


def test_T_gold_cannot_change_the_C_choice_or_the_target_decisions():
    rows, values, gate, original = fixture(); ids = [r['pair_id'] for r in rows]
    policy = w.choose(rows, values, gate, original, ids)[0]
    T = deepcopy(rows); predicted = w.predict(T, values, gate, policy, original)
    for r in T: r['spans'] = []
    assert policy == w.choose(rows, values, gate, original, ids)[0]
    assert predicted == w.predict(T, values, gate, policy, original)


@pytest.mark.parametrize('damage', ['order', 'duplicate', 'foreign_T', 'nan_gate'])
def test_C_order_scope_and_finite_gate_guards(damage):
    rows, values, gate, original = fixture(); ids = [r['pair_id'] for r in rows]
    if damage == 'order': ids.reverse()
    if damage == 'duplicate': rows = rows[:1] * 2; ids = [r['pair_id'] for r in rows]
    if damage == 'foreign_T': ids[0] = 'AUTHORED-foreign-T'
    if damage == 'nan_gate': gate[ids[0]] = float('nan')
    with pytest.raises(ValueError): w.choose(rows, values, gate, original, ids)


@pytest.mark.parametrize('field', ['threshold', 'decoder'])
def test_base_recalibration_is_prohibited(field):
    rows, values, gate, original = fixture(); policy = w.choose(rows, values, gate, original, [r['pair_id'] for r in rows])[0]
    policy[field] = .7 if field == 'threshold' else {**original['decoder'], 'max_spans': 99}
    with pytest.raises(ValueError, match='cannot change'): w.predict(rows, values, gate, policy, original)


def test_actual_authored_400_commit_gate_is_adopted_without_fit_and_T_gold_does_not_affect_it(tmp_path, monkeypatch):
    pytest.importorskip('torch')
    from tools import v7_selection_fit as fitting, v7_common_collect as old_audit
    from test_v7_selection_repair import fixture as own_fixture
    own, records, chain = own_fixture(); by_id = {r['pair_id']: r for r in population()}; by_id.update({r['pair_id']: r for r in own}); gold = list(by_id.values())
    refit = {'node': chain['refit_A'], 'fit_gold_ids': {k: chain['A_fit_ids'] for k in ('encoder', 'lexical', 'idf')},
        'shared_pretrain_gold_labels_used': False, 'scores': {'encoder': {}, 'lexical': {}}, 'native_lexical': {}}
    for pid in chain['refit_A']['predict_ids']:
        encoded, native = scores(by_id[pid]); refit['scores']['encoder'][pid] = encoded
        refit['scores']['lexical'][pid] = deepcopy(encoded); refit['native_lexical'][pid] = native
    source = tmp_path / 'AUTHORED-source'; source.mkdir(); path = tmp_path / 'AUTHORED-parent'; path.mkdir()
    write_json(source / 'raw-view-records.json', {'small': {'refit-A': refit, **{f'inner-{i}': r for i, r in enumerate(records)}}})
    write_json(source / 'fold-result.json', {'AUTHORED': True})
    matrix, anchors = repair.design(own, records)
    np.savez_compressed(path / 'A-inner-matrix.npz', **matrix)
    write_json(path / 'A-pair-order.json', chain['A_fit_ids']); write_json(path / 'A-hard-positive-and-competitor-design.json', anchors)
    p = plan(); base = w.a.read(w.ROOT / w.parent.PLAN); spec = base['saved_mixed_emissions']['0']
    binding = {'plan_sha256': p['parent_plan_sha256'], 'outer_fold': 0, 'original_graph_sha256': digest(chain),
        'A_pair_order_sha256': digest(chain['A_fit_ids']), 'A_matrix_file_sha256': sha256(path / 'A-inner-matrix.npz'),
        'A_anchor_file_sha256': sha256(path / 'A-hard-positive-and-competitor-design.json'), 'source_artifact_id': spec['artifact']['id'],
        'source_report_sha256': sha256(source / 'fold-result.json'), 'C_or_T_used_for_fit': False, 'encoder_updated': False, 'kind': 'gate'}
    head, fit = fitting.fit(matrix, anchors, 'gate', path / 'gate-fit', binding=binding)
    for key, value in {'GITHUB_RUN_ID': str(p['parent_run']['id']), 'GITHUB_SHA': p['parent_run']['head_sha'],
                       'SPANVER_SOURCE_SHA': p['parent_run']['head_sha'], 'GITHUB_RUN_ATTEMPT': '1'}.items(): monkeypatch.setenv(key, value)
    write_json(path / 'fold-result.json', {'provenance': provenance(), 'outer_fold': 0, 'all_pass': True,
        'plan_sha256': p['parent_plan_sha256'], 'actual_new_head_fits': {'gate': fit}})
    CT = [by_id[pid] for pid in chain['refit_A']['predict_ids']]
    design = repair.prediction_design(CT, refit['scores']['encoder'], refit['native_lexical'])
    expected = {r['pair_id']: float(v) for r, v in zip(CT, repair.probabilities(design, head))}
    write_json(path / 'C-T-gate-probabilities.json', expected)
    # Only transport/the already accepted old mixed-source audit are mocked.
    # New own-A/head/commit/statistics/C-T reconstruction above is real authored work.
    monkeypatch.setattr(w.old.saved, 'downloaded', lambda *_: source)
    monkeypatch.setattr(old_audit, 'audit_fold', lambda *a, **k: ({'AUTHORED': True}, {}, {}, {}))
    monkeypatch.setattr(fitting, 'fit', lambda *a, **k: pytest.fail('completed gate must NEVER be fitted again'))
    actual, copied_head, audit = w.gate_from_committed_parent(p, base, path, 0, gold)
    assert actual == expected and copied_head == head and audit['original_gate_updates_audited'] == 400 and audit['new_optimizer_updates'] == 0
    changed = deepcopy(gold)
    for r in changed:
        if r['pair_id'] in chain['outer_target_ids']: r['spans'] = []
    assert w.gate_from_committed_parent(p, base, path, 0, changed)[0] == actual
    altered = deepcopy(head); altered['state']['bias'][0] += 1; write_json(path / 'gate-fit/head.json', altered)
    with pytest.raises(ValueError): w.gate_from_committed_parent(p, base, path, 0, gold)


def env(monkeypatch):
    values = {'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_RUN_ATTEMPT': '1',
        'GITHUB_REPOSITORY': w.a.REPOSITORY, 'GITHUB_REF': 'refs/heads/' + w.a.BRANCH, 'GITHUB_RUN_ID': '888',
        'GITHUB_SHA': 'a' * 40, 'SPANVER_SOURCE_SHA': 'a' * 40, 'SPANVER_ACCEPTANCE': '1',
        'SPANVER_WAVE8_FIXED_GATE_PLAN_SHA256': sha256(w.ROOT / w.PLAN)}
    for k, v in values.items(): monkeypatch.setenv(k, v)


def api(p):
    run = {'path': w.WORKFLOW, 'display_title': w.TITLE, 'head_sha': 'a' * 40, 'head_branch': w.a.BRANCH, 'run_attempt': 1, 'event': 'workflow_dispatch', 'id': 888}
    def get(path):
        if path == 'actions/runs/888': return deepcopy(run)
        if '/runs?' in path: return {'total_count': 1, 'workflow_runs': [deepcopy(run)]}
        if path == 'actions/runs/49262227885': return deepcopy(p['parent_run'])
        raise AssertionError(path)
    return get


def test_context_and_plan_are_checked_before_API(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    forbidden = lambda *_: pytest.fail('API before guard')
    with pytest.raises(ValueError): w.guard(plan(), api=forbidden)
    env(monkeypatch); monkeypatch.setenv('SPANVER_WAVE8_FIXED_GATE_PLAN_SHA256', 'b' * 64)
    with pytest.raises(ValueError, match='plan binding'): w.guard(plan(), api=forbidden)


def test_one_new_source_bound_policy_wave_is_accepted(monkeypatch):
    p = plan(); env(monkeypatch); w.guard(p, api=api(p))


@pytest.mark.parametrize('damage', ['duplicate', 'attempt', 'workflow', 'source', 'parent'])
def test_favorable_replay_or_source_swap_is_rejected(monkeypatch, damage):
    p = plan(); env(monkeypatch); get = api(p)
    def bad(path):
        r = get(path)
        if '/runs?' in path and damage == 'duplicate': r['workflow_runs'] *= 2; r['total_count'] = 2
        if path == 'actions/runs/888':
            if damage == 'attempt': r['run_attempt'] = 2
            if damage == 'workflow': r['path'] = w.parent.WORKFLOW
            if damage == 'source': r['head_sha'] = 'b' * 40
        if path == 'actions/runs/49262227885' and damage == 'parent': r['conclusion'] = 'failure'
        return r
    with pytest.raises(ValueError): w.guard(p, api=bad)


@pytest.mark.parametrize('field', ['configuration', 'new_fits_authorized', 'VAL_authorized', 'held_authorized', 'inherited_files_sha256'])
def test_no_recipe_closed_data_or_source_relaxation(field):
    p = plan(); p[field] = {'AUTHORED': 'changed'}
    with pytest.raises(ValueError): w.validate(p)


def test_workflow_is_no_fit_echo_on_push_and_retains_native_failure_work():
    data = yaml.safe_load((w.ROOT / w.WORKFLOW).read_text())
    assert set(data['jobs']) == {'registration_only', 'fixed_policy_FULL5'}
    assert data['jobs']['registration_only']['if'] == "github.event_name == 'push'"
    assert data['concurrency']['cancel-in-progress'] is False
    job = data['jobs']['fixed_policy_FULL5']; runs = [s['run'] for s in job['steps'] if 'run' in s]
    assert '--stage guard' in runs[1] and 'pip install' in runs[2]
    assert not any('--stage ' + x in '\n'.join(runs) for x in ('fold', 'supplement-fit', 'legal', 'self', 'val'))
    assert any(s.get('uses') == 'actions/upload-artifact@v6' and s.get('if') == 'failure()' for s in job['steps'])
