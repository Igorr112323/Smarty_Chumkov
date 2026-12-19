"""Separately successful-CI-pinned registry for user-authorized V6 front.

Never expands the production loader or the closed MT/probe approval. RuFacts
empty spans are weak classification metadata, not clean gold. All reads are
regular-file/SHA/role checked. Corpus callers additionally require manual CI.
"""
from pathlib import Path

from tools.data_quality import document_keys, inspect_strict
from tools.protocol_common import ROOT, sha256
from tools.span_coordinates import INCLUSIVE, inspect_pairs
from tools.training_registry import _invalid_constant, _object, _regular_file, _unique_object, load_approved_freeze
import json

APPROVAL = 'data/levers_v6_registry_approval.json'
NAMES = ('train.jsonl', 'val.jsonl', 'synthetic6000.jsonl', 'rufactsweak.jsonl')


def approval(*, root=ROOT):
    a = _object(Path(root) / APPROVAL)
    if (a.get('schema') != 'v6-front-registry-approval-v1' or a.get('conclusion') != 'success'
            or a.get('event') != 'workflow_dispatch' or a.get('run_attempt') != 1
            or a.get('held_access_authorized') is not False or a.get('AB_review_completed') is not False
            or a.get('production_promotion_authorized') is not False
            or a.get('authorized_scope') != 'new_parallel_parts1_to5_plus_combined_VAL_only_fit_and_freeze'
            or a.get('run_url') != 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/' + str(a.get('run_id'))):
        raise ValueError('successful separate V6 front preparation approval required')
    return a


def load(directory, parent_train, parent_val, *, root=ROOT):
    directory, root = Path(directory), Path(root)
    a = approval(root=root)
    frozen, parent = load_approved_freeze(root=root)
    manifest_path = _regular_file(directory / 'registry/manifest.json')
    if sha256(manifest_path) != a['manifest_sha256']:
        raise ValueError('V6 front manifest SHA differs from committed CI approval')
    m = _object(manifest_path)
    if (m.get('schema') != 'v6-front-registry-v1' or m.get('all_pass') is not True
            or m.get('coordinate_convention') != INCLUSIVE
            or m.get('parent', {}).get('approved_data_manifest_sha256') != parent['approved_data_manifest_sha256']
            or m.get('provenance', {}).get('sha') != a['head_sha']
            or m.get('provenance', {}).get('run_id') != str(a['run_id'])):
        raise ValueError('V6 front provenance/parent/coordinates invalid')
    for name, field in (('v6-front-coordinates.json', 'coordinate_audit_sha256'),
                        ('v6-front-correction-log.json', 'correction_log_sha256')):
        path = _regular_file(directory / name)
        if sha256(path) != a[field] or sha256(path) != m[field]:
            raise ValueError('V6 front audit SHA differs from committed receipt')
    qc = _object(directory / 'v6-front-coordinates.json')
    if qc.get('all_pass') is not True or qc.get('protected_files_opened') != []:
        raise ValueError('V6 front lacks successful coordinate/isolation QC')
    if (qc['known_contamination_regressions'].get('mfava_v2_held_union_pair_id_hits') != 102
            or qc['known_contamination_regressions'].get('v19_historical_held_union_documents') != 21):
        raise ValueError('V6 known contamination regression evidence missing')
    result = {}
    for name in NAMES:
        path = _regular_file(directory / 'registry' / name)
        entry = m['outputs'][name]
        if sha256(path) != a['outputs_sha256'][name] or sha256(path) != entry['sha256']:
            raise ValueError('V6 front dataset SHA differs: ' + name)
        if entry.get('coordinate_convention') != INCLUSIVE or path.stat().st_size != entry['bytes']:
            raise ValueError('V6 front output bounds metadata differs')
        with path.open(encoding='utf-8') as handle:
            rows = [json.loads(line, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
                    for line in handle if line.strip()]
        role = 'val' if name == 'val.jsonl' else 'train'
        if len(rows) != entry['pairs'] or any(p.get('split') != role for p in rows):
            raise ValueError('V6 front pair count/split mismatch')
        if name != 'rufactsweak.jsonl':
            if not inspect_strict(rows, preserve_evaluation_membership=role == 'val')['ok']:
                raise ValueError('V6 front canonical rows failed QC')
        else:
            if any(p.get('supervision_role') != 'weak_candidate_classification_only_NOT_boundary_gold'
                   or p.get('boundary_gold_available') is not False or p.get('spans') != []
                   or type(p.get('weak_pair_label')) is not int or p['weak_pair_label'] not in {0, 1}
                   or p.get('source_coordinate_convention') != 'unicode_character_end_exclusive'
                   or p.get('source_path') not in {'Dataset/RuFacts/train_with_spans.json', 'Dataset/RuFacts/val_with_spans.json'}
                   for p in rows):
                raise ValueError('RuFacts may not masquerade as boundary gold or clean examples')
            if not inspect_pairs([dict(p, spans=p['weak_fact_units']) for p in rows], source_convention=INCLUSIVE)['deduplicated_admission_ok']:
                raise ValueError('RuFacts fact units failed coordinate/text QC')
        check = qc['output_QC'][name]
        if check.get('all_pass') is not True or check.get('prohibited_overlaps') != 0:
            raise ValueError('V6 front output missing zero-overlap QC')
        result[name] = rows
    for original, proposed in ((parent_train, result['train.jsonl']), (parent_val, result['val.jsonl'])):
        if [p['pair_id'] for p in original] != [p['pair_id'] for p in proposed]:
            raise ValueError('coordinate-only front changed original membership/order')
        if any(any(before[k] != after[k] for k in ('document_text', 'model_output', 'split'))
               for before, after in zip(original, proposed)):
            raise ValueError('coordinate-only front changed inputs/split')
    # Independently recheck opaque isolation, not merely trust output JSON flags.
    fp_path = _regular_file(root / 'data/protected_fingerprints.json')
    if sha256(fp_path) != frozen['protected_fingerprints_sha256']:
        raise ValueError('unapproved V6 protected fingerprint bytes')
    fp = _object(fp_path)
    blocked_keys = {key for role in fp['roles'].values() for key in role['document_keys']}
    blocked_ids = {pid for role in fp['roles'].values() for pid in role['pair_ids']}
    for name in ('train.jsonl', 'synthetic6000.jsonl', 'rufactsweak.jsonl'):
        for p in result[name]:
            if (p['pair_id'] in blocked_ids or document_keys(p) & blocked_keys
                    or (p.get('donor_document_sha256') and 'raw:' + p['donor_document_sha256'] in blocked_keys)):
                raise ValueError('V6 front output overlaps protected/VAL fingerprints')
    return result, {'approval': a, 'manifest_sha256': a['manifest_sha256'], 'outputs': m['outputs'],
                    'coordinate_audit_sha256': m['coordinate_audit_sha256'], 'parent': parent}
