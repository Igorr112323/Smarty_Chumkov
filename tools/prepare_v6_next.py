"""CI-only fresh human TRAIN packet/cohort and filtered-synthetic preparation.

Not a refit, not new human gold, not a repeat of old review200. Existing weak
spans are NEVER used to select natural items or included in reviewer packets.
"""
import argparse
from collections import Counter, defaultdict
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver.claims import NUMBER_RE
from spanver.module import STOPWORDS, TOKEN_RE, sentence_spans, tokens
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.data_quality import document_keys, inspect_strict, normalized, pair_key, text_hash
from tools.detector_augmentation import FINITE, SCOPE_SWAPS, generate
from tools.filter_synthetic_v6_next import select as filter_synthetic
from tools.levers_registry_v6 import load as load_front
from tools.new_human_v6 import export_packets, input_sha, write_jsonl
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import _object, _regular_file, load_approved_freeze, load_auxiliary_registry, load_registry

PLAN = 'data/v6_next_prepare_plan.json'
GOLD_SOURCES = ('gold_v3', 'mfava_train_v3')
STRATA = ('exact_clean', 'number', 'entity', 'negation', 'scope')


def context():
    if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('GITHUB_RUN_ATTEMPT') != '1' or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('new V6 preparation requires first-attempt manual CI, no acceptance/held')
    deny_protected_opens()


def check_plan(root=ROOT):
    root = Path(root)
    for name in ('v6_next_preparation_approval.json', 'v6_next_prepare_receipt.json'):
        path = root / 'data' / name
        if path.exists() or path.is_symlink(): raise ValueError('completed new-human preparation cannot be repeated')
    p = _object(root / PLAN)
    if (p.get('schema') != 'v6-next-prepare-plan-v1' or p.get('pairs') != 250
            or p.get('controlled_per_stratum') != 25 or p.get('natural_MT_pairs') != 125
            or p.get('filtered_synthetic_pairs') != 800 or p.get('model_predictions_used') is not False
            or p.get('held_authorized') is not False or p.get('human_annotations_completed') is not False):
        raise ValueError('unregistered new-human/source/filter scope')
    for name, digest in p['files_sha256'].items():
        if sha256(_regular_file(root / name)) != digest: raise ValueError('preparation source pin changed: ' + name)
    noise = _object(root / 'data/v6_next_noise_receipt.json')
    if noise.get('conclusion') != 'success' or noise.get('run_id') != 47518532150 or noise.get('repeat_authorized') is not False:
        raise ValueError('noise-first prerequisite is not closed successfully')
    return p


def ensure_safe(pair, blocked_keys, blocked_ids):
    if (pair.get('split') != 'train' or pair['pair_id'] in blocked_ids
            or document_keys(pair) & blocked_keys
            or (pair.get('donor_document_sha256') and 'raw:' + pair['donor_document_sha256'] in blocked_keys)):
        raise ValueError('source overlaps protected/VAL/known donor fingerprints or is not TRAIN')


def gold_only(train):
    rows = [p for p in train if p.get('source_dataset') in GOLD_SOURCES]
    if not rows or {p['source_dataset'] for p in rows} != set(GOLD_SOURCES):
        raise ValueError('registered human-origin parent gold slice missing')
    if not inspect_strict(rows)['ok']: raise ValueError('gold-only slice structural QC failed')
    return rows


