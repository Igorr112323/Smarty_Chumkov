"""Prospective runner refusal/binding/output tests: authored data, no network."""
from copy import deepcopy
import json

import numpy as np
import pytest

from tools import v7_next_product_sweep as runner
from tools.protocol_common import sha256, write_json
from spanver import v7_product_sweep as sweep
from spanver.evaluate import metrics
from spanver.v7_inputs import digest
from tests.test_v7_product_sweep import data


def test_workflow_registers_only_echo_on_push_and_keeps_real_work_manual_and_guarded():
    import yaml
    workflow = yaml.safe_load((runner.ROOT / runner.WORKFLOW).read_text())
    jobs = workflow['jobs']
    assert jobs['registration_only']['if'] == "github.event_name == 'push'"
    assert len(jobs['registration_only']['steps']) == 1
    assert jobs['registration_only']['steps'][0]['run'].startswith('echo ')
    assert jobs['exact_saved_scores_only']['if'] == "github.event_name == 'workflow_dispatch'"
    commands = [s['run'] for s in jobs['exact_saved_scores_only']['steps'] if 'run' in s]
    guard = next(i for i, command in enumerate(commands) if command.endswith('--guard'))
    pip = next(i for i, command in enumerate(commands) if 'pip install' in command)
    assert guard < pip and not workflow['concurrency']['cancel-in-progress']
    assert not any(name in '\\n'.join(commands) for name in ('v7_frozen_val', 'v7_wave5_val', '--stage held'))


def fixture_curve():
    rows, scores = data()
    decoders = {r['pair_id']: deepcopy(sweep.native.CONFIGS[0]) for r in rows}
    return rows, scores, decoders


def test_incomplete_common_wave_refuses_before_any_api_or_payload_io(monkeypatch):
    plan = {'execution_sealed': False, 'actual_complete_wave6': None}
    def forbidden(*_a, **_k):
        raise AssertionError('unexpected payload/API request')
    with pytest.raises(ValueError, match='awaits actual complete'):
        runner.guard(plan, api=forbidden)
    monkeypatch.setattr(runner, 'verify_complete_wave6', forbidden)
    monkeypatch.setattr(runner, 'load_train_gold', forbidden)
    with pytest.raises(ValueError, match='awaits actual complete'):
        runner.run(plan)


def test_current_registration_binds_every_original_pin_without_resealing_executed_plans():
    plan = json.loads((runner.ROOT / runner.PLAN).read_text())
    assert set(plan['immutable_plans_sha256']) == runner.IMMUTABLE_PLANS
    expected = {}
    for name, h in plan['immutable_plans_sha256'].items():
        assert sha256(runner.ROOT / name) == h
        p = json.loads((runner.ROOT / name).read_text())
        expected.update(p['files_sha256'])
        expected.update(p.get('frozen_verification_files_sha256', {}))
        expected.update(p.get('recovery_files_sha256', {}))
    assert plan['frozen_source_files_sha256'] == expected
    for name, h in {**expected, **plan['files_sha256']}.items():
        assert sha256(runner.ROOT / name) == h, name
    assert list(plan['profiles']) == plan['profile_order'] == list(runner.PROFILE_ORDER)
    for profile, specs in plan['profiles'].items():
        assert set(specs) == set(map(str, range(5)))
        assert all(spec['policy_arm'].endswith('__fpr_budget') for spec in specs.values())
        assert plan['original_FULL5_metrics'][profile]['n_pairs'] == 551
    assert plan['targets'] == sweep.TARGETS
    if plan['actual_complete_wave6'] is None:
        assert plan['execution_sealed'] is False  # Draft is not execution permission.
    assert not plan['VAL_authorized'] and not plan['held_authorized'] and not plan['new_fits_authorized']


