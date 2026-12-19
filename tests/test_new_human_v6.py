"""Authored-only annotation packets: no model, real reviewer or corpus access."""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from tools import new_human_v6 as h


def entry(i=1):
    return {'annotation_id': f'new-{i}', 'document_text': 'Завод выпустил 12 деталей. 🦔 Ёж прочитал документ.',
            'model_output': f'Завод выпустил {i + 18} деталей. 🦔 Ёж прочитал документ.', 'question_text': ''}


def packet(tmp_path, n=2):
    guide = tmp_path / 'guide-source.md'; guide.write_text('Authored guide')
    ui = tmp_path / 'source.html'; ui.write_text('<!doctype html><p>Authored offline fixture</p>')
    folder = tmp_path / 'packets'
    receipt = h.export_packets([dict(entry(i), risk=.99, spans=[{'fake': True}], gold_before='LEAK') for i in range(n)],
                               folder, guide, ui, {'fixture': True})
    items, manifest = h.load_packet(folder / 'A')
    blank = h.jsonl(folder / 'A/annotations.template.jsonl')
    return folder, receipt, items, manifest, blank


def complete(blank, items, *, positive=True):
    result = copy.deepcopy(blank)
    for row in result:
        row.update(status='complete', rationale='Самостоятельно проверено по документу', spans=[])
        if positive:
            answer = items[row['annotation_id']]['model_output']
            row['spans'] = [{'start': 0, 'end': answer.index('.') , 'text': answer[:answer.index('.') + 1], 'type': 'number'}]
    return result


def test_packets_have_only_predictions_free_inputs_distinct_order_and_null_labels(tmp_path):
    folder, receipt, items, manifest, blank = packet(tmp_path, n=5)
    b, mb = h.load_packet(folder / 'B')
    assert items == b and manifest['cohort_sha256'] == mb['cohort_sha256'] == receipt['cohort_sha256']
    assert set(next(iter(items.values()))) == h.ITEM_FIELDS
    assert list(items) != list(b)
    assert all(row['spans'] is None and row['status'] == 'pending' for row in blank)
    assert receipt['agreement'] is None and receipt['reviewers_received'] == 0
    assert (folder.parent / receipt['archive_file']).is_file()
    raw = (folder / 'A/items.jsonl').read_text()
    assert 'LEAK' not in raw and 'risk' not in raw and 'spans' not in raw
    with pytest.raises(ValueError, match='immutable'):
        h.export_packets([entry()], folder, folder / 'A/guide.md', folder / 'A/annotator.html', {})


def test_modified_input_or_guide_cannot_be_loaded_as_original_packet(tmp_path):
    folder, _, _, _, _ = packet(tmp_path)
    (folder / 'A/guide.md').write_text('retrospectively edited guide')
    with pytest.raises(ValueError, match='SHA'):
        h.load_packet(folder / 'A')


def test_full_pass_unknown_duplicate_missing_or_predictions_rejected(tmp_path):
    _, _, items, _, blank = packet(tmp_path)
    valid = complete(blank, items)
    assert len(h.validate_rows(valid, items, complete_required=True)) == len(items)
    for changed in (valid[:-1], valid + [valid[0]], [dict(valid[0], annotation_id='unknown')] + valid[1:],
                    [dict(valid[0], risk=.2)] + valid[1:], [dict(valid[0], input_sha256='0' * 64)] + valid[1:]):
        with pytest.raises(ValueError): h.validate_rows(changed, items)


def test_pending_uncertain_never_becomes_clean_and_complete_needs_rationale(tmp_path):
    _, _, items, _, blank = packet(tmp_path)
    assert len(h.validate_rows(blank, items)) == len(items)
    with pytest.raises(ValueError, match='every locked'):
        h.validate_rows(blank, items, complete_required=True)
    for row in (dict(blank[0], spans=[]), dict(blank[0], status='uncertain'),
                dict(blank[0], status='complete', spans=[], rationale=' ')):
        with pytest.raises(ValueError): h.validate_rows([row] + blank[1:], items)


def test_unicode_inclusive_bounds_strict_nonoverlap_and_evidence_no_find_or_clipping(tmp_path):
    _, _, items, _, blank = packet(tmp_path)
    rows = complete(blank, items)
    pid = rows[0]['annotation_id']; answer = items[pid]['model_output']; pos = answer.index('Ё')
    rows[0]['spans'] = [{'start': pos, 'end': pos, 'text': 'Ё', 'type': 'entity'}]
    document = items[pid]['document_text']; left = document.index('12')
    rows[0]['evidence'] = [{'start': left, 'end': left + 1, 'text': '12'}]
    assert h.validate_rows(rows, items)[pid]['spans'][0]['start'] == pos
    for span in (dict(rows[0]['spans'][0], start=True), dict(rows[0]['spans'][0], end=10**8),
                 dict(rows[0]['spans'][0], start=pos+1), dict(rows[0]['spans'][0], type='unapproved'),
                 dict(rows[0]['spans'][0], text='Е')):
        bad = copy.deepcopy(rows); bad[0]['spans'] = [span]
        with pytest.raises(ValueError): h.validate_rows(bad, items)
    bad = copy.deepcopy(rows); bad[0]['spans'] *= 2
    with pytest.raises(ValueError, match='overlapping'): h.validate_rows(bad, items)
    bad = copy.deepcopy(rows); bad[0]['evidence'][0]['end'] -= 1
    with pytest.raises(ValueError, match='inclusive'): h.validate_rows(bad, items)


