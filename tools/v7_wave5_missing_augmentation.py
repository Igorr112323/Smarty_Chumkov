# SPDX-License-Identifier: MIT
"""Fill only missing paraphrases, retaining every previously saved descendant.

Frozen RuT5 inference is not task training. Exact edit replay, protected gold,
source-local style and literal checks are NOT relaxed. No human review claimed.
"""
from copy import deepcopy
import os
import re

from spanver import v7_gold_paraphrase as g
from spanver.v7_inputs import digest
from tools import v7_wave5 as w, v7_wave5_augmentation as original
from tools.protocol_common import provenance, sha256, write_json


def retained_by_parent(gold, children):
    by_id = {r['pair_id']: r for r in gold}; result = {pid: [] for pid in by_id}; ids = set()
    for child in children:
        pid = child['parent_pair_id']; aug = child['augmentation']
        if pid not in by_id or child['pair_id'] in ids: raise ValueError('unique known source-local cached child required')
        expected = g.descendant(by_id[pid], document_edits=aug['document_edits'], answer_edits=aug['answer_edits'], variant=aug['variant'])
        if expected != child: raise ValueError('cached child edit replay differs; never silently repair or replace it')
        result[pid].append(deepcopy(child)); ids.add(child['pair_id'])
    if any(len(rows) > 3 or len({r['augmentation']['variant'] for r in rows}) != len(rows) for rows in result.values()):
        raise ValueError('at most3 exact cached variants per original parent')
    return result


