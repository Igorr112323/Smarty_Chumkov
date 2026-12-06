"""Authored-only sequential/matched-QC/no-fit/no-repeat regressions."""
import copy
import hashlib
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import qc_ablation_inputs_v6 as i, run_qc_ablation_v6 as r
from tools import label_qc_auto_v6 as qc
from tools.levers_learning_v6 import Pool
from tools.protocol_common import write_json, sha256
from tools.synthetic_front_v6 import generate


def row(pid='AUTHORED-one', *, spans=None):
    spans = [] if spans is None else spans
    return {'pair_id': pid, 'document_text': 'Код 12 указан в документе.', 'model_output': 'Код 12',
            'split': 'train', 'source_dataset': 'gold_v3', 'spans': spans, 'clean': not spans}


def span(end=5):
    return {'start': 0, 'end': end, 'text': 'Код 12'[:end+1], 'type': 'entity'}


def test_same_input_roles_and_lineage_no_automatic_semantics():
    before = [row(spans=[span()])]; after = [row(spans=[span(2)])]
    assert i.unchanged_inputs(before, after) == 1
    assert before[0]['spans'][0]['end'] == 5
    for field, value in [('split', 'val'), ('pair_id', 'OTHER'), ('source_dataset', 'weak'),
                         ('document_text', 'Другой документ'), ('donor_document_sha256', 'f'*64)]:
        bad = copy.deepcopy(after); bad[0][field] = value
        with pytest.raises(ValueError, match='QC may not change'): i.unchanged_inputs(before, bad)
    bad = copy.deepcopy(after); bad[0]['clean'] = True
    with pytest.raises(ValueError, match='geometry/clean'): i.unchanged_inputs(before, bad)


def fixture_admission():
    synthetic, _ = generate(128)
    fixed = [qc.repair_controlled(p)[0] for p in synthetic]
    filtered = synthetic[:32]; index = {p['pair_id']: p for p in fixed}
    train = [row(spans=[span()])]; changed = [row(spans=[span(2)])]
    front = {'train.jsonl': train, 'synthetic6000.jsonl': synthetic}
    prepared = {'gold-only.jsonl': train, 'filtered800.jsonl': filtered}
    datasets = {'train-qc': changed, 'gold-qc': changed, 'authored6000-qc': fixed,
                'filtered800-qc': [index[p['pair_id']] for p in filtered]}
    opts = {'endpoint_changes': 1,
            'synthetic_changes': sum(qc.label_signature(a) != qc.label_signature(b) for a, b in zip(synthetic, fixed)),
            'filtered_changes': sum(qc.label_signature(a) != qc.label_signature(b) for a, b in zip(filtered, datasets['filtered800-qc']))}
    return front, prepared, datasets, opts


def test_complete_controlled_QC_proof_and_fixed_subset_not_a_refilter():
    front, prepared, datasets, opts = fixture_admission()
    result = i.admit(front, prepared, datasets, **opts)
    assert result['R4b_proof_rechecked_for_all6000']
    assert result['all6000_synthetic_changed_pairs'] > 0
    wrong = copy.deepcopy(datasets); wrong['filtered800-qc'].reverse()
    with pytest.raises(ValueError, match='membership/order'): i.admit(front, prepared, wrong, **opts)
    wrong = copy.deepcopy(datasets); wrong['val-qc'] = []
    with pytest.raises(ValueError, match='only four'): i.admit(front, prepared, wrong, **opts)
    with pytest.raises(ValueError, match='all1300'): i.admit(front, prepared, datasets, **dict(opts, synthetic_changes=0))


def test_not_a_generic_comma_clipping_rule_or_a_model_vote():
    front, prepared, datasets, opts = fixture_admission()
    for p in datasets['authored6000-qc']:
        if p['spans']:
            s = p['spans'][0]; s['end'] -= 1; s['text'] = p['model_output'][s['start']:s['end']+1]
            break
    # Either exact change count or original template oracle must reject.
    with pytest.raises(ValueError): i.admit(front, prepared, datasets, **opts)


