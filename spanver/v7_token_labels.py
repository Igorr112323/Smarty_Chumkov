"""V7 answer-only token labels and probability-to-span mechanics (stdlib).

Fast-tokenizer offsets are explicitly end-exclusive; gold/output coordinates
are inclusive Unicode code points. No guessed answer boundary, clipping,
first-occurrence search, normalization or silent truncated-gold removal.
This is preparation code, not a promoted product decoder.
"""
import math

IGNORE = -100


def _spans(answer, spans):
    if not isinstance(answer, str) or not answer or not isinstance(spans, list):
        raise ValueError("nonempty unchanged answer and explicit gold list required")
    checked = []
    for s in spans:
        if not isinstance(s, dict):
            raise ValueError("gold span object required")
        a, b = s.get("start"), s.get("end")
        if type(a) is not int or type(b) is not int or not 0 <= a <= b < len(answer):
            raise ValueError("strict inclusive gold coordinates required")
        if s.get("text") != answer[a:b + 1]:
            raise ValueError("gold text must equal the verbatim inclusive answer slice")
        checked.append((a, b))
    checked.sort()
    if any(left[1] >= right[0] for left, right in zip(checked, checked[1:])):
        raise ValueError("overlapping gold requires an explicit upstream annotation policy")
    return checked


def _tokens(answer, offsets, sequence_ids, attention_mask, *, require_full_answer):
    if not isinstance(answer, str) or not answer:
        raise ValueError("nonempty unchanged answer required")
    if not all(isinstance(x, (list, tuple)) for x in (offsets, sequence_ids, attention_mask)) or not offsets:
        raise ValueError("explicit offset/sequence/mask arrays required")
    if len(offsets) != len(sequence_ids) or len(offsets) != len(attention_mask):
        raise ValueError("offset/sequence/mask lengths differ")
    active, previous, covered = [], -1, set()
    for index, (interval, seq, mask) in enumerate(zip(offsets, sequence_ids, attention_mask)):
        if seq is not None and (type(seq) is not int or seq not in {0, 1}):
            raise ValueError("pair sequence IDs must be None/context0/answer1")
        if type(mask) is not int or mask not in {0, 1}:
            raise ValueError("attention mask must contain integer zero/one")
        if (not isinstance(interval, (list, tuple)) or len(interval) != 2
                or any(type(x) is not int for x in interval) or not 0 <= interval[0] <= interval[1]):
            raise ValueError("explicit nonnegative end-exclusive offsets required")
        start, end = interval
        # Context offsets index the CONTEXT, not answer; never validate their
        # upper bound against the answer or use their probabilities as labels.
        if mask == 0 or seq != 1 or start == end:
            continue
        if not 0 <= start < end <= len(answer) or start < previous:
            raise ValueError("answer offsets out of bounds or not in source order")
        previous = start
        active.append((index, start, end))
        covered.update(range(start, end))
    if not active:
        raise ValueError("no actual answer tokens; sequence IDs cannot be guessed from length")
    missing = [i for i, c in enumerate(answer) if not c.isspace() and i not in covered]
    if require_full_answer and missing:
        raise ValueError("truncated/unmapped answer characters; window ownership must be explicit")
    return active, len(missing)


