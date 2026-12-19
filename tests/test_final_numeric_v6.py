"""CI-only authored fixtures for the independent final numerical route.

All rows below are invented. No source dataset, stored annotation or mixed-role
payload is deserialized. Hashing source pins is not an annotation/quality test.
"""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
import pytest
from tools import final_numeric_v6 as f
from tools import oof_v6 as oof
from tools.protocol_common import sha256


def row(i, *, source='gold_v3', positive=None):
    positive = bool(i % 2) if positive is None else positive
    document = f'Завод Мастер{i} выпустил {12+i} деталей и передал их на склад. Ёж 🦔 рядом.'
    answer = document.replace(f'{12+i} деталей', f'{137+i} деталей') if positive else document
    clause = answer.split('. ')[0] + '.'
    return {'pair_id': f'AUTHORED-g-{i:03}', 'split': 'train', 'document_text': document,
            'model_output': answer, 'spans': [{'start': 0, 'end': len(clause)-1, 'text': clause, 'type': 'number'}] if positive else [],
            'clean': not positive, 'source_dataset': source}


@pytest.fixture
def gold(): return [row(i) for i in range(36)]


def tiny_plan():
    # Invented smaller estimators are fixture-only; corpus dispatch checks its
    # separately committed exact source/parameters and 20,000 draws instead.
    p = json.loads((f.ROOT / 'data/v6_final_numerical_plan.json').read_text())
    p['lexical_parameters'] = {'max_iter': 4, 'max_leaf_nodes': 3, 'learning_rate': .08, 'l2_regularization': 5., 'min_samples_leaf': 2}
    p['head_parameters'] = dict(p['lexical_parameters'], kind='quality_regression')
    p['meta_gbm_parameters'] = dict(p['lexical_parameters'])
    p['selector'] = {'global_cap': 4, 'class_cap': 3, 'gate_cap': 3, 'passes': 1}
    p['resamples'] = 1000
    return p


def cache_for(rows):
    from spanver import fresh_ranker
    from spanver.claims import candidate_spans
    result = {}
    for p in rows:
        context = fresh_ranker.Context(p['model_output'], p['document_text']); rr = []
        for start, end, text in candidate_spans(p['model_output']):
            vector, supported = context.vector(text, start, end)
            compatibility = [0.] * 17; compatibility[16] = supported
            rr.append({'start': start, 'end': end, 'text': text, 'vector': vector, 'features': compatibility,
                       'head_vector': vector + [.01*(j+1) for j in range(20)] + [0.]})
        result[p['pair_id']] = {'rows': rr}
    return result


def simple_tables(rows, *, risks=None):
    from spanver import multispan
    result = {}
    for i, q in enumerate(rows):
        answer = q['model_output']; end = answer.index('.')
        own = {'rows': [{'start': 0, 'end': end, 'text': answer[:end+1], 'risk': risks[i] if risks is not None else .75,
                         'precision_type': 'number',
                         'precision_evidence': {'content_words': 6, 'aligned_content_recall': .8,
                            'explicit_kind': None, 'operator_difference': False, 'role_difference': False}}],
               'gate_probability': .8}
        result[q['pair_id']] = multispan.with_units(own, answer)
    return result


def test_registration_and_core_workflow_are_independently_pinned():
    p = f.plan(); f.core.check_plan()
    assert p['silver_weight'] == .2 and p['resamples'] == 20000
    assert p['dispatches_per_corpus_stage'] == 1
    assert {'tools/final_numeric_v6.py', 'tests/test_final_numeric_v6.py', 'spanver/evaluate.py'} <= set(p['files_sha256'])
    assert set(f.PREREQUISITES) == {'silver-preflight', 'silver', 'stack', 'freeze', 'val'}
    assert f.PREREQUISITES['val'] == ('freeze',)
    assert f.BASES == ('winner', 'silver', 'baseline')
    assert f.COMBINERS == ('average', 'logistic', 'gbm')


@pytest.mark.parametrize('field,value', [('silver_weight', 1), ('outer_folds', 2), ('meta_folds', 1),
    ('resamples', 20), ('seed', 1), ('held_authorized', True), ('intermediate_VAL_authorized', True),
    ('dispatches_per_corpus_stage', 2), ('silver_new_base_bundles', 9), ('stack_new_base_bundles', 9),
    ('stack_new_meta_bundles', 2), ('final_annotation_sha256', '0'*64)])