def test_matched_correction_changes_targets_not_features_geometry_or_weights():
    np = pytest.importorskip('numpy')
    before = row(spans=[span()]); after = row(spans=[span(2)])
    pool = Pool([before], [(0, 2)], np.zeros((2, 57)), np.zeros((2, 0)), np.array([[0, 5], [0, 2]]),
                np.array([1., .5]), np.array([1, 1]), np.array([8., 3.]), np.zeros(2))
    fixed = i.matched_target_relabel(pool, [after])
    assert fixed.weights is pool.weights and np.array_equal(fixed.weights, np.array([8., 3.]))
    assert fixed.base is pool.base and fixed.coords is pool.coords and fixed.offsets is pool.offsets
    assert not np.array_equal(fixed.quality, pool.quality)
    assert before['spans'][0]['end'] == 5
    bad = copy.deepcopy(after); bad['model_output'] = 'OTHER'
    with pytest.raises(ValueError, match='relabel'): i.matched_target_relabel(pool, [bad])


def test_matrix_preflight_hash_pins_order_dtype_all_values_not_only_shapes():
    np = pytest.importorskip('numpy')
    matrix = {'vectors': np.array([[0., 1.], [1., 0.]]), 'labels': np.array([0, 1]),
              'quality': np.array([0., 1.]), 'weights': np.ones(2)}
    original = i.matrix_fingerprint(matrix)
    reordered = dict(matrix, vectors=matrix['vectors'][::-1])
    assert original['vectors']['shape'] == i.matrix_fingerprint(reordered)['vectors']['shape']
    assert original['vectors']['sha256'] != i.matrix_fingerprint(reordered)['vectors']['sha256']
    assert original['labels'] != i.matrix_fingerprint(dict(matrix, labels=matrix['labels'].astype('float64')))['labels']


@pytest.mark.parametrize('excluded', [set(), {'UNKNOWN-gold'}])
def test_no_full_TRAIN_population_or_unknown_exclusion_can_be_fitted(excluded):
    pop = i.Population.__new__(i.Population); pop.gold = [row()]
    with pytest.raises(ValueError, match='no full-TRAIN'): pop.fit_pools(excluded)


@pytest.mark.parametrize('arm', [i.RETAINED, 'lexical_fuzzy_entities', 'common_control', 'full', 'silver', 'stack'])
def test_retained_original_arms_or_later_stages_cannot_get_new_pools(arm):
    with pytest.raises(ValueError, match='retained SELECT'): r.pools_for(None, {'AUTHORED'}, arm)


@pytest.mark.parametrize('bundle,arm', [('full', i.ENDPOINT), ('outer-3', i.AFTER),
    ('outer-0', i.RETAINED), ('../outer-0', i.BEFORE)])
def test_exact18_bundle_guard_before_any_estimation(tmp_path, monkeypatch, bundle, arm):
    monkeypatch.setattr(r.numeric, 'training_matrices', lambda *a, **kw: pytest.fail('must guard before numeric preparation'))
    with pytest.raises(ValueError, match='only18new'):
        r.fit_bundle(tmp_path / 'fit', bundle, arm, {}, {}, {}, {}, None)
    assert not (tmp_path / 'fit').exists()


def fake_preflight_signature(arm):
    vector = {'shape': [2, 57], 'dtype': 'float64', 'sha256': 'a'*64}
    return {'matrices': {'pretraining': {'vectors': vector, 'weights': vector,
            'labels': {'sha256': ('b' if arm == i.BEFORE else 'c')*64}}},
            'fit_pair_order_sha256': 'd'*64, 'head_pair_order_sha256': 'e'*64,
            'fit_local_IDF_sha256': 'f'*64, 'training_ledger': {}}