def controlled_candidates(train):
    """Full safe source document, fresh exact/mutated sentence answer, NO labels.

    Intended corruption is curator provenance only, not an annotation target.
    Human review may judge a mechanical mutation fluent/ambiguous/unsupported.
    """
    groups = defaultdict(list)
    for p in train:
        if p.get('source_dataset') != 'gold_v3': continue  # do not newly redistribute unresolved mFAVA source rights
        document = p['document_text']
        # A stable single owner avoids multiple observations of the same text.
        for start, end in sentence_spans(document):
            unit = document[start:end + 1]
            if not (35 <= len(unit) <= 400 and 5 <= len(tokens(unit)) <= 50) or any(c in unit for c in '?[]\n'):
                continue
            alternatives = [('exact_clean', unit, None)]
            n = NUMBER_RE.search(unit)
            if n and (digit := re.search(r'\d+', n.group())):
                raw = n.group(); replacement = str(int(digit.group()) + 137)
                while replacement in document: replacement = str(int(replacement) + 137)
                changed = raw[:digit.start()] + replacement + raw[digit.end():]
                alternatives.append(('number', unit[:n.start()] + changed + unit[n.end():], {'start_in_source_unit': n.start(), 'before': raw, 'after': changed}))
            name = next((m for m in TOKEN_RE.finditer(unit) if m.start() > 0 and m.group()[:1].isupper()
                         and len(m.group()) >= 4 and m.group().casefold() not in STOPWORDS), None)
            if name:
                # An authored absent proper name, not a corpus/donor assertion.
                replacement = 'Новоградск'
                if replacement.casefold() not in document.casefold():
                    alternatives.append(('entity', unit[:name.start()] + replacement + unit[name.end():],
                                         {'start_in_source_unit': name.start(), 'before': name.group(), 'after': replacement}))
            neg = list(re.finditer(r'(?<!\w)не\s+(?!только\b|менее\b|более\b)', unit, re.I))
            if len(neg) == 1:
                m = neg[0]; alternatives.append(('negation', unit[:m.start()] + unit[m.end():],
                                                 {'start_in_source_unit': m.start(), 'before': m.group(), 'after': ''}))
            elif not re.search(r'(?<!\w)(?:не|нет|никогда|без)(?!\w)', unit, re.I):
                m = next((m for m in TOKEN_RE.finditer(unit) if m.start() > 0 and FINITE.search(m.group())), None)
                if m: alternatives.append(('negation', unit[:m.start()] + 'не ' + unit[m.start():],
                                           {'start_in_source_unit': m.start(), 'before': '', 'after': 'не '}))
            scope = next((m for m in TOKEN_RE.finditer(unit) if m.group().casefold() in SCOPE_SWAPS), None)
            if scope:
                change = SCOPE_SWAPS[scope.group().casefold()]
                if scope.group()[:1].isupper(): change = change.capitalize()
                alternatives.append(('scope', unit[:scope.start()] + change + unit[scope.end():],
                                     {'start_in_source_unit': scope.start(), 'before': scope.group(), 'after': change}))
            for stratum, answer, mutation in alternatives:
                row = {'document_text': document, 'model_output': answer, 'question_text': ''}
                curator = {'source_pair_id': p['pair_id'], 'source_dataset': p['source_dataset'],
                    'source_document_sha256': text_hash(document), 'source_unit_start': start, 'source_unit_end_inclusive': end,
                    'intended_mechanical_stratum_NOT_human_gold': stratum, 'mutation': mutation,
                    'rights': 'inherits approved RusHallu/underlying source restrictions; authorized reviewer research TRAIN only',
                    'known_parent_TRAIN_document_exposure': True, 'independent_evaluation_allowed': False}
                groups[stratum].append((row, curator))
    return groups


def choose_cohort(train, natural, existing, *, per_stratum=25, natural_n=125):
    """Fixed source/hash selection, never rankings or label/prediction selection."""
    occupied = {pair_key(p) for p in existing}
    chosen, ledger, used_docs, counts = [], [], set(), {}
    groups = controlled_candidates(train)
    # Scarce strata first is predeclared, not changed after seeing source counts.
    for kind in ('scope', 'negation', 'number', 'entity', 'exact_clean'):
        count = 0
        seen = set()
        for item, curator in sorted(groups[kind], key=lambda x: (hashlib.sha256(('v6-new-cohort\0' + input_sha(x[0])).encode()).hexdigest(), x[1]['source_pair_id'])):
            key, doc = pair_key(item), text_hash(normalized(item['document_text']))
            if key in occupied or key in seen or doc in used_docs: continue
            seen.add(key); occupied.add(key); used_docs.add(doc)
            pid = 'new-v6-' + input_sha(item)[:24]
            chosen.append(dict(item, annotation_id=pid)); ledger.append(dict(curator, annotation_id=pid, origin='controlled_new_answer'))
            count += 1
            if count == per_stratum: break
        counts[kind] = {'eligible_candidates_before_dedup': len(groups[kind]), 'selected': count}
        if count != per_stratum: raise ValueError('insufficient preregistered new controlled stratum: ' + kind)
    count = 0
    for p in sorted(natural, key=lambda p: hashlib.sha256(('v6-new-natural\0' + p['pair_id']).encode()).hexdigest()):
        if p.get('supervision_role') != 'MT_weak_TRAIN_only_never_evaluation_gold' or p.get('split') != 'train':
            raise ValueError('natural items require approved upstream MT-generated research TRAIN source')
        key, doc = pair_key(p), text_hash(normalized(p['document_text']))
        if key in occupied or doc in used_docs: continue
        occupied.add(key); used_docs.add(doc)
        item = {'document_text': p['document_text'], 'model_output': p['model_output'],
                'question_text': p.get('query_text', p.get('question_text', '')) or ''}
        pid = 'new-v6-' + input_sha(item)[:24]
        chosen.append(dict(item, annotation_id=pid))
        ledger.append({'annotation_id': pid, 'origin': 'natural_upstream_generated_RAG_answer_after_MT',
            'source_pair_id': p['pair_id'], 'source_path': p['source_path'], 'source_row': p.get('source_row'),
            'source_document_sha256': text_hash(p['document_text']), 'weak_spans_or_labels_exported': False,
            'known_prior_weak_TRAIN_exposure': True, 'independent_evaluation_allowed': False,
            'rights': 'RAGTruth MIT source; underlying texts/MT terms apply, approved reviewer research TRAIN only; not human Russian gold'})
        count += 1
        if count == natural_n: break
    if count != natural_n: raise ValueError('insufficient preregistered new natural MT source items')
    if len({r['annotation_id'] for r in chosen}) != len(chosen): raise ValueError('opaque annotation ID collision')
    return sorted(chosen, key=lambda r: r['annotation_id']), ledger, {'controlled': counts, 'natural_MT': count,
        'pairs': len(chosen), 'unique_normalized_documents': len(used_docs), 'prior_parent_input_duplicates': 0,
        'selection_uses_model_or_gold_labels': False,
        'historical_external_review200_identity_supplied': False,
        'limit': 'all current-parent inputs excluded; historical external200 file unavailable, no invented exact cross-cohort comparison. Known TRAIN exposure means TRAIN-only, not fresh evaluation.'}


