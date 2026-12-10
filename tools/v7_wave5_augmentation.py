# SPDX-License-Identifier: MIT
"""CI-only frozen RuT5 source-local GOLD paraphrases and a real review packet.

No label/style fit across551, no external API receives a source document, and
no generator is trained on any gold. Own-A selection is enforced by the task
runner after this independent per-parent cache. Human review is NOT automated
or claimed: numeric experiments remain provisional and cannot win the VAL gate.
"""
from pathlib import Path
import re

from spanver import v7_gold_paraphrase as g
from spanver.v7_inputs import digest
from tools import v7_learning as l
from tools.protocol_common import provenance, sha256, write_json

MODEL = 'cointegrated/rut5-base-paraphraser'


def segments(text):
    result = []
    for match in re.finditer(r'[^.!?\n]+(?:[.!?]+|$)', text):
        a, b = match.span()
        while a < b and text[a].isspace(): a += 1
        while b > a and text[b-1].isspace(): b -= 1
        words = len(re.findall(r'\S+', text[a:b]))
        if 5 <= words <= 55: result.append((a, b))
    return result


def source_spec(metadata):
    """Validate Hub METADATA before corpus IO; never execute model-card text."""
    import re
    revision = metadata.get('sha'); license_name = (metadata.get('cardData') or {}).get('license')
    if (metadata.get('id') != MODEL or not isinstance(revision, str) or not re.fullmatch('[0-9a-f]{40}', revision)
            or license_name not in {'mit', 'apache-2.0'}):
        raise ValueError('immutable paraphraser revision and explicit permissive model grant required')
    siblings = {s['rfilename']: s for s in metadata['siblings']}
    weight = 'model.safetensors' if 'model.safetensors' in siblings else 'pytorch_model.bin'
    allowed = {'config.json', 'generation_config.json', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json',
               'spiece.model', weight, 'README.md', 'added_tokens.json'}
    names = sorted(set(siblings) & allowed)
    if not {'config.json', 'README.md', weight} <= set(names) or not set(names) & {'tokenizer.json', 'spiece.model'}:
        raise ValueError('one explicit native T5 tokenizer/config/card/weight snapshot required')
    return {'model_id': MODEL, 'revision': revision, 'license': license_name, 'download_files': names,
            'resolution_scope': 'same-dispatch metadata-only prepare, BEFORE any gold bytes',
            'runtime_grant_or_model_suitability_claimed': False}


def resolve_source():
    import json
    from urllib.request import urlopen
    # The fixed public Hub URL receives NO gold, user text, credentials or data.
    with urlopen('https://huggingface.co/api/models/'+MODEL, timeout=60) as response:
        metadata = json.load(response)
    return source_spec(metadata)


