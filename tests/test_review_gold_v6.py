"""Authored review mechanics only; no corpus or existing V5 predictions are read."""
import copy
import json
import os
from pathlib import Path

import pytest

from tools import review_gold_v6 as review
from tools.protocol_common import sha256, write_json
from tools.training_registry import load_registry


def span(answer, fragment, kind='number'):
    start = answer.index(fragment)
    return {'start': start, 'end': start+len(fragment)-1, 'text': fragment, 'type': kind}


@pytest.fixture
def bundle(tmp_path):
    root = tmp_path/'repo'; registry = root/'out/data'; directory = root/'data/reviews/v6'
    directory.mkdir(parents=True)
    rows = [
        {'pair_id': 'toy-train-error', 'split': 'train', 'document_text': 'Деталь 39 готова.',
         'model_output': 'Деталь 84 готова.', 'spans': []},
        {'pair_id': 'toy-train-clean', 'split': 'train', 'document_text': 'Посылка принята.',
         'model_output': 'Посылка принята.', 'spans': []},
        {'pair_id': 'toy-val-error', 'split': 'val', 'document_text': 'Насос отклонён.',
         'model_output': 'Насос принят.', 'spans': []},
        {'pair_id': 'toy-val-clean', 'split': 'val', 'document_text': 'Письмо получено.',
         'model_output': 'Письмо получено.', 'spans': []}]
    rows[0]['spans'] = [span(rows[0]['model_output'], '84')]
    rows[2]['spans'] = [span(rows[2]['model_output'], rows[2]['model_output'], 'contradiction')]
    for row in rows: row['clean'] = not row['spans']; row['source_dataset'] = 'authored-unit-test-only'
    outputs = {}
    for role in ('train', 'val'):
        path = registry/(role+'.jsonl'); review.write_jsonl(path, [r for r in rows if r['split'] == role])
        outputs[path.name] = {'sha256': sha256(path)}
    frozen = {'all_pass': True, 'version': 'authored-toy-v6-parent', 'outputs': outputs}
    write_json(registry/'manifest.json', frozen); write_json(root/'data/frozen_manifest.json', frozen)
    write_json(root/'data/freeze_evidence.json', {'conclusion': 'success', 'event': 'workflow_dispatch',
        'run_url': 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123',
        'files_sha256': {'frozen_manifest.json': sha256(root/'data/frozen_manifest.json')}})
    guide = directory/'guide.md'; guide.write_text('Authored guide, not a real historical annotation claim.')
    cohort = {'records': [{'pair_id': row['pair_id'], 'split': row['split'], 'input_sha256': review.input_sha(row),
                          'before_gold_sha256': review.digest(review.old_spans(row)), 'stratum': 'census'} for row in rows]}
    write_json(directory/'cohort.json', cohort)
    passes = []
    for name in ('a', 'b'):
        values = [{'pair_id': row['pair_id'], 'input_sha256': review.input_sha(row), 'status': 'complete',
                   'spans': copy.deepcopy(row['spans']), 'rationale': 'authored toy rationale'} for row in rows]
        if name == 'b':
            values[0]['spans'][0]['type'] = 'entity'
            values[2]['spans'] = [span(rows[2]['model_output'], 'принят', 'contradiction')]
        review.write_jsonl(directory/('pass-'+name+'.jsonl'), values); passes.append(values)
    source = {'approved_data_manifest_sha256': sha256(root/'data/frozen_manifest.json'),
              'training_data_sha256': {key: value['sha256'] for key, value in outputs.items()}}
    manifest = {'schema': review.BUNDLE_SCHEMA, 'source_registry': source,
                'guide': {'file': 'guide.md', 'sha256': sha256(guide), 'locked_before_review': True, 'lock_reference': 'authored pre-review fixture'},
                'cohort': {'file': 'cohort.json', 'sha256': sha256(directory/'cohort.json'), 'locked_before_review': True, 'lock_reference': 'authored pre-review fixture'},
                'selection': {'same_rule_train_val': True, 'uses_model_predictions': False, 'basis': ['census'],
                              'rule_definition': 'all four AUTHORED TOY cases, not product data'},
                'reviewers': [{'reviewer_id': 'AUTHORED-REVIEWER-'+name, 'method': 'human', 'file': 'pass-'+name+'.jsonl',
                    'sha256': sha256(directory/('pass-'+name+'.jsonl')), 'guide_sha256': sha256(guide), 'independent': True,
                    'saw_model_predictions': False, 'saw_other_pass': False, 'completed_before_arbitration': True,
                    'attestation_reference': 'authored metadata mechanics, not a real independence attestation'} for name in ('a', 'b')],
                'arbitration': None}
    path = directory/'manifest.json'; write_json(path, manifest)
    return root, registry, path, manifest, rows, cohort, passes


