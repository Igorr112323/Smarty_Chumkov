"""Synthetic static lineage fixtures, NOT clean-model/quality acceptance evidence.

The fake encoder is intentionally NOT a checkpoint: this gate must never load
ML code or deserialize it. No repository corpus or real learned asset is read.
"""
import copy
import importlib
import json
import os
from pathlib import Path

import pytest
import yaml

from spanver.evaluate import metrics
from spanver.model_features import HEAD_FEATURES, weights_sha
from spanver.model_score import save_head
from tools import check_model_provenance as gate
from tools.protocol_common import sha256, write_json


@pytest.fixture
def runtime(tmp_path):
    root = tmp_path / "synthetic-repo"
    for name in sorted(gate.REQUIRED_CODE):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# Synthetic static fixture only; never executed.\n', encoding='utf-8')
    for name in ('spanver/ranker_weights.json', 'spanver/ranker_weights_v26.zlib', 'models/local_encoder.pt'):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'NOT a real model; synthetic checksum fixture\n')
    encoder_sha = weights_sha(root / 'models')
    head = {'weights': [0.0] * len(HEAD_FEATURES), 'mean': [0.0] * len(HEAD_FEATURES), 'scale': [1.0] * len(HEAD_FEATURES)}
    save_head(root / 'artifacts/model_head.json', head, 0.5, encoder_sha)
    held = root / 'out/data' / gate.HELD_FILE
    held.parent.mkdir(parents=True)
    held.write_text(json.dumps({'pair_id': 'synthetic-fixture', 'split': 'held', 'model_output': 'Проверочная длинная строка.',
                                'document_text': 'Проверочная длинная строка.', 'spans': []}, ensure_ascii=False) + '\n', encoding='utf-8')
    data = {'all_pass': True, 'version': 'synthetic-unit-freeze', 'outputs': {
        'train.jsonl': {'sha256': 'c' * 64}, 'val.jsonl': {'sha256': 'd' * 64},
        gate.HELD_FILE: {'sha256': sha256(held)},
    }}
    write_json(root / 'data/frozen_manifest.json', data)
    freeze_sha = sha256(root / 'data/frozen_manifest.json')
    write_json(root / 'data/freeze_evidence.json', {
        'conclusion': 'success', 'event': 'workflow_dispatch', 'run_url': gate.RUN_PREFIX + '123',
        'files_sha256': {'frozen_manifest.json': freeze_sha},
    })
    metadata = {'data_version': data['version'], 'approved_data_manifest_sha256': freeze_sha,
                'training_data_sha256': {name: data['outputs'][name]['sha256'] for name in ('train.jsonl', 'val.jsonl')},
                'protected_data_used_for_selection': False}
    names = set(gate.REQUIRED_CODE) | {'spanver/ranker_weights.json', 'spanver/ranker_weights_v26.zlib',
                                     'models/local_encoder.pt', 'artifacts/model_head.json'}
    files = {name: sha256(root / name) for name in sorted(names)}
    model = {**metadata, 'schema': gate.SCHEMA, 'runtime_profile': gate.PROFILE, 'complete_runtime_provenance': True,
             'encoder_directory': 'models', 'encoder_bundle_sha256': encoder_sha, 'runtime_files_sha256': files, 'components': {}}
    components = {**gate.COMPONENT_FILES, 'encoder': ('models/local_encoder.pt',)}
    for index, (component, assets) in enumerate(sorted(components.items()), 200):
        evidence_name = f'data/runtime_evidence/{component}.json'
        expected = {name: files[name] for name in assets}
        evidence = {**metadata, 'schema': gate.EVIDENCE_SCHEMA, 'component': component,
                    'all_pass': True, 'deterministic': True, 'saved_artifact_validation_recomputed': True,
                    'retrained_from_scratch': True, 'training_split': 'train', 'selection_split': 'val',
                    'runtime_files_sha256': expected,
                    'runtime_code_sha256': {name: digest for name, digest in files.items() if name.endswith('.py')},
                    'provenance': {'sha': 'a' * 40, 'run_id': str(index), 'run_url': gate.RUN_PREFIX + str(index),
                                   'event': 'workflow_dispatch', 'run_attempt': '1'}}
        write_json(root / evidence_name, evidence)
        model['components'][component] = {'runtime_files_sha256': expected, 'evidence_file': evidence_name,
                                          'evidence_sha256': sha256(root / evidence_name)}
    write_json(root / 'data/runtime_provenance.json', model)
    return root, data, model