def run(args, plan):
    train0, val0, data = load_registry(args.registry, with_provenance=True)
    groups, front = load_front(args.front_registry, train0, val0)
    aux, silver_approval = load_auxiliary_registry(Path(args.auxiliary_registry) / 'registry', purpose='isolated_silver_experiment')
    train, val = groups['train.jsonl'], groups['val.jsonl']
    silver = aux['silver_train.jsonl']; human_origin = gold_only(train)
    frozen, _ = load_approved_freeze(); fp = _object(ROOT / 'data/protected_fingerprints.json')
    if sha256(ROOT / 'data/protected_fingerprints.json') != frozen['protected_fingerprints_sha256']: raise ValueError('fingerprint SHA differs')
    keys = {k for role in fp['roles'].values() for k in role['document_keys']}
    ids = {i for role in fp['roles'].values() for i in role['pair_ids']}
    for p in val: keys.update(document_keys(p)); ids.add(p['pair_id'])
    for p in human_origin + silver + groups['synthetic6000.jsonl']: ensure_safe(p, keys, ids)
    micro, _ = generate(train, limit=1400)
    entries, ledger, cohort_stats = choose_cohort(human_origin, silver, train + micro,
        per_stratum=plan['controlled_per_stratum'], natural_n=plan['natural_MT_pairs'])
    for row, curator in zip(entries, sorted(ledger, key=lambda r: r['annotation_id'])):
        original = next(p for p in train + silver if p['pair_id'] == curator['source_pair_id'])
        ensure_safe(original, keys, ids)
        safe = dict(original, document_text=row['document_text'], model_output=row['model_output'])
        ensure_safe(safe, keys, ids)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    source_lock = {'plan_sha256': sha256(ROOT / PLAN), 'front_manifest_sha256': front['manifest_sha256'],
        'silver_manifest_sha256': silver_approval['auxiliary_manifest_sha256'], 'intended_role': 'new_human_TRAIN_only'}
    packet = export_packets(entries, out / 'human-packets', ROOT / 'docs/annotation/new-gold-v6-guide.md',
                            ROOT / 'tools/templates/new-gold-annotator.html', source_lock)
    write_json(out / 'curator-only-source-lineage.json', {'records': ledger, 'warning': 'not for reviewer package; intended mutation is NOT human gold'})
    filtered, filter_report = filter_synthetic(groups['synthetic6000.jsonl'])
    if len(filtered) != plan['filtered_synthetic_pairs']: raise ValueError('filtered quota differs')
    outputs = {}
    for name, rows in (('filtered800.jsonl', filtered), ('gold-only.jsonl', human_origin)):
        target = out / 'registry' / name; write_jsonl(target, rows)
        outputs[name] = {'sha256': sha256(target), 'bytes': target.stat().st_size, 'pairs': len(rows),
            'spans': sum(len(p['spans']) for p in rows), 'source_counts': dict(Counter(p['source_dataset'] for p in rows))}
    manifest = {'schema': 'v6-next-prepared-registry-v1', 'provenance': provenance(), 'source_lock': source_lock,
        'outputs': outputs, 'gold_only_meaning': 'existing human-origin gold_v3+mfava_train_v3 with C1/C1U/P1 and exact endpoint proposal; NOT new double-human labels',
        'filter': filter_report, 'cohort_sha256': packet['cohort_sha256'], 'all_pass': True, 'held_opened': False}
    write_json(out / 'registry/manifest.json', manifest)
    report = {'schema': 'v6-next-prepare-v1', 'provenance': provenance(), 'plan_sha256': sha256(ROOT / PLAN),
        'source_lock': source_lock, 'registry_manifest_sha256': sha256(out / 'registry/manifest.json'), 'outputs': outputs,
        'filter': filter_report, 'new_human': packet, 'cohort_stats': cohort_stats,
        'new_human_labels_received': 0, 'human_AB_agreement': None, 'protected_files_opened': [],
        'fits_or_model_inference_performed': False, 'model_predictions_in_packets': False,
        'old_review200_relabelled_as_new': False, 'all_pass': True}
    write_json(out / 'v6-next-prepare.json', report)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', default='out/data'); p.add_argument('--front-registry', default='out/front-source')
    p.add_argument('--auxiliary-registry', default='out/auxiliary-source'); p.add_argument('--out', default='out/v6-next-prepare')
    args = p.parse_args(argv); context(); plan = check_plan()
    try: return run(args, plan)
    except Exception as e:
        write_json(Path(args.out) / 'v6-next-failure.json', {'provenance': provenance(), 'phase': 'prepare',
            'all_pass': False, 'error_type': type(e).__name__, 'error': str(e), 'retry_authorized': False})
        raise


if __name__ == '__main__':
    main()