def save_manifest(bundle):
    write_json(bundle[2], bundle[3])


def add_arbitration(bundle):
    _, _, path, manifest, rows, _, _ = bundle
    values = []
    for i in (0, 2):
        row = rows[i]
        final = [span(row['model_output'], 'Деталь 84')] if i == 0 else row['spans']
        values.append({'pair_id': row['pair_id'], 'input_sha256': review.input_sha(row),
                       'before_gold_sha256': review.digest(review.old_spans(row)), 'spans': final,
                       'reason_code': 'mixed' if i == 0 else 'retain_after_disagreement',
                       'reason': 'Authored unit arbitration, not human/product quality evidence.'})
    review.write_jsonl(path.parent/'arbitration.jsonl', values)
    manifest['arbitration'] = {'file': 'arbitration.jsonl', 'sha256': sha256(path.parent/'arbitration.jsonl'),
        'arbiter_id': 'AUTHORED-ARBITER', 'method': 'human', 'sealed_passes_sha256': [r['sha256'] for r in manifest['reviewers']],
        'used_model_predictions': False, 'after_independent_passes': True, 'attestation_reference': 'authored fixture'}
    save_manifest(bundle)
    return values


def test_compare_is_symmetric_complete_and_does_not_fabricate_arbitration(bundle, tmp_path):
    root, registry, path, _, rows, _, _ = bundle
    original = {role: (registry/(role+'.jsonl')).read_bytes() for role in ('train', 'val')}
    result = review.compare_bundle(path, registry, tmp_path/'comparison', root=root)
    assert result['arbitration_required_pairs'] == result['arbitration_pending_pairs'] == 2
    assert result['review_approved'] is False and result['training_authorized'] is False and result['all_pass'] is False
    assert result['agreement']['pooled']['pairs'] == 4
    assert result['agreement']['pooled']['pair_binary']['cohen_kappa'] == 1.
    assert result['agreement']['pooled']['span_agreement']['matched_iou_1.0_typed_True']['matched'] == 0
    assert not (tmp_path/'comparison/proposal').exists()
    assert all((registry/(role+'.jsonl')).read_bytes() == data for role, data in original.items())


def test_proposal_has_complete_before_after_sha_log_and_cannot_self_approve(bundle, tmp_path):
    root, registry, path, manifest, source, _, _ = bundle
    add_arbitration(bundle)
    out = tmp_path/'proposed'
    result = review.compare_bundle(path, registry, out, root=root, propose=True)
    assert result['all_pass'] and result['proposal_written'] and not result['review_approved'] and not result['training_authorized']
    assert result['change_counts']['pairs_changed'] == 1
    assert result['change_counts']['old_spans_removed_or_changed'] == result['change_counts']['new_spans_added_or_changed'] == 1
    changes = review.jsonl(out/'changes.jsonl')
    assert changes[0]['reason'] and changes[0]['before'] == source[0]['spans']
    before = review.obj(out/'before-manifest.json'); after = review.obj(out/'after-manifest.json')
    assert before['source_registry'] == after['parent'] == manifest['source_registry']
    assert after['change_log_sha256'] == sha256(out/'changes.jsonl') and after['approved'] is False
    assert after['all_registry_rows_manually_verified'] is False
    for role in ('train', 'val'):
        actual = review.jsonl(out/'proposal'/(role+'.jsonl'))
        original = [r for r in source if r['split'] == role]
        assert [(r['pair_id'], r['split'], r['document_text'], r['model_output']) for r in actual] == [(r['pair_id'], r['split'], r['document_text'], r['model_output']) for r in original]
        assert after['outputs'][role+'.jsonl']['sha256'] == sha256(out/'proposal'/(role+'.jsonl'))
    with pytest.raises(ValueError, match='registry missing'):
        load_registry(out/'proposal', root=root)
    assert load_registry(registry, root=root) == ([r for r in source if r['split'] == 'train'], [r for r in source if r['split'] == 'val'])


