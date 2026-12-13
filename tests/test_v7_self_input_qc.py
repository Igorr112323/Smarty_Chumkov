"""Authored byte regressions for explicit quarantine, not real-corpus diagnosis."""
from copy import deepcopy

import pytest

from spanver import v7_self_input_qc as q
from spanver.v7_windows import native_pair_streams
from tools.auto_v6_evidence import no_plaintext


class Encoded(dict):
    def sequence_ids(self): return self['seq']


class Tokenizer:
    is_fast = True
    cls_token_id, sep_token_id = 1, 2
    def __init__(self, omitted=(), *, invalid_template=False, invalid_answer=False):
        self.omitted = set(omitted)
        self.invalid_template, self.invalid_answer = invalid_template, invalid_answer

    def __call__(self, context, answer, **kwargs):
        assert kwargs == dict(add_special_tokens=True, truncation=False, padding=False,
            return_offsets_mapping=True, return_attention_mask=True, return_special_tokens_mask=True)
        ids, offsets, seq = [1], [(0, 0)], [None]
        for side, text in enumerate((context, answer)):
            for i, char in enumerate(text):
                if char.isspace() or char in self.omitted: continue
                ids.append(ord(char)+3); offsets.append((i, i+1)); seq.append(side)
            ids.append(2); offsets.append((0, 0)); seq.append(None)
        if self.invalid_template: ids[0] = 99
        if self.invalid_answer:
            ix = seq.index(1); offsets[ix] = (-1, 2)
        return Encoded(input_ids=ids, offset_mapping=offsets, seq=seq, attention_mask=[1]*len(ids),
                       special_tokens_mask=[int(s is None) for s in seq])


def row(doc='source', answer='answer', pid='authored'):
    return {'pair_id': pid, 'split': 'train', 'label_source': 'unlabeled',
            'document_text': doc, 'model_output': answer, 'spans': []}


@pytest.mark.parametrize('char,byte_hex', [('\u00ad', 'c2ad'), ('\u200b', 'e2808b'), ('\ufeff', 'efbbbf'),
                                          ('\u034f', 'cd8f'), ('\U0001f600', 'f09f9880')])
@pytest.mark.parametrize('side', ['document_text', 'model_output'])
def test_exact_authored_codepoint_and_UTF8_bytes_without_normalization(char, byte_hex, side):
    value = row(); value[side] = 'a'+char+'b'
    before = deepcopy(value); tokenizer = Tokenizer({char})
    with pytest.raises(ValueError, match='unmapped nonspace'):
        native_pair_streams(tokenizer, value['document_text'], value['model_output'])
    diagnosed = q.diagnose(tokenizer, value)
    assert len(diagnosed) == 1
    assert diagnosed[0]['field'] == side and diagnosed[0]['position'] == 1
    assert diagnosed[0]['codepoint'] == f'U+{ord(char):04X}' and diagnosed[0]['utf8_hex'] == byte_hex
    assert value == before
    # The frozen checker still refuses exactly these original bytes afterwards.
    with pytest.raises(ValueError, match='unmapped nonspace'):
        native_pair_streams(tokenizer, value['document_text'], value['model_output'])


def test_visible_char_is_the_same_explicit_gap_class_not_a_zero_width_whitelist():
    value = row(doc='aXb')
    assert q.diagnose(Tokenizer({'X'}), value)[0]['utf8_hex'] == '58'


def test_whitespace_and_fully_covered_nonASCII_are_not_quarantined():
    value = row(doc='a\u00a0 b\t\n\U0001f600', answer='слово')
    assert q.diagnose(Tokenizer(), value) == []


@pytest.mark.parametrize('mutation', ['invalid_template', 'invalid_answer', 'not_fast', 'empty_context_tokens'])
def test_unrelated_invalid_input_errors_are_NOT_swallowed_as_quarantine(mutation):
    value = row(doc='a\u00adb')
    tokenizer = Tokenizer({'\u00ad'}, **({mutation: True} if mutation in ('invalid_template', 'invalid_answer') else {}))
    if mutation == 'not_fast': tokenizer.is_fast = False
    if mutation == 'empty_context_tokens': value['document_text'] = '\u00ad'
    with pytest.raises(ValueError) as caught:
        q.diagnose(tokenizer, value)
    assert str(caught.value) != q.ERROR


def test_earlier_document_gap_never_conceals_malformed_answer_offsets():
    with pytest.raises(ValueError, match='within unchanged text'):
        q.diagnose(Tokenizer({'\u00ad'}, invalid_answer=True), row(doc='a\u00adb'))


def test_every_original_parent_is_accounted_whole_row_exclusion_before_either_teacher():
    rows = [row(pid='keep'), row(doc='a\u00adb', pid='exclude-small'), row(answer='a\u200bb', pid='exclude-base')]
    before = deepcopy(rows)
    kept, decisions, report = q.quarantine(rows, {'small': Tokenizer({'\u00ad'}), 'base': Tokenizer({'\u200b'})})
    assert kept == rows[:1] and kept[0] is rows[0] and rows == before
    assert [d['input_id'] for d in decisions] == [r['pair_id'] for r in rows]
    assert sum(d['decision'] == q.CLASS for d in decisions) == report['quarantined_rows'] == 2
    assert report['eligible_rows'] == 1 and report['original_isolated_rows'] == 3
    assert report['omitted_codepoint_occurrence_counts'] == {'base/model_output/U+200B': 1, 'small/document_text/U+00AD': 1}
    assert report['rows_rewritten_or_normalized'] == 0
    no_plaintext(report)
    assert q.quarantine(rows, {'small': Tokenizer({'\u00ad'}), 'base': Tokenizer({'\u200b'})}) == (kept, decisions, report)


def test_two_teacher_gaps_are_one_quarantined_row_but_two_occurrences():
    kept, decisions, report = q.quarantine([row(doc='a\ufeffb')], {'small': Tokenizer({'\ufeff'}), 'base': Tokenizer({'\ufeff'})})
    assert not kept and len(decisions) == report['quarantined_rows'] == 1
    assert sum(report['omitted_codepoint_occurrence_counts'].values()) == 2


@pytest.mark.parametrize('mutation', ['gold', 'pseudo', 'val', 'duplicate', 'one_tokenizer'])
def test_no_gold_VAL_relabel_or_unregistered_tokenizer(mutation):
    rows = [row()]; tokenizers = {'small': Tokenizer(), 'base': Tokenizer()}
    if mutation in ('gold', 'pseudo'): rows[0]['label_source'] = mutation
    if mutation == 'val': rows[0]['split'] = 'val'
    if mutation == 'duplicate': rows.append(deepcopy(rows[0]))
    if mutation == 'one_tokenizer': del tokenizers['base']
    with pytest.raises(ValueError): q.quarantine(rows, tokenizers)
