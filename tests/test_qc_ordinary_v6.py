"""Authored-only ordinary-file adapter/no-fit/reporting regressions."""
import ast
import copy
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from tools import run_qc_ordinary_v6 as r, qc_ordinary_evidence_v6 as e, auto_v6_evidence as j
from tools.protocol_common import sha256, write_json


def test_real_source_pins_numerical_ASTs_and_four_original_byte_receipts():
    registration, numerical = r.check_plan('fixtures')
    assert registration['new_fresh_bundles'] == 18 and registration['new_independent_refit_bundles'] == 18
    assert numerical['selector']['FPR_limit'] == .4 and r.numerical_identity()
    assert r.rebuilt.original_contracts()['train-qc']['bytes'] == 12492552


@pytest.mark.parametrize('name', ['preflight', 'fit_bundle', 'selection'])
def test_any_numerical_AST_change_in_adapter_refused(name, tmp_path, monkeypatch):
    (tmp_path / 'tools').mkdir()
    for f in ('tools/run_qc_ordinary_v6.py', 'tools/complete_qc_targets_v6.py'):
        shutil.copyfile(r.ROOT / f, tmp_path / f)
    monkeypatch.setattr(r.target, 'numerical_identity', lambda **kw: None)
    p = tmp_path / 'tools/run_qc_ordinary_v6.py'; module = ast.parse(p.read_text())
    fn = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == name)
    fn.body.append(ast.Pass()); p.write_text(ast.unparse(module))
    with pytest.raises(ValueError, match='any target-aware'): r.numerical_identity(root=tmp_path)


@pytest.mark.parametrize('name', ['execute', 'score', 'probabilities', 'fit_bundle', 'exact_refit'])
def test_no_fit_guard_refuses_any_estimation_or_inference_and_restores_functions(name):
    original = getattr(r.numeric, name)
    with r.no_fit_guard():
        with pytest.raises(AssertionError, match='no-fit stage'): getattr(r.numeric, name)(None)
    assert getattr(r.numeric, name) is original


def test_no_fit_guard_blocks_metrics_search_and_bootstrap():
    with r.no_fit_guard():
        for call in (lambda: r.metrics(None, None), lambda: r.contract.select_policy(None, None, None, None),
                     lambda: r.numeric.old.summarize_comparisons(None, None, None, None, None, None)):
            with pytest.raises(AssertionError, match='no-fit'): call()


def authored_payloads(tmp_path, monkeypatch):
    contracts, data = {}, {}
    manifest = {'all_pass': True, 'source_admitted_for_next_no_fit_preflight': True}
    write_json(tmp_path / 'manifest.json', manifest); (tmp_path / 'registry').mkdir()
    for name in r.rebuilt.NAMES:
        value = {'schema': 'v6-auto-QC-candidate-dataset-v1', 'dataset_name': name,
                 'items': [{'pair_id': 'AUTHORED', 'split': 'train', 'spans': [], 'clean': True,
                            'provenance': {'not_dropped': ['z', 'a']}}]}
        raw = j.canonical(value); (tmp_path / 'registry' / (name + '.json')).write_bytes(raw)
        contracts[name] = {'sha256': j.sha(raw), 'bytes': len(raw)}; data[name] = value
    monkeypatch.setattr(r, 'archived_receipt', lambda *args, **kw: ({}, manifest))
    monkeypatch.setattr(r.rebuilt, 'original_contracts', lambda: copy.deepcopy(contracts))
    return data, contracts


def test_only_original_complete_canonical_plaintexts_admitted(tmp_path, monkeypatch):
    data, _ = authored_payloads(tmp_path, monkeypatch)
    result = r.read_plain_TRAIN(tmp_path)
    assert set(result) == set(r.rebuilt.NAMES) and result['train-qc'] == data['train-qc']['items']