def run_check(runtime):
    root, data, model = runtime
    return gate.check(data, model, root=root)


def change_evidence(runtime, component, mutate):
    root, _, model = runtime
    entry = model['components'][component]
    path = root / entry['evidence_file']
    evidence = json.loads(path.read_text(encoding='utf-8'))
    mutate(evidence)
    write_json(path, evidence)
    entry['evidence_sha256'] = sha256(path)


def rebind_runtime_file(runtime, name):
    """Update checksum attestations only, to exercise later compatibility checks."""
    root, _, model = runtime
    digest = sha256(root / name)
    model['runtime_files_sha256'][name] = digest
    for component, entry in model['components'].items():
        if name in entry['runtime_files_sha256']:
            entry['runtime_files_sha256'][name] = digest
        def update(evidence):
            if name in evidence['runtime_files_sha256']:
                evidence['runtime_files_sha256'][name] = digest
            if name in evidence['runtime_code_sha256']:
                evidence['runtime_code_sha256'][name] = digest
        change_evidence(runtime, component, update)


def test_complete_static_attestation_is_not_quality_acceptance_and_does_not_load_models(runtime, monkeypatch):
    import spanver.model_features as features
    import spanver.local_model as local

    def forbidden(*_args, **_kwargs):
        raise AssertionError('static provenance must not load a model')
    monkeypatch.setattr(features, 'load_model', forbidden)
    monkeypatch.setattr(local, 'load', forbidden)
    result = run_check(runtime)
    assert set(result['component_evidence']) == gate.REQUIRED_COMPONENTS
    assert result['held_dataset']['name'] == gate.HELD_FILE
    assert 'not authenticated CI evidence or quality' in result['scope']


def test_old_one_file_attestation_that_previously_passed_is_rejected(runtime):
    root, data, model = runtime
    partial = {key: model[key] for key in ('training_data_sha256', 'protected_data_used_for_selection')}
    partial.update(runtime_files_sha256={'spanver/ranker_weights.json': sha256(root / 'spanver/ranker_weights.json')},
                   training_run_url=gate.RUN_PREFIX + '123')
    with pytest.raises(ValueError, match='versioned runtime provenance'):
        gate.check(data, partial, root=root)


@pytest.mark.parametrize('component', sorted(gate.REQUIRED_COMPONENTS))
def test_no_learned_component_can_be_omitted(runtime, component):
    del runtime[2]['components'][component]
    with pytest.raises(ValueError, match='every mandatory learned component'):
        run_check(runtime)


@pytest.mark.parametrize('name', ['spanver/module.py', 'spanver/model_features.py', 'spanver/ranker_weights.json',
                                  'spanver/ranker_weights_v26.zlib', 'models/local_encoder.pt', 'artifacts/model_head.json'])
def test_no_runtime_asset_or_code_can_be_omitted(runtime, name):
    del runtime[2]['runtime_files_sha256'][name]
    with pytest.raises(ValueError, match='exactly ALL'):
        run_check(runtime)


def test_arbitrary_private_filename_in_inventory_is_rejected_before_any_asset_hash(runtime, monkeypatch):
    runtime[2]['runtime_files_sha256']['artifacts/held-do-not-open.jsonl'] = '0' * 64
    monkeypatch.setattr(gate, 'sha256', lambda *_: pytest.fail('unapproved asset inventory must fail before hashing'))
    with pytest.raises(ValueError, match='exactly ALL'):
        run_check(runtime)