def test_preflight_never_calls_fit_inference_metrics_bootstrap_or_full_pool(monkeypatch):
    for module, name in [(r, 'fit_bundle'), (r, 'metrics'), (r.numeric, 'score')]:
        monkeypatch.setattr(module, name, lambda *a, **kw: pytest.fail('preflight must not fit/score/measure'))
    monkeypatch.setattr(r.numeric.old, 'summarize_comparisons', lambda *a, **kw: pytest.fail('no preflight bootstrap'))
    selected = []
    def pools(pop, excluded, arm):
        assert excluded; selected.append((frozenset(excluded), arm)); return {'ARM': arm}, {}, None
    monkeypatch.setattr(r, 'pools_for', pools)
    monkeypatch.setattr(r, 'signature', lambda pools, *a: fake_preflight_signature(pools['ARM']))
    result = r.preflight(None, {}, {'AUTHORED-0': 0, 'AUTHORED-1': 1, 'AUTHORED-2': 2},
                         {'recipes': {n: {} for n in i.NEW_ARMS}}, {})
    assert len(selected) == 18 and set(result) == set(i.NEW_ARMS)
    assert all(set(bundles) == set(r.BUNDLES) for bundles in result.values())


@pytest.mark.parametrize('field', ['vectors', 'weights', 'labels'])
def test_preflight_refuses_confounding_features_weights_or_non_effective_label_arm(monkeypatch, field):
    monkeypatch.setattr(r, 'pools_for', lambda pop, exc, arm: ({'ARM': arm}, {}, None))
    def signature(pools, *args):
        result = fake_preflight_signature(pools['ARM'])
        if pools['ARM'] == i.AFTER:
            result['matrices']['pretraining'][field] = {'sha256': 'b'*64}
        return result
    monkeypatch.setattr(r, 'signature', signature)
    with pytest.raises(ValueError): r.preflight(None, {}, {'AUTHORED-0': 0, 'AUTHORED-1': 1, 'AUTHORED-2': 2},
        {'recipes': {n: {} for n in i.NEW_ARMS}}, {})


def plan_root(tmp_path, monkeypatch):
    root = tmp_path / 'AUTHORED-plan-root'; p = json.loads((r.ROOT / r.PLAN).read_text())
    for name in p['files_sha256']:
        target = root / name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(r.ROOT / name, target)
    target = root / r.PLAN; target.parent.mkdir(parents=True, exist_ok=True); write_json(target, p)
    monkeypatch.setattr(r, 'inherited_sources', lambda root: None)
    return root, p


def fixture_receipt(root):
    report = 'docs/reports/v6-qc-evidence/AUTHORED-fixtures.json'
    write_json(root / report, {'all_pass': True, 'plan_sha256': sha256(root / r.PLAN),
        'provenance': {'sha': 'AUTHORED-sha', 'run_id': 'AUTHORED-run'}})
    f = {'conclusion': 'success', 'run_attempt': 1, 'plan_sha256': sha256(root / r.PLAN), 'all_pass': True,
         'repeat_authorized': False, 'model_fits_performed': False, 'VAL_inference_performed': False,
         'held_opened': False, 'skipped': 0, 'report_path': report, 'report_sha256': sha256(root / report),
         'head_sha': 'AUTHORED-sha', 'run_id': 'AUTHORED-run', 'event': 'push', 'corpus_opened': False,
         'tests': 2, 'failures': 0, 'errors': 0}
    write_json(root / r.FIXTURES, f); return f


def test_source_pinned_new_scope_does_not_modify_any_old_plan(tmp_path, monkeypatch):
    root, p = plan_root(tmp_path, monkeypatch)
    registered, numerical = r.check_plan('fixtures', root=root)
    assert registered['new_fresh_bundles'] == registered['new_independent_refit_bundles'] == 18
    assert numerical['selector']['FPR_limit'] == .40 and numerical['selector']['soft_preference'] == .35
    assert i.BEFORE not in registered['selection_candidates']
    assert registered['recipes'][i.BEFORE] == registered['recipes'][i.AFTER]