def test_plan_scope_cannot_be_silently_relaxed(tmp_path, field, value):
    p = json.loads((f.ROOT / f.PLAN).read_text()); p[field] = value
    f.write_json(tmp_path / f.PLAN, p)
    with pytest.raises(ValueError, match='scope'): f.plan(root=tmp_path)


def test_pin_tampering_or_traversal_is_rejected(tmp_path):
    p = json.loads((f.ROOT / f.PLAN).read_text())
    p['files_sha256']['../escape'] = '0'*64
    f.write_json(tmp_path / f.PLAN, p)
    # The absent required source files also fail closed before any corpus read.
    with pytest.raises((ValueError, FileNotFoundError)): f.plan(root=tmp_path)


def test_partition_and_entire_chain_exclusion_DAG(gold):
    chains, outer, groups, info = f.exclusion_graph(gold)
    assert len(chains) == 6 and len(groups) == 36 and info['assignment_uses_labels_or_predictions'] is False
    assert f.validate_graph(chains, set(outer))
    for c in chains:
        train, target, excluded = (set(c[k]) for k in ('fit_gold_ids', 'predict_ids', 'excluded_ids'))
        assert not train & target and train == set(outer) - excluded
        if c['name'].endswith('-inner'):
            assert not (train | target) & set(c['outer_test_ids'])
            assert set(c['outer_test_ids']) <= excluded
        seen = set()
        for task in c['meta_crossfits']:
            assert not (set(task['fit_gold_ids']) & (excluded | set(task['predict_ids'])))
            seen.update(task['predict_ids'])
        assert seen == train
    assert sum(len(c['meta_crossfits']) for c in chains) * len(f.BASES) == 54


def test_folds_ignore_labels_and_risk_and_keep_complete_components(gold):
    gold.append(dict(copy.deepcopy(gold[0]), pair_id='AUTHORED-sibling', spans=[], clean=True))
    before, _ = f.component_partition(gold)
    changed = copy.deepcopy(gold)
    for q in changed: q.update(spans=[], clean=True, risk=999., model_risk=-10)
    after, _ = f.component_partition(changed)
    assert before == after and before[gold[0]['pair_id']] == before['AUTHORED-sibling']
    assert f.exclusion_graph(gold)[1] == f.exclusion_graph(changed)[1]


@pytest.mark.parametrize('mode', ['fit_target', 'fit_held_meta', 'drop_meta_fold', 'repeat_meta_fold', 'outside_universe'])
def test_malformed_meta_graph_cannot_score_same_training_observation(gold, mode):
    graph, outer, *_ = f.exclusion_graph(gold)
    c = graph[0]
    if mode == 'fit_target': c['fit_gold_ids'].append(c['predict_ids'][0])
    elif mode == 'fit_held_meta': c['meta_crossfits'][0]['fit_gold_ids'].append(c['meta_crossfits'][0]['predict_ids'][0])
    elif mode == 'drop_meta_fold': c['meta_crossfits'].pop()
    elif mode == 'repeat_meta_fold': c['meta_crossfits'].append(copy.deepcopy(c['meta_crossfits'][0]))
    else: c['meta_crossfits'][0]['excluded_ids'].append('OUTSIDE')
    with pytest.raises(ValueError): f.validate_graph(graph, set(outer))


@pytest.mark.parametrize('mode', ['one_component', 'duplicate_id', 'VAL', 'two_rows'])
def test_partition_fails_closed_instead_of_splitting_components(gold, mode):
    if mode == 'one_component':
        for q in gold: q['doc_ids'] = ['SAME_DOCUMENT_COMPONENT']
    elif mode == 'duplicate_id': gold[1]['pair_id'] = gold[0]['pair_id']
    elif mode == 'VAL': gold[0]['split'] = 'val'
    else: gold = gold[:2]
    with pytest.raises(ValueError): f.component_partition(gold)


