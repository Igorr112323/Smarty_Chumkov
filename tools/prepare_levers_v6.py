"""V6 front Part1 and TRAIN-only preparation. CI only; no inference or fitting.

Repair only independently supplied source text matching an exact one-character
endpoint correction. No fuzzy relocation, prediction-driven edit or held read.
The approved parent is rebuilt/verified first and is NEVER overwritten.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.auxiliary_adapters_v6 import AdapterError, rufacts
from tools.auxiliary_census_v6 import deny_protected_opens, records, document_pair, overlap
from tools.data_quality import document_keys, inspect_strict, normalized, pair_key, text_hash
from tools.detector_augmentation import generate as microclaims
from tools.freeze_data import DEVELOPMENT_SOURCES, prepare_development, write_jsonl
from tools.protocol_common import provenance, sha256, write_json
from tools.span_coordinates import EXCLUSIVE, INCLUSIVE, inspect_pairs, to_inclusive
from tools.synthetic_front_v6 import generate as generate_synthetic
from tools.training_registry import _object, _regular_file, load_registry

PLAN = 'data/levers_v6_plan.json'


def ci_only():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('V6 front corpus operations require first-attempt manual CI without acceptance/held context')
    deny_protected_opens()


def pinned_plan():
    # Even a dangling symlink receipt means this fixed preparation is closed.
    receipt = ROOT / 'data/levers_v6_preparation_receipt.json'
    if receipt.exists() or receipt.is_symlink():
        raise ValueError('completed V6 coordinate preparation cannot be repeated')
    plan = _object(ROOT / PLAN)
    if (plan.get('schema') != 'v6-parallel-levers-plan-v1' or plan.get('held_access_authorized') is not False
            or plan.get('AB_review_completed') is not False or plan.get('production_promotion_authorized') is not False):
        raise ValueError('V6 front research authorization scope differs')
    for name, digest in plan['files_sha256'].items():
        if sha256(_regular_file(ROOT / name)) != digest:
            raise ValueError('preregistered source changed: ' + name)
    return plan


def endpoint_case(answer, span):
    """Classify exact supplied-text evidence, never infer from arithmetic alone."""
    text, start, end = span.get('text'), span.get('start'), span.get('end')
    if not isinstance(text, str) or not text:
        return 'missing_independent_text'
    if type(start) is not int or type(end) is not int:
        return 'invalid_offset_types'
    if 0 <= start <= end < len(answer) and answer[start:end + 1] == text:
        return 'inclusive_exact'
    if 0 <= start < end <= len(answer) and answer[start:end] == text:
        return 'exclusive_only_needs_one_minus_one'
    if 0 <= start <= end + 1 < len(answer) and answer[start:end + 2] == text:
        return 'inclusive_truncated_by_one_needs_plus_one'
    return 'neither_exact_one_character_convention'


def repair_endpoint(pair):
    result, log = copy.deepcopy(pair), []
    for n, span in enumerate(result.get('spans', [])):
        case = endpoint_case(result['model_output'], span)
        old = {k: span.get(k) for k in ('start', 'end', 'text', 'type')}
        if case == 'exclusive_only_needs_one_minus_one':
            converted = to_inclusive(result['model_output'], span['start'], span['end'],
                                     source_convention=EXCLUSIVE, annotated_text=span['text'])
        elif case == 'inclusive_truncated_by_one_needs_plus_one':
            converted = to_inclusive(result['model_output'], span['start'], span['end'] + 1,
                                     source_convention=INCLUSIVE, annotated_text=span['text'])
        else:
            continue
        span.update(converted)
        span['coordinate_repair_v6_front'] = case
        log.append({'pair_id': pair['pair_id'], 'span_index': n, 'reason': case,
                    'before': {k: old[k] for k in ('start', 'end', 'type')},
                    'after': {k: span[k] for k in ('start', 'end', 'type')},
                    'independent_annotation_text_sha256': hashlib.sha256(old['text'].encode()).hexdigest(),
                    'answer_text_changed': False, 'semantic_label_changed': False})
    return result, log


def dual_audit(pairs, name, *, lineage, minus_one):
    counts, originals, total = Counter(), Counter(), 0
    for p in pairs:
        for s in p.get('spans', []):
            counts[endpoint_case(p['model_output'], s)] += 1
            if all(key in s for key in ('original_text', 'original_start', 'original_end')):
                originals[endpoint_case(p['model_output'], {'text': s['original_text'],
                    'start': s['original_start'], 'end': s['original_end']})] += 1
            else:
                originals['pre_C1_fields_unavailable'] += 1
            total += 1
    return {'dataset': name, 'pairs': len(pairs), 'spans': total, 'actual_slice_evidence': dict(counts),
            'original_pre_C1_supplied_fields': dict(originals),
            'minus_one_lineage': minus_one, 'lineage': lineage,
            'off_by_one_with_independent_supplied_text': bool(counts['exclusive_only_needs_one_minus_one']
                or counts['inclusive_truncated_by_one_needs_plus_one']),
            'limit': 'inclusive equality of a reconstructed C1U slice alone is not independent evidence of original human semantic boundaries'}


def blocked(p, keys, ids):
    hits, _ = overlap(p, keys, ids)
    return any(hits.get(k, False) for k in ('historical_held', 'validation'))


def weak_rufacts(keys, ids, plan):
    accepted, quarantine, seen, seen_ids = [], [], set(), set()
    for rel in ('Dataset/RuFacts/train_with_spans.json', 'Dataset/RuFacts/val_with_spans.json'):
        if sha256(ROOT / rel) != plan['source_data_sha256'][rel]:
            raise ValueError('RuFacts source bytes changed before preparation')
        for n, raw in enumerate(records(ROOT / rel)):
            identity, _, _ = document_pair(raw, n, rel)
            if blocked(identity, keys, ids):
                quarantine.append({'source': rel, 'source_row': n, 'reason': 'protected_document_or_id'})
                continue
            try:
                p = rufacts(raw, n, rel)
                if pair_key(p) in seen or p['pair_id'] in seen_ids:
                    raise AdapterError('duplicate normalized RuFacts input')
                if not inspect_pairs([dict(p, spans=p['weak_fact_units'])], source_convention=INCLUSIVE)['deduplicated_admission_ok']:
                    raise AdapterError('RuFacts duplicate or invalid fact units')
                seen.add(pair_key(p))
                seen_ids.add(p['pair_id'])
                p.update(source_path=rel, source_row=n, boundary_gold_available=False,
                         rights='Competition organizers retain rights; research TRAIN only, no unrestricted redistribution claim')
                accepted.append(p)
            except (AdapterError, ValueError, TypeError):
                quarantine.append({'source': rel, 'source_row': n, 'reason': 'strict_RuFacts_adapter_or_duplicate_rejection'})
    counts, selected, docs = Counter(), [], set()
    for p in sorted(accepted, key=lambda p: (not bool(p['weak_fact_units']), hashlib.sha256(p['pair_id'].encode()).hexdigest())):
        label, key = p['weak_pair_label'], text_hash(normalized(p['document_text']))
        if counts[label] >= plan['rufacts']['pairs_per_label'] or key in docs:
            continue
        counts[label] += 1
        docs.add(key)
        selected.append(p)
    return selected, {'selected_pairs': len(selected), 'labels': dict(counts),
                      'with_claim_units': sum(bool(p['weak_fact_units']) for p in selected),
                      'claim_units': sum(len(p['weak_fact_units']) for p in selected),
                      'quarantined_records': len(quarantine), 'boundary_gold': False,
                      'supervision': 'label0 supports negative candidates; label1 only containing-fact-unit candidates or whole-answer classification; no IoU against tiny units'}, quarantine


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', default='out/data')
    parser.add_argument('--out', default='out/v6-front-prepare')
    args = parser.parse_args(argv)
    ci_only()
    plan = pinned_plan()
    train, val, parent = load_registry(args.registry, with_provenance=True)
    fp_path = ROOT / 'data/protected_fingerprints.json'
    frozen = json.loads((ROOT / 'data/frozen_manifest.json').read_text())
    if sha256(fp_path) != frozen['protected_fingerprints_sha256']:
        raise ValueError('unapproved protected fingerprints')
    fp = json.loads(fp_path.read_text())
    keys = {k: set(v['document_keys']) for k, v in fp['roles'].items()}
    ids = {k: set(v['pair_ids']) for k, v in fp['roles'].items()}
    sources = []
    for rel in DEVELOPMENT_SOURCES:
        if sha256(ROOT / rel) != frozen['source_sha256'][rel]:
            raise ValueError('approved development source changed: ' + rel)
        sources.append(list(records(ROOT / rel)))
    rebuilt_train, rebuilt_val, _ = prepare_development(sources, fp)
    if rebuilt_train != train or rebuilt_val != val:
        raise ValueError('unchanged approved parent does not exactly reproduce')
    active_ids = {p['pair_id'] for p in train + val}
    bad_v19_docs = {text_hash(normalized(p['document_text'])) for p in sources[2]
                    if overlap(p, keys, ids)[0].get('historical_held')}
    if len(bad_v19_docs) != 21:
        raise ValueError('historical v19 held-union document regression changed')
    regressions = {'v19_historical_held_union_documents': len(bad_v19_docs),
                   'v19_exact_current_held3': None,
                   'current_held3_note': 'union-only opaque fingerprints do not establish exact current3; no held opened'}
    audits, corrections, corrected_sources = [], [], []
    for rel, rows in zip(DEVELOPMENT_SOURCES, sources):
        safe = [p for p in rows if p['pair_id'] in active_ids or not blocked(p, keys, ids)]
        audits.append(dual_audit(safe, rel + ':active_SOURCE_before_C1U',
            lineage='pinned raw derivative; protected-overlap annotations excluded; approved VAL coordinate audit is not mining',
            minus_one='source history: C1 conversion uses inclusive inputs; no universal -1 in C1U repair; mixed old endpoints require per-span evidence'))
        fixed = []
        for p in rows:
            if p['pair_id'] in active_ids:
                p, changes = repair_endpoint(p)
                corrections.extend(dict(c, source=rel, source_sha256=frozen['source_sha256'][rel]) for c in changes)
            fixed.append(p)
        corrected_sources.append(fixed)
    new_train, new_val, quarantine = prepare_development(corrected_sources, fp)
    if [p['pair_id'] for p in new_train] != [p['pair_id'] for p in train] or [p['pair_id'] for p in new_val] != [p['pair_id'] for p in val]:
        raise ValueError('coordinate-only proposal changed frozen membership/order')
    for before, after in zip(train + val, new_train + new_val):
        if any(before[k] != after[k] for k in ('document_text', 'model_output', 'split')):
            raise ValueError('coordinate proposal changed input or split')
    for name, pairs in (('approved_parent_TRAIN_before', train), ('approved_parent_VAL_before', val),
                        ('coordinate_corrected_TRAIN', new_train), ('coordinate_corrected_VAL', new_val),
                        ('CURRENT_regenerated_rushallu_style', [p for p in new_train if p.get('source_dataset') == 'rushallu_style_v26_regenerated'])):
        audits.append(dual_audit(pairs, name, lineage='approved parent/C1U+P1 or exact controlled endpoint repair proposal',
            minus_one='regenerated synthesis: start+len(text)-1 CREATES inclusive last-character index; not conversion of archived512; no second -1'))
    old_micro, old_aug = microclaims(train, limit=400)
    new_micro, new_aug = microclaims(new_train, limit=400)
    if old_micro != new_micro or old_aug != new_aug:
        raise ValueError('coordinate-only change altered document-derived microclaims')
    audits.append(dual_audit(new_micro, 'CURRENT_head_microclaims_400_units',
        lineage='unchanged original 2001 baseline synthetic pairs, generated from approved TRAIN documents',
        minus_one='len(answer)-1 at new span creation; no imported endpoint conversion'))
    archive = []
    if sha256(ROOT / 'artifacts/rushallu_style_v26.jsonl') != plan['source_data_sha256']['artifacts/rushallu_style_v26.jsonl']:
        raise ValueError('archived synthetic source SHA changed')
    for n, p in enumerate(records(ROOT / 'artifacts/rushallu_style_v26.jsonl')):
        if not blocked(p, keys, ids):
            archive.append(p)
    audits.append(dual_audit(archive, 'ARCHIVED_rushallu_style_v26_NOT_TRAIN',
        lineage='historical512 artifact; never used by approved parent; current generator reconstructs different safe TRAIN rows',
        minus_one='archived payload still EXCLUSIVE; metadata corrected previously, bytes not converted; no connection to current regenerated data'))
    # Audit every other permitted named gold derivative; held overlaps are
    # excluded BEFORE reading span fields. These archival rows are NOT admitted.
    for rel in ('artifacts/mfava_train_extra.jsonl', 'artifacts/mfava_train_v2.jsonl'):
        if sha256(_regular_file(ROOT / rel)) != plan['source_data_sha256'][rel]:
            raise ValueError('archival derivative bytes changed: ' + rel)
        safe, skipped, held_id_hits = [], 0, 0
        for p in records(ROOT / rel):
            held_id_hits += p['pair_id'] in ids['historical_held']
            if blocked(p, keys, ids):
                skipped += 1
                continue
            safe.append(p)
        item = dual_audit(safe, rel + ':unprotected_archival_NOT_admitted',
            lineage='legacy NBSP/ZWSP normalization, partial-tag/short-span filtering and first find; supplied span.text is a prior derived string, not new human review',
            minus_one='start+len(text)-1 construction in legacy converter; no second conversion in this audit')
        item['protected_annotation_rows_not_inspected'] = skipped
        if rel.endswith('mfava_train_v2.jsonl'):
            if held_id_hits != 102:
                raise ValueError('historical 102-ID mFAVA contamination regression changed')
            regressions['mfava_v2_held_union_pair_id_hits'] = held_id_hits
        audits.append(item)
    # All raw CURRENT v26 spans have independent clause text from a donor;
    # verify BEFORE C1U can rewrite that text as well as the registry after it.
    from tools.synth_rushallu_v26 import generate as regenerate_v26
    raw_current = regenerate_v26([p for p in sources[0] if p['split'] == 'train'], target_count=1200)
    raw_current = [p for p in raw_current if not blocked(p, keys, ids)]
    audits.append(dual_audit(raw_current, 'CURRENT_v26_before_C1U_independent_donor_clause',
        lineage='pinned current generate() reads approved gold TRAIN document pool; span.text is the inserted donor clause, not an offset-derived repaired slice',
        minus_one='start+len(clause)-1 constructs inclusive end ONCE; archived end is never read'))
    synthetic, syn_manifest = generate_synthetic(plan['synthetic']['pairs'])
    weak, weak_report, weak_quarantine = weak_rufacts(keys, ids, plan)
    groups = {'train.jsonl': new_train, 'val.jsonl': new_val,
              'synthetic6000.jsonl': synthetic, 'rufactsweak.jsonl': weak}
    out = ROOT / args.out
    outputs, qc = {}, {}
    for name, pairs in groups.items():
        if name == 'rufactsweak.jsonl':
            check = inspect_pairs([dict(p, spans=p['weak_fact_units']) for p in pairs], source_convention=INCLUSIVE)
        else:
            check = inspect_strict(pairs, preserve_evaluation_membership=name == 'val.jsonl')
        prohibited = 0 if name == 'val.jsonl' else sum(blocked(p, keys, ids) for p in pairs)
        ok = check.get('ok', check.get('deduplicated_admission_ok'))
        if not ok or prohibited:
            raise ValueError('prepared front output failed QC/isolation: ' + name)
        path = out / 'registry' / name
        write_jsonl(path, pairs)
        outputs[name] = {'sha256': sha256(path), 'bytes': path.stat().st_size, 'pairs': len(pairs),
                         'spans': sum(len(p['spans']) for p in pairs), 'coordinate_convention': INCLUSIVE,
                         'role': 'val_reference_never_training_or_mining' if name == 'val.jsonl' else 'weak_candidate_TRAIN_not_boundaries' if name == 'rufactsweak.jsonl' else 'train'}
        qc[name] = {'check': check, 'prohibited_overlaps': prohibited, 'all_pass': bool(ok and not prohibited)}
    # Opaque before/after coordinates only; no protected or source text snippets.
    normalized_diff = []
    for before, after in zip(train + val, new_train + new_val):
        b = [(s['start'], s['end'], s['type']) for s in before['spans']]
        a = [(s['start'], s['end'], s['type']) for s in after['spans']]
        if a != b:
            normalized_diff.append({'pair_id': before['pair_id'], 'split': before['split'], 'before': b, 'after': a,
                                    'reason': 'independent raw supplied-text one-character endpoint evidence before uniform C1U/P1 rebuild'})
    report = {'schema': 'v6-front-coordinate-audit-v1', 'provenance': provenance(), 'parent': parent,
              'source_corrections': corrections, 'normalized_label_changes': normalized_diff,
              'changed_train_pairs': sum(d['split'] == 'train' for d in normalized_diff),
              'changed_val_pairs': sum(d['split'] == 'val' for d in normalized_diff),
              'conventions': audits, 'outputs': outputs, 'output_QC': qc, 'known_contamination_regressions': regressions,
              'synthetic': syn_manifest, 'rufacts': weak_report,
              'protected_combined_gold_sources': [{'path': p, 'opened': False, 'status': 'metadata-only: contains held; no per-span claim without opening it'} for p in ('artifacts/gold.jsonl', 'artifacts/gold1200.jsonl', 'artifacts/gold1200_v2.jsonl', 'artifacts/gold1200_v3.jsonl')],
              'original_human_semantics_reviewed': False, 'AB_review_performed': False,
              'source_text_or_membership_changed': False, 'current_microclaims_unchanged': True,
              'inference_or_training_performed': False, 'protected_files_opened': [],
              'all_pass': all(x['all_pass'] for x in qc.values()),
              'limit': 'Exact endpoint fixes only. Unmatched independently supplied legacy strings remain disclosed; C1U slice equality is not a new human semantic boundary certification.'}
    write_json(out / 'v6-front-coordinates.json', report)
    write_json(out / 'v6-front-correction-log.json', {'provenance': provenance(), 'source_corrections': corrections, 'normalized_label_changes': normalized_diff})
    write_json(out / 'rufacts-quarantine.json', {'records': weak_quarantine})
    manifest = {'schema': 'v6-front-registry-v1', 'provenance': provenance(), 'parent': parent, 'outputs': outputs,
                'coordinate_audit_sha256': sha256(out / 'v6-front-coordinates.json'),
                'correction_log_sha256': sha256(out / 'v6-front-correction-log.json'),
                'scope': 'user-authorized Parts1-5 and combined VAL-only research while A/B external; NOT product promotion or held acceptance',
                'coordinate_convention': INCLUSIVE, 'all_pass': report['all_pass']}
    write_json(out / 'registry' / 'manifest.json', manifest)
    write_json(out / 'v6-front-registry-receipt.json', {'provenance': provenance(), 'manifest': manifest,
        'manifest_sha256': sha256(out / 'registry' / 'manifest.json')})
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
