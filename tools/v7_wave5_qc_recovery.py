# SPDX-License-Identifier: MIT
"""Reuse all8 completed candidate shards, diagnose STRICT QC, fill rejected slots.

Candidates are retained, not repaired/relabelled or pretended to be human gold.
Geometry/type/edit-replay failures remain fatal. Only invalid *generated*
variants and normalized duplicates may be rejected before task training. The
registered option(a) fills those slots to exactly3; quota/TV0 are not relaxed.
"""
from collections import Counter
from copy import deepcopy
import os
import re

from spanver import v7_gold_paraphrase as g
from spanver.v7_inputs import digest
from tools import v7_wave5 as w
from tools import v7_wave5_missing_augmentation as previous
from tools.data_quality import inspect_strict, pair_key
from tools.protocol_common import provenance, sha256, write_json

CACHED_RUN = 48669322585
CACHED_SHA = 'dc16471e9898b6fd94efb2226b82c14d93e24424'


def aggregate_qc(qc):
    """No texts or example identities need to leave private artifacts."""
    return {k: v for k, v in qc.items() if k not in {'examples', 'repeated_pair_ids'}}


def admit_cached(parents, candidates):
    """Prediction/metric-blind. Preserve every admissible candidate byte-for-byte.

    The original audit proves exact replay/coordinates/types/style/quota. The
    original strict TRAIN inspector additionally catches e.g. case/whitespace
    normalized duplicates that the generator's raw-string comparison missed.
    Do not waive that inspector or modify a protected substring to make it pass.
    """
    replayed = previous.retained_by_parent(parents, candidates)
    if any(len(values) != 3 for values in replayed.values()):
        raise ValueError('all3candidate variant slots per original parent must be present before QC admission')
    by_id = {p['pair_id']: p for p in parents}
    accepted = {pid: [] for pid in by_id}; rejected = []; observed = set()
    geometry_errors = {'invalid_text', 'spans_not_list', 'inconsistent_clean', 'span_not_object',
        'non_integer_coordinates', 'out_of_bounds', 'span_text_mismatch', 'unknown_type',
        'overlapping_or_nested_spans', 'pair_id_missing', 'duplicate_pair_id'}
    for child in candidates:
        qc = inspect_strict([child]); errors = set(qc['errors'])
        if errors & geometry_errors:
            raise ValueError('cached geometry/label error is NOT a quota permission; no automatic repair')
        key = pair_key(child); pid = child['parent_pair_id']
        reason = sorted(errors)
        if key in observed: reason.append('duplicate_document_answer')
        if key == pair_key(by_id[pid]): reason.append('normalized_identity_to_original_parent')
        if reason:
            rejected.append({'pair_id': child['pair_id'], 'parent_pair_id': pid,
                'variant': child['augmentation']['variant'], 'codes': sorted(set(reason)),
                'candidate_sha256': digest(child)})
        else:
            accepted[pid].append(deepcopy(child)); observed.add(key)
    flat = [r for p in parents for r in accepted[p['pair_id']]]
    if not inspect_strict(flat)['ok']:
        raise ValueError('strict cached-admission QC failed; no silent weakening')
    return accepted, rejected


