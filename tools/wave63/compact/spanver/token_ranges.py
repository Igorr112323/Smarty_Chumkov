"""Exact interval indexes used only within one inference request.

No fitting, truncation, global input cache, approximate sums or new tokenization.
Bisection prunes non-overlapping tokens; summary arithmetic/order is unchanged.
"""
from bisect import bisect_left, bisect_right


class IntervalPresence:
    """Whether an end-exclusive query intersects ANY supplied interval."""
    def __init__(self, intervals):
        self.starts, self.max_stops = [], []
        last = -1
        for start, stop in sorted(intervals):
            if stop <= start:
                continue
            self.starts.append(start)
            last = max(last, stop)
            self.max_stops.append(last)

    def overlaps(self, start, stop):
        if stop <= start:
            return False
        index = bisect_left(self.starts, stop)-1
        return index >= 0 and self.max_stops[index] > start


class TokenRanges:
    """Original-order encoder tokens overlapping an inclusive candidate.

    HF offsets are monotone, but unusual/custom tokenizers are supported by an
    exact scan fallback. Duplicate/overlapping subword offsets are retained.
    """
    def __init__(self, rows):
        self.rows = rows
        self.starts = [row['start'] for row in rows]
        self.ends = [row['end'] for row in rows]
        self.monotone = (all(x <= y for x, y in zip(self.starts, self.starts[1:]))
                         and all(x <= y for x, y in zip(self.ends, self.ends[1:])))

    def overlapping(self, start, end):
        if not self.monotone:
            return [row for row in self.rows if row['start'] <= end and row['end'] >= start]
        return self.rows[bisect_left(self.ends, start):bisect_right(self.starts, end)]
