"""Exact runtime/reference equivalence on synthetic text, never model fitting."""
import random

import pytest
from spanver import ensemble, fast_features as fast, model_features as reference
from spanver.token_ranges import TokenRanges


def test_indexed_lexical_channels_match_reference_even_unsorted_and_cross_word_offsets():
    text = 'Предположительно станок 98 готов. Скорее всего детали нет. Станок исправен.'
    rng = random.Random(13)
    offsets = [(start, min(len(text), start+width)) for start in range(len(text)) for width in (1,3,10)]
    rng.shuffle(offsets)
    assert fast.lexical_token_channels(text, 'Станок 47 исправен.', offsets) == reference.lexical_token_channels(text, 'Станок 47 исправен.', offsets)


def test_indexed_candidate_summaries_preserve_float_arithmetic_and_token_order():
    rng = random.Random(19)
    rows = [{'start': i*2, 'end': i*2+2, 'values': [rng.random() for _ in range(5)]} for i in range(100)]
    index = TokenRanges(rows)
    for left in range(0, 201, 7):
        for width in (1, 15, 90, 201):
            assert ensemble.token_summary(index.overlapping(left, left+width), left, left+width) == ensemble.token_summary(rows, left, left+width)


def fake_bundle():
    torch = pytest.importorskip('torch')
    calls = []
    class Tokenizer:
        cls_token_id, sep_token_id = 100, 101
        def __call__(self, text, **kwargs):
            result = {'input_ids': [ord(c)%37+1 for c in text]}
            if kwargs.get('truncation'):
                result['input_ids'] = result['input_ids'][:kwargs['max_length']]
            if kwargs.get('return_offsets_mapping'):
                result['offset_mapping'] = [(i,i+1) for i in range(len(text))]
            return result
    def forward(ids):
        calls.append(tuple(ids))
        tensor = torch.tensor(ids, dtype=torch.float32)
        # Fixed frozen mathematical stand-in; depends on actual IDs, not text.
        probabilities = torch.softmax(tensor/10., dim=0).expand(len(ids), len(ids))
        attention = probabilities.unsqueeze(0).unsqueeze(0)
        hidden = torch.stack((tensor, torch.sin(tensor)), dim=1)
        return [attention], hidden
    return {'kind': 'hf', 'tokenizer': Tokenizer(), 'torch': torch, 'forward': forward}, calls


@pytest.mark.parametrize('document', ['', 'учебный документ', 'учебный документ. другой учебный документ.'])
def test_neural_reuse_is_exact_for_all_windows_and_empty_document(document):
    bundle, calls = fake_bundle()
    text = 'а'*384 + 'б'*11
    expected = reference.answer_token_features(bundle, text, document)
    before = len(calls)
    actual = fast.answer_token_features(bundle, text, document)
    assert actual == expected and len(actual) == len(text)
    if document:
        assert len(calls)-before < before  # exact ID/window dedup, not a speed measurement
    before = len(calls)
    assert fast.answer_token_features(bundle, text, document) == expected
    if document:
        assert len(calls) > before  # NO across-request user-text cache


def test_bounded_neural_cache_never_truncates_or_changes_unseen_windows(monkeypatch):
    bundle, _ = fake_bundle()
    monkeypatch.setattr(fast, 'CACHE_LIMIT', 1)
    text = ''.join(c*128 for c in 'абвгабвг') + 'хвост'
    assert fast.answer_token_features(bundle, text, 'документ.') == reference.answer_token_features(bundle, text, 'документ.')