@pytest.mark.parametrize('mutation', ['data_sha', 'freeze_sha', 'version', 'protected', 'missing_flag', 'schema', 'profile', 'evaluation_data', 'unapproved_freeze'])
def test_stale_tampered_or_unapproved_data_attestations_fail(runtime, mutation):
    root, data, model = runtime
    if mutation == 'data_sha':
        model['training_data_sha256']['train.jsonl'] = '0' * 64
    elif mutation == 'freeze_sha':
        model['approved_data_manifest_sha256'] = '0' * 64
    elif mutation == 'version':
        model['data_version'] = 'wrong'
    elif mutation == 'protected':
        model['protected_data_used_for_selection'] = 0  # bool equality must not suffice
    elif mutation == 'missing_flag':
        del model['complete_runtime_provenance']
    elif mutation in ('schema', 'profile'):
        model['schema' if mutation == 'schema' else 'runtime_profile'] = 'legacy'
    elif mutation == 'evaluation_data':
        data['outputs']['val.jsonl']['sha256'] = '0' * 64
    else:
        path = root / 'data/frozen_manifest.json'
        path.write_text(path.read_text(encoding='utf-8') + ' ', encoding='utf-8')
    with pytest.raises(ValueError):
        run_check(runtime)


@pytest.mark.parametrize('field,value', [
    ('schema', 'encoder-component-repeat'), ('component', 'encoder'), ('all_pass', False), ('all_pass', 1),
    ('deterministic', False), ('saved_artifact_validation_recomputed', False), ('retrained_from_scratch', False),
    ('protected_data_used_for_selection', 0), ('training_split', 'held'), ('selection_split', 'held'),
    ('runtime_files_sha256', {}), ('runtime_code_sha256', {}), ('training_data_sha256', {}),
    ('data_version', 'wrong'), ('approved_data_manifest_sha256', '0' * 64),
    ('provenance', {}), ('provenance', {'sha': 'a' * 40, 'run_id': '123', 'run_url': gate.RUN_PREFIX + '123suffix', 'event': 'workflow_dispatch'}),
    ('provenance', {'sha': 'a' * 40, 'run_id': '123', 'run_url': gate.RUN_PREFIX + '123', 'event': 'pull_request'}),
])
def test_partial_component_evidence_cannot_launder_the_runtime(runtime, field, value):
    change_evidence(runtime, 'lexical_ranker', lambda evidence: evidence.update({field: value}))
    with pytest.raises(ValueError):
        run_check(runtime)


@pytest.mark.parametrize('field,value', [('evidence_file', 'data/held-synthetic.jsonl'), ('evidence_sha256', '0' * 64),
                                         ('runtime_files_sha256', {})])
def test_component_evidence_must_have_exact_public_path_and_digest(runtime, field, value):
    runtime[2]['components']['encoder'][field] = value
    with pytest.raises(ValueError):
        run_check(runtime)


@pytest.mark.parametrize('directory', ['../models', '/models', 'models/../artifacts', 'models//encoder', 'models\\encoder', 'models:C', 'artifacts'])
def test_encoder_path_is_canonical_and_confined_before_model_reads(runtime, directory):
    runtime[2]['encoder_directory'] = directory
    with pytest.raises(ValueError):
        run_check(runtime)


@pytest.mark.parametrize('alias', ['file_symlink', 'parent_symlink', 'hardlink'])
def test_aliases_are_rejected_before_even_hashing_target(runtime, monkeypatch, alias):
    root, _, _ = runtime
    path = root / 'models/local_encoder.pt'
    outside = root.parent / 'held-synthetic.jsonl'
    outside.write_bytes(path.read_bytes())
    path.unlink()
    if alias == 'parent_symlink':
        path.parent.rmdir()
        path.parent.symlink_to(root.parent / 'alias-assets', target_is_directory=True)
        (root.parent / 'alias-assets').mkdir()
        (root.parent / 'alias-assets/local_encoder.pt').write_bytes(outside.read_bytes())
    elif alias == 'file_symlink':
        path.symlink_to(outside)
    else:
        os.link(outside, path)
    monkeypatch.setattr(gate, 'sha256', lambda *_: pytest.fail('unsafe alias must fail before asset hashing'))
    with pytest.raises(ValueError):
        run_check(runtime)


def test_changed_runtime_bytes_fail_even_if_report_files_are_unchanged(runtime):
    (runtime[0] / 'spanver/ranker_weights.json').write_bytes(b'changed')
    with pytest.raises(ValueError, match='file bytes changed'):
        run_check(runtime)


