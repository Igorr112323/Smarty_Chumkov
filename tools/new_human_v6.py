"""Prediction-free new-human packet export/import; does not annotate for people.

Only input texts are exported. Existing boundary labels, candidate scores and
weak fact units never enter reviewer folders. Corpus export is orchestrated by
manual preparation CI; pure functions support authored-fixture regressions.
"""
import argparse
from collections import Counter
import copy
import json
import os
import re
from pathlib import Path
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools.review_gold_v6 import agreement, binary_agreement, canonical, digest, jsonl, obj, spans, text, valid_sha
from tools.data_quality import ALLOWED_TYPES
from tools.training_registry import _regular_file

SCHEMA = 'v6-new-human-packet-v1'
ITEM_FIELDS = {'annotation_id', 'input_sha256', 'document_text', 'model_output', 'question_text'}
PASS_FIELDS = {'annotation_id', 'input_sha256', 'status', 'spans', 'rationale', 'evidence'}


def input_sha(item):
    return digest({k: item[k] for k in ('document_text', 'model_output', 'question_text')})


def write_jsonl(path, rows):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b''.join(canonical(r) + b'\n' for r in rows))


def export_packets(entries, directory, guide, ui, source_lock):
    folder = Path(directory)
    if folder.exists() or folder.is_symlink():
        raise ValueError('annotation export is immutable; refusing overwrite')
    if any(p.is_symlink() for p in folder.parents):
        raise ValueError('linked annotation output parent forbidden')
    items = []
    for row in entries:
        item = {k: row.get(k, '') for k in ('annotation_id', 'document_text', 'model_output', 'question_text')}
        for key in ('annotation_id', 'document_text', 'model_output'): text(item[key], key)
        if not isinstance(item['question_text'], str): raise ValueError('question must be text')
        item['input_sha256'] = input_sha(item)
        items.append(item)
    if not items or len({r['annotation_id'] for r in items}) != len(items) or len({r['input_sha256'] for r in items}) != len(items):
        raise ValueError('unique nonempty new annotation inputs required')
    locked = sorted([{'annotation_id': r['annotation_id'], 'input_sha256': r['input_sha256']} for r in items], key=lambda r: r['annotation_id'])
    cohort_sha = digest(locked)
    for name in ('A', 'B'):
        own = folder / name; own.mkdir(parents=True)
        ordered = sorted(items, key=lambda p: digest({'order_salt': 'v6-new-' + name, 'id': p['annotation_id']}))
        write_jsonl(own / 'items.jsonl', ordered)
        blank = [{'annotation_id': p['annotation_id'], 'input_sha256': p['input_sha256'], 'status': 'pending', 'spans': None, 'rationale': '', 'evidence': []} for p in ordered]
        write_jsonl(own / 'annotations.template.jsonl', blank)
        shutil.copyfile(_regular_file(guide), own / 'guide.md')
        shutil.copyfile(_regular_file(ui), own / 'annotator.html')
        manifest = {'schema': SCHEMA, 'reviewer_slot': name, 'pairs': len(items), 'cohort_sha256': cohort_sha,
            'guide_sha256': sha256(own / 'guide.md'), 'items_sha256': sha256(own / 'items.jsonl'),
            'template_sha256': sha256(own / 'annotations.template.jsonl'), 'UI_sha256': sha256(own / 'annotator.html'),
            'source_lock': source_lock, 'human_reviews_received': False, 'human_AB_agreement': None,
            'selection_uses_model_predictions': False, 'TRAIN_only_NOT_independent_evaluation': True}
        write_json(own / 'packet.json', manifest)
        write_json(own / 'reviewer.template.json', {'reviewer_id': None, 'method': None,
            'independent': None, 'saw_model_predictions': None, 'saw_other_pass': None,
            'completed_before_arbitration': None, 'attestation_reference': None,
            'cohort_sha256': cohort_sha, 'guide_sha256': manifest['guide_sha256'], 'pass_sha256': None})
    write_json(folder / 'cohort.json', {'records': locked, 'cohort_sha256': cohort_sha})
    zip_path = folder.parent / 'new-human-250-packets.zip'
    if zip_path.exists(): raise ValueError('refuse overwrite of sealed human archive')
    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(folder.rglob('*')):
            if p.is_file(): z.write(p, p.relative_to(folder))
    return {'pairs': len(items), 'cohort_sha256': cohort_sha, 'guide_sha256': sha256(Path(guide)),
        'archive_sha256': sha256(zip_path), 'archive_file': zip_path.name,
        'reviewer_A_items_sha256': sha256(folder / 'A/items.jsonl'),
        'reviewer_B_items_sha256': sha256(folder / 'B/items.jsonl'), 'records': locked,
        'reviewers_received': 0, 'agreement': None, 'model_predictions_in_packets': False}