@pytest.mark.parametrize('case', ['provenance', 'newline', 'reorder-list', 'changed-manifest'])
def test_counts_or_labels_match_is_not_enough_for_source_admission(case, tmp_path, monkeypatch):
    data, _ = authored_payloads(tmp_path, monkeypatch)
    p = tmp_path / 'registry/train-qc.json'
    if case == 'provenance':
        data['train-qc']['items'][0]['provenance']['not_dropped'] = []; p.write_bytes(j.canonical(data['train-qc']))
    if case == 'newline': p.write_bytes(p.read_bytes() + b'\n')
    if case == 'reorder-list':
        data['train-qc']['items'][0]['provenance']['not_dropped'].reverse(); p.write_bytes(j.canonical(data['train-qc']))
    if case == 'changed-manifest': write_json(tmp_path / 'manifest.json', {'all_pass': False})
    with pytest.raises(ValueError): r.read_plain_TRAIN(tmp_path)


def nofit_body():
    audit = {'all_pass': True, 'controlled_pairs': 6000, 'proof_bound_span_changed_pairs': 1300,
        'independent_binary_and_quality_oracles_match_both_arms': True,
        'exact_pre_QC_numerical_weight_oracle_matches_both_arms': True,
        'feature_weight_coordinate_order_identity_preserved': True, 'input_pools_mutated': False}
    plan = sha256(r.ROOT / r.TECH_PLAN)
    receipt = {'plan_sha256': r.target.ORIGINAL_PLAN_SHA, 'ordinary_plan_sha256': plan}
    body = {'ordinary_plan_sha256': plan, 'all_input_pools_validated': True,
        'model_fits_performed': False, 'model_inference_performed': False,
        'OOF_metrics_or_bootstrap_performed': False, 'VAL_reference_opened': False, 'held_opened': False,
        'populations': {a: {b: {} for b in r.BUNDLES} for a in r.inputs.NEW_ARMS},
        'synthetic_target_audit': audit, 'ordinary_raw_evidence': {'file_count': 1}}
    return receipt, body


def test_successful_actual_no_fit_and_raw_oracle_required_before_select(monkeypatch):
    receipt, body = nofit_body(); monkeypatch.setattr(r, 'archived_receipt', lambda *args, **kw: (receipt, body))
    assert r.preflight_prerequisite()[1] == body


@pytest.mark.parametrize('case', ['no-oracle', 'only800', 'missing-bundle', 'missing-arm', 'fit', 'inference', 'metrics',
                                  'VAL', 'held', 'no-raw', 'weights', 'mutated', 'plan'])
def test_fixtures_or_partial_no_fit_cannot_unlock_estimators(case, monkeypatch):
    receipt, body = nofit_body()
    if case == 'no-oracle': body['synthetic_target_audit'] = {}
    if case == 'only800': body['synthetic_target_audit']['controlled_pairs'] = 800
    if case == 'missing-bundle': body['populations'][r.inputs.AFTER].pop(r.BUNDLES[0])
    if case == 'missing-arm': body['populations'].pop(r.inputs.BEFORE)
    if case == 'fit': body['model_fits_performed'] = True
    if case == 'inference': body['model_inference_performed'] = True
    if case == 'metrics': body['OOF_metrics_or_bootstrap_performed'] = True
    if case == 'VAL': body['VAL_reference_opened'] = True
    if case == 'held': body['held_opened'] = True
    if case == 'no-raw': body['ordinary_raw_evidence'] = {}
    if case == 'weights': body['synthetic_target_audit']['exact_pre_QC_numerical_weight_oracle_matches_both_arms'] = False
    if case == 'mutated': body['synthetic_target_audit']['input_pools_mutated'] = True
    if case == 'plan': receipt['ordinary_plan_sha256'] = 'f' * 64
    monkeypatch.setattr(r, 'archived_receipt', lambda *args, **kw: (receipt, body))
    with pytest.raises(ValueError, match='actual no-fit'): r.preflight_prerequisite()