@pytest.mark.parametrize('mutation', ['encoder', 'head_binding', 'head_schema', 'bundle_claim'])
def test_repinning_checksums_does_not_bypass_head_encoder_schema_binding(runtime, mutation):
    root, _, model = runtime
    if mutation == 'encoder':
        (root / 'models/local_encoder.pt').write_bytes(b'changed encoder bytes')
        rebind_runtime_file(runtime, 'models/local_encoder.pt')
    elif mutation == 'bundle_claim':
        model['encoder_bundle_sha256'] = '0' * 64
    else:
        path = root / 'artifacts/model_head.json'
        payload = json.loads(path.read_text(encoding='utf-8'))
        payload['weights_sha256' if mutation == 'head_binding' else 'schema'] = '0' * 64
        write_json(path, payload)
        rebind_runtime_file(runtime, 'artifacts/model_head.json')
    with pytest.raises(ValueError, match='binding|head schema'):
        run_check(runtime)


def test_cli_requires_authenticated_ci_and_emits_controlled_failure(runtime, monkeypatch):
    root, _, _ = runtime
    responses = ci_responses(runtime)
    monkeypatch.setattr(gate, '_github_json', lambda endpoint: copy.deepcopy(responses[endpoint]))
    assert gate.main([], root=root) == 0
    result = json.loads((root / 'out/metrics/model-provenance.json').read_text(encoding='utf-8'))
    assert result['all_pass'] is True and result['quality_acceptance'] is False and result['ci_evidence_authenticated'] is True
    (root / 'data/runtime_provenance.json').write_text('[]', encoding='utf-8')
    assert gate.main([], root=root) == 1
    assert not json.loads((root / 'out/metrics/model-provenance.json').read_text(encoding='utf-8'))['all_pass']


@pytest.mark.parametrize('raw', ['{"schema":"first","schema":"second"}', '{"bad":NaN}', '{'])
def test_ambiguous_or_nonfinite_json_metadata_fails_closed(runtime, raw):
    root, _, _ = runtime
    (root / 'data/runtime_provenance.json').write_text(raw, encoding='utf-8')
    assert gate.main([], root=root) == 1


def ci_responses(runtime):
    from tools.annotate_evidence import TITLE, frames
    from tools.fetch_ci_evidence import REPOSITORY

    root, _, model = runtime
    responses = {}
    base = f'repos/{REPOSITORY}'
    for index, (component, entry) in enumerate(model['components'].items(), 1000):
        raw = (root / entry['evidence_file']).read_bytes()
        source = json.loads(raw)['provenance']
        run_id, job_id = source['run_id'], str(index)
        prefix = f'{base}/actions/runs/{run_id}'
        responses[prefix] = {'id': int(run_id), 'status': 'completed', 'conclusion': 'success',
                             'head_sha': source['sha'], 'html_url': source['run_url'],
                             'event': source['event'], 'run_attempt': 1}
        responses.setdefault(prefix + '/jobs?per_page=100&page=1', {'jobs': []})['jobs'].append({'id': int(job_id), 'conclusion': 'success'})
        publish = root / f'out/publish/{component}/runtime-component-verification.json'
        publish.parent.mkdir(parents=True, exist_ok=True)
        publish.write_bytes(raw)
        responses[f'{base}/check-runs/{job_id}/annotations?per_page=100&page=1'] = [
            {'title': TITLE, 'message': json.dumps(frame)} for frame in frames(publish, source)]
    return responses


def test_ci_authentication_fetches_only_exact_public_evidence_never_artifact_or_dataset_urls(runtime):
    responses = ci_responses(runtime)
    visited = []
    def api(endpoint):
        assert 'artifacts' not in endpoint and endpoint.startswith('repos/Igorr112323/Smarty_Chumkov/')
        visited.append(endpoint)
        return copy.deepcopy(responses[endpoint])
    result = gate.verify_ci_lineage(run_check(runtime), api=api)
    assert result['all_pass'] and set(result['components']) == gate.REQUIRED_COMPONENTS
    assert all(row['ci_report_authenticated'] for row in result['components'].values())
    assert len(visited) == 3 * len(gate.REQUIRED_COMPONENTS)


