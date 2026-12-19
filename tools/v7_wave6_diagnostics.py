# SPDX-License-Identifier: MIT
"""Excluded FULL5 gold-consistency views. No human agreement or relabeling claim."""
from copy import deepcopy
import gc
import os
import re

from tools import v7_next_common_wave as c, v7_legal_prepare as a
from tools.protocol_common import provenance, sha256, write_json
from spanver import v7_annotation_diagnostics as diag
from spanver.v7_inputs import digest, nested_graph


def lexical_scores(rows, parent):
    from spanver import fresh_ranker, lexical_v6
    from spanver.claims import candidate_spans
    from spanver.exact_forests import compile_forest
    model = a.read(parent / 'lexical/model.json'); idf = a.read(parent / 'lexical/idf.json')
    proof = a.read(parent / 'base-result.json')['summary']['lexical']
    if sha256(parent / 'lexical/model.json') != proof['new_model_sha256'] or sha256(parent / 'lexical/idf.json') != proof['new_idf_sha256']:
        raise ValueError('actual original own-A lexical/IDF model bytes required, no fresh fit')
    predict = compile_forest(model); result = {}
    for row in rows:
        answer, document = row['model_output'], row['document_text']
        base, extra = fresh_ranker.Context(answer, document), lexical_v6.Context(answer, document, idf)
        coords, risks = [], []
        for start, end, fragment in candidate_spans(answer):
            coords.append([start, end]); risks.append(predict(list(base.vector(fragment, start, end)[0]) + extra.vector(fragment, start, end)))
        result[row['pair_id']] = {'coordinates': coords, 'probabilities': risks}
    return result


def generator(source, directory):
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    from tools.v7_engineering_pilot import offline
    snapshot_download(source['model_id'], revision=source['revision'], local_dir=str(directory), allow_patterns=source['download_files'])
    for name, spec in source['files'].items():
        if sha256(directory / name) != spec['sha256']: raise ValueError('same original immutable paraphraser/tokenizer bytes required')
    tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
        use_fast='spiece.model' not in source['download_files'], legacy=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
        use_safetensors='model.safetensors' in source['download_files'], torch_dtype=torch.float32).cpu().eval()
    def rewrite(text):
        inputs = tokenizer(text, return_tensors='pt', truncation=False)
        if inputs.input_ids.shape[1] > 160: return []
        with offline(), torch.inference_mode():
            output = model.generate(**inputs, do_sample=False, num_beams=diag.CONFIG['paraphrase_beams'],
                num_return_sequences=diag.CONFIG['paraphrase_beams'], max_new_tokens=diag.CONFIG['paraphrase_max_new_tokens'],
                no_repeat_ngram_size=3, early_stopping=True)
        return list(dict.fromkeys(tokenizer.batch_decode(output, skip_special_tokens=True)))
    return rewrite


def document_variant(row, rewrite):
    from tools.v7_wave5_augmentation import segments
    from spanver.v7_gold_paraphrase import acceptable_rewrite
    original = row['document_text']
    units = sorted(segments(original), key=lambda bounds: digest(['wave6-diagnostic-document-unit', row['pair_id'], bounds]))
    for start, end in units[:diag.CONFIG['paraphrase_units_attempted_per_pair']]:
        before = original[start:end]
        for after in rewrite(before):
            if acceptable_rewrite(before, after):
                result = deepcopy(row); result['document_text'] = original[:start] + after + original[end:]
                return result, {'changed': True, 'start': start, 'end_exclusive': end, 'before': before, 'after': after,
                    'gold_spans_used_for_unit_selection': False, 'semantic_validity_human_reviewed': False}
    return deepcopy(row), {'changed': False, 'gold_spans_used_for_unit_selection': False, 'semantic_validity_human_reviewed': False}


