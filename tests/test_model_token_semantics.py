"""Meaning tests, not just vector width. No corpus or trained head is opened."""
import math
import pytest
from spanver import model_features as f


def test_overlap_is_per_word_not_number_missing_or_substring():
    answer = 'Станок 98 готов предположительно.'
    offsets = [(0, 6), (7, 9), (10, 15), (16, 31)]
    rows = f.lexical_token_channels(answer, 'Станок 47 готов.', offsets)
    assert [v[0] for v in rows] == [1., 0., 1., 0.]
    assert [v[1] for v in rows] == [0., 0., 0., 1.]
    assert f.lexical_token_channels('насос', 'насосный', [(0, 5)]) == [(0., 0.)]


def test_uncertainty_marks_only_cue_tokens_including_multiword_cues():
    text = 'Скорее всего станок уже готов.'
    rows = f.lexical_token_channels(text, text, [(0, 6), (7, 12), (13, 19), (20, 23), (24, 29)])
    assert [v[0] for v in rows] == [1.] * 5
    assert [v[1] for v in rows] == [1., 1., 0., 0., 0.]
    assert f.lexical_token_channels('невозможно', '', [(0, 10)])[0][1] == 0.


def test_subwords_receive_their_own_word_support_not_a_fragment_constant():
    rows = f.lexical_token_channels('деталь бракована', 'деталь', [(0, 3), (3, 6), (7, 10), (10, 15)])
    assert rows == [(1., 0.), (1., 0.), (0., 0.), (0., 0.)]


def test_attention_semantics_uniform_vs_concentrated_and_full_answer_windows():
    torch = pytest.importorskip('torch')
    class Tokenizer:
        cls_token_id, sep_token_id = 10, 11
        def __call__(self, text, **kwargs):
            result = {'input_ids': [1] * len(text)}
            if kwargs.get('truncation'):
                result['input_ids'] = result['input_ids'][:kwargs['max_length']]
            if kwargs.get('return_offsets_mapping'):
                result['offset_mapping'] = [(i, i+1) for i in range(len(text))]
            return result
    def bundle(concentrated):
        def forward(ids):
            n = len(ids)
            matrix = torch.zeros((1, 1, n, n))
            matrix[:, :, :, 1:3] = .2
            if concentrated:
                matrix[:, :, :, 1] = .4
                matrix[:, :, :, 2] = 0.
            hidden = torch.tensor([[1., 0.]] * n)
            return [matrix], hidden
        return {'kind': 'hf', 'tokenizer': Tokenizer(), 'torch': torch, 'forward': forward}
    uniform = f.answer_token_features(bundle(False), 'а' * 260, 'аб')
    concentrated = f.answer_token_features(bundle(True), 'а', 'аб')
    assert len(uniform) == 260 and uniform[-1]['end'] == 259
    assert uniform[0]['values'][:3] == [.4, 1., 1.]
    assert concentrated[0]['values'][:3] == [.4, 0., 1.]
    assert all(len(r['values']) == 5 and all(math.isfinite(x) for x in r['values']) for r in uniform)