def test_raw_evidence_is_ordinary_exact_files_not_ciphertext(tmp_path, monkeypatch):
    for name in ('encrypt', 'decrypt', '_crypto'):
        monkeypatch.setattr(j, name, lambda *args, **kw: pytest.fail('no retired transport operations'))
    path = tmp_path / 'row-order.json'; path.write_bytes(b'{"AUTHORED":true}\n')
    np.savez_compressed(tmp_path / 'matrix.npz', vectors=np.arange(6).reshape((2, 3)), labels=np.asarray([0, 1]))
    receipt = r.raw_manifest(tmp_path)
    assert receipt['file_count'] == 2 and receipt['total_bytes'] == sum(p.stat().st_size for p in tmp_path.iterdir())
    assert {f['sha256'] for f in receipt['files']} == {sha256(p) for p in tmp_path.iterdir()}
    j.no_plaintext(receipt)


def test_linked_raw_artifacts_refused(tmp_path):
    (tmp_path / 'AUTHORED').write_text('test'); (tmp_path / 'linked').symlink_to(tmp_path / 'AUTHORED')
    with pytest.raises(ValueError, match='linked'): r.raw_manifest(tmp_path)


def counts_fixture(directory, *, different_draws=False):
    groups = [[0, 1], [2, 3]]; boot = r.numeric.old.boot
    matrix = np.ones((4, len(boot.FIELDS)), dtype=np.int64)
    counts = {a: matrix.copy() for a in r.inputs.ALL_ARMS}
    draws = {'pairs': boot.weights(4, 1000, 7), 'document_components': boot.weights(2, 1000, 8)}
    for name in ('primary', 'old-reference-sensitivity'):
        out = directory / name; out.mkdir()
        np.savez_compressed(out / 'pair-counts.npz', **counts)
        own = {k: v.copy() for k, v in draws.items()}
        if different_draws and name == 'old-reference-sensitivity': own['pairs'][0, 0] += 1
        np.savez_compressed(out / 'draw-weights.npz', **own)
    return groups


def test_label_only_reports_separate_family_and_reuses_exact_draws_without_fit(tmp_path):
    groups = counts_fixture(tmp_path)
    with r.no_fit_guard(): value = r.label_only_effects(tmp_path, groups)
    assert value['same_frozen_predictions_before_after_references'] and value['same_saved_draw_weights_reused']
    assert value['paired_reference_reporting_family_size'] == 4 and value['new_fits_or_policy_search'] is False
    assert value['changes_selection'] is False and set(value['arms']) == set(r.inputs.ALL_ARMS)
    j.no_plaintext(value)


def test_mismatched_draws_cannot_masquerade_as_paired_reference_effect(tmp_path):
    groups = counts_fixture(tmp_path, different_draws=True)
    with pytest.raises(ValueError, match='exact paired'): r.label_only_effects(tmp_path, groups)


@pytest.mark.parametrize('stage', ['preflight', 'select'])
def test_local_corpus_or_hidden_stage_execution_refused(stage, monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(ValueError, match='manual TRAIN-only'): r.context(stage)


def test_workflow_manual_sequential_no_source_rebuild_secrets_or_VAL_entrypoints():
    s = (r.ROOT / e.WORKFLOW).read_text(); w = yaml.load(s, Loader=yaml.BaseLoader)
    assert set(w['on']) == {'push', 'workflow_dispatch'}
    assert w['on']['push']['paths'] == ['.github/workflows/v6-qc-ordinary.yml']
    assert w['on']['workflow_dispatch']['inputs']['stage']['options'] == ['fixtures', 'preflight', 'select']
    assert 'download-artifact' not in str(w['jobs']['authored-ordinary-adapter'])
    assert not any(t in s for t in ('secrets.', 'freeze_data.py', 'run_auto_label_qc_v6.py',
        'prepare_levers_v6.py', 'environment:', 'requirements-auto', 'requirements-train-head'))
    assert '15981936605' in s and 'raw-matrices-models-and-row-order' in s
    module = ast.parse((r.ROOT / 'tools/run_qc_ordinary_v6.py').read_text())
    main = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    calls = {n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id for n in ast.walk(main)
        if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))}
    assert not calls & {'serve', 'seal_private', 'encrypt', 'decrypt', 'load_registry', 'prepare_development'}