def test_lineage_is_transitive_for_source_donor_and_shared_ancestor():
    ancestor, target, child, grandchild, safe = [row(i) for i in range(5)]
    target['source_pair_id'] = ancestor['pair_id']
    child['source_pair_id'] = ancestor['pair_id']
    grandchild['source_pair_id'] = child['pair_id']
    donor = row(6); donor['donor_document_sha256'] = f.text_hash(target['document_text'])
    rows = [ancestor, target, child, grandchild, safe, donor]
    lineage = oof.lineage_index(rows)
    kept, receipt = f.isolate(rows, [target], lineage)
    assert [p['pair_id'] for p in kept] == [safe['pair_id']]
    assert receipt['known_parent_document_donor_overlap_after_exclusion'] == 0
    assert receipt['transitive_closure_on_fit_and_target_sides']


@pytest.mark.parametrize('mode', ['cycle', 'missing_parent', 'conflicting_duplicate'])
def test_unresolved_or_conflicting_ancestors_are_not_guessed(mode):
    a, b = row(1), row(2)
    if mode == 'cycle':
        a['source_pair_id'] = b['pair_id']; b['source_pair_id'] = a['pair_id']
    elif mode == 'missing_parent': a['source_pair_id'] = 'NOT_AVAILABLE'
    else: b = dict(a, model_output='another answer')
    with pytest.raises(ValueError): f.lineage_join([a], [b], [])


def test_opaque_evaluation_component_blocking_uses_no_protected_text(monkeypatch, tmp_path):
    # Loader is mocked with a fixture-only opaque fingerprint contract.
    rows = [row(1)]; fp = {'roles': {'val': {'document_keys': sorted(oof.input_keys(rows[0])), 'pair_ids': []}}}
    f.write_json(tmp_path / 'data/protected_fingerprints.json', fp)
    import tools.training_registry as registry
    monkeypatch.setattr(registry, 'load_approved_freeze', lambda: ({'protected_fingerprints_sha256': sha256(tmp_path / 'data/protected_fingerprints.json')}, {}))
    monkeypatch.setattr(f, 'ROOT', tmp_path)
    with pytest.raises(ValueError, match='opaque'): f.protected_exclusion(rows)
    assert f.protected_exclusion([row(2)])


def test_exact_weak_duplicates_replaced_not_combined_and_human_gold_not_overwritten():
    a = row(1, source='ragtruth_ru_silver_v6'); silver = dict(a, pair_id='AUTHORED-new', source_dataset=f.SILVER_SOURCE)
    kept, removed = f.remove_duplicates([a, row(2)], [silver])
    assert removed == [a['pair_id']] and [p['pair_id'] for p in kept] == [row(2)['pair_id']]
    with pytest.raises(ValueError, match='human-origin'): f.remove_duplicates([dict(a, source_dataset='gold_v3')], [silver])
    with pytest.raises(ValueError, match='nonexact'):
        f.remove_duplicates([dict(a, model_output=a['model_output']+' ')], [silver])


@pytest.fixture
def invented250():
    items, labels, records, originals = [], [], [], {}
    for i in range(250):
        src = row(i, source='gold_v3' if i < 125 else 'ragtruth_ru_silver_v6')
        if i >= 125: src['supervision_role'] = 'MT_weak_TRAIN_only_never_evaluation_gold'
        originals[src['pair_id']] = src
        answer = src['model_output'] if i >= 125 else src['model_output'] + ' Добавочное утверждение.'
        item = {'annotation_id': f'AUTHORED-new-{i}', 'document_text': src['document_text'], 'model_output': answer, 'question_text': ''}
        item['input_sha256'] = f.core.h.input_sha(item); items.append(item)
        labels.append({'annotation_id': item['annotation_id'], 'input_sha256': item['input_sha256'], 'status': 'complete',
                       'spans': [], 'rationale': 'Авторская искусственная clean-метка только для теста механики, не corpus.', 'evidence': []})
        records.append({'annotation_id': item['annotation_id'], 'source_pair_id': src['pair_id'],
                        'source_document_sha256': f.text_hash(src['document_text']),
                        'origin': 'controlled_new_answer' if i < 125 else 'natural_upstream_generated_RAG_answer_after_MT'})
    return items, labels, records, originals