def test_several_components_in_one_original_ci_run_share_cached_metadata(runtime):
    for component in gate.REQUIRED_COMPONENTS:
        change_evidence(runtime, component, lambda report: report['provenance'].update(run_id='999', run_url=gate.RUN_PREFIX + '999'))
    responses = ci_responses(runtime)
    visited = []
    def api(endpoint):
        visited.append(endpoint)
        return copy.deepcopy(responses[endpoint])
    result = gate.verify_ci_lineage(run_check(runtime), api=api)
    assert result['all_pass']
    assert len(visited) == 2 + len(gate.REQUIRED_COMPONENTS)


@pytest.mark.parametrize('mutation', ['run_failed', 'run_in_progress', 'run_source', 'run_event', 'run_attempt',
                                      'job_failed', 'missing_report', 'wrong_report_name', 'truncated', 'corrupt_data',
                                      'republished_source', 'frame_attempt', 'frame_digest', 'duplicate_report'])
def test_quoted_success_url_or_stale_republished_corrupt_ci_evidence_cannot_authorize_held(runtime, mutation):
    responses = ci_responses(runtime)
    lineage = run_check(runtime)
    identity = lineage['component_evidence']['encoder']
    base = 'repos/Igorr112323/Smarty_Chumkov'
    run_endpoint = f"{base}/actions/runs/{identity['run_id']}"
    job_endpoint = run_endpoint + '/jobs?per_page=100&page=1'
    job = responses[job_endpoint]['jobs'][0]
    annotation_endpoint = f"{base}/check-runs/{job['id']}/annotations?per_page=100&page=1"
    annotations = responses[annotation_endpoint]
    if mutation == 'run_failed':
        responses[run_endpoint]['conclusion'] = 'failure'
    elif mutation == 'run_in_progress':
        responses[run_endpoint]['status'] = 'in_progress'
    elif mutation == 'run_source':
        responses[run_endpoint]['head_sha'] = 'b' * 40
    elif mutation == 'run_event':
        responses[run_endpoint]['event'] = 'pull_request'
    elif mutation == 'run_attempt':
        responses[run_endpoint]['run_attempt'] = 2
    elif mutation == 'job_failed':
        job['conclusion'] = 'failure'
    elif mutation == 'missing_report':
        responses[annotation_endpoint] = []
    elif mutation == 'truncated':
        annotations[0]['message'] = '{'
    elif mutation == 'duplicate_report':
        other_job = {'id': 9999, 'conclusion': 'success'}
        responses[job_endpoint]['jobs'].append(other_job)
        responses[f"{base}/check-runs/9999/annotations?per_page=100&page=1"] = copy.deepcopy(annotations)
    else:
        frame = json.loads(annotations[0]['message'])
        if mutation == 'wrong_report_name':
            frame['name'] = 'encoder-training-verification.json'
        elif mutation == 'corrupt_data':
            frame['data'] = 'AAAA'
        elif mutation == 'republished_source':
            frame['source']['run_id'] = '999'
        elif mutation == 'frame_attempt':
            frame['source']['run_attempt'] = '2'
        else:
            frame['sha256'] = '0' * 64
        annotations[0]['message'] = json.dumps(frame)
    with pytest.raises(ValueError, match='cannot authenticate'):
        gate.verify_ci_lineage(lineage, api=lambda endpoint: copy.deepcopy(responses[endpoint]))


def test_ci_api_unavailable_is_a_controlled_failure_not_a_static_only_fallback(runtime, monkeypatch):
    import subprocess

    def unavailable(_endpoint):
        raise subprocess.CalledProcessError(1, ['gh', 'api'], stderr='synthetic private diagnostic')
    monkeypatch.setattr(gate, '_github_json', unavailable)
    root, _, _ = runtime
    assert gate.main([], root=root) == 1
    result = json.loads((root / 'out/metrics/model-provenance.json').read_text(encoding='utf-8'))
    assert not result['all_pass'] and not result['ci_evidence_authenticated']
    assert 'synthetic private diagnostic' not in str(result)


def test_empty_ci_attestation_is_never_an_authorization():
    with pytest.raises(ValueError, match='every mandatory'):
        gate.verify_ci_lineage({'component_evidence': {}}, api=lambda _: pytest.fail('no network for empty lineage'))