def diagnose(plan, outer):
    import torch
    from safetensors.torch import load_file
    from tools import v7_learning as l, v7_wave5 as w, v7_wave3 as v3
    from tools.v7_engineering_pilot import configure_cpu, offline
    from spanver import v7_candidate_stacking as native
    if plan['annotation_diagnostic'] != diag.CONFIG: raise ValueError('fixed non-training diagnostic required')
    configure_cpu(plan['recipe']['CPU'])
    generated = c.external(plan, 'paraphrases', c.OUT / 'completed-paraphrase-source')
    source = a.read(generated / 'paraphraser-source.json')
    if source['license'] not in {'mit', 'apache-2.0'}: raise ValueError('same original permissive frozen generator source required')
    # Provision/check the fixed generator BEFORE any diagnostic gold input.
    rewrite = generator(source, c.OUT / 'diagnostic-paraphraser')
    gold, _ = l.load_gold(c.OUT / 'inputs-gold'); chain = nested_graph(gold)['chains'][outer]
    by_id = {r['pair_id']: r for r in gold}; rows = [by_id[i] for i in chain['outer_target_ids']]
    variants, edits = [], {}
    for row in rows:
        variant, edit = document_variant(row, rewrite); variants.append(variant); edits[row['pair_id']] = edit
        if variant['model_output'] != row['model_output'] or variant['spans'] != row['spans']:
            raise ValueError('diagnostic may not alter an answer or gold annotation')
    del rewrite; gc.collect()
    parent = c.external(plan, f'small/{outer}/refit-A', c.OUT / 'small-refit-source')
    packet = a.read(parent / 'base-result.json'); record = packet['record']
    if (record['node'] != chain['refit_A'] or sha256(parent / 'fit/fit.json') != packet['summary']['fit_file_sha256']
            or sha256(parent / 'base-emissions-and-membership.json') != packet['summary']['emissions_sha256']):
        raise ValueError('same excluded own-A refit weights/record required, never retrain')
    model, tokenizer, _ = w.provision('small')
    state = load_file(str(parent / 'refit-model.safetensors'), device='cpu')
    if l.tensor_sha(state) != packet['summary']['final_model_sha256']: raise ValueError('saved completed refit model state differs')
    model.load_state_dict(state, strict=True); del state
    encoded = l.Encoded(variants, tokenizer, c.OUT / 'diagnostic-encoded')
    with offline(), torch.inference_mode(): scores = l.infer(model, encoded, variants)
    lexical = lexical_scores(variants, parent)
    head_path = c.external(plan, f'stronger/{outer}', c.OUT / 'frozen-stronger-head')
    budget = c.external(plan, f'control/{outer}', c.OUT / 'frozen-budget40-policy')
    head = a.read(head_path / 'stronger-native-head.json')
    if a.read(head_path / 'executed-DAG.json') != chain or head['parameters'] != v3.STRONGER:
        raise ValueError('exact original own-A stronger head required')
    original_parameters = native.PARAMETERS
    try:
        native.PARAMETERS = v3.STRONGER
        emissions = native.apply_meta(variants, scores, lexical, head)
    finally: native.PARAMETERS = original_parameters
    arm = 'stack_native_stronger_inner_OOF__no_unit_merge__fpr_budget'
    policy = a.read(budget / 'C-selected-policies.json')[arm]
    original = a.read(budget / 'T-predictions.json')[arm]
    predicted = {r['pair_id']: native.decode_policy(r['model_output'], emissions[r['pair_id']], policy) for r in variants}
    if set(original) != set(predicted) or set(original) != set(chain['outer_target_ids']): raise ValueError('unaltered whole own-T diagnostic coverage required')
    directory = c.OUT / 'diagnostics'
    write_json(directory / 'original-gold-rows.json', rows); write_json(directory / 'paraphrased-document-rows.json', variants)
    write_json(directory / 'document-rewrite-audit.json', edits); write_json(directory / 'encoder-emissions.json', scores)
    write_json(directory / 'native-emissions.json', emissions); write_json(directory / 'original-frozen-model-predictions.json', original)
    write_json(directory / 'paraphrase-model-predictions.json', predicted)
    write_json(directory / 'rule-predictions.json', {r['pair_id']: diag.rule_predictions(r) for r in rows})
    # Private navigation sheet for an actual future blind human study. It is not
    # a completed human review and is never used by the training branches.
    write_json(directory / 'blind-human-review-inputs.json', [{k: r[k] for k in ('pair_id', 'document_text', 'model_output')} for r in rows])
    write_json(directory / 'human-review-key-NOT-COMPLETED.json', {'original_gold': {r['pair_id']: r['spans'] for r in rows}, 'reviews_received': 0})
    aggregate = diag.summary(rows, original, predicted, changed={pid: e['changed'] for pid, e in edits.items()})
    report = {'schema': 'v7-wave6-annotation-consistency-fold-v1', 'provenance': provenance(), 'outer_fold': outer,
        'recipe_sha256': digest(diag.CONFIG), 'OOF_pairs': len(rows), 'OOF_spans': sum(len(r['spans']) for r in rows),
        'diagnostic': aggregate, 'independent_human_annotators': 0, 'new_encoder_lexical_IDF_or_meta_fits': 0,
        'source_model_sha256': packet['summary']['final_model_sha256'], 'C_policy_sha256': digest(policy),
        'generator_source_sha256': sha256(generated / 'paraphraser-source.json'),
        'paraphrase_semantic_validity_human_reviewed': False, 'gold_relabeling': False,
        'training_or_decoder_selection_gate': False, 'VAL_opened': False, 'held_opened': False,
        'raw_evidence_files': {f.name: {'sha256': sha256(f), 'bytes': f.stat().st_size} for f in directory.iterdir() if f.is_file()},
        'all_pass': True, 'PASS_means': 'complete automated views, NOT human agreement, annotation correctness or a measured ceiling'}
    write_json(directory / 'result.json', report); c.seal(plan, directory, f'v7-common-diagnostics-{outer}')
    c.publish(report, f'wave6-annotation-consistency-{outer}')
