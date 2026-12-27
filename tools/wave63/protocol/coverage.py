def _intersection(a, b):
    return max(0, min(a["end"], b["end"]) - max(a["start"], b["start"]) + 1)


def _covers(prediction, gold, threshold=0.5):
    hit = _intersection(prediction, gold)
    return hit > 0 and hit / (gold["end"] - gold["start"] + 1) >= threshold


def gold_coverage_counts(predicted, gold, threshold=0.5):
    """Gold-centric coverage rule: returns (tp, fp, fn)."""
    covered = sum(1 for g in gold if any(_covers(p, g, threshold) for p in predicted))
    flagged = sum(1 for p in predicted if any(_covers(p, g, threshold) for g in gold))
    return covered, len(predicted) - flagged, len(gold) - covered


def one_to_one_counts(predicted, gold, threshold=0.5):
    """One-to-one greedy coverage matching: returns (tp, fp, fn)."""
    used = set()
    matched = 0
    for span in predicted:
        best = None
        for index, truth in enumerate(gold):
            if index in used:
                continue
            hit = _intersection(span, truth)
            if hit <= 0:
                continue
            ratio = hit / (truth["end"] - truth["start"] + 1)
            if ratio < threshold:
                continue
            key = (-ratio, index)
            if best is None or key < best[0]:
                best = (key, index)
        if best is not None:
            used.add(best[1])
            matched += 1
    return matched, len(predicted) - matched, len(gold) - matched


def ratio(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def _f1(tp, fp, fn):
    return ratio(2 * tp, 2 * tp + fp + fn)


def _block(tp, fp, fn, rule):
    return dict(tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn),
                f1=_f1(tp, fp, fn), fpr=None, rule=rule)


def metrics(rows, predictor):
    """One predictor call per pair; protocol 1.0.0 levels plus the two coverage readings."""
    from spanver.evaluate import metrics as strict_metrics
    cache = {}
    calls = 0

    def adapter(pair):
        nonlocal calls
        calls += 1
        spans = predictor(pair)
        cache[pair["pair_id"]] = spans
        return spans

    strict = strict_metrics(rows, adapter, iou_threshold=0.5)
    g = [0, 0, 0]
    o = [0, 0, 0]
    for pair in rows:
        gold = pair.get("spans") or []
        predicted = cache[pair["pair_id"]]
        for acc, fn in ((g, gold_coverage_counts), (o, one_to_one_counts)):
            tp, fp, miss = fn(predicted, gold)
            acc[0] += tp
            acc[1] += fp
            acc[2] += miss
    return dict(protocol_version="1.0.0", predictor_calls=calls, n_pairs=len(rows),
                span_coverage=_block(g[0], g[1], g[2],
                                     "gold-centric coverage: intersection/gold_length >= 0.5"),
                span_coverage_1to1=_block(o[0], o[1], o[2],
                                          "one-to-one greedy coverage: intersection/gold_length >= 0.5"),
                span_strict=strict["span_level"],
                token_level=strict["token_level"],
                pair_existence=strict["pair_existence"],
                fragment_candidate_level=strict["fragment_candidate_level"],
                type_correct=strict["type_correct"], type_accuracy=strict["type_accuracy"])