def test_canonical_metadata_and_safe_output_validation_precede_open(runtime, monkeypatch):
    root, _, _ = runtime
    monkeypatch.setattr(gate, '_object', lambda *_: pytest.fail('no arbitrary metadata open'))
    with pytest.raises(ValueError, match='canonical public'):
        gate.validate_runtime(model_manifest='artifacts/held-synthetic.jsonl', root=root)
    for output in ('data/runtime_provenance.json', 'out/data/manifest.json', 'out/../artifacts/model_head.json'):
        with pytest.raises(SystemExit) as raised:
            gate.main(['--output', output], root=root)
        assert raised.value.code == 2


@pytest.fixture
def acceptance_context(monkeypatch):
    from tools import protocol_common as policy
    for name, value in {'SPANVER_ACCEPTANCE': '1', 'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'workflow_dispatch',
                        'GITHUB_RUN_ID': '123', 'GITHUB_SHA': 'a' * 40, 'SPANVER_SOURCE_SHA': 'a' * 40,
                        'GITHUB_REPOSITORY': 'Igorr112323/Smarty_Chumkov', 'GITHUB_ACTOR': 'unit-fixture',
                        'SPANVER_LOGGED_DATASETS': '[]'}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(policy, 'source_manifest', lambda: {'synthetic-code': 'b' * 64})


def test_direct_protected_evaluator_cannot_skip_lineage_gate(tmp_path, monkeypatch, acceptance_context):
    from tools import evaluate_protocol as evaluator

    def blocked():
        raise ValueError('synthetic missing complete lineage')
    def forbidden(*_args, **_kwargs):
        raise AssertionError('no journal, dataset hash/read or inference before provenance')
    monkeypatch.setattr(evaluator, 'validate_runtime', blocked)
    monkeypatch.setattr(evaluator, 'log_access', forbidden)
    monkeypatch.setattr(evaluator, 'load_split', forbidden)
    with pytest.raises(SystemExit, match='incomplete runtime provenance'):
        evaluator.main(['--dataset', str(tmp_path / gate.HELD_FILE), '--split', 'held', '--acceptance',
                        '--reason', 'synthetic fixture', '--output', str(tmp_path / 'result.json')])
    assert not (tmp_path / 'result.json').exists()


def test_protected_evaluator_pins_held_hash_and_does_not_evaluate_changed_bytes(runtime, monkeypatch, acceptance_context):
    from tools import evaluate_protocol as evaluator

    root, _, _ = runtime
    lineage = run_check(runtime)
    dataset = root / 'out/data' / gate.HELD_FILE
    dataset.write_text(dataset.read_text(encoding='utf-8') + ' ', encoding='utf-8')
    monkeypatch.setattr(evaluator, 'validate_runtime', lambda: lineage)
    monkeypatch.setattr(evaluator, 'load_split', lambda *_: pytest.fail('changed held must not be parsed or predicted'))
    journal = root / 'out/acceptance/access.jsonl'
    with pytest.raises(ValueError, match='immutable freeze'):
        evaluator.main(['--dataset', str(dataset), '--split', 'held', '--acceptance', '--reason', 'synthetic fixture',
                        '--access-log', str(journal), '--output', str(root / 'out/result.json')])
    assert [json.loads(line)['phase'] for line in journal.read_text(encoding='utf-8').splitlines()] == ['intent', 'failed']
    assert json.loads(os.environ['SPANVER_LOGGED_DATASETS']) == []