def answer_labels(answer, offsets, sequence_ids, attention_mask, spans, *, require_full_answer=True):
    """Any positive character overlap labels the answer subword as positive.

    Subword expansion and two gold spans sharing a token are reported, not
    represented as exact boundary supervision. Context/special/padding stay -100.
    A caller handling explicit answer windows must preserve coverage accounting;
    it may not quietly set require_full_answer=False for whole-pair training.
    """
    if type(require_full_answer) is not bool:
        raise ValueError("explicit full-answer coverage policy required")
    gold = _spans(answer, spans)
    active, missing = _tokens(answer, offsets, sequence_ids, attention_mask, require_full_answer=require_full_answer)
    labels = [IGNORE] * len(offsets)
    starts, ends = [IGNORE] * len(offsets), [IGNORE] * len(offsets)
    membership, hit_gold = {}, set()
    positive_characters, expanded = 0, 0
    for index, start, end in active:
        hits = [j for j, (a, b) in enumerate(gold) if start <= b and a < end]
        labels[index] = int(bool(hits))
        starts[index] = ends[index] = 0
        membership[index] = hits
        hit_gold.update(hits)
        if hits:
            positive_characters += end - start
            expanded += sum(not any(a <= c <= b for a, b in gold) for c in range(start, end))
    missing_gold = set(range(len(gold))) - hit_gold
    if require_full_answer and missing_gold:
        raise ValueError("gold span has no mapped answer token; no silent loss of supervision")
    for j in hit_gold:
        positions = [i for i, _, _ in active if j in membership[i]]
        starts[positions[0]] = 1
        ends[positions[-1]] = 1
    return {"labels": labels, "start_labels": starts, "end_labels": ends,
            "audit": {"answer_tokens": len(active), "masked_tokens": len(offsets) - len(active),
                      "positive_tokens": sum(labels[i] == 1 for i, _, _ in active),
                      "unmapped_nonspace_answer_characters": missing, "unmapped_gold_spans": len(missing_gold),
                      "tokens_touching_multiple_gold_spans": sum(len(v) > 1 for v in membership.values()),
                      "positive_subword_characters_with_multiplicity": positive_characters,
                      "expanded_non_gold_characters_with_multiplicity": expanded,
                      "boundary_targets_are_token_quantized_not_exact_character_targets": True}}


def probability_spans(answer, offsets, sequence_ids, attention_mask, probabilities, *, threshold,
                      require_full_answer=True, span_type="unsupported_addition"):
    """Decode thresholded answer tokens, joining only overlaps/whitespace gaps.

    A negative answer token terminates the run; punctuation is not silently
    swallowed. Overlapping byte-fallback offsets are handled as one character
    region with max evidence, so token ordering cannot produce overlapping spans.
    """
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("finite threshold in [0,1] required")
    if span_type not in {"number", "temporal", "entity", "contradiction", "omission", "scope", "unsupported_addition"}:
        raise ValueError("registered output span type required")
    if type(require_full_answer) is not bool:
        raise ValueError("explicit full-answer coverage policy required")
    active, _ = _tokens(answer, offsets, sequence_ids, attention_mask, require_full_answer=require_full_answer)
    if not isinstance(probabilities, (tuple, list)) or len(probabilities) != len(offsets):
        raise ValueError("one probability per token required")
    for p in probabilities:
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("all token probabilities must be finite in [0,1]")
    # Some byte-level tokenizers produce several pieces for the same character
    # or overlapping intervals. First coalesce overlap groups; max evidence is
    # explicit and does not depend on which byte-fallback token is visited last.
    regions = []
    for index, start, end in active:
        p = float(probabilities[index])
        if regions and start < regions[-1][1]:
            old = regions[-1]
            regions[-1] = (old[0], max(old[1], end), max(old[2], p))
        else:
            regions.append((start, end, p))
    runs, current = [], None
    for start, end, p in regions:
        if p < threshold:
            if current is not None:
                runs.append(current)
                current = None
            continue
        if current is not None and (start <= current[1] or answer[current[1]:start].isspace()):
            current = (current[0], max(current[1], end))
        else:
            if current is not None:
                runs.append(current)
            current = (start, end)
    if current is not None:
        runs.append(current)
    result = []
    for a, b in runs:
        # Byte-level offsets can include a leading space. Whitespace is not a
        # predicted error by itself; trim only that whitespace, never words.
        while a < b and answer[a].isspace():
            a += 1
        while b > a and answer[b - 1].isspace():
            b -= 1
        if a < b:
            result.append({"start": a, "end": b - 1, "text": answer[a:b], "type": span_type})
    return result