def load_packet(directory):
    folder = Path(directory); manifest = obj(folder / 'packet.json')
    if manifest.get('schema') != SCHEMA or manifest.get('selection_uses_model_predictions') is not False:
        raise ValueError('new human packet schema/scope differs')
    for name, field in (('guide.md', 'guide_sha256'), ('items.jsonl', 'items_sha256')):
        if sha256(_regular_file(folder / name)) != manifest[field]: raise ValueError('immutable packet file SHA differs')
    items = jsonl(folder / 'items.jsonl')
    if any(not isinstance(i, dict) or set(i) != ITEM_FIELDS or not all(isinstance(i[k], str) for k in ITEM_FIELDS)
           or not i['annotation_id'] or not i['document_text'] or not i['model_output'] or i['input_sha256'] != input_sha(i) for i in items):
        raise ValueError('packet includes unapproved fields/predictions or changed text')
    index = {p['annotation_id']: p for p in items}
    records = sorted([{'annotation_id': i['annotation_id'], 'input_sha256': i['input_sha256']} for i in items], key=lambda i: i['annotation_id'])
    if len(index) != manifest['pairs'] or digest(records) != manifest['cohort_sha256']:
        raise ValueError('packet cohort identity differs')
    return index, manifest


def evidence(value, document):
    if not isinstance(value, list): raise ValueError('evidence must be a list')
    for s in value:
        if not isinstance(s, dict) or set(s) != {'start', 'end', 'text'}:
            raise ValueError('evidence range schema differs')
        left, right = s['start'], s['end']
        if (type(left) is not int or type(right) is not int or not 0 <= left <= right < len(document)
                or s['text'] != document[left:right + 1]):
            raise ValueError('evidence must exactly match inclusive document code points')
    return copy.deepcopy(value)


def validate_rows(rows, items, *, complete_required=False):
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != PASS_FIELDS: raise ValueError('unexpected pass fields (predictions forbidden)')
        pid = row['annotation_id']
        if not isinstance(pid, str) or pid not in items or pid in result: raise ValueError('unknown/duplicate annotation ID')
        if row['input_sha256'] != items[pid]['input_sha256']: raise ValueError('annotation input SHA differs')
        status = row['status']
        if status not in {'pending', 'uncertain', 'complete'}: raise ValueError('invalid annotation status')
        if not isinstance(row['rationale'], str): raise ValueError('rationale must be text')
        own = copy.deepcopy(row)
        own['evidence'] = evidence(row['evidence'], items[pid]['document_text'])
        if status == 'complete':
            if len(row['rationale'].strip()) < 8: raise ValueError('complete annotation requires real rationale')
            own['spans'] = spans(row['spans'], items[pid]['model_output'])
        elif row['spans'] is not None:
            raise ValueError('pending/uncertain is not a clean label or partial gold')
        elif status == 'uncertain' and len(row['rationale'].strip()) < 8:
            raise ValueError('uncertainty requires an explanation')
        if complete_required and status != 'complete': raise ValueError('every locked case must be complete; no dropped/uncertain cases')
        result[pid] = own
    if set(result) != set(items): raise ValueError('pass must preserve the entire locked cohort')
    return result


def sealed_pass(path, metadata_path, items, packet):
    meta = obj(metadata_path)
    if (meta.get('method') != 'human' or meta.get('independent') is not True
            or meta.get('saw_model_predictions') is not False or meta.get('saw_other_pass') is not False
            or meta.get('completed_before_arbitration') is not True
            or meta.get('cohort_sha256') != packet['cohort_sha256'] or meta.get('guide_sha256') != packet['guide_sha256']
            or meta.get('pass_sha256') != sha256(_regular_file(path))):
        raise ValueError('sealed independent human pass/guide/cohort/bytes attestation incomplete')
    text(meta.get('reviewer_id'), 'reviewer_id'); text(meta.get('attestation_reference'), 'attestation_reference')
    return validate_rows(jsonl(path), items, complete_required=True), meta