def generate(gold, directory, model_directory, cpu, pinned_source):
    import torch
    from huggingface_hub import HfApi, snapshot_download
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    from tools.v7_engineering_pilot import configure_cpu, offline
    configure_cpu(cpu); directory = Path(directory); directory.mkdir(parents=True)
    info = HfApi().model_info(MODEL, revision=pinned_source['revision'])
    if (pinned_source['model_id'] != MODEL or info.sha != pinned_source['revision']
            or getattr(info.card_data, 'license', None) != pinned_source['license']):
        raise ValueError('same metadata-pinned immutable generator/grant required; never resolve main after opening gold')
    names = pinned_source['download_files']
    snapshot_download(MODEL, revision=info.sha, local_dir=str(model_directory), allow_patterns=names)
    source = {**pinned_source,
              'files': {name: {'sha256': sha256(Path(model_directory)/name), 'bytes': (Path(model_directory)/name).stat().st_size} for name in names}}
    write_json(directory/'paraphraser-source.json', source)
    tokenizer = AutoTokenizer.from_pretrained(model_directory, local_files_only=True, trust_remote_code=False,
        use_fast='spiece.model' not in names, legacy=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_directory, local_files_only=True, trust_remote_code=False,
        use_safetensors='model.safetensors' in names, torch_dtype=torch.float32).cpu().eval()
    cache = {}; attempts = []; children = []
    def paraphrases(before):
        if before not in cache:
            encoded = tokenizer(before, return_tensors='pt', truncation=False)
            if encoded.input_ids.shape[1] > 160: return []  # Resource guard skips a UNIT, never truncates gold/document.
            with offline(), torch.inference_mode():
                result = model.generate(**encoded, do_sample=False, num_beams=8, num_return_sequences=8,
                    max_new_tokens=160, no_repeat_ngram_size=3, early_stopping=True)
            cache[before] = list(dict.fromkeys(tokenizer.batch_decode(result, skip_special_tokens=True)))
        return cache[before]
    for parent in sorted(gold, key=lambda r: digest(['wave5-paraphrase-parent-order', r['pair_id']])):
        accepted = []; identities = set()
        doc_segments = sorted(segments(parent['document_text']), key=lambda x: digest([parent['pair_id'], 'doc', x]))
        answer_segments = [(a, b) for a, b in segments(parent['model_output'])
                           if not any(a <= s['end'] and b > s['start'] for s in parent['spans'])]
        answer_segments.sort(key=lambda x: digest([parent['pair_id'], 'answer', x]))
        answer_options = [[]]
        for a, b in answer_segments[:2]:
            before = parent['model_output'][a:b]
            for after in paraphrases(before):
                if g.acceptable_rewrite(before, after):
                    answer_options.append([{'start': a, 'end': b, 'before': before, 'after': after}])
        tried = 0
        for a, b in doc_segments[:16]:
            before = parent['document_text'][a:b]
            for after in paraphrases(before):
                tried += 1
                if not g.acceptable_rewrite(before, after): continue
                document_edits = [{'start': a, 'end': b, 'before': before, 'after': after}]
                # Prefer actual answer rewrites where exact protected spans permit
                # them, then document-only. Never rewrite/guess a gold substring.
                for answer_edits in answer_options[1:] + answer_options[:1]:
                    try:
                        child = g.descendant(parent, document_edits=document_edits, answer_edits=answer_edits, variant=len(accepted))
                    except ValueError:
                        continue  # Rejected BEFORE admission; reasons/counts are not semantic approval.
                    identity = (child['document_text'], child['model_output'])
                    if identity in identities: continue
                    accepted.append(child); identities.add(identity); break
                if len(accepted) == g.CHILDREN_PER_PARENT: break
            if len(accepted) == g.CHILDREN_PER_PARENT: break
        attempts.append({'parent_pair_id': parent['pair_id'], 'candidates_tried': tried, 'accepted_children': len(accepted)})
        children.extend(accepted)
        write_json(directory/'partial-children.json', children)
        write_json(directory/'generation-progress.json', {'parents_attempted': len(attempts), 'accepted_children': len(children),
            'missing_parents': sum(r['accepted_children'] != g.CHILDREN_PER_PARENT for r in attempts),
            'human_review_completed': False, 'quality_result': None})
        if len(attempts) % 25 == 0: print('gold paraphrase source-local parents', len(attempts), '/', len(gold), flush=True)
    write_json(directory/'parent-admission-ledger.json', attempts)
    audit = g.audit_collection(gold, children)  # Fails if ANY parent lacks its3 distinct substantive variants.
    from tools.data_quality import inspect_strict
    qc = inspect_strict(children)
    if not qc['ok']: raise ValueError('generated descendant geometry/TRAIN QC failed')
    write_json(directory/'children.json', children)
    # Stratified source-local sample: clean, positive, answer-changed/document-only.
    strata = {}
    by_id = {r['pair_id']: r for r in gold}
    for child in children:
        key = (bool(child['spans']), bool(child['augmentation']['answer_edits']))
        strata.setdefault(key, []).append(child)
    packet = []
    for key, values in sorted(strata.items()):
        for child in sorted(values, key=lambda r: digest(['wave5-human-review', r['pair_id']]))[:16]:
            parent = by_id[child['parent_pair_id']]
            packet.append({'parent': parent, 'descendant': child, 'human_decision': None,
                'questions': ['Document facts preserved?', 'Answer meaning and gold error types preserved?',
                              'Every transferred inclusive span exact?', 'Natural gold-style Russian?']})
    write_json(directory/'HUMAN-REVIEW-PENDING.json', {'schema': 'v7-gold-paraphrase-human-review-packet-v1',
        'reviewer': None, 'human_review_completed': False, 'sample': packet,
        'automatic_or_assistant_review_is_NOT_human_review': True})
    report = {'schema': 'v7-wave5-gold-paraphrase-v1', 'provenance': provenance(), 'source': source,
        'audit': audit, 'children_file_sha256': sha256(directory/'children.json'),
        'sample_review_pairs': len(packet), 'answer_rewritten_children': sum(bool(r['augmentation']['answer_edits']) for r in children),
        'document_only_children': sum(not r['augmentation']['answer_edits'] for r in children),
        'source_local_frozen_generation_no_cross_parent_label_or_style_fit': True,
        'gold_generator_updates': 0, 'raw_children_and_review_packet_CI_only': True,
        'human_review_completed': False, 'eligible_for_VAL_or_final_ensemble': False,
        'status': 'provisional_geometry_style_only__human_review_pending', 'VAL_opened': False, 'held_opened': False,
        'all_pass': True, 'PASS_means': 'automatic coordinate/style mechanics ONLY; NOT semantic/human acceptance'}
    write_json(directory/'result.json', report)
    return report
