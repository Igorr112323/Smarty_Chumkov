"""Full importer-path regressions on invented inputs, NOT a human handback.

Only CI context and receipt roots are substituted. The actual packet loader,
sealed-pass checks, main -> followup -> audit -> rebuild path and arbitration
validator run unchanged. The process-global open hook is recorded rather than
installed again; tests/conftest.py already denies real corpus access.
"""
import copy
import json

import pytest

from tools import auxiliary_census_v6 as census
from tools import new_human_v6 as h
from tools import new_human_v6_followup as f
from tools.protocol_common import sha256, write_json


def authored_bundle(monkeypatch, tmp_path):
    root = tmp_path / 'authored-root'
    base = root / 'authored-handback'
    base.mkdir(parents=True)
    guide = base / 'guide-source.md'
    ui = base / 'ui-source.html'
    guide.write_text('Invented CI-only guide; not the approved real cohort guide.')
    ui.write_text('<!doctype html><p>Invented offline fixture</p>')
    entries = [
        {'annotation_id': f'AUTHORED-ENTRYPOINT-{i}',
         'document_text': f'Вымышленный отдельный документ {i}. Выпущено 12 деталей.',
         'model_output': f'Вымышленный ответ {i}: выпущена 21 деталь.',
         'question_text': ''}
        for i in range(4)
    ]
    h.export_packets(entries, base / 'packets', guide, ui, {'AUTHORED_FIXTURE_ONLY': True})
    items, packet = h.load_packet(base / 'packets/A')
    left = h.jsonl(base / 'packets/A/annotations.template.jsonl')
    for row in left:
        row.update(status='complete', spans=[], rationale='Authored CI fixture, not a human judgment.')
    pid = sorted(items)[0]
    answer = items[pid]['model_output']
    start = answer.index('21')
    span = {'start': start, 'end': start + 1, 'text': '21', 'type': 'number'}
    next(row for row in left if row['annotation_id'] == pid)['spans'] = [span]
    right = copy.deepcopy(left)
    next(row for row in right if row['annotation_id'] == pid)['spans'] = []

    def pin(name):
        return {'file': name, 'sha256': sha256(base / name)}

    manifest = {'schema': 'v6-new-human-import-v1', 'packet_directory': 'packets/A'}
    metadata = []
    for slot, rows in (('A', left), ('B', right)):
        pass_name, meta_name = f'{slot}-pass.jsonl', f'{slot}-metadata.json'
        h.write_jsonl(base / pass_name, rows)
        meta = {'method': 'human', 'independent': True, 'saw_model_predictions': False,
                'saw_other_pass': False, 'completed_before_arbitration': True,
                'cohort_sha256': packet['cohort_sha256'], 'guide_sha256': packet['guide_sha256'],
                'pass_sha256': sha256(base / pass_name),
                'reviewer_id': f'AUTHORED-NOT-A-PERSON-{slot}',
                'attestation_reference': 'Invented CI fixture; not an actual human attestation.'}
        write_json(base / meta_name, meta)
        metadata.append(meta)
        manifest[slot] = {'pass': pin(pass_name), 'metadata': pin(meta_name)}

    sources = [{'pair_id': pid + '-WEAK', 'split': 'train',
                'document_text': items[pid]['document_text'], 'model_output': items[pid]['model_output'],
                'spans': [], 'source_dataset': 'AUTHORED-WEAK-FIXTURE',
                'supervision_role': 'MT_weak_TRAIN_only_never_evaluation_gold'}]
    snapshot = f.reference_snapshot(items, sources, {'AUTHORED_REFERENCE_ONLY': True})
    proposal = {'cohort_sha256': packet['cohort_sha256'], 'guide_sha256': packet['guide_sha256'],
                'source_lock': packet['source_lock']}
    write_json(base / 'reference.json', snapshot)
    write_json(base / 'allocation.json', proposal)
    manifest['followup'] = {'reference_snapshot': pin('reference.json'), 'allocation_proposal': pin('allocation.json')}
    write_json(root / 'data/v6_next_preparation_approval.json', {
        'schema': 'v6-next-preparation-approval-v1', 'conclusion': 'success',
        'run_attempt': 1, 'held_opened': False, 'cohort_sha256': packet['cohort_sha256'],
        'guide_sha256': packet['guide_sha256']})
    write_json(root / 'data/v6_human_proposal_receipt.json', {
        'conclusion': 'success', 'run_attempt': 1, 'applied': False,
        'cohort_sha256': packet['cohort_sha256'], 'guide_sha256': packet['guide_sha256'],
        'reference_source_lock': snapshot['source_lock'], 'reference_snapshot_sha256': sha256(base / 'reference.json'),
        'allocation_proposal_file_sha256': sha256(base / 'allocation.json')})
    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch')
    monkeypatch.setattr(h, 'ROOT', root)
    monkeypatch.setattr(f, '__file__', str(root / 'tools/new_human_v6_followup.py'))
    hook_calls = []
    monkeypatch.setattr(census, 'deny_protected_opens', lambda: hook_calls.append('open guard requested'))
    write_json(base / 'bundle.json', manifest)
    return base, manifest, items, left, right, metadata, pid, pin, hook_calls