def test_propose_without_arbitration_leaves_no_dataset(bundle, tmp_path):
    root, registry, path, *_ = bundle
    with pytest.raises(ValueError, match='arbitration incomplete'):
        review.compare_bundle(path, registry, tmp_path/'pending', root=root, propose=True)
    assert not (tmp_path/'pending/proposal').exists()
    assert review.obj(tmp_path/'pending/v6-gold-review.json')['arbitration_pending_pairs'] == 2


@pytest.mark.parametrize('damage', ['same-reviewer', 'same-file', 'saw-model', 'saw-other', 'posthoc-guide', 'posthoc-cohort',
                                   'val-only-rule', 'error-mined', 'wrong-parent', 'guide-drift', 'pass-drift', 'prediction-field'])
def test_metadata_integrity_failure_happens_before_any_corpus_loader(bundle, monkeypatch, tmp_path, damage):
    root, registry, path, m, *_ = bundle
    if damage == 'same-reviewer': m['reviewers'][1]['reviewer_id'] = m['reviewers'][0]['reviewer_id']
    elif damage == 'same-file': m['reviewers'][1]['file'] = m['reviewers'][0]['file']
    elif damage == 'saw-model': m['reviewers'][1]['saw_model_predictions'] = True
    elif damage == 'saw-other': m['reviewers'][1]['saw_other_pass'] = True
    elif damage == 'posthoc-guide': m['guide']['locked_before_review'] = False
    elif damage == 'posthoc-cohort': m['cohort']['locked_before_review'] = False
    elif damage == 'val-only-rule': m['selection']['same_rule_train_val'] = False
    elif damage == 'error-mined': m['selection']['uses_model_predictions'] = True
    elif damage == 'wrong-parent': m['source_registry']['approved_data_manifest_sha256'] = '0'*64
    elif damage == 'guide-drift': m['guide']['sha256'] = '0'*64
    elif damage == 'pass-drift': m['reviewers'][0]['sha256'] = '0'*64
    elif damage == 'prediction-field': m['predictions'] = []
    save_manifest(bundle)
    def forbidden(*_, **__): pytest.fail('metadata integrity must fail before any corpus read')
    monkeypatch.setattr(review, 'load_registry', forbidden)
    with pytest.raises(ValueError): review.compare_bundle(path, registry, tmp_path/'rejected', root=root)


@pytest.mark.parametrize('path', ['../held.jsonl', '/tmp/held.jsonl', '', 'folder\\held.jsonl'])
def test_review_file_path_cannot_escape_bundle(tmp_path, path):
    with pytest.raises(ValueError): review.pinned_file(tmp_path, {'file': path, 'sha256': '0'*64})


