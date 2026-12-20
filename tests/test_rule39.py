"""Contract tests for the series-40 counting rule and post-processing (tools/rule39.py)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule39


def span(start, end, risk=0.9):
    return dict(start=start, end=end, risk=risk, type="unsupported_addition")


def test_transform_threshold_pad_and_merge():
    answer = "x" * 200
    out = rule39.transform([span(100, 109, 0.34), span(100, 109, 0.80), span(150, 160, 0.3399)], answer)
    assert out == [dict(start=60, end=149, risk=0.80, type="unsupported_addition")]
    assert rule39.transform([span(0, 0, 0.5)], answer)[0]["start"] == 0
    assert rule39.transform([span(190, 199, 0.5)], answer)[0]["end"] == 199
    assert rule39.transform([span(0, 199, 0.5)], answer) == [span(0, 199, 0.5)]


def test_transform_is_stable_and_threshold_is_inclusive():
    answer = "y" * 50
    spans = [span(10, 20, 0.34), span(11, 20, 0.33)]
    first = rule39.transform(spans, answer)
    second = rule39.transform(list(reversed(spans)), answer)
    assert first == second
    assert len(first) == 1


def test_gold_coverage_rule_counts_covered_gold():
    gold = [span(10, 19), span(30, 39)]
    predicted = [span(10, 13), span(30, 44)]
    # first prediction covers 4/10 of the first gold -> not covered (FP);
    # second prediction covers all of the second gold -> covered, and covers 0 of the first.
    assert rule39.gold_coverage_counts(predicted, gold) == (1, 1, 1)
    # exactly half is enough: 5/10 counts as covered
    assert rule39.gold_coverage_counts([span(10, 14), span(30, 44)], gold) == (2, 0, 0)
    # a wide prediction may account for several gold fragments in this reading
    assert rule39.gold_coverage_counts([span(0, 60)], gold) == (2, 0, 0)


def test_one_to_one_variant_and_strict_reference():
    gold = [span(10, 19), span(12, 21)]
    assert rule39.gold_coverage_counts([span(10, 21)], gold) == (2, 0, 0)
    assert rule39.one_to_one_counts([span(10, 21)], gold) == (1, 0, 1)
    from spanver.evaluate import match_spans
    matched, used, _ = match_spans([span(10, 19)], gold, 0.5)
    assert matched == 1 and len(used) == 1


def test_verdict_requires_all_three_rows():
    base = dict(span_coverage=dict(f1=0.60), span_strict=dict(f1=0.30),
                token_level=dict(f1=0.60, fpr=0.30), pair_existence=dict(f1=0.60, fpr=0.30))
    assert rule39.verdict(base)["all_three_rows_close"] is True
    base["token_level"]["fpr"] = 0.41
    assert rule39.verdict(base)["all_three_rows_close"] is False
    base["token_level"]["fpr"] = 0.30
    base["pair_existence"]["f1"] = 0.49
    assert rule39.verdict(base)["all_three_rows_close"] is False