def invoke(base, out, mode):
    return h.main(['--bundle-manifest', str(base / 'bundle.json'), '--out', str(out), '--mode', mode])


def test_main_compare_emits_agreement_diff_and_missing_arbitration_without_rebuild(monkeypatch, tmp_path):
    base, _, _, _, _, _, pid, _, hooks = authored_bundle(monkeypatch, tmp_path)
    out = tmp_path / 'compare-result'
    assert invoke(base, out, 'compare') == 0
    status = json.loads((out / 'arbitration-status.json').read_text())
    assert hooks == ['open guard requested']
    assert status['missing_required_annotation_ids'] == [pid]
    assert status['status'] == 'awaiting_post_seal_arbitration'
    assert status['post_seal_arbitration_validated'] is False
    agreement = json.loads((out / 'agreement.json').read_text())
    assert agreement['schema'] == 'v6-sealed-AB-agreement-v1'
    assert agreement['agreement']['pair_binary']['cohen_kappa'] is not None
    diff = json.loads((out / 'reference-diff-A-B.json').read_text())
    assert diff['reference_coverage'] == {'MT_weak_NOT_human_gold': 1, 'new_input_NO_exact_reference': 3}
    assert sum(row['reference_label'] == 'нет эталона' for row in diff['records']) == 3
    assert sorted(path.name for path in out.iterdir()) == [
        'agreement.json', 'arbitration-status.json', 'reference-diff-A-B.json']


def test_main_propose_preserves_diagnostics_before_rejecting_unresolved_arbitration(monkeypatch, tmp_path):
    base, _, _, _, _, _, pid, _, _ = authored_bundle(monkeypatch, tmp_path)
    out = tmp_path / 'pending-result'
    with pytest.raises(ValueError, match='arbitration'):
        invoke(base, out, 'propose')
    assert json.loads((out / 'arbitration-status.json').read_text())['missing_required_annotation_ids'] == [pid]
    assert (out / 'agreement.json').is_file() and (out / 'reference-diff-A-B.json').is_file()
    assert not (out / 'human-retrain-proposal.json').exists()
    assert not (out / 'candidate-manifest.json').exists()
    assert not list(out.glob('*.jsonl'))