@pytest.mark.parametrize('field,value', [('synthetic_pairs', 800), ('synthetic_label_changed_pairs', 200),
    ('new_fresh_bundles', 12), ('VAL_inference_authorized', True), ('full_TRAIN_fit_authorized', True),
    ('seed', 9), ('family_size', 1), ('held_authorized', True), ('stacking_authorized', True)])
def test_registered_numerical_scope_not_adapted_after_results(tmp_path, monkeypatch, field, value):
    root, p = plan_root(tmp_path, monkeypatch); p[field] = value; write_json(root / r.PLAN, p)
    with pytest.raises(ValueError, match='numerical scope'): r.check_plan('fixtures', root=root)


def test_no_QC_dispatch_before_complete_valid_stage1_or_source_pin(tmp_path, monkeypatch):
    root, p = plan_root(tmp_path, monkeypatch)
    path = root / 'data/v6_contract40_completion_receipt.json'
    closed = json.loads(path.read_text()); closed['all19_arm_points_and_conditional_CIs_available'] = False
    write_json(path, closed); p['files_sha256'][path.relative_to(root).as_posix()] = sha256(path); write_json(root / r.PLAN, p)
    with pytest.raises(ValueError, match='complete valid19arm'): r.check_plan('fixtures', root=root)
    (root / 'tools/qc_ablation_inputs_v6.py').write_text('AUTHORED changed source')
    with pytest.raises(ValueError, match='source pin'): r.check_plan('fixtures', root=root)


@pytest.mark.parametrize('stage,pending,symlink', [('preflight', 'data/v6_qc_ablation_preflight_execution.json', False),
    ('preflight', r.PREFLIGHT, True), ('select', 'data/v6_qc_ablation_execution.json', False), ('select', r.TERMINAL, True)])
def test_dispatch_and_terminal_markers_even_dangling_block_repeat(tmp_path, monkeypatch, stage, pending, symlink):
    root, p = plan_root(tmp_path, monkeypatch); target = root / pending
    if symlink: target.symlink_to(root / 'AUTHORED-ABSENT')
    else: write_json(target, {'status': 'in_progress'})
    with pytest.raises(ValueError, match='already dispatched/terminal'): r.check_plan(stage, root=root)


def test_fixture_success_and_separate_no_fit_preflight_required_before_estimation(tmp_path, monkeypatch):
    root, p = plan_root(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match='regular non-symlink.*v6_qc_ablation_fixtures_receipt'):
        r.check_plan('preflight', root=root)
    f = fixture_receipt(root); r.check_plan('preflight', root=root)
    with pytest.raises(ValueError, match='regular non-symlink.*v6_qc_ablation_preflight_receipt'):
        r.check_plan('select', root=root)
    f['skipped'] = 1; write_json(root / r.FIXTURES, f)
    with pytest.raises(ValueError, match='zero-skip'): r.check_plan('preflight', root=root)


def test_hard40_soft35_contract_is_inherited_not_old35_rejection():
    m = {'a': {'span_level': {'f1': .4}, 'token_level': {'fpr': .399}},
         'b': {'span_level': {'f1': .39}, 'token_level': {'fpr': .34}}}
    assert r.contract.choose_arm(m, order=('a', 'b'))['winner'] == 'a'
    m['b']['span_level']['f1'] = .4
    assert r.contract.choose_arm(m, order=('a', 'b'))['winner'] == 'b'