def test_synthetic_held_evaluation_records_bound_lineage_after_durable_intent(runtime, monkeypatch, acceptance_context):
    from tools import evaluate_protocol as evaluator
    from tools.check_access_log import validate

    root, _, _ = runtime
    lineage = run_check(runtime)
    dataset = root / 'out/data' / gate.HELD_FILE
    monkeypatch.setattr(evaluator, 'validate_runtime', lambda: lineage)
    monkeypatch.setattr(evaluator, 'evaluate_pairs', lambda pairs: metrics(pairs, lambda _: []))
    monkeypatch.setattr(evaluator, 'source_manifest', lambda: {'synthetic-code': 'b' * 64})
    output, journal = root / 'out/result.json', root / 'out/acceptance/access.jsonl'
    assert evaluator.main(['--dataset', str(dataset), '--split', 'held', '--acceptance', '--reason', 'synthetic fixture',
                           '--access-log', str(journal), '--output', str(output)]) == 0
    result = json.loads(output.read_text(encoding='utf-8'))
    assert result['runtime_lineage'] == lineage and result['dataset']['sha256'] == lineage['held_dataset']['sha256']
    records = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
    assert validate(records)['all_pass']
    records[1]['expected_datasets_sha256'] = {}
    assert not validate(records)['all_pass']


@pytest.mark.parametrize('arguments', [['--question'], ['--split', 'test'], ['--dataset', 'gold1200_v3.jsonl']])
def test_protected_quality_rejects_other_split_filename_and_question_before_access(runtime, monkeypatch, acceptance_context, arguments):
    from tools import evaluate_protocol as evaluator

    monkeypatch.setattr(evaluator, 'validate_runtime', lambda: run_check(runtime))
    monkeypatch.setattr(evaluator, 'log_access', lambda *_args, **_kwargs: pytest.fail('invalid held request must not open data'))
    with pytest.raises(SystemExit, match='approved held'):
        evaluator.main(['--dataset', gate.HELD_FILE, '--split', 'held', '--acceptance', '--reason', 'synthetic fixture',
                        '--output', 'unused.json', *arguments])


def test_development_evaluation_does_not_request_protected_lineage(tmp_path, monkeypatch):
    from tools import evaluate_protocol as evaluator

    monkeypatch.setattr(evaluator, 'validate_runtime', lambda: pytest.fail('val is not protected quality acceptance'))
    monkeypatch.setattr(evaluator, 'load_split', lambda *_: [{'model_output': 'Синтетическая длинная строка.', 'spans': []}])
    monkeypatch.setattr(evaluator, 'evaluate_pairs', lambda pairs: metrics(pairs, lambda _: []))
    monkeypatch.setattr(evaluator, 'source_manifest', lambda: {})
    monkeypatch.setattr(evaluator, 'sha256', lambda *_: 'c' * 64)
    output = tmp_path / 'val.json'
    assert evaluator.main(['--dataset', 'synthetic-val.jsonl', '--split', 'val', '--output', str(output)]) == 0
    assert json.loads(output.read_text(encoding='utf-8'))['runtime_lineage'] is None


@pytest.mark.parametrize('name', ['train_module', 'run_model_eval'])
def test_retired_combined_trainers_never_open_any_input_cache_weight_or_output(name, monkeypatch, capsys):
    module = importlib.import_module('tools.' + name)
    def forbidden(*_args, **_kwargs):
        raise AssertionError('retired trainer must do NO file IO')
    monkeypatch.setattr(Path, 'open', forbidden)
    monkeypatch.setattr('builtins.open', forbidden)
    assert module.main(['--data', 'held-do-not-open.jsonl', '--weights', 'models', '--cache', 'old-cache.jsonl', '--out', 'spanver']) == 2
    assert 'retired' in capsys.readouterr().err


def test_workflow_provenance_precedes_all_quality_mode_protected_opens():
    workflow = yaml.load((gate.ROOT / '.github/workflows/metrics.yml').read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
    steps = workflow['jobs']['held-acceptance']['steps']
    quality = [step for step in steps if step.get('if') != "inputs.mode == 'data-freeze'" and 'run' in step]
    assert quality[0]['run'].startswith('python tools/check_model_provenance.py --data-manifest data/frozen_manifest.json')
    assert quality[1]['run'].startswith('python tools/freeze_data.py')
    assert quality[2]['run'].startswith('python tools/check_model_provenance.py --data-manifest out/data/manifest.json')
    assert quality[3]['run'].startswith('python tools/evaluate_protocol.py')
    caller = yaml.load((gate.ROOT / '.github/workflows/evaluate.yml').read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
    for permission in ('actions', 'checks'):
        assert caller['permissions'][permission] == workflow['jobs']['held-acceptance']['permissions'][permission] == 'read'