def units(text):
    """Source substrings, not padded/truncated GOLD or invented surrogate data."""
    candidates = set(original.segments(text)); words = list(re.finditer(r'\S+', text))
    for width in (8, 16, 28):
        for start in range(0, len(words), max(4, width//2)):
            own = words[start:start+width]
            if len(own) >= 5: candidates.add((own[0].start(), own[-1].end()))
    return sorted(candidates, key=lambda span: digest(['wave5-missing-source-unit', span]))[:64]


def complete_parent(parent, saved, paraphrases):
    """Pure admission loop; completed cached parents never invoke the model."""
    accepted = deepcopy(saved)
    identities = {(r['document_text'], r['model_output']) for r in accepted}
    occupied = {r['augmentation']['variant'] for r in accepted}
    calls = 0; document_options = []; answer_options = []
    def admit(doc, ans):
        if len(accepted) == 3: return
        variant = next(i for i in range(3) if i not in occupied)
        try: child = g.descendant(parent, document_edits=doc, answer_edits=ans, variant=variant)
        except ValueError: return
        key = (child['document_text'], child['model_output'])
        if key in identities: return
        accepted.append(child); identities.add(key); occupied.add(variant)
    if len(accepted) == 3: return accepted, calls
    for mode, text in [('document', parent['document_text']), ('answer', parent['model_output'])]:
        intervals = units(text)
        if mode == 'answer': intervals = [(a,b) for a,b in intervals if not any(a <= s['end'] and b > s['start'] for s in parent['spans'])]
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
                # Distinct combinations of genuine source-local model rewrites;
                # never fill a quota with punctuation/whitespace/identity copies.
                for other in options:
                    if other['end'] <= edit['start'] or edit['end'] <= other['start']:
                        edits = sorted([other, edit], key=lambda e: e['start'])
                        admit(edits if mode == 'document' else [], edits if mode == 'answer' else [])
                if len(accepted) == 3: return accepted, calls
    return accepted, calls


def shard(shard_id):
    import torch
    from huggingface_hub import HfApi, snapshot_download
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    from tools.v7_engineering_pilot import configure_cpu, offline
    plan = w.plan_source()
    path = w.download('v7-wave5-gold-paraphrases', w.OUT/'original-augmentation', run=48482146980)
    if (sha256(path/'partial-children.json') != plan['audit']['augmentation']['partial_file_sha256']
            or sha256(path/'paraphraser-source.json') != plan['audit']['augmentation']['generator_source_file_sha256']):
        raise ValueError('same audited cached descendants and immutable generator source required')
    pinned = w.l.read(path/'paraphraser-source.json')
    if (pinned['revision'] != plan['paraphraser_source']['revision'] or pinned['license'] != 'mit'
            or pinned['model_id'] != plan['paraphraser_source']['model_id']):
        raise ValueError('same already frozen immutable RuT5 source required')
    gold, _ = w.l.load_gold(w.OUT/'inputs-gold')
    saved = w.l.read(path/'partial-children.json'); retained = retained_by_parent(gold, saved)
    own = sorted([r for r in gold if int(digest(['wave5-paraphrase-shard', r['pair_id']]), 16)%8 == shard_id],
                 key=lambda r: digest(['wave5-missing-parent-order', r['pair_id']]))
    directory = w.OUT/f'augmentation-shards/{shard_id}'; directory.mkdir(parents=True)
    write_json(directory/'paraphraser-source.json', pinned)
    configure_cpu(plan['recipes']['aug']['CPU'])
    model = tokenizer = None
    if any(len(retained[r['pair_id']]) != 3 for r in own):
        source = w.OUT/'paraphraser-source'
        info = HfApi().model_info(pinned['model_id'], revision=pinned['revision'])
        if info.sha != pinned['revision'] or getattr(info.card_data, 'license', None) != pinned['license']:
            raise ValueError('unchanged permissive generator identity required')
        snapshot_download(pinned['model_id'], revision=pinned['revision'], local_dir=str(source), allow_patterns=pinned['download_files'])
        if any(sha256(source/name) != spec['sha256'] for name,spec in pinned['files'].items()):
            raise ValueError('exact same original generator/tokenizer bytes required')
        tokenizer = AutoTokenizer.from_pretrained(source, local_files_only=True, trust_remote_code=False,
            use_fast='spiece.model' not in pinned['download_files'], legacy=True)
        model = AutoModelForSeq2SeqLM.from_pretrained(source, local_files_only=True, trust_remote_code=False,
            use_safetensors='model.safetensors' in pinned['download_files'], torch_dtype=torch.float32).cpu().eval()
    cache = {}; actual_generation_calls = 0
    def paraphrases(before):
        nonlocal actual_generation_calls
        if model is None: raise ValueError('completed parent must never invoke generation')
        if before not in cache:
            encoded = tokenizer(before, return_tensors='pt', truncation=False)
            if encoded.input_ids.shape[1] > 160: return []
            actual_generation_calls += 1
            with offline(), torch.inference_mode():
                outputs = model.generate(**encoded, do_sample=False, num_beams=16, num_return_sequences=16,
                    max_new_tokens=160, no_repeat_ngram_size=3, early_stopping=True)
            cache[before] = list(dict.fromkeys(tokenizer.batch_decode(outputs, skip_special_tokens=True)))
        return cache[before]
    children = []; ledger = []
    for parent in own:
        old = retained[parent['pair_id']]; filled, calls = complete_parent(parent, old, paraphrases)
        old_index = {r['pair_id']: r for r in old}; new_index = {r['pair_id']: r for r in filled}
        if any(new_index[pid] != row for pid,row in old_index.items()): raise ValueError('a cached descendant was changed')
        children.extend(filled); ledger.append({'parent_pair_id': parent['pair_id'], 'previous_children': len(old),
            'children': len(filled), 'unit_rewrite_requests': calls})
        write_json(directory/'partial-children.json', children); write_json(directory/'ledger.json', ledger)
    report = {'schema': 'v7-wave5-missing-paraphrase-shard-v1', 'provenance': provenance(), 'shard': shard_id,
        'parents': len(own), 'preserved_children': sum(x['previous_children'] for x in ledger),
        'children': len(children), 'missing_children': 3*len(own)-len(children),
        'new_generator_inference_calls': actual_generation_calls,
        'completed_cached_parents_regenerated': 0, 'generator_updates': 0, 'human_review_completed': False,
        'original_partial_children_sha256': plan['audit']['augmentation']['partial_file_sha256'],
        'generator_source_file_sha256': sha256(directory/'paraphraser-source.json'),
        'partial_children_sha256': sha256(directory/'partial-children.json'),
        'all_pass': len(children) == 3*len(own), 'PASS_means': 'quota and edit mechanics only, NOT human semantic approval',
        'VAL_opened': False, 'held_opened': False}
    write_json(directory/'result.json', report); w.public(report, 'finish-augmentation-shard-'+str(shard_id))
    if report['missing_children']:
        raise ValueError('source-local generation still short of3children for every source parent; training blocked')


def merge():
    plan = w.plan_source()
    gold, _ = w.l.load_gold(w.OUT/'inputs-gold'); children = []; source = None; preserved = 0
    for shard_id in range(8):
        path = w.download(f'v7-wave5-paraphrase-shard-{shard_id}', w.OUT/f'shards/{shard_id}')
        report = w.l.read(path/'result.json')
        if (report['missing_children'] or not report['all_pass'] or report['shard'] != shard_id
                or report['provenance']['sha'] != os.environ['GITHUB_SHA']
                or report['provenance']['run_id'] != os.environ['GITHUB_RUN_ID']
                or report['original_partial_children_sha256'] != plan['audit']['augmentation']['partial_file_sha256']
                or report['generator_source_file_sha256'] != plan['audit']['augmentation']['generator_source_file_sha256']
                or sha256(path/'paraphraser-source.json') != report['generator_source_file_sha256']
                or sha256(path/'partial-children.json') != report['partial_children_sha256']):
            raise ValueError('augmentation still incomplete or different source; no shrinking corpus or fake quality result')
        own = w.l.read(path/'partial-children.json')
        if (len(own) != report['children'] or any(int(digest(['wave5-paraphrase-shard', r['parent_pair_id']]),16)%8 != shard_id for r in own)):
            raise ValueError('same deterministic source parent partition required')
        children.extend(own); preserved += report['preserved_children']
        source = w.l.read(path/'paraphraser-source.json')
    if preserved != plan['audit']['augmentation']['saved_children']:
        raise ValueError('every original saved descendant must be retained byte-equivalently')
    audit = g.audit_collection(gold, children)
    from tools.data_quality import inspect_strict
    if not inspect_strict(children)['ok']: raise ValueError('same strict coordinate/TRAIN QC required')
    directory = w.OUT/'augmentation'; directory.mkdir(parents=True)
    write_json(directory/'children.json', children)
    write_json(directory/'paraphraser-source.json', source)
    by_id = {r['pair_id']: r for r in gold}; strata = {}
    for child in children: strata.setdefault((bool(child['spans']), bool(child['augmentation']['answer_edits'])), []).append(child)
    sample = [{'parent': by_id[c['parent_pair_id']], 'descendant': c, 'human_decision': None,
        'questions': ['Document facts preserved?', 'Answer meaning and gold error types preserved?',
                      'Every transferred inclusive span exact?', 'Natural gold-style Russian?']}
              for _, values in sorted(strata.items()) for c in sorted(values, key=lambda r: digest(['wave5-human-review',r['pair_id']]))[:16]]
    write_json(directory/'HUMAN-REVIEW-PENDING.json', {'schema': 'v7-gold-paraphrase-human-review-packet-v1',
        'reviewer': None, 'human_review_completed': False,
        'automatic_or_assistant_review_is_NOT_human_review': True, 'sample': sample})
    report = {'schema': 'v7-wave5-gold-paraphrase-v1', 'provenance': provenance(), 'audit': audit, 'source': source,
        'original_cached_children_preserved': preserved, 'original_cached_children_replaced': 0,
        'children_file_sha256': sha256(directory/'children.json'), 'human_review_completed': False,
        'sample_review_pairs': len(sample), 'new_human_gold_labels': 0, 'raw_children_and_review_packet_CI_only': True,
        'eligible_for_VAL_or_final_ensemble': False, 'status': 'PROVISIONAL__HUMAN_REVIEW_PENDING',
        'generator_updates': 0, 'VAL_opened': False, 'held_opened': False, 'all_pass': True,
        'PASS_means': 'automatic quota/coordinate/style checks only, NOT semantic or human approval'}
    write_json(directory/'result.json', report); w.public(report, 'finish-augmentation-complete')


def run(shard_id=None):
    return merge() if shard_id is None else shard(shard_id)