def test_entire250_admitted_with_explicit_provenance_not_MT_gold(invented250):
    items, labels, records, originals = invented250
    result, retired = f.admit_silver(*invented250)
    assert len(result) == 250 and len(retired) == 125
    assert {q['source_dataset'] for q in result} == {f.SILVER_SOURCE}
    assert {q['relative_gold_weight'] for q in result} == {.2}
    assert all(q['boundary_gold_available'] is False and q['split'] == 'train' for q in result)
    assert all(q['source_pair_id'] in originals for q in result)
    assert all(q['label_method'] == 'same_AI_A_B_sealed_then_reasoned_arbitration' for q in result)


@pytest.mark.parametrize('mode', ['missing_final', 'uncertain', 'missing_lineage', 'duplicate_lineage', 'absent_source',
    'source_document_mismatch', 'lineage_hash_mismatch', 'changed_natural_answer', 'changed_natural_role', 'VAL_source', 'controlled_rights'])
def test_no_dropped_or_unresolved_or_forged250_can_be_admitted(invented250, mode):
    items, labels, records, originals = invented250
    if mode == 'missing_final': labels.pop()
    elif mode == 'uncertain': labels[0].update(status='uncertain', spans=None)
    elif mode == 'missing_lineage': records.pop()
    elif mode == 'duplicate_lineage': records[1] = copy.deepcopy(records[0])
    elif mode == 'absent_source': records[0]['source_pair_id'] = 'MISSING'
    elif mode == 'source_document_mismatch': originals[records[0]['source_pair_id']]['document_text'] += 'changed'
    elif mode == 'lineage_hash_mismatch': records[0]['source_document_sha256'] = '0'*64
    elif mode == 'changed_natural_answer': originals[records[-1]['source_pair_id']]['model_output'] += 'changed'
    elif mode == 'changed_natural_role': originals[records[-1]['source_pair_id']]['supervision_role'] = 'human_gold'
    elif mode == 'VAL_source': originals[records[0]['source_pair_id']]['split'] = 'val'
    else: originals[records[0]['source_pair_id']]['source_dataset'] = 'UNRESOLVED_mFAVA'
    with pytest.raises(ValueError): f.admit_silver(*invented250)


def test_no_fit_guard_actually_refuses_estimation_inference_and_selection():
    from tools import levers_learning_v6 as learn, bootstrap_v6 as boot, run_contract40_v6 as num
    from sklearn.linear_model import LogisticRegression
    from spanver import ensemble, evaluate
    targets = [lambda: learn.fit_one(None, None, None), lambda: LogisticRegression().fit(None, None),
               lambda: f.fit_base(None, None, None, None, None), lambda: num.score(None, None, None, None),
               lambda: ensemble.decode(None, None), lambda: evaluate.metrics(None, None),
               lambda: boot.weights(None, None, None), lambda: f.select_policy(None, None, None)]
    previous = learn.fit_one
    with f.no_fit_guard():
        for fn in targets:
            with pytest.raises(AssertionError, match='no-fit'): fn()
    assert learn.fit_one is previous


@pytest.mark.parametrize('field,value', [('GITHUB_ACTIONS', 'false'), ('GITHUB_EVENT_NAME', 'pull_request'),
    ('GITHUB_RUN_ATTEMPT', '2'), ('GITHUB_REF', 'refs/heads/other'), ('SPANVER_ACCEPTANCE', '1')])
def test_real_numerics_refuse_nonmanual_or_held_or_other_branch_context(monkeypatch, field, value):
    monkeypatch.setenv('GITHUB_ACTIONS', 'true'); monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT', '1'); monkeypatch.setenv('GITHUB_REF', 'refs/heads/' + f.core.evidence.BRANCH)
    monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False); monkeypatch.setenv(field, value)
    with pytest.raises(ValueError, match='manual'): f.require_numeric_ci()


def test_source_metadata_is_full_identity_not_count_only(monkeypatch):
    s = {'run_id': 111, 'artifact_id': 222, 'head_sha': 'b'*40, 'event': 'workflow_dispatch', 'conclusion': 'success',
         'artifact_name': 'fixture', 'artifact_digest': 'sha256:'+'c'*64}
    r = {'id': 111, 'status': 'completed', 'conclusion': 'success', 'head_sha': s['head_sha'], 'run_attempt': 1, 'event': 'workflow_dispatch'}
    a = {'id': 222, 'expired': False, 'name': 'fixture', 'digest': s['artifact_digest'], 'workflow_run': {'id': 111, 'head_sha': s['head_sha']}}
    monkeypatch.setattr(f.j, 'gh', lambda path: copy.deepcopy(r if 'runs/' in path else a))
    f.verify_source(s)
    for key in ('artifact_digest', 'artifact_name', 'head_sha', 'conclusion', 'event'):
        wrong = dict(s, **{key: 'wrong'})
        with pytest.raises(ValueError): f.verify_source(wrong)
    a['expired'] = True
    with pytest.raises(ValueError): f.verify_source(s)