def test_only_ciphertext_private_numerical_archive_is_publishable(tmp_path, monkeypatch):
    pytest.importorskip('cryptography')
    from tools import auto_v6_evidence as t
    hashes, serialization, padding, rsa, AESGCM = t._crypto()
    priv = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    root = tmp_path / 'AUTHORED-root'; (root / 'data').mkdir(parents=True)
    pub = root / 'data/v6_auto_transport.pub.pem'
    pub.write_bytes(priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    monkeypatch.setattr(r, 'ROOT', root)
    private = root / 'PRIVATE-numerical'; private.mkdir(); public = root / 'PUBLIC'
    write_json(private / 'prediction.json', {'pair_id': 'AUTHORED-SECRET', 'text': 'AUTHORED-SOURCE-SECRET'})
    manifest = r.seal_private(private, public)
    t.no_plaintext(manifest)
    uploaded = list(public.rglob('*')); assert uploaded and all(p.suffix == '.json' for p in uploaded if p.is_file())
    for path in uploaded:
        if path.is_file():
            assert b'AUTHORED-SECRET' not in path.read_bytes() and b'AUTHORED-SOURCE-SECRET' not in path.read_bytes()
    assert 'per_pair_matrices_draw_weights_models_row_order_predictions' in manifest


@pytest.mark.parametrize('history_mode', ['duplicate', 'wrong_current', 'too_many', 'artifact_digest'])
def test_GitHub_history_and_source_artifacts_block_implicit_retries(monkeypatch, history_mode):
    rec = {'run_id': 9, 'conclusion': 'success', 'head_sha': 'AUTHORED-source', 'event': 'push',
           'artifact_id': 10, 'artifact_name': 'AUTHORED-artifact', 'artifact_digest_from_GitHub': 'sha256:'+'a'*64}
    monkeypatch.setattr(r, '_object', lambda *a, **kw: rec)
    monkeypatch.setenv('GITHUB_RUN_ID', '41')
    current = {'id': 41, 'path': r.keys.WORKFLOW, 'event': 'workflow_dispatch', 'run_attempt': 1,
        'status': 'in_progress', 'head_branch': r.keys.BRANCH, 'display_title': 'V6 QC OOF ablation / preflight'}
    def api(path):
        if path == 'actions/runs/9':
            return {'status': 'completed', 'conclusion': 'success', 'head_sha': 'AUTHORED-source', 'event': 'push', 'run_attempt': 1}
        if path == 'actions/artifacts/10':
            return {'expired': False, 'workflow_run': {'id': 9}, 'name': 'AUTHORED-artifact',
                    'digest': 'sha256:' + ('b' if history_mode == 'artifact_digest' else 'a')*64}
        if path == 'actions/runs/47240687476': return {'conclusion': 'success', 'run_attempt': 1}
        if path == 'actions/runs/41': return current
        assert '/runs?event=workflow_dispatch&per_page=100' in path
        entry = dict(current, id=42 if history_mode == 'wrong_current' else 41)
        return {'total_count': 101 if history_mode == 'too_many' else 2 if history_mode == 'duplicate' else 1,
                'workflow_runs': [entry, dict(entry, id=40)] if history_mode == 'duplicate' else [entry]}
    monkeypatch.setattr(r.keys, 'api', api)
    with pytest.raises(ValueError): r.verify_sources('preflight')


def test_workflow_uploads_only_public_ciphertext_and_has_no_VAL_or_default_corpus_dispatch():
    yaml = pytest.importorskip('yaml')
    d = yaml.safe_load((r.ROOT / '.github/workflows/v6-qc-ablation.yml').read_text())
    jobs = d['jobs']; corpus = jobs['isolated-QC-TRAIN-only']
    assert 'workflow_dispatch' in corpus['if'] and "!= 'fixtures'" in corpus['if']
    assert all('${{' not in job_id for job_id in jobs)
    steps = corpus['steps']; guard = next(n for n, s in enumerate(steps) if '--mode guard' in s.get('run', ''))
    assert all(n > guard for n, s in enumerate(steps) if 'download-artifact' in s.get('uses', ''))
    uploads = [s['with']['path'] for s in steps if 'upload-artifact' in s.get('uses', '')]
    assert uploads == ['out/v6-qc-public/', 'out/v6-qc-guard-tests/']
    assert corpus['timeout-minutes'] == 360
    assert d['env']['OMP_NUM_THREADS'] == '1' and d['env']['OPENBLAS_CORETYPE'] == 'Haswell'