@pytest.mark.parametrize('alias', ['symlink', 'parent_symlink', 'hardlink'])
def test_alias_is_rejected_before_any_sha_read(tmp_path, monkeypatch, alias):
    target = tmp_path/'source'; target.mkdir(); (target/'pass.jsonl').write_text('{}\n')
    if alias == 'symlink': (tmp_path/'pass.jsonl').symlink_to(target/'pass.jsonl'); name = 'pass.jsonl'
    elif alias == 'parent_symlink': (tmp_path/'alias').symlink_to(target, target_is_directory=True); name = 'alias/pass.jsonl'
    else: os.link(target/'pass.jsonl', tmp_path/'pass.jsonl'); name = 'pass.jsonl'
    def forbidden(*_): pytest.fail('alias must be rejected before hashing any supplied data')
    monkeypatch.setattr(review, 'sha256', forbidden)
    with pytest.raises(ValueError): review.pinned_file(tmp_path, {'file': name, 'sha256': '0'*64})


@pytest.mark.parametrize('damage', ['missing', 'extra', 'duplicate', 'abstain', 'wrong-input', 'wrong-text', 'bool-coordinate', 'overlap', 'unknown-field'])
def test_pass_coverage_offsets_identity_and_fields_cannot_be_repaired_silently(bundle, tmp_path, damage):
    root, registry, path, m, _, _, passes = bundle
    a = passes[0]
    if damage == 'missing': a.pop()
    elif damage == 'extra': a.append(dict(a[0], pair_id='unapproved-extra'))
    elif damage == 'duplicate': a.append(copy.deepcopy(a[0]))
    elif damage == 'abstain': a[0]['status'] = 'abstain'
    elif damage == 'wrong-input': a[0]['input_sha256'] = '0'*64
    elif damage == 'wrong-text': a[0]['spans'][0]['text'] = 'wrong'
    elif damage == 'bool-coordinate': a[0]['spans'][0]['start'] = True
    elif damage == 'overlap': a[0]['spans'].append(copy.deepcopy(a[0]['spans'][0]))
    elif damage == 'unknown-field': a[0]['prediction'] = 'must not be accepted'
    review.write_jsonl(path.parent/'pass-a.jsonl', a); m['reviewers'][0]['sha256'] = sha256(path.parent/'pass-a.jsonl'); save_manifest(bundle)
    with pytest.raises(ValueError): review.compare_bundle(path, registry, tmp_path/'bad-pass', root=root)


def test_agreed_change_still_requires_arbitration(bundle, tmp_path):
    root, registry, path, m, _, _, passes = bundle
    passes[0][0]['spans'] = passes[1][0]['spans']
    review.write_jsonl(path.parent/'pass-a.jsonl', passes[0]); m['reviewers'][0]['sha256'] = sha256(path.parent/'pass-a.jsonl'); save_manifest(bundle)
    report = review.compare_bundle(path, registry, tmp_path/'agreed-change', root=root)
    assert report['arbitration_required_pairs'] == 2  # one agreed gold correction + one boundary disagreement


def test_train_only_or_val_only_cohort_is_not_uniform_review(bundle):
    _, _, _, _, rows, cohort, _ = bundle
    source = {r['pair_id']: r for r in rows}
    with pytest.raises(ValueError, match='TRAIN and VAL'):
        review.cohort_index([r for r in cohort['records'] if r['split'] == 'val'], source)


def test_identical_source_observations_require_closed_cohort(bundle):
    _, _, _, _, rows, cohort, _ = bundle
    source = {r['pair_id']: r for r in rows}
    source['toy-duplicate'] = dict(rows[0], pair_id='toy-duplicate')
    with pytest.raises(ValueError, match='every observation'):
        review.cohort_index(cohort['records'], source)


def test_symmetric_matching_and_kappa_degenerate_denominators_are_explicit():
    answer = '01234567890123456789'
    a = [span(answer, '0123456789'), {'start': 5, 'end': 14, 'text': answer[5:15], 'type': 'number'}]
    b = [{'start': 0, 'end': 14, 'text': answer[:15], 'type': 'number'}, span(answer, '012345')]
    assert review.maximum_matches(a, b) == review.maximum_matches(b, a) == 2
    assert review.maximum_matches(list(reversed(a)), b) == 2
    assert review.binary_agreement({})['cohen_kappa'] is None
    all_clean = review.binary_agreement({'0/0': 7})
    assert all_clean['observed_agreement'] == 1. and all_clean['cohen_kappa'] is None
    assert review.binary_agreement({'0/0': 1, '0/1': 1, '1/0': 1, '1/1': 1})['cohen_kappa'] == 0.


