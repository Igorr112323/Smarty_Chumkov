"""Frozen runtime for series 39: pair decision + clause block extents.

Pure standard library. Weights are a zlib-compressed JSON exported by
`tools/final39_train.py`; parity against the training library is checked before
the configuration is frozen.

One block model estimates whether a candidate block covers at least half of an
erroneous fragment. The prediction is the *smallest* candidate block whose
estimated coverage probability clears the frozen threshold: among blocks that
are equally likely to contain a fragment, the narrowest one keeps the token and
fragment false-positive counts low.

The detector reports candidate erroneous fragments. It does not prove that a
claim is false and it does not identify authorship.
"""
from __future__ import annotations
import json
import zlib
from functools import lru_cache

from .final39_feat import features, NAMES
from .protocol_candidates import candidate_spans

PAYLOAD = "final39.zlib"
INDEX = {name: position for position, name in enumerate(NAMES)}
CONTEXT = ["missing_ratio", "stem_recall", "bigram_recall", "trigram_recall", "refusal_rate",
           "log_answer_chars", "number_missing_ratio", "copied_sentence_rate", "meta_rate",
           "mean_sentence_support"]
BLOCK_NAMES = ["block_ratio", "is_whole", "is_sentence", "is_clause", "is_merge", "position",
               "block_chars", "support_delta", "support_rank", "support_delta2", "block_count",
               "starts_answer", "ends_answer", "starts_line", "starts_after_stop", "ends_comma",
               "ends_stop", "starts_capital", "before_char", "after_char",
               "delta_prefix", "delta_suffix", "prefix_support", "suffix_support"]
NAMES_ALL = BLOCK_NAMES + NAMES + ["pair_" + name for name in CONTEXT]


def forest(payload):
    return dict(feature=[node[0] for node in payload["nodes"]],
                threshold=[node[1] for node in payload["nodes"]],
                left=[node[2] for node in payload["nodes"]],
                right=[node[3] for node in payload["nodes"]],
                value=[node[4] for node in payload["nodes"]],
                roots=payload["roots"], baseline=payload["baseline"], scale=payload["scale"])


def _tree(net, root, row):
    node = root
    feature, threshold, left, right, value = (net["feature"], net["threshold"], net["left"],
                                              net["right"], net["value"])
    while feature[node] >= 0:
        node = left[node] if row[feature[node]] <= threshold[node] else right[node]
    return value[node]


def raw(net, row):
    total = net["baseline"]
    for root in net["roots"]:
        total += _tree(net, root, row)
    return total * net["scale"]


def sigmoid(value):
    if value < -60:
        return 0.0
    if value > 60:
        return 1.0
    return 1.0 / (1.0 + pow(2.718281828459045, -value))


def block_rows(answer, document, question, pair_vector, blocks):
    size = max(1, len(answer))
    support = []
    for start, end, _text in blocks:
        vector = features(answer[start:end + 1], document, question)
        support.append((vector[INDEX["stem_recall"]] + vector[INDEX["bigram_recall"]]) / 2)
    order = sorted(range(len(blocks)), key=lambda i: -support[i])
    rank = {index: position / max(1, len(blocks) - 1) for position, index in enumerate(order)}
    best = max(support) if support else 0.0
    second = sorted(support, reverse=True)[1] if len(support) > 1 else 0.0
    rows = []
    for index, (start, end, _text) in enumerate(blocks):
        piece = answer[start:end + 1]
        whole = start == 0 and end == len(answer) - 1
        tail = answer[end:end + 1]
        clause = tail in {",", ";", ":"}
        sentence = (tail in {".", "!", "?", "\n"} or end == len(answer) - 1) and not clause
        before = answer[start - 1] if start > 0 else " "
        after = answer[end + 1] if end + 1 < len(answer) else " "
        extra = [
            float(start == 0), float(end == len(answer) - 1), float(before == "\n"),
            float(before in ".!?;:"), float(tail == ","), float(tail in ".!?;"),
            float(piece[:1].isupper()), float(before in " \n\t"), float(after in " \n\t"),
            (end - start + 1) / size, float(whole), float(sentence), float(clause),
            float(not sentence and not clause and not whole), start / size,
            min(1.0, (end - start + 1) / 200.0), support[index] - best, rank[index],
            support[index] - second, len(blocks) / 20.0,
        ]
        prefix = features(answer[:start], document, question) if start > 2 else None
        suffix = features(answer[end + 1:], document, question) if end + 3 < len(answer) else None
        prefix_support = ((prefix[INDEX["stem_recall"]] + prefix[INDEX["bigram_recall"]]) / 2
                          if prefix else support[index])
        suffix_support = ((suffix[INDEX["stem_recall"]] + suffix[INDEX["bigram_recall"]]) / 2
                          if suffix else support[index])
        extra = extra + [support[index] - prefix_support, support[index] - suffix_support,
                         prefix_support, suffix_support]
        rows.append(extra + pair_vector + [pair_vector[INDEX[name]] for name in CONTEXT])
    return rows


def select(blocks, scores, settings):
    """Greedy selection; the second block must clear a higher score."""
    cut, second, limit = settings["score_threshold"], settings["second_threshold"], settings["max_spans"]
    order = sorted(range(len(blocks)), key=lambda i: -scores[i])
    chosen = []
    for index in order:
        score = scores[index]
        if score < (cut if not chosen else second):
            break
        start, end, _text = blocks[index]
        duplicate = False
        for _score, (left, right, _ignored) in chosen:
            intersection = max(0, min(end, right) - max(start, left) + 1)
            union = max(end, right) - min(start, left) + 1
            if (intersection / union >= settings["nms_iou"] or intersection / (end - start + 1) >= 0.8
                    or intersection / (right - left + 1) >= 0.8):
                duplicate = True
                break
        if duplicate:
            continue
        chosen.append((score, blocks[index]))
        if len(chosen) >= limit:
            break
    return chosen


class Detector:
    def __init__(self, payload=None):
        data = payload if payload is not None else json.loads(
            zlib.decompress(__import__("pkgutil").get_data("spanver", PAYLOAD)))
        self.version = data["version"]
        self.settings = data["settings"]
        self.pair = forest(data["pair_model"])
        self.cover = forest(data["cover_model"])

    def score(self, answer, document, question=None):
        """Pair probability and, per candidate block, the coverage probability."""
        answer = answer or ""
        document = document or ""
        question = question or ""
        pair_vector = features(answer, document, question)
        probability = sigmoid(raw(self.pair, pair_vector))
        blocks = candidate_spans(answer)
        if not blocks:
            return probability, []
        rows = block_rows(answer, document, question, pair_vector, blocks)
        scored = [(block, sigmoid(raw(self.cover, row))) for block, row in zip(blocks, rows)]
        return probability, scored

    def predict(self, answer, document, question=None):
        answer = answer or ""
        probability, scored = self.score(answer, document, question)
        settings = self.settings
        if probability < settings["pair_threshold"] or not scored:
            return []
        size = max(1, len(answer))
        delta = settings.get("size_penalty", 0.0)
        blocks, scores = [], []
        for block, cover in scored:
            if cover < settings["cover_threshold"]:
                continue
            blocks.append(block)
            # equal coverage, but the narrower block wins: fewer tokens covered
            scores.append(cover - delta * (block[1] - block[0] + 1) / size)
        if not blocks:
            return []
        chosen = select(blocks, scores, settings)
        return [dict(start=block[0], end=block[1],
                     risk=round(float(dict(scored)[block]), 6)) for _score, block in chosen]


@lru_cache(maxsize=1)
def default():
    return Detector()