def test_sparse_exact_curve_export_has_csv_svg_and_reconstructable_counts(tmp_path):
    rows, scores, decoders = fixture_curve()
    curve = sweep.exact_curve(rows, scores, decoders)
    directory = tmp_path / 'exports'
    manifest = runner.export_curve(directory, curve, 'authored-fixture')
    with np.load(directory / 'raw-event-matrices.npz', allow_pickle=False) as archive:
        for i, threshold in enumerate(archive['curve_thresholds']):
            per_pair = archive['empty_per_pair'].copy()
            for row, t, delta in zip(archive['event_pair_indices'], archive['event_thresholds'], archive['event_deltas']):
                if t >= threshold:
                    per_pair[row] += delta
            assert per_pair.sum(axis=0).tolist() == archive['curve_totals'][i].tolist()
    assert len((directory / 'curve.csv').read_text().splitlines()) == len(curve['curve']) + 1
    assert (directory / 'token_level-F1-FPR.svg').is_file()
    assert 'not blind confirmation' in (directory / 'pair_existence-F1-FPR.svg').read_text()
    assert manifest['raw-event-matrices.npz']['sha256'] == sha256(directory / 'raw-event-matrices.npz')


def test_export_refuses_unsafe_or_unknown_title_population_before_creating_directory(tmp_path):
    rows, scores, decoders = fixture_curve()
    curve = sweep.exact_curve(rows, scores, decoders)
    with pytest.raises(ValueError, match='static registry'):
        runner.export_curve(tmp_path / 'bad', curve, '<script>')
    assert not (tmp_path / 'bad').exists()


def test_conditional_intervals_keep_11_counts_and_whole_source_groups():
    rows, scores, decoders = fixture_curve()
    pred = sweep.predict(rows, scores, decoders, .5)
    result = sweep.conditional_intervals(rows, pred, control_predictions=pred, groups=[[0], [1]], resamples=1000, seed=3)
    assert result['per_pair_count_matrix'].shape == (2, 11)
    assert result['resample_weights'].shape == (1000, 2)
    assert result['conditional_on_models_and_selected_policies']
    assert 'F1_CI95_marginal' in result['intervals']['token_level']
    assert result['intervals']['token_level']['paired_delta_vs_frozen_original_policy']['F1_CI95_marginal'] == [0., 0.]
    assert result['intervals']['pair_existence']['paired_delta_vs_frozen_original_policy']['FPR'] == 0.


@pytest.mark.parametrize('groups', [[[0], [0]], [[0]], [[0], []], [[False], [1]]])
def test_conditional_bootstrap_rejects_missing_duplicate_or_invalid_members(groups):
    rows, scores, decoders = fixture_curve()
    pred = sweep.predict(rows, scores, decoders, .5)
    with pytest.raises(ValueError, match='components'):
        sweep.conditional_intervals(rows, pred, groups=groups, resamples=1000)


def complete_authored_boundary():
    lanes = {'legal', 'gold_repeat_control', 'legal_clean_control', 'self_training'}
    nodes = {f'{outer}/{name}' for outer in range(5) for name in runner.c.NODES}
    report = {'schema': 'v7-wave6-three-branch-common-OOF-v1', 'complete_wave6': True, 'all_pass': True,
        'missing': [], 'branches': ['legal', 'self_training', 'annotation_consistency_diagnostic'],
        'diagnostic_completed_folds': list(range(5)), 'actual_completed_encoder_fits': {lane: 20 for lane in lanes},
        'actual_legal_control_matching': dict.fromkeys(nodes, {}),
        'summaries': [{'lane': lane, 'complete_five_fold_OOF': True, 'completed_folds': list(range(5)),
                      'OOF_pairs': 551, 'OOF_spans': 213} for lane in lanes | set(runner.PROFILE_ORDER[2:])],
        'VAL_authorized': False, 'VAL_opened': False, 'held_opened': False}
    audits = {lane: {} for lane in lanes}
    for lane in lanes:
        for key in nodes:
            outer, name = key.split('/')
            audits[lane][key] = {'all_pass': True, 'schema': 'v7-common-complete-own-A-raw-audit-v1',
                'lane': lane, 'outer': int(outer), 'node_name': name, 'actual_total_updates': 128,
                'actual_complete_fit': {'complete_schedule': True, 'actual_completed_baseline_gold_passes': 6,
                                       'optimizer_updates': 128, 'schedule': {'total_optimizer_updates': 128}},
                'raw_sections': [{'section': 0, 'start': 0, 'finish': 128, 'raw_journal_sha256': '1'*64,
                                  'checkpoint_manifest_sha256': '2'*64}],
                'fit_sha256': '3'*64, 'emissions_sha256': '4'*64, 'source_packet_sha256': '5'*64}
    return report, audits