@pytest.mark.parametrize('raw', ['{"x":1,"x":2}', '{"x":NaN}'])
def test_ambiguous_review_metadata_is_rejected(raw):
    with pytest.raises(ValueError): review.parse(raw)


def test_unicode_inclusive_end_is_not_utf8_or_utf16():
    answer = 'Ёж 🦔: 84!'
    value = span(answer, '84')
    assert review.spans([value], answer) == [value]
    damaged = dict(value, start=value['start']+1, end=value['end']+1)
    with pytest.raises(ValueError): review.spans([damaged], answer)


def test_preflight_reads_metadata_not_corpus_and_reports_blocked_not_perfect_agreement(bundle, tmp_path, monkeypatch):
    root, _, _, _, *_ = bundle
    protocol = root/'guide.md'; protocol.write_text('authored plan guide')
    frozen = review.obj(root/'data/frozen_manifest.json')
    plan = {'schema': review.PLAN_SCHEMA, 'state': 'awaiting_external_review_bundle',
            'before_registry': {'approved_data_manifest_sha256': sha256(root/'data/frozen_manifest.json'),
                                'training_data_sha256': {k: frozen['outputs'][k]['sha256'] for k in ('train.jsonl', 'val.jsonl')}},
            'protocol_files_sha256': {'guide.md': sha256(protocol)}}
    path = root/'plan.json'; write_json(path, plan)
    original = Path.open
    def only_metadata(path, *a, **k):
        assert path.suffix != '.jsonl', 'preflight must not read corpus or annotation rows'
        return original(path, *a, **k)
    monkeypatch.setattr(Path, 'open', only_metadata)
    report = review.preflight(path, tmp_path/'preflight', root=root)
    assert report['integrity_passed'] and not report['all_pass']
    assert report['agreement'] is report['gold_changes'] is None
    assert report['gold_review_completed'] is False and report['next_parts_blocked'] == [2, 3, 4, 5, 6]


@pytest.mark.parametrize('context', ['local', 'protected', 'pull_request'])
def test_context_rejected_before_any_registry_or_bundle_io(monkeypatch, context):
    monkeypatch.setenv('GITHUB_ACTIONS', 'false' if context == 'local' else 'true')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'pull_request' if context == 'pull_request' else 'workflow_dispatch')
    if context == 'protected': monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    else: monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    def forbidden(*_, **__): pytest.fail('context must reject before IO')
    monkeypatch.setattr(review, 'preflight', forbidden)
    monkeypatch.setattr(review, 'compare_bundle', forbidden)
    with pytest.raises(SystemExit) as e: review.main([])
    assert e.value.code == 2


@pytest.mark.parametrize('output', ['data/overwrite', 'out/../data/overwrite', 'out', 'out/data', 'out/data/child'])
def test_output_cannot_escape_out_or_overwrite_active_registry(monkeypatch, output):
    monkeypatch.setenv('GITHUB_ACTIONS', 'true'); monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    monkeypatch.setattr(review, 'preflight', lambda *_: pytest.fail('invalid output before any IO'))
    with pytest.raises(SystemExit): review.main(['--out', output])


def test_arbitrary_or_held_bundle_path_is_not_permission_to_read_it(monkeypatch):
    monkeypatch.setenv('GITHUB_ACTIONS', 'true'); monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    monkeypatch.setattr(review, 'compare_bundle', lambda *_a, **_k: pytest.fail('protected path before any IO'))
    with pytest.raises(SystemExit): review.main(['--mode', 'compare', '--bundle-manifest', 'artifacts/gold1200_v3.jsonl'])


