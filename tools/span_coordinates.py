"""Strict Unicode-character span coordinates for auxiliary-data adapters.

One output convention: inclusive first and last character. No clipping,
first-occurrence relocation, empty-span invention, or implicit inference of a
source convention. This module does not change the product evaluator.
"""
from collections import Counter
from statistics import median

INCLUSIVE = "unicode_character_end_inclusive"
EXCLUSIVE = "unicode_character_end_exclusive"
CONVENTIONS = {INCLUSIVE, EXCLUSIVE}


class CoordinateError(ValueError):
    """A source annotation must be quarantined rather than silently repaired."""


def to_inclusive(text, start, end, *, source_convention, annotated_text=None):
    """Validate source bounds and convert [start,end) or [start,end] once.

    ``len`` and slicing use Python Unicode code points, not UTF-8 bytes or
    UTF-16 code units. Zero-length/inverted ranges and bool offsets fail.
    Supplied annotation text must equal the exact slice (including spaces).
    """
    if source_convention not in CONVENTIONS:
        raise CoordinateError("explicit supported source coordinate convention required")
    if not isinstance(text, str) or type(start) is not int or type(end) is not int:
        raise CoordinateError("string text and integer offsets required")
    last = end - 1 if source_convention == EXCLUSIVE else end
    if not 0 <= start <= last < len(text):
        raise CoordinateError("empty, inverted or out-of-bounds range")
    fragment = text[start:last + 1]
    if annotated_text is not None:
        if not isinstance(annotated_text, str) or fragment != annotated_text:
            raise CoordinateError("annotated text differs from exact source slice")
    return {"start": start, "end": last, "text": fragment}


def from_start_and_text(text, start, annotation):
    """Construct an inclusive range without the historical end=start+len bug."""
    if not isinstance(annotation, str):
        raise CoordinateError("annotation must be text")
    return to_inclusive(text, start, start + len(annotation),
                        source_convention=EXCLUSIVE, annotated_text=annotation)


def length_summary(values):
    values = sorted(values)
    if not values:
        return {"count": 0, "min": None, "median": None, "p90": None, "max": None, "mean": None}
    return {"count": len(values), "min": values[0], "median": median(values),
            "p90": values[min(len(values) - 1, int((len(values) - 1) * .9))],
            "max": values[-1], "mean": sum(values) / len(values)}


def inspect_pairs(pairs, *, source_convention):
    """Coordinate/text/duplicate QC; never silently deduplicate or relabel.

    Missing original annotation text is counted explicitly: slicing offsets
    alone is a bounds check, NOT independent confirmation of annotation text.
    Overlaps/nesting are reported but not automatically merged human labels.
    """
    if source_convention not in CONVENTIONS:
        raise CoordinateError("QC requires an explicit source convention")
    from tools.data_quality import pair_key
    errors, ids, inputs = Counter(), Counter(), Counter()
    lengths, spans_per_pair = [], []
    supplied_text = missing_text = overlapping = duplicates = span_count = 0
    for pair in pairs:
        ids[pair.get("pair_id")] += 1
        if not all(isinstance(pair.get(k), str) and pair[k] for k in ("document_text", "model_output")):
            errors["invalid_text"] += 1
            continue
        inputs[pair_key(pair)] += 1
        seen, intervals = set(), []
        spans = pair.get("spans")
        if not isinstance(spans, list):
            errors["spans_not_list"] += 1
            continue
        spans_per_pair.append(len(spans))
        for span in spans:
            span_count += 1
            if not isinstance(span, dict):
                errors["span_not_object"] += 1
                continue
            annotation = span.get("text")
            supplied_text += annotation is not None
            missing_text += annotation is None
            try:
                converted = to_inclusive(pair["model_output"], span.get("start"), span.get("end"),
                                         source_convention=source_convention, annotated_text=annotation)
            except CoordinateError as error:
                errors[str(error)] += 1
                continue
            start, end = converted["start"], converted["end"]
            lengths.append(end - start + 1)
            key = (start, end, span.get("type"))
            if key in seen:
                duplicates += 1
            seen.add(key)
            overlapping += any(start <= right and left <= end for left, right in intervals)
            intervals.append((start, end))
    duplicate_ids = sum(n - 1 for n in ids.values() if n > 1)
    duplicate_inputs = sum(n - 1 for n in inputs.values() if n > 1)
    return {"pairs": len(pairs), "spans": span_count, "source_convention": source_convention,
            "output_convention": INCLUSIVE, "errors": dict(sorted(errors.items())),
            "span_length_characters": length_summary(lengths), "spans_per_pair": length_summary(spans_per_pair),
            "original_annotation_text_present": supplied_text, "original_annotation_text_missing": missing_text,
            "duplicate_pair_ids": duplicate_ids, "duplicate_normalized_inputs": duplicate_inputs,
            "duplicate_spans": duplicates, "overlapping_or_nested_spans": overlapping,
            "coordinate_text_ok": not errors, "deduplicated_admission_ok": not errors and not duplicate_ids and not duplicate_inputs and not duplicates}
