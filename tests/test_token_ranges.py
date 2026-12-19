"""Synthetic exactness tests for speed indexes, not speed/quality acceptance."""
from random import Random

from spanver.token_ranges import IntervalPresence, TokenRanges


def test_presence_matches_full_scan_with_nested_and_unsorted_intervals():
    random = Random(17)
    intervals = [(random.randint(0, 90), random.randint(20, 100)) for _ in range(100)]
    intervals = [(left, right) for left, right in intervals if right > left]
    index = IntervalPresence(intervals)
    for left in range(-2, 105):
        for width in (0, 1, 5, 25):
            stop = left + width
            assert index.overlaps(left, stop) == (stop > left and any(a < stop and left < b for a, b in intervals))


def test_token_ranges_include_duplicate_subwords_and_inclusive_edges_exactly():
    rows = [{'start': left, 'end': right, 'values': [float(i)]*5}
            for i, (left, right) in enumerate(((0,2), (3,3), (3,5), (7,8), (10,20)))]
    for order in (rows, rows[::-1]):
        indexed = TokenRanges(order)
        for left in range(-1, 25):
            for right in range(left, 25):
                expected = [r for r in order if r['start'] <= right and r['end'] >= left]
                assert indexed.overlapping(left, right) == expected


def test_no_global_text_cache_or_cross_request_state():
    a = TokenRanges([{'start': 1, 'end': 3}])
    b = TokenRanges([{'start': 10, 'end': 13}])
    assert a.overlapping(1, 3) != b.overlapping(1, 3) == []