def toy_plan(bundle, *, registered=False):
    root, _, path, manifest, *_ = bundle
    plan = {'schema': review.PLAN_SCHEMA,
            'state': 'registered_existing_review_bundle' if registered else 'awaiting_external_review_bundle',
            'before_registry': manifest['source_registry'],
            'protocol_files_sha256': {}}
    if registered:
        plan.update(review_bundle_manifest_sha256=sha256(path), registration_reference='AUTHORED pre-import registration')
    target = root/'plan.json'; write_json(target, plan)
    return target, plan


def test_missing_original_metadata_registration_blocks_before_even_hashing_a_bundle(bundle, monkeypatch):
    root, *_ = bundle
    path, _ = toy_plan(bundle)
    original = Path.open
    def no_bundle(file, *a, **kw):
        assert 'reviews' not in file.parts, 'no bundle or annotation read before pre-import registration'
        return original(file, *a, **kw)
    monkeypatch.setattr(Path, 'open', no_bundle)
    with pytest.raises(ValueError, match='registered BEFORE'):
        review.registered_bundle(path, root/'data/reviews/v6/manifest.json', root=root)


def test_registered_metadata_sha_is_verified_before_annotation_parsing(bundle):
    root, _, bundle_path, *_ = bundle
    plan_path, plan = toy_plan(bundle, registered=True)
    assert review.registered_bundle(plan_path, bundle_path, root=root) == sha256(plan_path)
    plan['review_bundle_manifest_sha256'] = '0'*64; write_json(plan_path, plan)
    with pytest.raises(ValueError, match='registered metadata SHA'):
        review.registered_bundle(plan_path, bundle_path, root=root)


@pytest.mark.parametrize('damage', ['model-used', 'before-pass-seal', 'wrong-pass-sha'])
def test_arbitration_cannot_masquerade_as_blind_and_presealed(bundle, tmp_path, monkeypatch, damage):
    add_arbitration(bundle)
    root, registry, path, manifest, *_ = bundle
    if damage == 'model-used': manifest['arbitration']['used_model_predictions'] = True
    elif damage == 'before-pass-seal': manifest['arbitration']['after_independent_passes'] = False
    else: manifest['arbitration']['sealed_passes_sha256'] = ['0'*64, '0'*64]
    save_manifest(bundle)
    monkeypatch.setattr(review, 'load_registry', lambda *_a, **_kw: pytest.fail('bad arbitration metadata before corpus read'))
    with pytest.raises(ValueError): review.compare_bundle(path, registry, tmp_path/'bad-arbitration', root=root)


def test_identical_pass_contents_are_reported_not_mistaken_for_proof_of_independence(bundle, tmp_path):
    root, registry, path, manifest, _, _, passes = bundle
    review.write_jsonl(path.parent/'pass-b.jsonl', passes[0])
    manifest['reviewers'][1]['sha256'] = sha256(path.parent/'pass-b.jsonl'); save_manifest(bundle)
    report = review.compare_bundle(path, registry, tmp_path/'identical', root=root, propose=True)
    assert report['byte_identical_pass_files'] is True
    assert report['change_counts']['pairs_changed'] == 0
    assert report['review_approved'] is False and report['training_authorized'] is False
    assert 'does not certify' in report['independence_scope']


def test_proposal_bytes_repeat_without_reordering_membership_or_rewriting_source(bundle, tmp_path):
    add_arbitration(bundle)
    root, registry, path, *_ = bundle
    outputs = []
    for suffix in ('first', 'independent-second-output'):
        out = tmp_path/suffix
        review.compare_bundle(path, registry, out, root=root, propose=True)
        outputs.append([sha256(out/name) for name in ('proposal/train.jsonl', 'proposal/val.jsonl', 'changes.jsonl', 'before-manifest.json', 'after-manifest.json')])
    assert outputs[0] == outputs[1]  # export determinism, NOT annotator independence or model refit evidence
