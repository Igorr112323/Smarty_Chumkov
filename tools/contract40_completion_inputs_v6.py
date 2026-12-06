"""Read the same approved TRAIN bytes for the missing union arm, never VAL.

No new data preparation/labels. The original SELECT opened paired TRAIN/VAL
loaders only to verify immutable input bytes. This completion instead reads its
already CI-approved TRAIN artifacts. Every consumed TRAIN byte is bound to the
same receipts. Unused before-endpoint ablation inputs are not consumed by the
union recipe. All six training pools additionally must match the original
zero-fit preflight; retained abandoned matrices get elementwise equality gates.
"""
import ast
import base64
import json
from pathlib import Path
import subprocess

from tools import oof_v6 as oof
from tools.data_quality import document_keys, inspect_strict
from tools.levers_registry_v6 import approval as front_approval
from tools.protocol_common import ROOT, sha256
from tools.registry_v6_next import load as load_prepared
from tools.span_coordinates import INCLUSIVE, inspect_pairs
from tools.training_registry import (_object, _regular_file, _unique_object, _invalid_constant,
                                     load_approved_freeze, load_auxiliary_registry)


def train_jsonl(path, entry, expected_sha, *, weak=False):
    path = Path(path)
    if path.name == 'val.jsonl' or 'held' in path.name.lower():
        raise ValueError('completion TRAIN reader refuses evaluation files')
    path = _regular_file(path)
    if sha256(path) != expected_sha or expected_sha != entry['sha256'] or path.stat().st_size != entry['bytes']:
        raise ValueError('approved TRAIN artifact byte identity differs')
    rows = [json.loads(line, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
            for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len(rows) != entry['pairs'] or not rows or any(p.get('split') != 'train' for p in rows):
        raise ValueError('completion needs exact nonempty TRAIN-only rows')
    if weak:
        if any(p.get('supervision_role') != 'weak_candidate_classification_only_NOT_boundary_gold'
               or p.get('boundary_gold_available') is not False or p.get('spans') != []
               or type(p.get('weak_pair_label')) is not int or p['weak_pair_label'] not in {0, 1}
               or p.get('source_coordinate_convention') != 'unicode_character_end_exclusive'
               or p.get('source_path') not in {'Dataset/RuFacts/train_with_spans.json', 'Dataset/RuFacts/val_with_spans.json'} for p in rows):
            raise ValueError('unchanged registered weak RuFacts roles required')
        if not inspect_pairs([dict(p, spans=p['weak_fact_units']) for p in rows], source_convention=INCLUSIVE)['deduplicated_admission_ok']:
            raise ValueError('unchanged TRAIN RuFacts geometry differs')
    elif not inspect_strict(rows)['ok']:
        raise ValueError('completion approved TRAIN geometry/QC failed')
    return rows


def front_train(directory, *, root=ROOT):
    directory, root = Path(directory), Path(root)
    a = front_approval(root=root)
    frozen, parent = load_approved_freeze(root=root)
    path = _regular_file(directory / 'registry/manifest.json')
    if sha256(path) != a['manifest_sha256']:
        raise ValueError('original front manifest identity differs')
    manifest = _object(path)
    if (manifest.get('schema') != 'v6-front-registry-v1' or manifest.get('all_pass') is not True
            or manifest.get('coordinate_convention') != INCLUSIVE
            or manifest.get('parent', {}).get('approved_data_manifest_sha256') != parent['approved_data_manifest_sha256']
            or manifest.get('provenance', {}).get('sha') != a['head_sha']
            or manifest.get('provenance', {}).get('run_id') != str(a['run_id'])):
        raise ValueError('original front source/coordinate/approval differs')
    for name, field in (('v6-front-coordinates.json', 'coordinate_audit_sha256'),
                        ('v6-front-correction-log.json', 'correction_log_sha256')):
        if sha256(_regular_file(directory / name)) != a[field] or manifest[field] != a[field]:
            raise ValueError('original front coordinate/audit source differs')
    qc = _object(directory / 'v6-front-coordinates.json')
    if (qc.get('all_pass') is not True or qc.get('protected_files_opened') != []
            or qc['known_contamination_regressions'].get('mfava_v2_held_union_pair_id_hits') != 102
            or qc['known_contamination_regressions'].get('v19_historical_held_union_documents') != 21):
        raise ValueError('original front isolation/known-regression evidence differs')
    outputs = {}
    for name in ('train.jsonl', 'synthetic6000.jsonl', 'rufactsweak.jsonl'):
        entry = manifest['outputs'][name]
        check = qc['output_QC'][name]
        if entry.get('coordinate_convention') != INCLUSIVE or check.get('all_pass') is not True or check.get('prohibited_overlaps') != 0:
            raise ValueError('original front TRAIN roles/QC differ')
        outputs[name] = train_jsonl(directory / 'registry' / name, entry, a['outputs_sha256'][name], weak=name == 'rufactsweak.jsonl')
    fp = _regular_file(root / 'data/protected_fingerprints.json')
    if sha256(fp) != frozen['protected_fingerprints_sha256']:
        raise ValueError('original opaque protected fingerprints differ')
    fingerprints = _object(fp)
    blocked_keys = {k for r in fingerprints['roles'].values() for k in r['document_keys']}
    blocked_ids = {k for r in fingerprints['roles'].values() for k in r['pair_ids']}
    for rows in outputs.values():
        for p in rows:
            if (p['pair_id'] in blocked_ids or document_keys(p) & blocked_keys
                    or (p.get('donor_document_sha256') and 'raw:' + p['donor_document_sha256'] in blocked_keys)):
                raise ValueError('completion TRAIN touches an opaque evaluation fingerprint')
    return outputs


def cached_record_header(line):
    # Original pinned JSONL is pair_id, split, table in that order. Inspect only
    # bounded routing metadata before deserializing the potentially huge table.
    prefix, separator, _ = line.partition('"table":')
    if not separator or len(prefix) > 2048:
        raise ValueError('bounded pinned cache routing header required')
    header = json.loads(prefix + '"table":null}', object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    if set(header) != {'pair_id', 'split', 'table'} or header['table'] is not None or header['split'] not in {'train', 'val'}:
        raise ValueError('original pinned cache routing schema differs')
    return header


def cache_train(directory, plan, required_pair_ids, *, root=ROOT):
    root, directory = Path(root), Path(directory)
    def unique(name):
        paths = list(directory.rglob(name))
        if len(paths) != 1:
            raise ValueError('exactly one original input cache component required')
        return _regular_file(paths[0])
    report = _object(unique('model-head-training.json'))
    frozen, _ = load_approved_freeze(root=root)
    if (report['training_data_sha256'] != {n: frozen['outputs'][n]['sha256'] for n in ('train.jsonl', 'val.jsonl')}
            or report['encoder_sha256'] != plan['encoder_sha256']
            or int(report['provenance']['run_id']) != plan['feature_source_run']
            or report['feature_cache_sha256'] != plan['feature_cache_sha256']
            or report['feature_matrix_sha256'] != plan['feature_matrix_sha256']):
        raise ValueError('same original input-cache public identities required')
    for name in ('spanver/model_features.py', 'spanver/fresh_ranker.py', 'spanver/claims.py'):
        if report['feature_source_sha256'][name] != sha256(root / name):
            raise ValueError('original input feature extraction changed')
    response = json.loads(subprocess.check_output(['gh', 'api', 'repos/Igorr112323/Smarty_Chumkov/contents/spanver/ensemble.py?ref=' + report['provenance']['sha']]))
    old_source = base64.b64decode(response['content'])
    import hashlib
    if hashlib.sha256(old_source).hexdigest() != report['feature_source_sha256']['spanver/ensemble.py']:
        raise ValueError('original feature extraction source SHA differs')
    def extraction(source):
        return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(source).body
                if isinstance(n, ast.FunctionDef) and n.name in ('feature_table', 'token_summary')}
    if extraction(old_source) != extraction((root / 'spanver/ensemble.py').read_bytes()):
        raise ValueError('same original five-channel extraction AST required')
    cache, matrix = unique('features.jsonl'), unique('matrix.json')
    if sha256(cache) != plan['feature_cache_sha256'] or sha256(matrix) != plan['feature_matrix_sha256']:
        raise ValueError('original numeric cache/matrix opaque byte SHA differs')
    return oof.sanitized_cache(read_train_cache(cache, required_pair_ids))


def read_train_cache(cache, required_pair_ids):
    required_pair_ids = set(required_pair_ids)
    tables = {}
    with _regular_file(cache).open(encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            header = cached_record_header(line)
            if header['split'] != 'train':
                continue  # VAL cache payloads are not even deserialized.
            # Preserve the original sanitizer's ENTIRE TRAIN cache (including
            # original input-only augmentation entries). Subsetting to parent
            # IDs here would not be the same source object as original SELECT.
            row = json.loads(line, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
            if row['pair_id'] in tables:
                raise ValueError('duplicate approved TRAIN input-cache row')
            tables[row['pair_id']] = row['table']
    if not required_pair_ids <= set(tables):
        raise ValueError('all original approved TRAIN input-only channels required')
    return tables


def load(args, plan):
    from tools.run_contract40_v6 import Population
    front = front_train(args.front_registry)
    prepared, _ = load_prepared(args.prepared_registry, front)
    auxiliary, _ = load_auxiliary_registry(Path(args.auxiliary_registry) / 'registry', purpose='isolated_silver_experiment')
    cache = cache_train(args.feature_cache, plan, {p['pair_id'] for p in front['train.jsonl']})
    # The missing parent_hgb/common_union recipe consumes control/control_head,
    # never gold_before. Corrected TRAIN suffices for its identity-only before
    # argument; unused before-endpoint pools cannot enter this registered arm.
    population = Population(front['train.jsonl'], front, prepared, cache, auxiliary['silver_train.jsonl'])
    return population, cache, {
        'same_approved_TRAIN_source_artifacts': True, 'VAL_reference_files_opened': False,
        'VAL_cache_payloads_deserialized': False, 'VAL_or_held_inference_performed': False,
        'mixed_numeric_cache_opaque_SHA_verified': True, 'source_registries_regenerated': False,
        'gold_before_ablation_pool_unused_by_only_authorized_union_recipe': True,
        'all_six_pool_identities_must_match_original_preflight_before_each_fit': True}
