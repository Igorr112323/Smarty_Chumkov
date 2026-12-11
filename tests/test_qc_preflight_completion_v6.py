"""Corpus-free path repair/unchanged numeric AST/separate FAIL and receipt gates."""
import ast
import copy
import json
from pathlib import Path
import shutil

import pytest

from tools import complete_qc_preflight_v6 as c, qc_train_key_transport_v6 as old_keys
from tools.protocol_common import write_json, sha256


def test_frozen_registration_and_ALL_old_source_pins_remain_exact():
    registration, numerical = c.check_plan('fixtures')
    c.numerical_identity()
    assert sha256(c.ROOT / c.PLAN) == c.ORIGINAL_PLAN_SHA
    assert registration['synthetic_pairs'] == 6000 and registration['synthetic_label_changed_pairs'] == 1300
    assert registration['new_fresh_bundles'] == registration['new_independent_refit_bundles'] == 18
    assert numerical['selector']['FPR_limit'] == .40 and numerical['selector']['soft_preference'] == .35
    assert c.inputs.BEFORE not in registration['selection_candidates']
    assert json.loads((c.ROOT / c.frozen.PREFLIGHT).read_text())['conclusion'] == 'failure'


def test_numerical_helpers_are_frozen_aliases_and_self_spawning_functions_identical_AST():
    for name in ('pools_for', 'signature', 'preflight', 'replay', 'seal_private'):
        assert getattr(c, name) is getattr(c.frozen, name)
    c.numerical_identity()


def test_separate_transport_identity_without_changing_frozen_crypto_or_allowlist():
    assert old_keys.WORKFLOW == '.github/workflows/v6-qc-ablation.yml' and old_keys.PLAN == c.PLAN
    assert c.keys.WORKFLOW == '.github/workflows/v6-qc-preflight-completion.yml'
    assert c.keys.PLAN == c.TECH_PLAN and c.keys.NAMES == old_keys.NAMES
    assert 'val-qc' not in c.keys.NAMES
    for name in ('binding', 'check_run', 'checked_headers', 'validate_challenge', 'forward_payload',
                 'opened_packets', 'serve', 'forward', 'publish_aggregates', 'fetch_aggregates'):
        a, b = getattr(c.keys, name), getattr(old_keys, name)
        assert a.__code__.co_code == b.__code__.co_code
        assert a.__globals__ is c.keys.__dict__ and a.__globals__ is not b.__globals__
    b = c.keys.binding({'id': 17, 'head_sha': 'AUTHORED'}, 'preflight', 'a'*64, 'b'*64, 123)
    assert b['workflow'] == c.keys.WORKFLOW and b['plan_sha256'] == 'b'*64


def plan_root(tmp_path, monkeypatch):
    root = tmp_path / 'AUTHORED-completion'; p = json.loads((c.ROOT / c.TECH_PLAN).read_text())
    for name in p['files_sha256']:
        target = root / name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(c.ROOT / name, target)
    write_json(root / c.TECH_PLAN, p)
    monkeypatch.setattr(c.frozen, 'check_plan', lambda *a, **kw: ({'AUTHORED': True}, {}))
    return root, p


def prerequisite(root, *, preflight=False):
    path = c.PREFLIGHT if preflight else c.FIXTURES
    report = 'docs/reports/v6-qc-evidence/AUTHORED-' + ('preflight' if preflight else 'fixtures') + '.json'
    body = {'all_pass': True, 'plan_sha256': sha256(root / c.PLAN),
        'completion_plan_sha256': sha256(root / c.TECH_PLAN),
        'verified_QC_reader_root': c.QC_ROOT, 'original_preflight_failure_preserved': True,
        'provenance': {'sha': 'AUTHORED-source', 'run_id': 'AUTHORED-run'}}
    write_json(root / report, body)
    r = {'conclusion': 'success', 'run_attempt': 1, 'plan_sha256': sha256(root / c.PLAN),
        'completion_plan_sha256': sha256(root / c.TECH_PLAN), 'all_pass': True,
        'repeat_authorized': False, 'model_fits_performed': False, 'VAL_inference_performed': False,
        'held_opened': False, 'skipped': 0, 'report_path': report, 'report_sha256': sha256(root / report),
        'head_sha': 'AUTHORED-source', 'run_id': 'AUTHORED-run',
        'event': 'workflow_dispatch' if preflight else 'push', 'corpus_opened': False,
        'tests': 7, 'failures': 0, 'errors': 0, 'model_inference_performed': False,
        'OOF_metrics_or_bootstrap_performed': False, 'all_input_pools_validated': True,
        'original_failed_preflight_run': 47564905803}
    write_json(root / path, r); return r, body


