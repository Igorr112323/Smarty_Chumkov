# SPDX-License-Identifier: MIT
"""Authored scores/graphs/estimators and static workflow tests only."""
from copy import deepcopy
import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from spanver import v7_system_fusion as f
from tools import v7_wave5 as w, v7_wave5_collect as c, v7_wave5_val as val5
from tools import v7_wave3 as v3
from test_v7_wave2 import records_fixture, scores


def fixture(variant):
    rows, chain, records = records_fixture(); by_id = {r['pair_id']: r for r in rows}
    fitting = [by_id[i] for i in chain['A_fit_ids']]; spec = f.ALL_VARIANTS[variant]
    views = {v: deepcopy(records) for v in spec['views']}
    for view, own in views.items():
        if view == 'boundary':
            for r in own:
                for pid, score in r['scores']['encoder'].items():
                    r['scores']['encoder'][pid] = {'offsets': score['offsets'],
                        'start_probabilities': score['probabilities'], 'end_probabilities': list(reversed(score['probabilities']))}
    system = []
    for r in records:
        system.append({'node': deepcopy(r['node']), 'system_fit_gold_ids': r['node']['fit_gold_ids'],
            'system_scores': {pid: {**deepcopy(s), 'present': [True]*len(s['coordinates']), 'gate_probability': .7}
                              for pid, s in r['native_lexical'].items()},
            'further_crossfit_complete': True, 'all_component_ancestor_exclusions_checked': True})
    return fitting, views, system if spec['system'] else None


@pytest.mark.parametrize('variant', list(f.ALL_VARIANTS))
def test_separate_view_features_actual_authored_meta_fit_and_json_reload(variant):
    fitting, views, systems = fixture(variant)
    head, matrix = f.fit_meta(fitting, views, systems, variant)
    assert head['iterations_completed'] == 240 and head['parameters'] == v3.STRONGER
    assert head['historical_full_system_emission_included'] == f.ALL_VARIANTS[variant]['system']
    assert matrix['vectors'].shape[1] == len(f.feature_names(variant))
    assert matrix['weights'].sum() == pytest.approx(len(fitting))
    encoders = {v: {pid: s for r in own for pid, s in r['scores']['encoder'].items()} for v, own in views.items()}
    lexical = {pid: s for r in next(iter(views.values())) for pid, s in r['native_lexical'].items()}
    system = {pid: s for r in systems for pid, s in r['system_scores'].items()} if systems else None
    result = f.apply_meta(fitting, encoders, lexical, system, json.loads(json.dumps(head)))
    assert set(result) == {r['pair_id'] for r in fitting}
    assert all(0 <= p <= 1 for r in result.values() for p in r['probabilities'])
    row = fitting[0]; pid = row['pair_id']
    np.testing.assert_array_equal(f.features(row, {v: r[pid] for v, r in encoders.items()}, lexical[pid], system[pid] if system else None, variant),
        f.features({**row, 'spans': []}, {v: r[pid] for v, r in encoders.items()}, lexical[pid], system[pid] if system else None, variant))


def test_historical_whole_system_must_exclude_own_A_targets_not_just_new_meta_algorithm():
    fitting, views, systems = fixture('gbm-small')
    bad = deepcopy(systems); bad[0]['system_fit_gold_ids'] = bad[0]['system_fit_gold_ids'] + [bad[0]['node']['predict_ids'][0]]
    with pytest.raises(ValueError, match='entire historical'): f.fit_meta(fitting, views, bad, 'gbm-small')
    bad = deepcopy(systems); bad[0]['further_crossfit_complete'] = False
    with pytest.raises(ValueError, match='entire historical'): f.fit_meta(fitting, views, bad, 'gbm-small')
    with pytest.raises(ValueError, match='complete A-inner-OOF'):
        f.fit_meta(fitting+[{**fitting[0], 'pair_id': 'authored-C'}], views, systems, 'gbm-small')
    bad = deepcopy(views); r = bad['small'][0]; r['fit_gold_ids']['idf'].append(r['node']['predict_ids'][0])
    with pytest.raises(ValueError, match='IDF exclusions'): f.fit_meta(fitting, bad, systems, 'gbm-small')