def test_main_resolved_arbitration_writes_quarantine_change_log_and_proposal_not_train(monkeypatch, tmp_path):
    base, manifest, items, left, right, metadata, pid, pin, _ = authored_bundle(monkeypatch, tmp_path)
    a = next(row for row in left if row['annotation_id'] == pid)
    b = next(row for row in right if row['annotation_id'] == pid)
    decisions = [{'annotation_id': pid, 'input_sha256': items[pid]['input_sha256'],
                  'before_A_sha256': h.digest(a['spans']), 'before_B_sha256': h.digest(b['spans']),
                  'spans': a['spans'], 'reason_code': 'semantic', 'reason': 'Explicit invented fixture resolution.'}]
    h.write_jsonl(base / 'arbitration.jsonl', decisions)
    write_json(base / 'arbiter.json', {'method': 'human', 'after_independent_passes': True,
        'used_model_predictions': False, 'sealed_passes_sha256': [m['pass_sha256'] for m in metadata],
        'arbiter_id': 'AUTHORED-NOT-A-PERSON-C',
        'attestation_reference': 'Invented post-seal fixture, not real arbitration.',
        'decisions_sha256': sha256(base / 'arbitration.jsonl')})
    manifest['arbitration'] = {'decisions': pin('arbitration.jsonl'), 'metadata': pin('arbiter.json')}
    write_json(base / 'bundle.json', manifest)
    out = tmp_path / 'resolved-result'
    assert invoke(base, out, 'propose') == 0
    assert json.loads((out / 'arbitration-status.json').read_text())['post_seal_arbitration_validated'] is True
    proposal = json.loads((out / 'human-retrain-proposal.json').read_text())
    assert proposal['arbitration_completed'] is True and proposal['allocation_still_required'] is True
    assert proposal['TRAIN_candidate_pairs'] == 0 and proposal['quarantined_pairs'] == len(items)
    assert proposal['TRAIN_admission_authorized'] is proposal['automatic_training'] is False
    assert proposal['fits_performed'] == 0 and proposal['held_opened'] is False
    rows = h.jsonl(out / 'all_new_human_quarantined.jsonl')
    assert len(rows) == len(items)
    assert all(row['split'] == 'unassigned' and row['TRAIN_admitted'] is False for row in rows)
    assert h.jsonl(out / 'candidate_TRAIN150_NOT_admitted.jsonl') == []
    assert h.jsonl(out / 'candidate_reserved100_audit_NEVER_TRAIN.jsonl') == []
    change = next(row for row in json.loads((out / 'before-after-reason.json').read_text())['records']
                  if row['annotation_id'] == pid)
    assert change['before_A'] == a['spans'] and change['before_B'] == b['spans']
    assert change['after'] == a['spans'] and change['reason'] == decisions[0]['reason']
    candidate = json.loads((out / 'candidate-manifest.json').read_text())
    assert candidate['admitted'] is candidate['TRAIN_changed'] is candidate['VAL_changed'] is False
    assert all(sha256(out / name) == expected for name, expected in candidate['files_sha256'].items())


@pytest.mark.parametrize('bad', ['same_person', 'saw_other_pass', 'incomplete_pass'])
def test_main_rejects_invalid_handback_before_any_agreement_or_candidate(monkeypatch, tmp_path, bad):
    base, manifest, _, _, right, metadata, _, pin, _ = authored_bundle(monkeypatch, tmp_path)
    changed = copy.deepcopy(metadata[1])
    if bad == 'same_person':
        changed['reviewer_id'] = metadata[0]['reviewer_id']
    elif bad == 'saw_other_pass':
        changed['saw_other_pass'] = True
    else:
        right[0].update(status='pending', spans=None)
        h.write_jsonl(base / 'B-pass.jsonl', right)
        changed['pass_sha256'] = sha256(base / 'B-pass.jsonl')
        manifest['B']['pass'] = pin('B-pass.jsonl')
    write_json(base / 'B-metadata.json', changed)
    manifest['B']['metadata'] = pin('B-metadata.json')
    write_json(base / 'bundle.json', manifest)
    out = tmp_path / 'invalid-result'
    with pytest.raises(ValueError, match='same person|attestation|every locked'):
        invoke(base, out, 'propose')
    assert not list(out.iterdir())