def metric(f1, fpr):
    return {'span_level': {'f1': f1, 'recall': f1, 'precision': f1, 'fp': 1}, 'token_level': {'fpr': fpr}}


@pytest.mark.parametrize('safe,expected', [(.495, 'safe'), (.49499999999, 'best'), (.49, 'best')])
def test_final_absolute_margin_rule_and_no_silent_hard_limit(safe, expected):
    cells = [{'id': 'best', 'metrics': metric(.5, .399)}, {'id': 'safe', 'metrics': metric(safe, .38)},
             {'id': 'infeasible', 'metrics': metric(.99, .40001)}]
    chosen, receipt = f.choose_margin(cells)
    assert chosen['id'] == expected and receipt['preferred_selected'] is (expected == 'safe')
    assert receipt['hard_best_F1'] == .5


def test_no_margin_and_no_feasible_point_are_explicit():
    chosen, receipt = f.choose_margin([{'metrics': metric(.5, .39)}])
    assert receipt['preferred_best_F1'] is None and receipt['preferred_selected'] is False
    with pytest.raises(ValueError): f.choose_margin([{'metrics': metric(.7, .41)}])


def test_threshold_selector_is_TRAIN_only_and_matches_frozen_evaluator(gold):
    p = tiny_plan(); rows = gold[:8]; tables = simple_tables(rows, risks=[.1, .9]*4)
    policy, observed, receipt = f.select_policy(rows, tables, p)
    raw, _ = f.measured(rows, tables, policy)
    for level, fields in [('span_level', ('tp', 'fp', 'fn', 'f1')), ('token_level', ('tp', 'fp', 'fn', 'tn', 'fpr'))]:
        assert {k: raw[level][k] for k in fields} == {k: observed[level][k] for k in fields}
    assert raw['span_level']['f1'] == 1 and raw['token_level']['fpr'] == 0
    assert receipt['VAL_used'] is False and receipt['bounded_not_exhaustive']
    assert receipt['preferred_selected']
    with pytest.raises(ValueError, match='TRAIN-only'):
        f.select_policy([dict(rows[0], split='val')], tables, p)


def test_all_empty_policy_always_feasible_and_not_fabricated_gain(gold):
    tables = simple_tables(gold[:6], risks=[1.]*6)
    policy, raw, receipt = f.select_policy(gold[:6], tables, tiny_plan())
    assert raw['token_level']['fpr'] <= .4
    assert any(c['metrics']['span_level']['tp'] == c['metrics']['span_level']['fp'] == 0 for c in receipt['cells'])


def test_meta_rows_align_candidate_identity_order_and_full_crossfit_risks(gold):
    rows = gold[:6]; base = {fam: simple_tables(rows, risks=[.1+j*.1]*6) for j, fam in enumerate(f.BASES)}
    matrix, records = f.meta_matrix(rows, base)
    assert matrix['vectors'].shape == (6, 3)
    assert np.allclose(matrix['vectors'][0], [.1, .2, .3])
    assert matrix['labels'].tolist() == [0, 1, 0, 1, 0, 1]
    assert [r['pair_id'] for r in records] == [q['pair_id'] for q in rows]
    wrong = copy.deepcopy(base); wrong['silver'][rows[0]['pair_id']]['rows'][0]['end'] -= 1
    with pytest.raises(ValueError, match='candidate'): f.meta_matrix(rows, wrong)
    with pytest.raises(ValueError): f.meta_matrix([dict(rows[0], split='val')], base)