def complete_parent(parent, saved, paraphrases, *, reserved):
    """Frozen inference only for QC-rejected slots; never regenerate valid children."""
    accepted = deepcopy(saved); occupied = {r['augmentation']['variant'] for r in accepted}
    own_keys = {pair_key(r) for r in accepted}; original_key = pair_key(parent)
    if len(accepted) == 3: return accepted, 0
    calls = 0; document_options = []; answer_options = []
    def admit(document_edits, answer_edits):
        if len(accepted) == 3: return
        variant = next(i for i in range(3) if i not in occupied)
        try:
            child = g.descendant(parent, document_edits=document_edits, answer_edits=answer_edits, variant=variant)
            key = pair_key(child)
            if key == original_key or key in reserved or key in own_keys or not inspect_strict([child])['ok']: return
        except ValueError:
            return
        accepted.append(child); occupied.add(variant); own_keys.add(key)
    for mode, text in [('document', parent['document_text']), ('answer', parent['model_output'])]:
        intervals = previous.units(text)
        if mode == 'answer':
            intervals = [(a,b) for a,b in intervals if not any(a <= s['end'] and b > s['start'] for s in parent['spans'])]
        # A different, fixed unit order explores new candidates, never task scores.
        intervals.sort(key=lambda span: digest(['wave5-strict-QC-recovery-unit', parent['pair_id'], mode, span]))
        for a,b in intervals:
            before = text[a:b]; calls += 1
            for after in paraphrases(before):
                if not g.acceptable_rewrite(before, after): continue
                edit = {'start': a, 'end': b, 'before': before, 'after': after}
                options = document_options if mode == 'document' else answer_options
                if edit not in options: options.append(edit)
                admit([edit] if mode == 'document' else [], [edit] if mode == 'answer' else [])
                if mode == 'answer':
                    for doc in document_options: admit([doc], [edit])
                for other in options:
                    if other['end'] <= edit['start'] or edit['end'] <= other['start']:
                        edits = sorted([other, edit], key=lambda item: item['start'])
                        admit(edits if mode == 'document' else [], edits if mode == 'answer' else [])
                if len(accepted) == 3: return accepted, calls
    return accepted, calls


def cached_candidates(plan):
    candidates = []; sources = []; preserved = 0; source = None
    archived = w.l.read(w.ROOT/'docs/reports/v7-evidence/learning-wave5-finish/dc16471-generation-shards.json')
    reports = {r['shard']: r for r in archived['completed_shard_reports']}
    for shard_id in range(8):
        path = w.download(f'v7-wave5-paraphrase-shard-{shard_id}', w.OUT/f'cached-shards/{shard_id}', run=CACHED_RUN)
        report = w.l.read(path/'result.json'); own = w.l.read(path/'partial-children.json')
        if (report != reports[shard_id] or report['provenance']['sha'] != CACHED_SHA
                or int(report['provenance']['run_id']) != CACHED_RUN or report['missing_children']
                or not report['all_pass'] or report['completed_cached_parents_regenerated']
                or sha256(path/'partial-children.json') != report['partial_children_sha256']
                or sha256(path/'paraphraser-source.json') != report['generator_source_file_sha256']
                or report['original_partial_children_sha256'] != plan['audit']['augmentation']['partial_file_sha256']
                or len(own) != report['children']
                or any(int(digest(['wave5-paraphrase-shard',r['parent_pair_id']]),16)%8 != shard_id for r in own)):
            raise ValueError('all8exact completed cached candidate shards required; never restart missing26')
        next_source = w.l.read(path/'paraphraser-source.json')
        if source is not None and next_source != source: raise ValueError('one immutable original generator identity required')
        source = next_source; preserved += report['preserved_children']; candidates.extend(own)
        sources.append({'shard': shard_id, 'candidate_file_sha256': report['partial_children_sha256']})
    if preserved != 1627 or len(candidates) != 1653:
        raise ValueError('retain the1627original plus all26already completed new candidates')
    return candidates, source, sources