def compare(items, left, right):
    a = {pid: r['spans'] for pid, r in left.items()}; b = {pid: r['spans'] for pid, r in right.items()}
    result = agreement(sorted(items), items, a, b)
    # Explicit overlap also covers a one-character span wholly inside a token;
    # do not inherit the old review200 endpoint-only token coverage helper.
    def tokens_for(la, lb):
        counts = Counter()
        for pid in sorted(items):
            for token in re.finditer(r'\S+', items[pid]['model_output']):
                ca, cb = [any(s['start'] < token.end() and s['end'] >= token.start() for s in rows[pid]) for rows in (la, lb)]
                counts[f'{int(ca)}/{int(cb)}'] += 1
        return binary_agreement(counts)
    result['token_binary'] = tokens_for(a, b)
    result['token_coverage'] = 'Unicode nonwhitespace tokens; any inclusive-character intersection'
    result['by_type'] = {}
    for kind in sorted(ALLOWED_TYPES):
        la = {pid: [s for s in a[pid] if s['type'] == kind] for pid in items}
        lb = {pid: [s for s in b[pid] if s['type'] == kind] for pid in items}
        row = agreement(sorted(items), items, la, lb)
        row['token_binary'] = tokens_for(la, lb)
        result['by_type'][kind] = row
    return result


