"""Series 39: block-level scoring over the frozen audit candidate universe.

A block is one entry of `audit-candidates-v1`. The scorer sees only the answer
text, the document text and the optional question. Every block inherits the
pair-level evidence of its answer plus its own support measurements.
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from final39_feat import features, NAMES  # noqa: E402
from spanver.protocol_candidates import candidate_spans  # noqa: E402

CONTEXT = ["missing_ratio", "stem_recall", "bigram_recall", "trigram_recall", "refusal_rate",
           "log_answer_chars", "number_missing_ratio", "copied_sentence_rate", "meta_rate",
           "mean_sentence_support"]
INDEX = {name: i for i, name in enumerate(NAMES)}
BLOCK_NAMES = ["block_ratio", "is_whole", "is_sentence", "is_clause", "is_merge", "position",
               "block_chars", "support_delta", "support_rank", "support_delta2", "block_count",
               "starts_answer", "ends_answer", "starts_line", "starts_after_stop", "ends_comma",
               "ends_stop", "starts_capital", "before_char", "after_char",
               "delta_prefix", "delta_suffix", "prefix_support", "suffix_support"]
NAMES_ALL = BLOCK_NAMES + NAMES + ["pair_" + name for name in CONTEXT]


def _kind(start, end, answer):
    """Classify a universe entry by its right boundary and length."""
    whole = start == 0 and end == len(answer) - 1
    tail = answer[end:end + 1]
    head = answer[:start]
    clause = tail in {",", ";", ":"}
    sentence = tail in {".", "!", "?", "\n"} or end == len(answer) - 1
    return whole, sentence and not clause, clause


def block_vector(answer, document, question, pair_vector, blocks):
    """Return feature rows and (start, end) keys for one answer."""
    size = max(1, len(answer))
    support = []
    for start, end, _text in blocks:
        piece = answer[start:end + 1]
        vector = features(piece, document, question)
        support.append((vector[INDEX["stem_recall"]] + vector[INDEX["bigram_recall"]]) / 2)
    order = sorted(range(len(blocks)), key=lambda i: -support[i])
    rank = {index: position / max(1, len(blocks) - 1) for position, index in enumerate(order)}
    best = max(support) if support else 0.0
    second = sorted(support, reverse=True)[1] if len(support) > 1 else 0.0
    rows, keys = [], []
    for index, (start, end, _text) in enumerate(blocks):
        piece = answer[start:end + 1]
        whole, sentence, clause = _kind(start, end, answer)
        before = answer[start - 1] if start > 0 else " "
        after = answer[end + 1] if end + 1 < len(answer) else " "
        extra = [
            float(start == 0),
            float(end == len(answer) - 1),
            float(before == "\n"),
            float(before in ".!?;:"),
            float(answer[end:end + 1] == ","),
            float(answer[end:end + 1] in ".!?;"),
            float(piece[:1].isupper()),
            float(before in " \n\t"),
            float(after in " \n\t"),
            (end - start + 1) / size,
            float(whole),
            float(sentence),
            float(clause),
            float(not sentence and not clause and not whole),
            start / size,
            min(1.0, (end - start + 1) / 200.0),
            support[index] - best,
            rank[index],
            support[index] - second,
            len(blocks) / 20.0,
        ]
        prefix = features(answer[:start], document, question) if start > 2 else None
        suffix = features(answer[end + 1:], document, question) if end + 3 < len(answer) else None
        own = (support[index],)
        prefix_support = (prefix[INDEX["stem_recall"]] + prefix[INDEX["bigram_recall"]]) / 2 if prefix else own[0]
        suffix_support = (suffix[INDEX["stem_recall"]] + suffix[INDEX["bigram_recall"]]) / 2 if suffix else own[0]
        extra = extra + [own[0] - prefix_support, own[0] - suffix_support, prefix_support, suffix_support]
        rows.append(extra + pair_vector + [pair_vector[INDEX[name]] for name in CONTEXT])
        keys.append((start, end))
    return rows, keys


def blocks_of(answer):
    return candidate_spans(answer or "")