def test_fixed_averaging_cannot_change_candidate_filter_or_gate_recipe(gold):
    rows = gold[:4]; tables = {fam: simple_tables(rows, risks=[.3+j*.1]*4) for j, fam in enumerate(f.BASES)}
    result = f.combine_tables(rows, tables, 'average')
    for q in rows:
        own = result[q['pair_id']]
        assert own['rows'][0]['risk'] == pytest.approx(.4)
        assert own['gate_probability'] == pytest.approx(.8)
        assert len(own['rows']) == 1
    with pytest.raises(ValueError): f.combine_tables(rows, tables, 'unregistered')


@pytest.mark.parametrize('method', ['logistic', 'gbm'])
def test_portable_meta_export_and_refit_have_finite_exact_predictions(tmp_path, method):
    from tools.run_oof_v6 import spec_matrix
    x = np.asarray([[i/30, (i%5)/5, (i%7)/7] for i in range(60)])
    y = np.asarray([i%2 for i in range(60)])
    m = {'vectors': x, 'labels': y, 'quality': y.astype(float), 'weights': np.ones(60)}
    p = tiny_plan(); pars = p['meta_gbm_parameters'] if method == 'gbm' else p['meta_logistic_parameters']
    spec = spec_matrix(tmp_path, 'meta', m, 'meta_'+method, pars)
    one = f.fit_components(tmp_path, {'meta': spec}, p)
    two = f.fit_components(tmp_path, {'meta': spec}, p)
    assert f.j.canonical(one) == f.j.canonical(two)
    fn = f.portable_meta_predictor(one['meta'])
    assert all(0 <= fn(v) <= 1 for v in x)
    with pytest.raises(ValueError):
        f.fit_components(tmp_path, {'meta': dict(spec, parameters={'wrong': True})}, p)


def test_true_independent_subprocess_exact_refit_uses_only_authored_numeric_matrix(tmp_path):
    from tools.run_oof_v6 import spec_matrix
    p = f.plan()
    x = np.asarray([[i, i%3, i%5] for i in range(60)], dtype=float)
    y = np.asarray([i%2 for i in range(60)], dtype=np.int32)
    matrix = {'vectors': x, 'labels': y, 'weights': np.ones(60), 'quality': y.astype(float)}
    spec = spec_matrix(tmp_path, 'fixture-meta', matrix, 'meta_logistic', p['meta_logistic_parameters'])
    models = f.exact_fit(tmp_path, {'meta': spec}, p)
    assert (tmp_path / 'independent-repeat/models.json').is_file()
    assert f.read(tmp_path / 'independent-repeat/models.json') == models


def test_base_weight_point_two_is_applied_once_to_candidates_and_gate(monkeypatch, tmp_path, gold):
    from tools import levers_learning_v6 as learn
    from spanver import lexical_v6
    p = tiny_plan(); parent = gold[:12]; silver = [dict(row(100), source_dataset=f.SILVER_SOURCE)]
    cached = cache_for(parent)
    monkeypatch.setattr(f, 'protected_exclusion', lambda rows: True)
    pop = f.Population({'train.jsonl': parent}, parent, silver, [], cached)
    base, plus, hp, idf, ledger = pop.pools([])
    assert ledger['head_silver_pairs'] == 0
    silver_pool = learn.build_pool(silver, idf, extended=True)
    for q, (left, right) in zip(plus.pairs, plus.offsets):
        if q['pair_id'] == silver[0]['pair_id']:
            assert np.array_equal(plus.weights[left:right], silver_pool.weights * .2)
    saved = {}
    def fake_exact(folder, specs, plan):
        from tools.run_oof_v6 import read_matrix
        for k, s in specs.items(): saved[k] = read_matrix(folder, s)
        return f.fit_components(folder, specs, plan)
    monkeypatch.setattr(f, 'exact_fit', fake_exact)
    models, idf, bundle = f.fit_base(pop, [], 'silver', tmp_path/'fit', p)
    assert saved['gate']['weights'][-1] == .2
    assert not np.shares_memory(saved['lexical']['weights'], saved['gate']['weights'])
    scored = f.score_base(parent[:3], models, idf, 'silver', cached)
    assert set(scored) == {q['pair_id'] for q in parent[:3]}
    assert bundle['head_matrix']['features'] == 78
    assert (tmp_path/'fit/lexical-coordinates.npy').is_file()