def propose(items, left, right, decisions, reviewer_meta, arbiter_meta=None):
    if reviewer_meta[0]['reviewer_id'] == reviewer_meta[1]['reviewer_id']: raise ValueError('two different human reviewers required')
    required = {p for p in items if left[p]['spans'] != right[p]['spans']}
    indexed = {}
    if decisions or required:
        meta = arbiter_meta or {}
        if (meta.get('method') != 'human' or meta.get('after_independent_passes') is not True
                or meta.get('used_model_predictions') is not False
                or meta.get('sealed_passes_sha256') != [m['pass_sha256'] for m in reviewer_meta]
                or meta.get('arbiter_id') in {m['reviewer_id'] for m in reviewer_meta}):
            raise ValueError('real independent post-seal human arbitration required')
        text(meta.get('arbiter_id'), 'arbiter_id'); text(meta.get('attestation_reference'), 'arbitration attestation')
    for d in decisions:
        if not isinstance(d, dict) or set(d) != {'annotation_id', 'input_sha256', 'before_A_sha256', 'before_B_sha256', 'spans', 'reason_code', 'reason'}:
            raise ValueError('explicit before/after/reason arbitration schema required')
        pid = d['annotation_id']
        if pid not in items or pid in indexed or d['input_sha256'] != items[pid]['input_sha256']:
            raise ValueError('arbitration cohort differs')
        if d['before_A_sha256'] != digest(left[pid]['spans']) or d['before_B_sha256'] != digest(right[pid]['spans']):
            raise ValueError('arbitration did not pin both independent before-labels')
        if d['reason_code'] not in {'boundary', 'type', 'semantic', 'retain', 'joint_error'}:
            raise ValueError('explicit arbitration reason code required')
        text(d['reason'], 'arbitration reason')
        final = spans(d['spans'], items[pid]['model_output'])
        if pid not in required and final != left[pid]['spans']:
            raise ValueError('agreed labels cannot be edited without a separate locked human review')
        indexed[pid] = dict(d, spans=final)
    if required - set(indexed): raise ValueError('all disagreements require arbitration; no selective dropping')
    rows, audit = [], []
    for pid in sorted(items):
        final = indexed[pid]['spans'] if pid in indexed else left[pid]['spans']
        source = items[pid]
        rows.append({'pair_id': pid, 'split': 'train', 'document_text': source['document_text'], 'model_output': source['model_output'],
            'query_text': source['question_text'], 'spans': final, 'clean': not final,
            'source_dataset': 'new_double_human_v6_candidate_NOT_admitted', 'label_source': 'two independent human passes; explicit disagreement arbitration',
            'priority': 'reviewed_human_above_all_weak_sources', 'human_passes_sha256': [m['pass_sha256'] for m in reviewer_meta]})
        audit.append({'annotation_id': pid, 'input_sha256': source['input_sha256'], 'before_A_sha256': digest(left[pid]['spans']),
            'before_B_sha256': digest(right[pid]['spans']), 'after_sha256': digest(final),
            'reason_code': indexed[pid]['reason_code'] if pid in indexed else 'independent_exact_agreement',
            'reason': indexed[pid]['reason'] if pid in indexed else 'Both separately sealed human passes supplied the same spans'})
    return rows, audit


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle-manifest', required=True); p.add_argument('--out', default='out/v6-new-human-import')
    p.add_argument('--mode', choices=['validate', 'compare', 'propose'], default='validate')
    args = p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch':
        raise ValueError('actual external annotation imports/agreement require manual CI')
    from tools.auxiliary_census_v6 import deny_protected_opens
    from tools.review_gold_v6 import pinned_file
    deny_protected_opens()
    # This is a candidate importer, not authority to alter TRAIN/VAL/product.
    mpath = _regular_file(args.bundle_manifest); m = obj(mpath)
    if m.get('schema') != 'v6-new-human-import-v1': raise ValueError('explicit new-human bundle schema required; not historical review200')
    packet_dir = Path(m['packet_directory'])
    if packet_dir.is_absolute() or '..' in packet_dir.parts: raise ValueError('contained packet path required')
    items, packet = load_packet(mpath.parent / packet_dir)
    approved = obj(ROOT / 'data/v6_next_preparation_approval.json')
    if (approved.get('schema') != 'v6-next-preparation-approval-v1' or approved.get('conclusion') != 'success'
            or approved.get('run_attempt') != 1 or approved.get('held_opened') is not False
            or packet['cohort_sha256'] != approved['cohort_sha256'] or packet['guide_sha256'] != approved['guide_sha256']):
        raise ValueError('packet lacks committed successful-CI cohort/guide approval')
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    if args.mode == 'validate':
        path = pinned_file(mpath.parent, m['pass'])
        valid = validate_rows(jsonl(path), items)
        write_json(out / 'validation.json', {'pairs': len(valid), 'statuses': dict(Counter(v['status'] for v in valid.values())), 'admitted': False})
        return 0
    passes, metadata, pass_paths = [], [], []
    for slot in ('A', 'B'):
        entry = m[slot]
        path, mp = pinned_file(mpath.parent, entry['pass']), pinned_file(mpath.parent, entry['metadata'])
        if path.resolve() in pass_paths: raise ValueError('two separately supplied human files required, not the same path')
        pass_paths.append(path.resolve())
        rows, meta = sealed_pass(path, mp, items, packet); passes.append(rows); metadata.append(meta)
    if metadata[0]['reviewer_id'] == metadata[1]['reviewer_id']: raise ValueError('same person is not two independent passes')
    write_json(out / 'agreement.json', {'provenance': provenance(), 'agreement': compare(items, *passes), 'admitted': False})
    if args.mode == 'propose':
        arb = m.get('arbitration')
        decisions, arbmeta = [], None
        if arb is not None:
            path = pinned_file(mpath.parent, arb['decisions']); arbmeta = obj(pinned_file(mpath.parent, arb['metadata']))
            if arbmeta.get('decisions_sha256') != sha256(path): raise ValueError('arbitration metadata SHA differs')
            decisions = jsonl(path)
        rows, audit = propose(items, *passes, decisions, metadata, arbmeta)
        write_jsonl(out / 'candidate_new_human_train.jsonl', rows)
        write_json(out / 'before-after-reason-SHA.json', {'records': audit})
        write_json(out / 'candidate-manifest.json', {'pairs': len(rows), 'sha256': sha256(out / 'candidate_new_human_train.jsonl'),
            'cohort_sha256': packet['cohort_sha256'], 'guide_sha256': packet['guide_sha256'],
            'status': 'REQUIRES_SEPARATE_RIGHTS_ISOLATION_AND_COMMITTED_TRAIN_APPROVAL', 'admitted': False, 'VAL_changed': False, 'held_opened': False})
    return 0


if __name__ == '__main__':
    main()
