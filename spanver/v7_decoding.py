# SPDX-License-Identifier: MIT
# Original V7 decoder hypotheses; LICENSE-V7. No model, data or network IO.
"""Bounded span decoding candidates, to be selected on calibration C ONLY.

This is not a type classifier, CRF, trained span head, or product decoder.
The binary model has no per-type posterior: gold types must NEVER be used to
route predictions or choose per-type thresholds. All coordinates remain
inclusive Unicode slices of the unchanged answer.
"""
from itertools import product
import math
import re

from spanver.v7_token_labels import probability_spans

BASE_DECODER = {"pooling": "subword", "min_span_tokens": 1, "merge_gap_tokens": 0}
# The one-token candidate MUST remain: real number/entity errors can be short.
DECODER_GRID = tuple({"pooling": pooling, "min_span_tokens": length, "merge_gap_tokens": gap}
                     for pooling, length, gap in product(("subword", "word_mean"), (1, 2, 3), (0, 1)))
_SENTENCE_BREAK = re.compile(r"[\r\n.!?;:…]")


def policy_candidates(thresholds):
    """Full bounded C-grid, plus ONE explicit empty endpoint; no T adaptation."""
    return [{"threshold": threshold, "decoder": dict(config)}
            for config in DECODER_GRID for threshold in thresholds if threshold is not None] + [
                {"threshold": None, "decoder": dict(BASE_DECODER)}]


def _config(config):
    if (not isinstance(config, dict) or set(config) != set(BASE_DECODER)
            or config["pooling"] not in {"subword", "word_mean"}
            or type(config["min_span_tokens"]) is not int or config["min_span_tokens"] < 1
            or type(config["merge_gap_tokens"]) is not int or not 0 <= config["merge_gap_tokens"] <= 1):
        raise ValueError("explicit pooling, positive contract-token minimum and zero/one-token merge gap required")
    return config


def _word_scores(answer, scored):
    """Unicode-character mean within each contractual \\S+ token.

    Max over overlapping byte-fallback pieces FIRST, then a character-weighted
    mean. No punctuation deletion, guessed word normalization or gold boundary
    snapping. The accepted decoder has already checked full nonspace coverage.
    """
    characters = [0.] * len(answer)
    for (start, end), probability in zip(scored["offsets"], scored["probabilities"]):
        for position in range(start, end):
            characters[position] = max(characters[position], probability)
    offsets, probabilities = [], []
    for word in re.finditer(r"\S+", answer):
        start, end = word.span()
        offsets.append((start, end))
        probabilities.append(math.fsum(characters[start:end]) / (end - start))
    return offsets, probabilities


def _merge(answer, spans, max_gap):
    if not max_gap:
        return spans  # Exact historical raw-run candidate is preserved.
    result = []
    for span in spans:
        if result:
            previous = result[-1]
            gap = answer[previous["end"] + 1:span["start"]]
            # A bounded negative gap may be included, but never a sentence/line
            # crossing or silently swallowed punctuation. Its cost enters C FPR.
            boundary = answer[previous["end"]] + gap + answer[span["start"]]
            if not _SENTENCE_BREAK.search(boundary) and len(re.findall(r"\S+", gap)) <= max_gap:
                previous["end"] = span["end"]
                previous["text"] = answer[previous["start"]:previous["end"] + 1]
                continue
        result.append(dict(span))
    return result


def decode_policy(answer, scored, policy):
    config = _config(policy["decoder"])
    threshold = policy["threshold"]
    if threshold is None:
        return []
    offsets, probabilities = scored["offsets"], scored["probabilities"]
    n = len(offsets)
    # Reuse accepted offset/probability/coverage validation and raw decoding.
    spans = probability_spans(answer, offsets, [1] * n, [1] * n, probabilities, threshold=threshold)
    if config["pooling"] == "word_mean":
        offsets, probabilities = _word_scores(answer, scored)
        n = len(offsets)
        spans = probability_spans(answer, offsets, [1] * n, [1] * n, probabilities, threshold=threshold)
    spans = _merge(answer, spans, config["merge_gap_tokens"])
    words = [match.span() for match in re.finditer(r"\S+", answer)]
    # Minimum length is evaluated AFTER merging. No expansion to gold spans,
    # no type-specific rescue of a filtered short error using its true label.
    return [span for span in spans if sum(a <= span["end"] and b > span["start"] for a, b in words)
            >= config["min_span_tokens"]]
