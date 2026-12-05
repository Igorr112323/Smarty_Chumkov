"""Exact, per-request accelerators for the frozen token-five-v2 extractor.

model_features.answer_token_features and ensemble.feature_table remain the
source-bound reference used by existing CI feature artifacts. This runtime
path must match their FULL rows/vectors exactly in CI before delivery. No
changed windows, retrieval, neural math, feature meaning or token coverage.
"""
import math
import re

from . import model_features as reference
from .module import TOKEN_RE, UNCERTAINTY_WORDS, normalize, tokens
from .token_ranges import IntervalPresence, TokenRanges

CUE = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(cue) for cue in UNCERTAINTY_WORDS) + r')(?!\w)', re.I)
CACHE_LIMIT = 256


def lexical_token_channels(answer, document, offsets):
    document_words = set(tokens(document))
    supported = IntervalPresence((m.start(), m.end()) for m in TOKEN_RE.finditer(answer)
                                 if normalize(m.group()) in document_words)
    cues = IntervalPresence((m.start(), m.end()) for m in CUE.finditer(answer))
    return [(float(supported.overlaps(start, stop)), float(cues.overlaps(start, stop))) for start, stop in offsets]


def answer_token_features(bundle, answer, document):
    """Same five channels for every encoder token; exact repeated-input reuse.

    Reuse is bounded and local to THIS pair, keyed by the actual encoder input
    IDs AND document boundary. It does not reuse user responses globally,
    substitute approximate attention, skip windows or cap answer length.
    """
    if 'forward_batch' in bundle:
        from .batched_features import answer_token_features as batched
        return batched(bundle,answer,document)
    if getattr(bundle.get('model'), 'training', False):
        raise reference.ModelUnavailable('exact token inference requires the frozen encoder in eval mode')
    tokenizer = bundle['tokenizer']
    if bundle['kind'] == 'local':
        encoded_chars = [(tokenizer.index.get(char, tokenizer.unk_id), (i, i+1))
                         for i, original in enumerate(answer) for char in original.lower()]
        ids = [item[0] for item in encoded_chars]
        offsets = [item[1] for item in encoded_chars]
        cls_id, sep_id = tokenizer.cls_id, tokenizer.sep_id
    else:
        encoded = tokenizer(answer, add_special_tokens=False, return_offsets_mapping=True, truncation=False)
        ids, offsets = encoded['input_ids'], encoded['offset_mapping']
        cls_id, sep_id = tokenizer.cls_token_id, tokenizer.sep_token_id
    if not ids:
        return []
    pieces, stems = reference.index_chunks(document)
    lexical = lexical_token_channels(answer, document, offsets)
    torch = bundle['torch']
    rows = []
    retrieval_cache, document_cache, neural_cache = {}, {}, {}
    for begin in range(0, len(ids), reference.FRAGMENT_TOKENS):
        end = min(len(ids), begin + reference.FRAGMENT_TOKENS)
        fragment = answer[offsets[begin][0]:offsets[end-1][1]]
        retrieved = retrieval_cache.get(fragment)
        if retrieved is None:
            retrieved = reference.retrieve(fragment, pieces, stems)
            if len(retrieval_cache) < CACHE_LIMIT and len(fragment) <= 4096:
                retrieval_cache[fragment] = retrieved
        best = None
        for index in retrieved:
            doc_ids = document_cache.get(index)
            if doc_ids is None:
                doc_ids = (tokenizer.ids(pieces[index], reference.SEGMENT_TOKENS) if bundle['kind'] == 'local' else
                           tokenizer(pieces[index], add_special_tokens=False, truncation=True, max_length=reference.SEGMENT_TOKENS)['input_ids'])
                if len(document_cache) < CACHE_LIMIT:
                    document_cache[index] = doc_ids
            if not doc_ids:
                continue
            sequence = [cls_id] + doc_ids + [sep_id] + ids[begin:end] + [sep_id]
            key = (len(doc_ids), tuple(sequence))
            value = neural_cache.get(key)
            if value is None:
                doc_start, doc_stop = 1, 1 + len(doc_ids)
                answer_start, answer_stop = doc_stop + 1, doc_stop + 1 + end - begin
                attentions, hidden = bundle['forward'](sequence)
                matrix = torch.stack([layer[0].mean(dim=0) for layer in attentions[-reference.ATTENTION_LAYERS:]]).mean(dim=0)
                doc_matrix = matrix[answer_start:answer_stop, doc_start:doc_stop]
                share = doc_matrix.sum(dim=1).clamp(0.0, 1.0)
                distribution = doc_matrix / doc_matrix.sum(dim=1, keepdim=True).clamp_min(1e-12)
                entropy = -(distribution * distribution.clamp_min(1e-12).log()).sum(dim=1)
                entropy = (entropy / math.log(len(doc_ids))).clamp(0.0, 1.0) if len(doc_ids) > 1 else torch.zeros_like(share)
                cosine = torch.nn.functional.cosine_similarity(hidden[answer_start:answer_stop], hidden[doc_start:doc_stop].mean(dim=0).unsqueeze(0), dim=1).clamp(-1.0, 1.0)
                values = list(zip(share.tolist(), entropy.tolist(), cosine.tolist()))
                quality = sum(row[2] for row in values) / len(values)
                value = quality, values
                if len(neural_cache) < CACHE_LIMIT:
                    neural_cache[key] = value
            if best is None or value[0] > best[0]:
                best = value
        neural = best[1] if best else [(0.0, 0.0, 0.0)] * (end - begin)
        for index, channels in zip(range(begin, end), neural):
            start, stop = offsets[index]
            if stop <= start:
                raise reference.ModelUnavailable('answer tokenizer returned a zero-width token')
            rows.append({'start': start, 'end': stop-1, 'values': [round(float(v), 6) for v in (*channels, *lexical[index])]})
    if len(rows) != len(ids):
        raise reference.ModelUnavailable('not all answer tokens received five channels')
    return rows


def feature_table(bundle, answer, document):
    from . import ensemble, ranker
    if bundle.get('exact_lexical_predictor') is not None:
        from .exact_forests import score_candidates
        table = score_candidates(answer, document, ranker._model(), bundle['exact_lexical_predictor'])
    else:
        table = ranker.score_candidates(answer, document)
    token_rows = answer_token_features(bundle, answer, document)
    index = TokenRanges(token_rows)
    # Preserve the reference arithmetic and original token order exactly, not
    # prefix sums whose rounding/cancellation could move a fitted threshold.
    rows = [dict(row, head_vector=list(row['vector']) + ensemble.token_summary(index.overlapping(row['start'], row['end']), row['start'], row['end']) + [row['risk']])
            for row in table['rows']]
    return dict(table, rows=rows), token_rows