def test_authored_then_no_fit_success_receipt_is_required_before_registered_OOF(tmp_path, monkeypatch):
    root, p = plan_root(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match='regular non-symlink.*path_completion_fixtures'):
        c.check_plan('preflight', root=root)
    prerequisite(root); c.check_plan('preflight', root=root)
    with pytest.raises(ValueError, match='regular non-symlink.*preflight_completion_receipt'):
        c.check_plan('select', root=root)
    # Original terminal FAIL never qualifies as the separate successful receipt.
    shutil.copyfile(root / c.frozen.PREFLIGHT, root / c.PREFLIGHT)
    with pytest.raises(ValueError, match='successful zero-skip'): c.check_plan('select', root=root)
    prerequisite(root, preflight=True); c.check_plan('select', root=root)


@pytest.mark.parametrize('field,value', [('conclusion', 'failure'), ('model_fits_performed', True),
    ('model_inference_performed', True), ('OOF_metrics_or_bootstrap_performed', True),
    ('all_input_pools_validated', False), ('repeat_authorized', True), ('skipped', 1),
    ('completion_plan_sha256', 'a'*64), ('original_failed_preflight_run', 9)])
def test_no_fit_completion_receipt_cannot_be_waived(tmp_path, monkeypatch, field, value):
    root, p = plan_root(tmp_path, monkeypatch); prerequisite(root)
    r, _ = prerequisite(root, preflight=True); r[field] = value; write_json(root / c.PREFLIGHT, r)
    with pytest.raises(ValueError): c.check_plan('select', root=root)


@pytest.mark.parametrize('stage,path,linked', [
    ('preflight', 'data/v6_qc_ablation_preflight_completion_execution.json', False),
    ('preflight', c.PREFLIGHT, True), ('select', 'data/v6_qc_ablation_execution.json', False),
    ('select', c.frozen.TERMINAL, True)])
def test_one_shot_completion_and_registered_study_markers_even_dangling_block_repeat(tmp_path, monkeypatch, stage, path, linked):
    root, _ = plan_root(tmp_path, monkeypatch); target = root / path
    if linked: target.symlink_to(root / 'AUTHORED-NONEXISTENT')
    else: write_json(target, {'status': 'in_progress'})
    with pytest.raises(ValueError, match='already dispatched or terminal'): c.check_plan(stage, root=root)


@pytest.mark.parametrize('field,value', [('verified_QC_reader_root', 'out/qc-source'),
    ('numerical_rules_change_authorized', True), ('original_preflight_repeat_authorized', True),
    ('full_TRAIN_fit_authorized', True), ('VAL_reference_read_authorized', True),
    ('held_authorized', True), ('silver_or_stacking_authorized', True),
    ('source_failed_preflight_run', 9)])
def test_conditional_path_only_authority_not_widened(tmp_path, monkeypatch, field, value):
    root, p = plan_root(tmp_path, monkeypatch); p[field] = value; write_json(root / c.TECH_PLAN, p)
    with pytest.raises(ValueError, match='path-only completion scope'): c.check_plan('fixtures', root=root)


def test_even_refreshed_new_pin_cannot_change_frozen_fit_or_selection_code(tmp_path, monkeypatch):
    root, p = plan_root(tmp_path, monkeypatch)
    path = root / 'tools/complete_qc_preflight_v6.py'; src = path.read_text()
    assert src.count('for f in range(3):') == 1
    path.write_text(src.replace('for f in range(3):', 'for f in range(2):'))
    p['files_sha256']['tools/complete_qc_preflight_v6.py'] = sha256(path); write_json(root / c.TECH_PLAN, p)
    with pytest.raises(ValueError, match='numerical entrypoint AST'): c.check_plan('fixtures', root=root)


