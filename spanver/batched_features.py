"""Bounded same-length batching of ALL original joint encoder inputs.

No padding, token/window/retrieval truncation, cross-request cache or changed
five-channel arithmetic. CI must prove byte equality against the unbatched
original encoder before a marked runtime variant can be adopted.
"""
import math
from . import model_features as reference

WINDOW_BLOCK = 8
BATCH = 8
CACHE_LIMIT = 256


def neural_value(torch, attentions, hidden, document_length, answer_length):
    doc_start, doc_stop = 1, 1+document_length
    answer_start, answer_stop = doc_stop+1, doc_stop+1+answer_length
    matrix = torch.stack([layer[0].mean(dim=0) for layer in attentions[-reference.ATTENTION_LAYERS:]]).mean(dim=0)
    doc_matrix = matrix[answer_start:answer_stop, doc_start:doc_stop]
    share = doc_matrix.sum(dim=1).clamp(0., 1.)
    distribution = doc_matrix/doc_matrix.sum(dim=1, keepdim=True).clamp_min(1e-12)
    entropy = -(distribution*distribution.clamp_min(1e-12).log()).sum(dim=1)
    entropy = (entropy/math.log(document_length)).clamp(0., 1.) if document_length > 1 else torch.zeros_like(share)
    cosine = torch.nn.functional.cosine_similarity(hidden[answer_start:answer_stop],
        hidden[doc_start:doc_stop].mean(dim=0).unsqueeze(0), dim=1).clamp(-1., 1.)
    values = list(zip(share.tolist(), entropy.tolist(), cosine.tolist()))
    return sum(row[2] for row in values)/len(values), values


def answer_token_features(bundle, answer, document):
    from .fast_features import lexical_token_channels
    if getattr(bundle.get('model'), 'training', False):
        raise reference.ModelUnavailable('exact batch inference requires the frozen eval encoder')
    tokenizer = bundle['tokenizer']; torch = bundle['torch']
    encoded = tokenizer(answer, add_special_tokens=False, return_offsets_mapping=True, truncation=False)
    ids, offsets = encoded['input_ids'], encoded['offset_mapping']
    if not ids: return []
    pieces, stems = reference.index_chunks(document)
    lexical = lexical_token_channels(answer, document, offsets)
    document_cache, content_cache, retrieval_cache, neural_cache = {}, {}, {}, {}
    rows = []
    for block in range(0, len(ids), reference.FRAGMENT_TOKENS*WINDOW_BLOCK):
        windows = []; pending = {}
        for begin in range(block, min(len(ids), block+reference.FRAGMENT_TOKENS*WINDOW_BLOCK), reference.FRAGMENT_TOKENS):
            end = min(len(ids), begin+reference.FRAGMENT_TOKENS)
            fragment = answer[offsets[begin][0]:offsets[end-1][1]]
            retrieved = retrieval_cache.get(fragment)
            if retrieved is None:
                retrieved = reference.retrieve(fragment, pieces, stems)
                if len(retrieval_cache) < CACHE_LIMIT and len(fragment) <= 4096: retrieval_cache[fragment] = retrieved
            keys = []
            for index in retrieved:
                doc_ids = document_cache.get(index)
                if doc_ids is None:
                    piece = pieces[index]; doc_ids = content_cache.get(piece)
                    if doc_ids is None:
                        doc_ids = tokenizer(piece, add_special_tokens=False, truncation=True,
                                            max_length=reference.SEGMENT_TOKENS)['input_ids']
                        if len(content_cache) < CACHE_LIMIT and len(piece) <= 4096: content_cache[piece] = doc_ids
                    if len(document_cache) < CACHE_LIMIT: document_cache[index] = doc_ids
                if not doc_ids: continue
                sequence = (tokenizer.cls_token_id, *doc_ids, tokenizer.sep_token_id, *ids[begin:end], tokenizer.sep_token_id)
                key = len(doc_ids), sequence
                keys.append(key)
                if key not in neural_cache: pending.setdefault(key, None)
            windows.append((begin, end, keys))
        groups = {}
        for key in pending: groups.setdefault(len(key[1]), []).append(key)
        for group in groups.values():
            for begin in range(0, len(group), BATCH):
                keys = group[begin:begin+BATCH]
                output = bundle['forward_batch']([key[1] for key in keys])
                if len(output) != len(keys): raise reference.ModelUnavailable('batch forward lost an original joint input')
                for key, (attentions, hidden) in zip(keys, output):
                    document_length, sequence = key
                    value = neural_value(torch, attentions, hidden, document_length, len(sequence)-document_length-3)
                    pending[key] = value
        for begin, end, keys in windows:
            best = None
            for key in keys:  # original retrieval order, including exact quality ties
                value = neural_cache[key] if key in neural_cache else pending[key]
                if best is None or value[0] > best[0]: best = value
            neural = best[1] if best else [(0., 0., 0.)]*(end-begin)
            for index, channels in zip(range(begin, end), neural):
                start, stop = offsets[index]
                if stop <= start: raise reference.ModelUnavailable('answer tokenizer returned a zero-width token')
                rows.append({'start': start, 'end': stop-1,
                             'values': [round(float(value), 6) for value in (*channels, *lexical[index])]})
        for key, value in pending.items():
            if len(neural_cache) < CACHE_LIMIT: neural_cache[key] = value
    if len(rows) != len(ids): raise reference.ModelUnavailable('not all answer tokens received five channels')
    return rows