def test_actual_complete_boundary_requires_raw_audits_not_green_counts():
    report, audits = complete_authored_boundary()
    assert runner.check_complete_wave6(report, audits)
    audits['self_training'].clear()
    with pytest.raises(ValueError, match='all20'):
        runner.check_complete_wave6(report, audits)


@pytest.mark.parametrize('mutation', ['incomplete', 'missing_legal', 'partial_fold', 'moved_denominator', 'scheduled_only', 'noncontiguous'])
def test_product_sweep_never_promotes_partial_science_to_next_wave(mutation):
    report, audits = complete_authored_boundary()
    if mutation == 'incomplete':
        report['complete_wave6'] = False
    elif mutation == 'missing_legal':
        report['actual_completed_encoder_fits']['legal'] = 0
    elif mutation == 'partial_fold':
        report['summaries'][0]['completed_folds'] = [0, 1, 2, 3]
    elif mutation == 'moved_denominator':
        report['summaries'][0]['OOF_pairs'] = 550
    elif mutation == 'scheduled_only':
        audits['legal']['0/refit-A']['actual_complete_fit']['complete_schedule'] = False
    else:
        audits['legal']['0/refit-A']['raw_sections'][0]['start'] = 1
    with pytest.raises(ValueError):
        runner.check_complete_wave6(report, audits)


@pytest.fixture
def saved_authored_fold(tmp_path, monkeypatch):
    from tools.v7_wave3_budget40 import cached_grid
    from spanver.v7_budget_selection import select_policy
    from spanver.claims import candidate_spans
    C, _ = data('c')
    T, _ = data('t')
    by_id = {r['pair_id']: r for r in C + T}
    chain = {'outer_fold': 0, 'A_fit_ids': ['authored-a'], 'C_calibration_ids': [r['pair_id'] for r in C],
             'outer_target_ids': [r['pair_id'] for r in T], 'refit_A': {'predict_ids': list(by_id)}}
    values = {pid: {'coordinates': [[a, b] for a, b, _ in candidate_spans(row['model_output'])],
                    'probabilities': [.65 if row['spans'] else .2]*len(candidate_spans(row['model_output']))}
              for pid, row in by_id.items()}
    source, cal = tmp_path / 'source', tmp_path / 'policy'
    source.mkdir()
    cal.mkdir()
    spec = {'emissions_artifact': {'artifact': {'id': 11}, 'run_id': 21, 'head_sha': 'a'*40},
            'policy_artifact': {'artifact': {'id': 12}, 'run_id': 22, 'head_sha': 'b'*40},
            'emissions_file': 'C-T-emissions.json', 'score_source': 'authored-source',
            'policy_arm': 'authored-source__fpr_budget', 'original_lane': 'authored-lane'}
    candidates = [{'threshold': tau, 'decoder': deepcopy(sweep.native.CONFIGS[0])} for tau in (.5, None)]
    matrix = np.asarray([[sweep.counts(metrics([row], lambda r: sweep.native.decode_policy(r['model_output'], values[r['pair_id']], p)))[:7]
                          for row in C] for p in candidates], dtype=np.int64)
    grid = source / 'calibration' / spec['score_source']
    grid.mkdir(parents=True)
    np.savez_compressed(grid / 'C-counts.npz', counts=matrix)
    write_json(grid / 'C-grid.json', candidates)
    write_json(grid / 'C-row-order.json', chain['C_calibration_ids'])
    _, totals, _, hashes = cached_grid(source, spec['score_source'], 'native')
    chosen = select_policy(candidates, totals, geometry='native', family='no_unit_merge', budget=.40)
    predicted = sweep.predict(T, {r['pair_id']: values[r['pair_id']] for r in T},
                              {r['pair_id']: chosen['decoder'] for r in T}, chosen['threshold'])
    report = {'all_pass': True, 'outer_fold': 0, 'lane': 'authored-lane',
              'provenance': {'run_id': '21', 'sha': 'a'*40, 'run_attempt': '1'}}
    write_json(source / 'fold-result.json', report)
    write_json(source / 'executed-DAG.json', chain)
    write_json(source / spec['emissions_file'], {spec['score_source']: values})
    report = deepcopy(report)
    report.update(provenance={'run_id': '22', 'sha': 'b'*40, 'run_attempt': '1'},
                  C_grid_files={spec['score_source']: hashes},
                  arms={spec['policy_arm']: {'specification': {'source': spec['score_source'], 'geometry': 'native',
                        'calibration_budget': .40, 'objective': 'fpr_budget', 'decoder_family': 'no_unit_merge'},
                        'metrics': metrics(T, lambda r: predicted[r['pair_id']])}})
    write_json(cal / 'fold-result.json', report)
    write_json(cal / 'C-selected-policies.json', {spec['policy_arm']: chosen})
    write_json(cal / 'T-predictions.json', {spec['policy_arm']: predicted})
    monkeypatch.setattr(runner, 'downloaded', lambda s: source if s['artifact']['id'] == 11 else cal)
    return spec, chain, by_id, source, cal