def test_prefit_matrix_mismatch_stops_before_any_estimator(monkeypatch, tmp_path, gold):
    parent = gold[:9]; cached = cache_for(parent)
    monkeypatch.setattr(f, 'protected_exclusion', lambda rows: True)
    pop = f.Population({'train.jsonl': parent}, parent, [], [], cached)
    monkeypatch.setattr(f, 'exact_fit', Mock(side_effect=AssertionError('must not fit')))
    with pytest.raises(ValueError, match='identity changed'):
        f.fit_base(pop, [], 'winner', tmp_path/'fit', tiny_plan(), expected={'forged': True})
    f.exact_fit.assert_not_called()


def test_actual_prefit_exports_authored_matrices_and_future_exclusions_without_fits(monkeypatch, tmp_path, gold):
    parent = [row(i, positive=True) for i in range(12)]; cached = cache_for(parent)
    monkeypatch.setattr(f, 'protected_exclusion', lambda rows: True)
    pop = f.Population({'train.jsonl': parent}, parent, [], [], cached)
    graph, *_ = f.exclusion_graph(parent)
    with f.no_fit_guard(): result = f.preflight(pop, graph, tmp_path, tiny_plan())
    assert result['prefit_base_populations'] == 18 and result['model_fits_performed'] is False
    assert result['model_inference_performed'] is False
    assert f.read(tmp_path/'exclusion-DAG.json') == graph
    assert len(f.read(tmp_path/'prefit-signatures.json')) == 6


def test_component_bootstrap_retains_counts_orders_draws_and_identical_null(tmp_path, gold):
    from tools.noise_v6 import components
    rows = gold[:6]; pred = {q['pair_id']: q['spans'] for q in rows}
    result = f.uncertainty(rows, {'silver': pred, 'winner': pred}, components(rows), [('silver', 'winner')], tiny_plan(), tmp_path/'ci')
    comp = result['primary_document_source_components']['comparisons']['silver__vs__winner']
    assert comp['SpanF1']['paired_delta_CI95_percentile'] == [0., 0.]
    assert comp['SpanF1']['Holm_p'] == 1
    assert (tmp_path/'ci/pair-counts.npz').is_file() and (tmp_path/'ci/draw-weights.npz').is_file()


def test_portable_json_has_deterministic_sets_and_strict_nan_rejection(tmp_path):
    path = tmp_path/'evidence.json'
    f.write_json(path, {'units': {(9, 12), (0, 4)}, 'value': 1})
    assert f.read(path) == {'units': [[0, 4], [9, 12]], 'value': 1}
    with pytest.raises(ValueError): f.write_json(path, {'risk': float('nan')})


def test_raw_manifest_and_prior_source_reject_tampering(monkeypatch, tmp_path):
    f.write_json(tmp_path/'policy.json', {'policy': 'fixture'})
    proof = f.write_raw_manifest(tmp_path)
    assert proof['raw_file_count'] == 1
    monkeypatch.setattr(f, 'source_folder', lambda name: tmp_path)
    monkeypatch.setattr(f.core, 'verify_archive', lambda name: ({}, proof))
    assert f.prior_source('freeze')[0] == tmp_path
    (tmp_path/'policy.json').write_text('tampered')
    with pytest.raises(ValueError, match='bytes differ'): f.prior_source('freeze')


def test_public_result_defense_rejects_raw_text_not_metrics():
    f.j.no_plaintext({'VAL': metric(.4, .3), 'TRAIN_admitted_pairs': 250})
    with pytest.raises(ValueError): f.j.no_plaintext({'document_text': 'raw source text'})


def test_closed_runners_and_original_core_have_not_been_relaxed():
    source = Path(f.__file__).read_text()
    for forbidden in ('prepare_levers_v6.main(', 'freeze_data.prepare_development(', 'old.select(', 'old.confirm(',
                      'experiment_silver_v6.run(', 'core.adjudicate(', 'numeric.selection('):
        assert forbidden not in source
    assert "def main()" in source and "'VAL_is_historically_reused_not_untouched': True" in source
    assert "'VAL_fit_search_or_rescue_performed': False" in source
    assert "'head_silver_pairs': 0" in source
    assert "'pooled_in_sample_meta_scoring_used': False" in source
    assert "'meta_training_has_further_base_crossfits': True" in source