def test_seals_pin_bytes_human_identity_guide_and_blindness(tmp_path):
    folder, _, items, manifest, blank = packet(tmp_path)
    path = tmp_path / 'pass.jsonl'; h.write_jsonl(path, complete(blank, items))
    meta = {'method': 'human', 'independent': True, 'saw_model_predictions': False, 'saw_other_pass': False,
            'completed_before_arbitration': True, 'cohort_sha256': manifest['cohort_sha256'],
            'guide_sha256': manifest['guide_sha256'], 'pass_sha256': h.sha256(path),
            'reviewer_id': 'real-external-person', 'attestation_reference': 'external human attestation required'}
    metadata = tmp_path / 'meta.json'; metadata.write_text(json.dumps(meta))
    assert h.sealed_pass(path, metadata, items, manifest)[1] == meta
    for field, value in [('method', 'model'), ('independent', False), ('saw_model_predictions', True), ('saw_other_pass', True), ('pass_sha256', '0'*64)]:
        metadata.write_text(json.dumps(dict(meta, **{field: value})))
        with pytest.raises(ValueError, match='attestation'): h.sealed_pass(path, metadata, items, manifest)


def test_agreement_is_symmetric_typed_and_includes_one_character_inside_token(tmp_path):
    _, _, items, _, blank = packet(tmp_path)
    left = h.validate_rows(complete(blank, items), items, complete_required=True)
    right = copy.deepcopy(left)
    pid = sorted(items)[0]; answer = items[pid]['model_output']; pos = answer.index('детал') + 1
    left[pid]['spans'] = [{'start': pos, 'end': pos, 'text': answer[pos], 'type': 'number'}]
    right[pid]['spans'] = copy.deepcopy(left[pid]['spans'])
    result = h.compare(items, left, right)
    assert result['span_agreement']['matched_iou_1.0_typed_True']['symmetric_f1'] == 1.
    assert result['token_binary']['matrix_A_by_B']['1/1'] > 0
    assert result['token_binary']['observed_agreement'] == 1.
    assert set(result['by_type']) == h.ALLOWED_TYPES
    right[pid]['spans'][0]['type'] = 'entity'
    r = h.compare(items, left, right); rr = h.compare(items, right, left)
    assert r['span_agreement'] == rr['span_agreement']
    assert r['span_agreement']['matched_iou_1.0_typed_True']['symmetric_f1'] < 1.
    assert r['by_type']['omission']['pair_binary']['cohen_kappa'] is None


def test_every_disagreement_needs_pinned_post_seal_arbitration_before_candidate_train(tmp_path):
    _, _, items, _, blank = packet(tmp_path)
    a = h.validate_rows(complete(blank, items), items, complete_required=True)
    b = copy.deepcopy(a); pid = sorted(items)[0]; b[pid]['spans'] = []
    meta = [{'reviewer_id': 'person-A', 'pass_sha256': 'a' * 64}, {'reviewer_id': 'person-B', 'pass_sha256': 'b' * 64}]
    arb = {'method': 'human', 'after_independent_passes': True, 'used_model_predictions': False,
           'sealed_passes_sha256': [m['pass_sha256'] for m in meta], 'arbiter_id': 'person-C', 'attestation_reference': 'external arbitration'}
    with pytest.raises(ValueError, match='all disagreements'): h.propose(items, a, b, [], meta, arb)
    d = {'annotation_id': pid, 'input_sha256': items[pid]['input_sha256'], 'before_A_sha256': h.digest(a[pid]['spans']),
         'before_B_sha256': h.digest(b[pid]['spans']), 'spans': a[pid]['spans'], 'reason_code': 'semantic', 'reason': 'explicit human resolution'}
    rows, audit = h.propose(items, a, b, [d], meta, arb)
    assert len(rows) == len(items) and all(r['split'] == 'train' and r['source_dataset'].endswith('NOT_admitted') for r in rows)
    assert all(len(r['after_sha256']) == 64 and r['reason'] for r in audit)
    with pytest.raises(ValueError): h.propose(items, a, b, [dict(d, before_A_sha256='0'*64)], meta, arb)
    with pytest.raises(ValueError): h.propose(items, a, b, [d], [meta[0], meta[0]], arb)
    with pytest.raises(ValueError): h.propose(items, a, b, [d], meta, dict(arb, used_model_predictions=True))


def test_duplicate_json_keys_nonfinite_links_and_path_escape_fail_closed(tmp_path):
    p = tmp_path / 'row.jsonl'
    for payload in ('{"status":"complete","status":"pending"}', '{"risk":NaN}'):
        p.write_text(payload)
        with pytest.raises(ValueError): h.jsonl(p)
    alias = tmp_path / 'alias.jsonl'; alias.symlink_to(p)
    with pytest.raises(ValueError): h.jsonl(alias)
    from tools.review_gold_v6 import pinned_file
    with pytest.raises(ValueError): pinned_file(tmp_path, {'file': '../escape', 'sha256': 'a'*64})


def test_actual_annotation_import_refuses_local_execution_before_manifest_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(h, 'obj', lambda *a: pytest.fail('must reject context before corpus/manifest'))
    with pytest.raises(ValueError, match='manual CI'): h.main(['--bundle-manifest', 'missing.json'])