def frozen_generator(source):
    """No model provisioning for a source parent whose three children pass QC."""
    import torch
    from huggingface_hub import HfApi, snapshot_download
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    from tools.v7_engineering_pilot import offline
    directory = w.OUT/'paraphraser-source'
    info = HfApi().model_info(source['model_id'], revision=source['revision'])
    if (info.sha != source['revision'] or getattr(info.card_data, 'license', None) != source['license']):
        raise ValueError('same immutable original frozen generator and permissive grant required')
    snapshot_download(source['model_id'], revision=source['revision'], local_dir=str(directory), allow_patterns=source['download_files'])
    if any(sha256(directory/name) != spec['sha256'] for name,spec in source['files'].items()):
        raise ValueError('every original frozen generator/tokenizer byte must match')
    tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
        use_fast='spiece.model' not in source['download_files'], legacy=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
        use_safetensors='model.safetensors' in source['download_files'], torch_dtype=torch.float32).cpu().eval()
    cache = {}; counters = {'new_frozen_generator_inference_calls': 0}
    def paraphrases(before):
        if before not in cache:
            encoded = tokenizer(before, return_tensors='pt', truncation=False)
            if encoded.input_ids.shape[1] > 160: return []
            counters['new_frozen_generator_inference_calls'] += 1
            with offline(), torch.inference_mode():
                output = model.generate(**encoded, do_sample=False, num_beams=16, num_return_sequences=16,
                    max_new_tokens=160, no_repeat_ngram_size=3, early_stopping=True)
            cache[before] = list(dict.fromkeys(tokenizer.batch_decode(output, skip_special_tokens=True)))
        return cache[before]
    return paraphrases, counters


def shard(shard_id):
    from tools.v7_engineering_pilot import configure_cpu
    plan = w.plan_source()
    candidates, source, sources = cached_candidates(plan)
    gold, _ = w.l.load_gold(w.OUT/'inputs-gold')
    qc = aggregate_qc(inspect_strict(candidates))
    directory = w.OUT/f'qc-recovery-shards/{shard_id}'; directory.mkdir(parents=True)
    write_json(directory/'all-cached-candidates.json', candidates)
    write_json(directory/'original-candidate-strict-QC.json', qc)
    w.public({'schema': 'v7-wave5-close-cached-candidate-QC-v1', 'provenance': provenance(),
        'cached_run_id': CACHED_RUN, 'shard': shard_id, 'QC': qc,
        'QC_relaxed': False, 'human_review_completed': False, 'task_training_started': False,
        'VAL_opened': False, 'held_opened': False, 'all_pass': qc['ok']}, f'close-cached-candidate-QC-{shard_id}')
    accepted, rejected = admit_cached(gold, candidates)
    write_json(directory/'candidate-rejections.json', rejected)
    own = sorted([r for r in gold if int(digest(['wave5-paraphrase-shard',r['pair_id']]),16)%8 == shard_id],
                 key=lambda r: digest(['wave5-strict-QC-recovery-parent',r['pair_id']]))
    reserved = {pair_key(r) for values in accepted.values() for r in values}
    need = any(len(accepted[r['pair_id']]) < 3 for r in own)
    configure_cpu(plan['recipes']['aug']['CPU'])
    paraphrases, counters = frozen_generator(source) if need else (None, {'new_frozen_generator_inference_calls': 0})
    children = []; ledger = []
    for parent in own:
        saved = accepted[parent['pair_id']]
        filled, calls = complete_parent(parent, saved, paraphrases, reserved=reserved)
        if any(next(r for r in filled if r['pair_id'] == old['pair_id']) != old for old in saved):
            raise ValueError('every strict-QC-valid cached child must remain byte-equivalent')
        children.extend(filled); reserved.update(pair_key(r) for r in filled)
        ledger.append({'parent_pair_id': parent['pair_id'], 'strict_QC_valid_cached_children': len(saved),
            'accepted_children': len(filled), 'rewrite_requests': calls})
        write_json(directory/'children.json', children); write_json(directory/'ledger.json', ledger)
    write_json(directory/'paraphraser-source.json', source)
    report = {'schema': 'v7-wave5-strict-QC-recovery-shard-v1', 'provenance': provenance(), 'shard': shard_id,
        'cached_run_id': CACHED_RUN, 'all1653cached_candidates_retained': True, 'cached_sources': sources,
        'original_candidate_QC': qc, 'original_candidate_rejection_codes': dict(Counter(code for row in rejected for code in row['codes'])),
        'global_rejected_candidate_count': len(rejected), 'own_parents': len(own),
        'own_valid_cached_children_preserved': sum(row['strict_QC_valid_cached_children'] for row in ledger),
        'own_children': len(children), 'missing_children': 3*len(own)-len(children),
        'new_accepted_replacements_for_rejected_variants': sum(row['accepted_children']-row['strict_QC_valid_cached_children'] for row in ledger),
        **counters, 'generator_training_updates': 0, 'completed_task_training_repeated': 0,
        'geometry_or_labels_repaired': False, 'quota_relaxed': False, 'strict_QC_relaxed': False,
        'children_file_sha256': sha256(directory/'children.json'), 'source_file_sha256': sha256(directory/'paraphraser-source.json'),
        'human_review_completed': False, 'VAL_opened': False, 'held_opened': False,
        'all_pass': len(children) == 3*len(own) and inspect_strict(children)['ok']}
    write_json(directory/'result.json', report); w.public(report, f'close-augmentation-QC-shard-{shard_id}')
    if not report['all_pass']: raise ValueError('strict candidate QC/quota recovery incomplete; task fit remains blocked')