@pytest.mark.parametrize('path', ['out/qc-source', 'out/qc-source/OTHER', 'out/qc-source/v6-auto-public/../'])
def test_no_recursive_fallback_or_unverified_reader_prefix(path, monkeypatch):
    monkeypatch.setattr(c.numeric.old, 'context', lambda: None)
    monkeypatch.setattr(c, 'check_plan', lambda *a, **kw: pytest.fail('invalid path must fail first'))
    with pytest.raises(ValueError, match='exact verified QC artifact prefix'):
        c.main(['--mode', 'preflight', '--qc-source', path])


@pytest.mark.parametrize('bad', ['duplicate', 'wrong_current', 'old_preflight_retry', 'old_OOF', 'artifact_digest'])
def test_history_and_artifact_metadata_do_not_allow_hidden_retry_or_source_substitution(monkeypatch, bad):
    rec = {'run_id': 9, 'conclusion': 'success', 'head_sha': 'AUTHORED-source', 'event': 'push',
        'artifact_id': 10, 'artifact_name': 'AUTHORED-artifact', 'artifact_digest_from_GitHub': 'sha256:'+'a'*64}
    monkeypatch.setattr(c, '_object', lambda *a, **kw: rec); monkeypatch.setenv('GITHUB_RUN_ID', '41')
    current = {'id': 41, 'path': c.keys.WORKFLOW, 'event': 'workflow_dispatch', 'run_attempt': 1,
        'status': 'in_progress', 'head_branch': c.keys.BRANCH, 'display_title': 'V6 QC OOF ablation / preflight'}
    def api(path):
        if path == 'actions/runs/9':
            return {'status': 'completed', 'conclusion': 'success', 'head_sha': 'AUTHORED-source', 'event': 'push', 'run_attempt': 1}
        if path == 'actions/artifacts/10':
            return {'expired': False, 'workflow_run': {'id': 9}, 'name': rec['artifact_name'],
                    'digest': 'sha256:' + ('b' if bad == 'artifact_digest' else 'a')*64}
        if path == 'actions/runs/47240687476': return {'conclusion': 'success', 'run_attempt': 1}
        if path == 'actions/runs/41': return current
        if path.startswith('actions/workflows/v6-qc-ablation.yml/'):
            old = [dict(current, id=47564905803)]
            if bad == 'old_preflight_retry': old.append(dict(current, id=12))
            if bad == 'old_OOF': old.append(dict(current, id=13, display_title='V6 QC OOF ablation / select'))
            return {'total_count': len(old), 'workflow_runs': old}
        assert path.startswith('actions/workflows/' + c.WORKFLOW + '/')
        own = [dict(current, id=42 if bad == 'wrong_current' else 41)]
        if bad == 'duplicate': own.append(dict(current, id=40))
        return {'total_count': len(own), 'workflow_runs': own}
    monkeypatch.setattr(c.keys, 'api', api)
    with pytest.raises(ValueError): c.verify_sources('preflight')


def test_completion_workflow_cannot_run_models_on_push_or_change_immutable_input_paths():
    yaml = pytest.importorskip('yaml')
    workflow = yaml.safe_load((c.ROOT / '.github/workflows/v6-qc-preflight-completion.yml').read_text())
    job = workflow['jobs']['isolated-QC-TRAIN-only']; steps = job['steps']
    assert "workflow_dispatch" in job['if'] and "!= 'fixtures'" in job['if']
    guard = next(n for n, s in enumerate(steps) if '--mode guard' in s.get('run', ''))
    assert all(n > guard for n, s in enumerate(steps) if 'download-artifact' in s.get('uses', ''))
    run = next(s['run'] for s in steps if "--mode '${{ inputs.stage }}'" in s.get('run', ''))
    assert '--qc-source ' + c.QC_ROOT in run
    assert [s['with']['path'] for s in steps if 'upload-artifact' in s.get('uses', '')] == ['out/v6-qc-public/', 'out/v6-qc-guard-tests/']
    assert workflow['env']['OMP_NUM_THREADS'] == '1' and workflow['env']['OPENBLAS_CORETYPE'] == 'Haswell'
    assert job['timeout-minutes'] == 360