def test_source_binding_reconstructs_original_C_counts_T_predictions_and_metrics(saved_authored_fold):
    spec, chain, by_id, _, _ = saved_authored_fold
    values, decoder, proof, predictions = runner.fold_inputs(spec, chain, by_id)
    assert set(values) == set(chain['refit_A']['predict_ids'])
    assert decoder in sweep.native.CONFIGS and proof['original_T_exact_reconstruction_passed']
    assert set(predictions) == set(chain['outer_target_ids'])


@pytest.mark.parametrize('mutation', ['provenance', 'lane', 'missing_emission', 'omit_native_negative', 'policy', 'raw_counts', 'predictions'])
def test_altered_native_score_policy_matrix_or_reference_binding_is_FAIL(saved_authored_fold, mutation):
    spec, chain, by_id, source, cal = saved_authored_fold
    if mutation in ('provenance', 'lane'):
        p = json.loads((source / 'fold-result.json').read_text())
        if mutation == 'provenance':
            p['provenance']['sha'] = 'c'*40
        else:
            p['lane'] = 'other-lane'
        write_json(source / 'fold-result.json', p)
    elif mutation in ('missing_emission', 'omit_native_negative'):
        p = json.loads((source / spec['emissions_file']).read_text())
        if mutation == 'missing_emission':
            p[spec['score_source']].pop(chain['C_calibration_ids'][0])
        else:
            p[spec['score_source']][chain['C_calibration_ids'][0]]['coordinates'].clear()
        write_json(source / spec['emissions_file'], p)
    elif mutation == 'policy':
        p = json.loads((cal / 'C-selected-policies.json').read_text())
        p[spec['policy_arm']]['decoder'] = deepcopy(sweep.native.CONFIGS[-1])
        write_json(cal / 'C-selected-policies.json', p)
    elif mutation == 'raw_counts':
        np.savez_compressed(source / 'calibration' / spec['score_source'] / 'C-counts.npz', counts=np.zeros((2, 2, 7), dtype=np.int64))
    else:
        write_json(cal / 'T-predictions.json', {spec['policy_arm']: {}})
    with pytest.raises(ValueError):
        runner.fold_inputs(spec, chain, by_id)


