"""Raw-offset boundary behavior; only synthetic examples here."""
import pytest

from spanver.boundaries import apply


def flag(start, end, risk=.8):
    return {'start': start, 'end': end, 'risk': risk, 'type': 'unsupported_addition', 'confidence': .7}


@pytest.mark.parametrize('gap_limit', [2, 3])
def test_merge_two_or_three_token_gaps_inside_a_sentence(gap_limit):
    text = 'красный один два синий'
    start = text.index('синий')
    result = apply([flag(0, 6), flag(start, len(text)-1, .9)], text, merge_gap_tokens=gap_limit)
    assert len(result) == 1 and (result[0]['start'], result[0]['end']) == (0, len(text)-1)
    assert result[0]['risk'] == .9


def test_two_token_gap_does_not_merge_three_tokens_or_cross_independent_sentences():
    text = 'красный один два три синий'
    assert len(apply([flag(0, 6), flag(text.index('синий'), len(text)-1)], text, merge_gap_tokens=2)) == 2
    text = 'Красный. Синий.'
    assert len(apply([flag(0, 7), flag(9, 14)], text, merge_gap_tokens=3)) == 2


def test_one_token_is_valid_no_ten_character_minimum_and_whitespace_is_not_a_flag():
    assert apply([flag(0, 0)], '7')[0]['end'] == 0
    assert apply([flag(0, 2)], '   ') == []


@pytest.mark.parametrize('mode', ['none', 'nearest', 'expand', 'shrink'])
def test_snap_is_deterministic_bounded_and_preserves_raw_unicode_indices(mode):
    text = '  Полка синяя, а чашка медная. '
    spans = [flag(text.index('синяя'), text.index('медная')+2)]
    first = apply(spans, text, snap_mode=mode)
    assert first == apply(spans, text, snap_mode=mode)
    assert spans[0]['start'] == text.index('синяя')
    assert all(0 <= span['start'] <= span['end'] < len(text) for span in first)
    assert all(text[span['start']:span['end']+1].strip() for span in first)


def test_no_merge_control_keeps_nonoverlapping_flags():
    assert len(apply([flag(0, 1), flag(3, 4)], 'аа бб', merge_gap_tokens=0)) == 2
