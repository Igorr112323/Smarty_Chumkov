import json
from pathlib import Path

import pytest

from tools.data_quality import document_keys
from tools.freeze_data import write_jsonl
from tools.levers_registry_v6 import load
from tools.protocol_common import sha256, write_json
from tools.span_coordinates import INCLUSIVE


def row(n, role='train'):
    text = f'Искусственный документ номер {n} описывает медные детали.'
    return {'pair_id': f'fixture-{n}', 'split': role, 'document_text': text,
            'model_output': text, 'spans': [], 'clean': True}


@pytest.fixture
def front(tmp_path):
    root, folder = tmp_path / 'repo', tmp_path / 'prepared'
    train, val = [row(1)], [row(2, 'val')]
    fp = {'roles': {'historical_held': {'document_keys': [], 'pair_ids': []},
        'validation': {'document_keys': sorted(document_keys(val[0])), 'pair_ids': [val[0]['pair_id']]}}}
    write_json(root / 'data/protected_fingerprints.json', fp)
    frozen = {'all_pass': True, 'version': 'authored-freeze',
              'protected_fingerprints_sha256': sha256(root / 'data/protected_fingerprints.json')}
    write_json(root / 'data/frozen_manifest.json', frozen)
    parent_sha = sha256(root / 'data/frozen_manifest.json')
    run_url = 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123'
    write_json(root / 'data/freeze_evidence.json', {'conclusion': 'success', 'event': 'workflow_dispatch',
        'run_url': run_url, 'files_sha256': {'frozen_manifest.json': parent_sha}})
    weak = row(4)
    weak.pop('clean')
    weak.update(supervision_role='weak_candidate_classification_only_NOT_boundary_gold',
        weak_pair_label=1, weak_fact_units=[], boundary_gold_available=False,
        source_coordinate_convention='unicode_character_end_exclusive',
        source_path='Dataset/RuFacts/train_with_spans.json')
    rows = {'train.jsonl': train, 'val.jsonl': val, 'synthetic6000.jsonl': [row(3)], 'rufactsweak.jsonl': [weak]}
    outputs = {}
    for name, group in rows.items():
        path = folder / 'registry' / name
        write_jsonl(path, group)
        outputs[name] = {'sha256': sha256(path), 'bytes': path.stat().st_size,
                         'pairs': len(group), 'coordinate_convention': INCLUSIVE}
    audit = {'all_pass': True, 'protected_files_opened': [],
        'known_contamination_regressions': {'mfava_v2_held_union_pair_id_hits': 102, 'v19_historical_held_union_documents': 21},
        'output_QC': {name: {'all_pass': True, 'prohibited_overlaps': 0} for name in rows}}
    write_json(folder / 'v6-front-coordinates.json', audit)
    write_json(folder / 'v6-front-correction-log.json', {'authored': True})
    manifest = {'schema': 'v6-front-registry-v1', 'all_pass': True, 'coordinate_convention': INCLUSIVE,
        'parent': {'approved_data_manifest_sha256': parent_sha}, 'provenance': {'sha': 'a' * 40, 'run_id': '123'},
        'outputs': outputs, 'coordinate_audit_sha256': sha256(folder / 'v6-front-coordinates.json'),
        'correction_log_sha256': sha256(folder / 'v6-front-correction-log.json')}
    write_json(folder / 'registry/manifest.json', manifest)
    approval = {'schema': 'v6-front-registry-approval-v1', 'conclusion': 'success', 'event': 'workflow_dispatch',
        'run_attempt': 1, 'run_id': 123, 'run_url': run_url, 'head_sha': 'a' * 40,
        'held_access_authorized': False, 'AB_review_completed': False, 'production_promotion_authorized': False,
        'authorized_scope': 'new_parallel_parts1_to5_plus_combined_VAL_only_fit_and_freeze',
        'manifest_sha256': sha256(folder / 'registry/manifest.json'),
        'outputs_sha256': {n: e['sha256'] for n, e in outputs.items()},
        'coordinate_audit_sha256': manifest['coordinate_audit_sha256'],
        'correction_log_sha256': manifest['correction_log_sha256']}
    write_json(root / 'data/levers_v6_registry_approval.json', approval)
    return root, folder, train, val


def test_separate_loader_accepts_verified_authored_front_and_preserves_weak_not_clean(front):
    root, folder, train, val = front
    groups, proof = load(folder, train, val, root=root)
    assert groups['train.jsonl'] == train and groups['val.jsonl'] == val
    weak = groups['rufactsweak.jsonl'][0]
    assert weak['spans'] == [] and weak['weak_pair_label'] == 1 and 'clean' not in weak
    assert proof['manifest_sha256']


def test_front_manifest_cannot_self_authorize_modified_rows(front):
    root, folder, train, val = front
    path = folder / 'registry/train.jsonl'
    path.write_text('{}\n')
    mpath = folder / 'registry/manifest.json'
    m = json.loads(mpath.read_text())
    m['outputs']['train.jsonl']['sha256'] = sha256(path)
    write_json(mpath, m)
    with pytest.raises(ValueError, match='committed CI approval'):
        load(folder, train, val, root=root)


def test_front_symlink_rejected_before_hash_read(front, monkeypatch):
    root, folder, train, val = front
    path = folder / 'registry/train.jsonl'
    saved = path.with_suffix('.saved')
    path.rename(saved)
    path.symlink_to(saved)
    with pytest.raises(ValueError, match='non-symlink'):
        load(folder, train, val, root=root)


@pytest.mark.parametrize('field', ['held_access_authorized', 'AB_review_completed', 'production_promotion_authorized'])
def test_front_approval_cannot_invent_human_review_or_held_promotion(front, field):
    root, folder, train, val = front
    path = root / 'data/levers_v6_registry_approval.json'
    a = json.loads(path.read_text()); a[field] = True; write_json(path, a)
    with pytest.raises(ValueError, match='preparation approval'):
        load(folder, train, val, root=root)


def test_front_membership_input_change_fails_even_if_an_untrusted_caller_supplies_it(front):
    root, folder, train, val = front
    with pytest.raises(ValueError, match='membership'):
        load(folder, [dict(train[0], pair_id='other')], val, root=root)
    with pytest.raises(ValueError, match='inputs'):
        load(folder, [dict(train[0], model_output='другое')], val, root=root)