def test_JSON_roundtrip_restores_exact_frozen_decoder_not_silent_single_span(tmp_path):
    from spanver import ensemble, multispan
    answer = 'Завод выпустил 19 деталей. Цех отгрузил 27 изделий.'
    first_end = answer.index('.'); second_start = first_end + 2
    evidence = {'content_words': 6, 'aligned_content_recall': .8, 'explicit_kind': None,
                'operator_difference': False, 'role_difference': False}
    table = {'rows': [{'start': left, 'end': right, 'text': answer[left:right+1], 'risk': risk,
                      'precision_type': 'number', 'precision_evidence': evidence}
                     for left,right,risk in ((0,first_end,.91),(second_start,len(answer)-1,.9))], 'gate_probability': .8}
    table = multispan.with_units(table, answer); policy = tiny_plan()['base_policy']
    before = ensemble.decode(table, policy)
    assert len(before) == 2  # both input-aligned independent number clauses
    f.write_json(tmp_path/'tables.json', {'AUTHORED': table}); loaded = f.read(tmp_path/'tables.json')
    assert len(ensemble.decode(loaded['AUTHORED'], policy)) == 1  # regression witness, NOT accepted behavior
    # Deliberately no document/reference/spans/labels: restoration is input-only.
    restored = f.restore_input_units([{'pair_id': 'AUTHORED', 'model_output': answer}], loaded)
    assert f.j.canonical(ensemble.decode(restored['AUTHORED'], policy)) == f.j.canonical(before)
    assert restored['AUTHORED']['rows'] == loaded['AUTHORED']['rows']
    assert isinstance(restored['AUTHORED']['atomic_spans'], set)
    assert isinstance(restored['AUTHORED']['sentence_units'], set)


@pytest.mark.parametrize('mode', ['missing', 'duplicate'])
def test_JSON_restoration_cannot_drop_or_duplicate_scored_inputs(gold, mode):
    rows = gold[:2]; tables = simple_tables(rows)
    if mode == 'missing': tables.pop(rows[0]['pair_id'])
    else: rows.append(copy.deepcopy(rows[0]))
    with pytest.raises(ValueError, match='membership'): f.restore_input_units(rows, tables)


def test_serialization_amendment_preserves_all_original_scientific_fields_and_AST():
    p = f.plan(); a = f.serialization_amendment(p)
    parent = f.core.read(a['parent_numerical_plan_path'])
    assert sha256(f.ROOT/a['parent_numerical_plan_path']) == a['parent_numerical_plan_sha256']
    assert {k:v for k,v in p.items() if k in parent and k != 'files_sha256'} == {k:v for k,v in parent.items() if k != 'files_sha256'}
    assert {'Population', 'exclusion_graph', 'fit_base', 'fit_components', 'fit_meta', 'meta_matrix',
            'silver_stage', 'stack_stage', 'select_policy', 'choose_margin', 'val_stage', 'uncertainty'} <= set(a['unchanged_AST_sha256'])
    p['lexical_parameters'] = dict(p['lexical_parameters'], min_samples_leaf=26)
    with pytest.raises(ValueError, match='scientific protocol'): f.serialization_amendment(p)


def test_only_exact_unaffected_parent_stage_heads_are_reusable():
    p = f.plan(); a = f.serialization_amendment(p)
    body = {'numerical_plan_sha256': a['parent_numerical_plan_sha256'],
            'provenance': {'sha': a['compatible_parent_stage_heads']['silver-preflight']},
            'TRAIN_admitted_pairs': 250, 'evaluation_reference_sha256': '3f4a86cea1f8c32cd8cb3a1d528a56707abfdb099e45d12d0e85e812117736b8',
            'model_fits_performed': False, 'prefit_base_populations': 18}
    assert f.compatible_prior('silver-preflight', body, p)
    assert not f.compatible_prior('stack', body, p)
    body['provenance']['sha'] = '0'*40
    assert not f.compatible_prior('silver-preflight', body, p)
    body['provenance']['sha'] = a['compatible_parent_stage_heads']['silver']
    body.update(all_refits_exact=True, new_base_fit_bundles=18)
    assert f.compatible_prior('silver', body, p)
    body['new_base_fit_bundles'] = 19
    assert not f.compatible_prior('silver', body, p)