def test_future_manual_seal_is_not_local_or_VAL_access_permission(monkeypatch):
    plan = json.loads((runner.ROOT / runner.PLAN).read_text())
    plan.update(execution_sealed=True, actual_complete_wave6={'authored_metadata_only': True})
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    def forbidden(*_a, **_k):
        raise AssertionError('unexpected network request')
    with pytest.raises(ValueError, match='TRAIN-only product-sweep CI'):
        runner.guard(plan, api=forbidden)


def test_saved_bootstrap_has_exact_private_11_count_matrices_not_public_row_payload(tmp_path):
    rows, scores, decoders = fixture_curve()
    rows[0]['document_text'] = 'AUTHORED independent source zero'
    rows[1]['document_text'] = 'AUTHORED independent source one'
    pred = sweep.predict(rows, scores, decoders, .5)
    result = runner.save_intervals(rows, pred, tmp_path, control_predictions=pred)
    assert result['raw_matrix_and_weight_file_sha256'] == sha256(tmp_path / 'conditional-bootstrap.npz')
    assert 'per_pair_count_matrix' not in result and 'source_components' not in result
    with np.load(tmp_path / 'conditional-bootstrap.npz', allow_pickle=False) as packet:
        assert packet['per_pair_count_matrix'].shape == (2, 11)
        assert np.array_equal(packet['per_pair_count_matrix'], packet['control_per_pair_count_matrix'])
    from tools.auto_v6_evidence import no_plaintext
    no_plaintext(result)


def test_product_table_keeps_original_honest_and_development_scopes_distinct():
    rows, scores, decoders = fixture_curve()
    dev = sweep.development_profile(rows, scores, decoders)
    report = {'profiles': {'authored-fixture': {
        'original_frozen_policy_FULL5': dev['profiles']['token_level']['point']['metrics'],
        'honest_C_only_FULL5': {level: {'metrics': point['point']['metrics'], 'target_met_on_actual_FULL5': False}
                               for level, point in dev['profiles'].items()},
        'product_development_profiles': dev['profiles']}}}
    table = runner.result_table(report)
    assert 'ORIGINAL C40' in table and 'honest own-C' in table and 'DEVELOPMENT selected' in table
    assert 'NOT blind confirmation' in table and 'new direct user command' in table
    assert 'Token TP/FP/FN/TN' in table and 'Answer TP/FP/FN/TN' in table


def test_failed_TRAIN_intent_prevents_download_and_does_not_authorize_other_members(monkeypatch, tmp_path):
    from tools import v7_train_inputs as inputs, protocol_common as protocol
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(runner, 'OUT', tmp_path / 'out')
    (tmp_path / 'data').mkdir()
    (tmp_path / runner.PLAN).write_text('{}')
    monkeypatch.setattr(inputs, 'authenticate_source', lambda: {'authored': 'metadata only'})
    def failed_intent(*_a, **_k):
        raise OSError('authored intent fsync failure')
    def forbidden(*_a, **_k):
        raise AssertionError('unexpected payload download')
    monkeypatch.setattr(protocol, '_append_access_record', failed_intent)
    monkeypatch.setattr(runner.subprocess, 'run', forbidden)
    with pytest.raises(OSError, match='intent fsync failure'):
        runner.load_train_gold({})
    assert not (tmp_path / 'out' / 'inputs-gold' / 'approved-TRAIN.zip').exists()


def test_cached_artifact_cannot_be_rebound_to_new_source_without_authentication(monkeypatch, tmp_path):
    spec = {'artifact': {'id': 11}, 'run_id': 21, 'head_sha': 'a'*40}
    monkeypatch.setattr(runner, '_DOWNLOADS', {11: (digest(spec), tmp_path)})
    def forbidden(*_a, **_k):
        raise AssertionError('unexpected network request')
    monkeypatch.setattr(runner.a, 'gh', forbidden)
    assert runner.downloaded(spec) == tmp_path
    changed = deepcopy(spec)
    changed['head_sha'] = 'b'*40
    with pytest.raises(ValueError, match='different source/plan'):
        runner.downloaded(changed)