def test_historical_full_filtered_scores_keep_missing_candidate_flag_and_gate():
    from tools.v7_wave5_historical import native_emissions
    from spanver.claims import candidate_spans
    rows, _, _ = records_fixture(); row = rows[0]; coordinates = candidate_spans(row['model_output'])
    a, b, _ = coordinates[0]
    table = {row['pair_id']: {'rows': [{'start': a, 'end': b, 'risk': .73}], 'gate_probability': .42}}
    result = native_emissions([row], table)[row['pair_id']]
    assert result['coordinates'] == [[a, b] for a, b, _ in coordinates]
    assert result['probabilities'][0] == .73 and result['present'][0] is True and result['gate_probability'] == .42
    assert all(p == 0. and not present for p, present in zip(result['probabilities'][1:], result['present'][1:]))


@pytest.mark.parametrize('kind', ['lexical', 'head', 'gate'])
def test_actual_historical_component_witness_is_post_fit_bound_to_matrix_and_model(tmp_path, kind):
    from tools.v7_wave5_historical import component
    from tools.protocol_common import sha256
    matrix = {'vectors': np.arange(192).reshape(64, 3).astype(float), 'labels': np.asarray([0, 1]*32),
              'weights': np.ones(64), 'quality': np.asarray([0., .8]*32)}
    parameters = {'max_iter': 4, 'max_leaf_nodes': 3, 'min_samples_leaf': 2}
    if kind == 'head':
        from spanver.ensemble import FEATURE_NAMES
        parameters['kind'] = 'quality_regression'
        matrix['vectors'] = np.tile(matrix['vectors'], (1, len(FEATURE_NAMES)//3))
        assert matrix['vectors'].shape[1] == len(FEATURE_NAMES)
    model, witness = component(kind, matrix, parameters, tmp_path/'component', context='AUTHORED')
    assert witness['actual_iterations'] == (4 if kind != 'gate' else None) and witness['phase'] == 'actual_estimator_fit_completed'
    assert witness['matrix_sha256'] == sha256(tmp_path/'component/matrix.npz')
    assert witness['model_sha256'] == sha256(tmp_path/'component/model.json')
    assert not witness['C_or_T_used_for_fit']


def summary(variant, f1=.37, fpr=.39, complete=True):
    spec = next(s for s in w.arm_specs(variant).values() if s['calibration_budget'] == .40)
    return {'lane': variant, 'complete_five_fold_OOF': complete, 'arms': {'AUTHORED': {
        'SpanF1': f1, 'tokenFPR': fpr, 'specification': spec}}}


def test_strict_complete_primary_actual_FPR_gate_human_pending_and_next_wave():
    s = [summary(v) for v in f.VARIANTS]
    assert c.decision(s, scope='wave5')['run_next_mixed_wave']
    s[0]['arms']['AUTHORED']['SpanF1'] = .372
    assert not c.decision(s, scope='wave5')['authorize_VAL']
    s[0]['arms']['AUTHORED']['SpanF1'] = .373
    assert c.decision(s, scope='wave5')['authorize_VAL']
    s[0]['arms']['AUTHORED']['tokenFPR'] = .40000001
    assert not c.decision(s, scope='wave5')['authorize_VAL']
    s[0]['arms']['AUTHORED']['tokenFPR'] = .39; s[-1]['complete_five_fold_OOF'] = False
    assert not c.decision(s, scope='wave5')['authorize_VAL']
    assert not c.decision(s, scope='wave5')['run_next_mixed_wave']
    s = [summary(v) for v in f.VARIANTS]
    next(r for r in s if r['lane'] == 'gold-augmentation')['arms']['AUTHORED']['SpanF1'] = .9
    assert not c.decision(s, scope='wave5')['authorize_VAL']  # Cannot manufacture human review from a high score.
    assert not c.decision([summary('gbm-small', .5)], scope='first')['authorize_VAL']


def test_frozen_VAL_gate_happens_before_model_cache_or_VAL_bytes(monkeypatch):
    def closed(wave): raise ValueError('AUTHORED VAL gate remains closed')
    monkeypatch.setattr(val5.val, 'frozen', closed)
    monkeypatch.setattr(w, 'download', lambda *a, **k: pytest.fail('download before gate'))
    with pytest.raises(ValueError, match='gate remains closed'): val5.fold(0)


def test_CI_only_campaign_scope_and_frozen_controls(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='scientific CI only'): w.ci_scope()
    assert w.BASE_SECTIONS*w.BASE_SECTION_UPDATES == 5004
    assert w.NEW_LANES == ('aug', 'repeat', 'boundary', 'base')
    assert all(not s['eligible_for_final_ensemble'] for s in w.arm_specs('gold-augmentation').values())


def test_single_scientific_workflow_parallel_schedule_and_skip_safe_VAL():
    jobs = yaml.safe_load(Path('.github/workflows/v7-wave5.yml').read_text())['jobs']
    assert jobs['historical']['strategy']['max-parallel'] == 8
    assert jobs['small_prefix']['strategy']['max-parallel'] == jobs['small_finish']['strategy']['max-parallel'] == 8
    assert jobs['base_prefix']['strategy']['max-parallel'] == jobs['base_finish']['strategy']['max-parallel'] == 10
    assert 'small_meta' in jobs['base_prefix']['needs'] and 'base_shared_11' in jobs['base_prefix']['needs']
    assert 'historical' == jobs['priority_fold']['needs']
    for section in range(12):
        assert jobs['base_shared_'+str(section)]['needs'] == ('prepare' if section == 0 else 'base_shared_'+str(section-1))
    assert 'small_prefix' in jobs['small_finish']['needs'] and 'base_prefix' in jobs['base_finish']['needs']
    assert 'outputs.run_mixed' in jobs['mixed']['if'] and jobs['mixed']['strategy']['max-parallel'] == 10
    assert jobs['val']['if'].startswith('always()') and 'VAL_authorized' in jobs['val']['if']
    assert jobs['val_collect']['if'].startswith('always()') and "needs.val.result == 'success'" in jobs['val_collect']['if']
    assert jobs['wave5_collect']['if'] == 'always()'
    assert jobs['val']['strategy']['max-parallel'] == 5
    # No separate auxiliary workflow dispatch/poller and no ordinary frozen verification change.
    source = Path('tools/v7_wave5.py').read_text()
    assert 'gh workflow run' not in source and 'git push' not in source
    assert 'execute_spec(' not in source and 'n.main(' not in source


def test_actual_authored_historical_whole_system_further_crossfit_and_own_exclusions(tmp_path, monkeypatch):
    from test_final_numeric_v6 import row, cache_for, tiny_plan
    from tools import final_numeric_v6 as n
    from tools.v7_wave5_historical import system
    # ONLY these invented examples bypass the real opaque-reference metadata
    # check. Corpus guard stays installed; no registry/raw input IO happens.
    gold = [row(i) for i in range(36)]
    monkeypatch.setattr(n, 'protected_exclusion', lambda rows: True)
    pop = n.Population({'train.jsonl': gold}, gold, [], [], cache_for(gold))
    assignments, _ = n.component_partition(gold)
    excluded = sorted(r['pair_id'] for r in gold if assignments[r['pair_id']] == 0)
    fitting = sorted(r['pair_id'] for r in gold if r['pair_id'] not in excluded)
    node = {'name': 'AUTHORED-system', 'fit_gold_ids': fitting, 'excluded_gold_ids': excluded, 'predict_ids': excluded}
    report = system(pop, node, tmp_path/'system', tiny_plan())
    assert report['new_base_bundles'] == 12 and report['new_base_components'] == 36
    assert report['system_meta_post_fit']['phase'] == 'actual_estimator_fit_completed'
    assert report['further_crossfit_complete'] and report['all_component_ancestor_exclusions_checked']
    assert set(report['system_scores']) == set(excluded)
    assert {pid for fold in report['further_crossfit_DAG'] for pid in fold['predict_ids']} == set(fitting)
    assert all(set(excluded) <= set(fold['excluded_gold_ids']) and set(fold['predict_ids']) <= set(fold['excluded_gold_ids'])
               for fold in report['further_crossfit_DAG'])
    for path in (tmp_path/'system').rglob('identities-and-exclusions.json'):
        ledger = json.loads(path.read_text())
        assert not set(ledger['fit_local_IDF_parent_ids']) & set(ledger['excluded_gold_ids'])
        assert ledger['parent']['known_parent_document_donor_overlap_after_exclusion'] == 0
    assert len(list((tmp_path/'system').rglob('actual-fit.json'))) == 37


def test_metadata_only_prepare_preserves_recipe_and_does_not_substitute_small_for_base(tmp_path, monkeypatch):
    from tools.v7_learning_recipes import recipe_for
    from tools import v7_wave5_augmentation as aug
    monkeypatch.setattr(w, 'OUT', tmp_path/'out')
    monkeypatch.setattr(w, 'ci_scope', lambda: {'AUTHORED': True})
    monkeypatch.setattr(w, 'public', lambda *a: None)
    monkeypatch.setattr(w.l, 'gh', lambda endpoint: {'head_sha': w.SOURCE_SHAS[int(endpoint.rsplit('/', 1)[-1])],
        'status': 'completed', 'conclusion': 'failure' if endpoint.endswith('/47914936641') else 'success',
        'head_branch': 'arena/a09b0669-smarty-chumkov', 'event': 'workflow_dispatch', 'run_attempt': 1})
    monkeypatch.setattr(aug, 'resolve_source', lambda: {'model_id': aug.MODEL, 'revision': 'a'*40})
    recipe = recipe_for('wave2-ce-w2-e6-goldstyle')
    source = tmp_path/'decision'; source.mkdir()
    (source/'result.json').write_text(json.dumps({'lanes': {'gold-e6-tv0': {'recipe': recipe}}}))
    monkeypatch.setattr(w, 'download', lambda *a, **k: source)
    monkeypatch.setattr(w.l, 'load_gold', lambda *a: pytest.fail('prepare must not open any corpus'))
    w.prepare()
    plan = json.loads((w.OUT/'plan/result.json').read_text())
    assert plan['recipes']['base']['model'] == 'base'
    assert plan['recipes']['small']['model'] == 'small'
    assert all(plan['recipes']['base'][k] == recipe[k] for k in ('gold_replay_epochs', 'gold_weight', 'encoder_lr', 'token_head_lr', 'goldstyle'))
    assert plan['reused_previous_small_fits'] == 20 and plan['new_lexical_or_IDF_fits_for_DL'] == 0
    assert plan['base_common_pretrain']['updates'] == 5004 and plan['base_common_pretrain']['new_fits'] == 1
    assert plan['paraphraser_source']['revision'] == 'a'*40
    assert not plan['human_augmentation_review_completed']


def test_wave5_registration_binds_actual_sources_and_frozen_parts_without_claiming_results():
    import hashlib
    p = json.loads(Path(w.REGISTRATION).read_text())
    assert p['branch'] == 'arena/a09b0669-smarty-chumkov'
    assert p['initial_variants'] == f.VARIANTS and p['conditional_next_mixed_wave'] == f.MIXED_VARIANTS
    assert p['base_full_task_cycle']['optimizer_updates'] == w.BASE_SECTION_UPDATES*w.BASE_SECTIONS
    assert p['augmentation']['human_review_completed'] is False and p['augmentation']['eligible_for_VAL_or_final_ensemble'] is False
    assert p['new_gold_encoder_fits'] == 80 and p['auxiliary_or_code_gate_dispatches'] == 0
    assert p['reused_completed_sources'] == {str(k): v for k, v in w.SOURCE_SHAS.items()}
    assert p['primary_C_budget'] == .40 and not p['T_selected_sensitivity_fallback']
    assert not p['repeat_completed_training_as_recovery_authorized']
    assert not p['held_authorized'] and not p['runtime_promotion_authorized']
    for name, expected in p['files_sha256'].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