def merge():
    plan = w.plan_source(); gold, _ = w.l.load_gold(w.OUT/'inputs-gold')
    children = []; source = None; reports = []
    for shard_id in range(8):
        path = w.download(f'v7-wave5-QC-recovery-shard-{shard_id}', w.OUT/f'qc-shards/{shard_id}')
        report = w.l.read(path/'result.json')
        if (not report['all_pass'] or report['missing_children'] or report['shard'] != shard_id
                or report['provenance']['sha'] != os.environ['GITHUB_SHA']
                or report['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']
                or sha256(path/'children.json') != report['children_file_sha256']
                or sha256(path/'paraphraser-source.json') != report['source_file_sha256']
                or report['strict_QC_relaxed'] or report['quota_relaxed'] or report['geometry_or_labels_repaired']):
            raise ValueError('exact successful current-source strict-QC recovery shards required')
        own = w.l.read(path/'children.json')
        if len(own) != report['own_children'] or any(int(digest(['wave5-paraphrase-shard',r['parent_pair_id']]),16)%8 != shard_id for r in own):
            raise ValueError('exact deterministic source-parent partition required')
        own_source = w.l.read(path/'paraphraser-source.json')
        if source is not None and own_source != source: raise ValueError('same frozen generator for every child')
        source = own_source; children.extend(own); reports.append(report)
    directory = w.OUT/'augmentation'; directory.mkdir(parents=True)
    qc = inspect_strict(children)
    write_json(directory/'strict-QC-before-global-dedup.json', qc)
    global_replacements = 0
    if not qc['ok'] and set(qc['errors']) == {'duplicate_document_answer'}:
        # Independent new shard variants can collide with EACH OTHER. Preserve
        # their packets and all valid outputs, then fill only those rejected
        # slots with one GLOBAL normalized-identity ledger, in this same job.
        write_json(directory/'all-shard-output-candidates.json', children)
        accepted, rejected = admit_cached(gold, children)
        write_json(directory/'cross-shard-duplicate-rejections.json', rejected)
        from tools.v7_engineering_pilot import configure_cpu
        configure_cpu(plan['recipes']['aug']['CPU'])
        paraphrases, _ = frozen_generator(source)
        reserved = {pair_key(r) for values in accepted.values() for r in values}
        children = []
        for parent in sorted(gold,key=lambda r:digest(['wave5-global-QC-only-recovery',r['pair_id']])):
            saved = accepted[parent['pair_id']]
            filled, _ = complete_parent(parent, saved, paraphrases, reserved=reserved)
            if len(filled) != 3: raise ValueError('global strict-QC recovery could not fill a rejected slot; no task training')
            global_replacements += len(filled)-len(saved)
            children.extend(filled); reserved.update(pair_key(r) for r in filled)
            write_json(directory/'global-QC-recovery-progress.json', children)
        qc = inspect_strict(children)
    write_json(directory/'strict-QC.json', qc)
    summary = {'schema': 'v7-wave5-strict-merged-augmentation-QC-v1', 'provenance': provenance(),
        'QC': aggregate_qc(qc), 'candidate_cache_reused_from_run': CACHED_RUN,
        'cross_shard_duplicate_variant_slots_replaced': global_replacements,
        'all8completed_candidate_shards_reused': True, 'original_candidate_QC': reports[0]['original_candidate_QC'],
        'original_candidate_rejection_codes': reports[0]['original_candidate_rejection_codes'],
        'human_review_completed': False, 'strict_QC_relaxed': False, 'VAL_opened': False, 'held_opened': False,
        'all_pass': qc['ok']}
    write_json(directory/'strict-QC-summary.json', summary); w.public(summary, 'close-augmentation-merged-QC')
    if not qc['ok']: raise ValueError('same unchanged strict coordinate/TRAIN QC required after recovery')
    audit = g.audit_collection(gold, children)  # Exactly3 per parent and raw histogram TV0.
    by_id = {r['pair_id']: r for r in gold}; strata = {}
    for child in children: strata.setdefault((bool(child['spans']),bool(child['augmentation']['answer_edits'])),[]).append(child)
    packet = [{'parent': by_id[c['parent_pair_id']], 'descendant': c, 'human_decision': None,
        'questions': ['Document facts preserved?', 'Answer meaning and gold error types preserved?',
                      'Every transferred inclusive span exact?', 'Natural gold-style Russian?']}
        for _,values in sorted(strata.items()) for c in sorted(values,key=lambda r:digest(['wave5-human-review',r['pair_id']]))[:16]]
    write_json(directory/'HUMAN-REVIEW-PENDING.json', {'schema': 'v7-gold-paraphrase-human-review-packet-v1',
        'reviewer': None, 'human_review_completed': False, 'automatic_or_assistant_review_is_NOT_human_review': True, 'sample': packet})
    write_json(directory/'children.json', children); write_json(directory/'paraphraser-source.json', source)
    report = {'schema': 'v7-wave5-gold-paraphrase-v1', 'provenance': provenance(), 'audit': audit, 'source': source,
        'children_file_sha256': sha256(directory/'children.json'), 'cached_candidate_shards_source_run': CACHED_RUN,
        'all1653original_candidates_retained_in_private_shard_packets': True,
        'strict_QC_valid_cached_children_preserved': sum(r['own_valid_cached_children_preserved'] for r in reports),
        'QC_rejected_variants_replaced_before_training': sum(r['new_accepted_replacements_for_rejected_variants'] for r in reports)+global_replacements,
        'cross_shard_duplicate_variant_slots_replaced': global_replacements,
        'original_candidate_QC': reports[0]['original_candidate_QC'],
        'original_candidate_rejection_codes': reports[0]['original_candidate_rejection_codes'],
        'merged_strict_QC': aggregate_qc(qc), 'quota_relaxed': False, 'strict_QC_relaxed': False,
        'generator_updates': 0, 'new_human_gold_labels': 0, 'human_review_completed': False,
        'sample_review_pairs': len(packet), 'raw_children_and_review_packet_CI_only': True,
        'eligible_for_VAL_or_final_ensemble': 'experimental_only_with_explicit_HUMAN_REVIEW_NOT_PERFORMED_warning',
        'status': 'EXPERIMENTAL__HUMAN_REVIEW_NOT_PERFORMED', 'VAL_opened': False, 'held_opened': False,
        'all_pass': True, 'PASS_means': 'unchanged strict automatic QC, exact3per551parents and TV0; NOT human semantic review'}
    write_json(directory/'result.json', report); w.public(report, 'close-augmentation-complete')
