"""Strict QC for normalized active datasets; archival/raw schemas are not accepted."""
import hashlib
import json
import re
import unicodedata
from collections import Counter

ALLOWED_TYPES = {"contradiction", "entity", "number", "omission", "scope", "temporal", "unsupported_addition"}
HEADER_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.M)
MAX_CHARS = 2_000_000


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def document_keys(pair):
    """Full raw/normalized text, component text and supplied document identities."""
    document = pair.get("document_text") or ""
    keys = {"raw:" + text_hash(document), "norm:" + text_hash(normalized(document))}
    headers = list(HEADER_RE.finditer(document))
    for index, match in enumerate(headers):
        end = headers[index + 1].start() if index + 1 < len(headers) else len(document)
        body = document[match.end():end].strip()
        keys.add("id:" + match.group(1).strip())
        if body:
            keys.add("norm:" + text_hash(normalized(body)))
    for ident in pair.get("doc_ids") or []:
        keys.add("id:" + str(ident))
    return keys


def pair_key(pair):
    return text_hash(normalized(pair["document_text"]) + "\0" + normalized(pair["model_output"]))


def repair_text_and_union(pair):
    """C1U: preserve annotated coverage, union intersecting spans, keep provenance.

    No prediction, thresholds or labels from another answer are consulted. This
    does not assert semantic correctness of programmatically produced labels.
    """
    answer = pair["model_output"]
    if pair.get("clean") is not (not pair.get("spans")):
        raise ValueError(f"{pair.get('pair_id')}: inconsistent clean flag; do not silently relabel")
    source = []
    for span in pair.get("spans") or []:
        start, end = span.get("start"), span.get("end")
        if type(start) is not int or type(end) is not int or not 0 <= start <= end < len(answer):
            raise ValueError(f"{pair.get('pair_id')}: invalid inclusive coordinates {(start, end)}")
        if span.get("type") not in ALLOWED_TYPES:
            raise ValueError(f"{pair.get('pair_id')}: unknown span type {span.get('type')}")
        source.append(dict(span))
    source.sort(key=lambda span: (span["start"], span["end"]))
    groups = []
    for span in source:
        if groups and span["start"] <= max(item["end"] for item in groups[-1]):
            groups[-1].append(span)
        else:
            groups.append([span])
    spans = []
    for group in groups:
        start = min(span["start"] for span in group)
        end = max(span["end"] for span in group)
        types = sorted({span["type"] for span in group})
        item = dict(group[0])
        item.update(start=start, end=end, text=answer[start:end + 1], type=types[0] if len(types) == 1 else "unsupported_addition")
        # Keep existing provenance, making repeat application byte-stable.
        changed = len(group) > 1 or any(span.get("text") != answer[span["start"]:span["end"] + 1] for span in group)
        if changed:
            item["repair"] = "C1U_v4_exact_text_union_intersections"
            item["source_spans"] = group
            item["source_types"] = types
        spans.append(item)
    return dict(pair, spans=spans, clean=not spans)


def reconcile_positive_annotations(pairs):
    """Pool complementary positive annotations for an EXACT same input.

    All original observations and their weights are retained. Clean/positive
    disagreements are NOT auto-resolved and will still fail strict QC. This is
    annotation aggregation, never based on a detector prediction or metrics.
    """
    groups = {}
    for index, pair in enumerate(pairs):
        groups.setdefault((pair["document_text"], pair["model_output"]), []).append(index)
    result = list(pairs)
    for indices in groups.values():
        if len(indices) < 2:
            continue
        observations = [pairs[index] for index in indices]
        signatures = {tuple(sorted((span["start"], span["end"], span["type"]) for span in pair["spans"])) for pair in observations}
        if len(signatures) == 1 or any(not pair["spans"] for pair in observations):
            continue
        pooled = dict(observations[0], spans=[span for pair in observations for span in pair["spans"]], clean=False)
        pooled = repair_text_and_union(pooled)
        for index in indices:
            original = pairs[index]
            result[index] = dict(original, spans=pooled["spans"], annotation_reconciliation={
                "rule": "P1_union_complementary_positive_annotations_exact_input",
                "source_pair_ids": sorted(pair["pair_id"] for pair in observations),
                "original_observation_spans": original["spans"],
            })
    assert [pair["pair_id"] for pair in result] == [pair["pair_id"] for pair in pairs]
    return result


def inspect_strict(pairs, *, preserve_evaluation_membership=False):
    errors = Counter()
    examples = []
    total_spans = 0
    seen_ids = set()
    seen_pairs = set()
    exact_inputs = {}
    repeated_inputs = []

    def error(code, pair_id):
        errors[code] += 1
        if len(examples) < 25:
            examples.append({"code": code, "pair_id": pair_id})

    for pair in pairs:
        ident = pair.get("pair_id")
        if not isinstance(ident, str) or not ident:
            error("pair_id_missing", ident)
        if ident in seen_ids:
            error("duplicate_pair_id", ident)
        seen_ids.add(ident)
        if any(not isinstance(pair.get(name), str) or not pair[name] for name in ("document_text", "model_output")):
            error("invalid_text", ident)
            continue
        document, answer = pair["document_text"], pair["model_output"]
        if len(document) > MAX_CHARS or len(answer) > MAX_CHARS:
            error("over_character_limit", ident)
        if any(unicodedata.category(char) == "Cc" and char not in "\n\r\t" for char in document + answer):
            error("control_characters", ident)
        content_key = pair_key(pair)
        if content_key in seen_pairs:
            repeated_inputs.append(ident)
            if not preserve_evaluation_membership:
                error("duplicate_document_answer", ident)
        seen_pairs.add(content_key)
        exact_key = (document, answer)
        raw_spans = pair.get("spans")
        label_signature = sorted(json.dumps({key: span.get(key) for key in ("start", "end", "type")}, sort_keys=True) for span in (raw_spans if isinstance(raw_spans, list) else []) if isinstance(span, dict))
        if exact_key in exact_inputs and exact_inputs[exact_key] != label_signature:
            error("conflicting_annotations_for_identical_input", ident)
        exact_inputs.setdefault(exact_key, label_signature)
        if not isinstance(pair.get("spans"), list):
            error("spans_not_list", ident)
            continue
        spans = pair["spans"]
        if pair.get("clean") is not (not spans):
            error("inconsistent_clean", ident)
        intervals = []
        for span in spans:
            total_spans += 1
            if not isinstance(span, dict):
                error("span_not_object", ident)
                continue
            start, end = span.get("start"), span.get("end")
            if type(start) is not int or type(end) is not int:
                error("non_integer_coordinates", ident)
                continue
            if not 0 <= start <= end < len(answer):
                error("out_of_bounds", ident)
                continue
            if span.get("text") != answer[start:end + 1]:
                error("span_text_mismatch", ident)
            if span.get("type") not in ALLOWED_TYPES:
                error("unknown_type", ident)
            intervals.append((start, end))
        intervals.sort()
        for index, (start, end) in enumerate(intervals):
            for left, right in intervals[:index]:
                if start <= right:
                    error("overlapping_or_nested_spans", ident)
    return {"pairs": len(pairs), "spans": total_spans, "errors": dict(sorted(errors.items())), "examples": examples, "normalized_input_repeats": len(repeated_inputs), "repeated_pair_ids": repeated_inputs, "evaluation_membership_preserved": preserve_evaluation_membership, "ok": not errors}


def split_integrity(groups):
    roles = sorted(groups)
    keys = {role: set().union(*(document_keys(pair) for pair in groups[role])) if groups[role] else set() for role in roles}
    ids = {role: {pair["pair_id"] for pair in groups[role]} for role in roles}
    signatures = {role: {pair_key(pair) for pair in groups[role]} for role in roles}
    comparisons = []
    for index, left in enumerate(roles):
        for right in roles[index + 1:]:
            comparisons.append({
                "left": left, "right": right,
                "document_key_intersection": len(keys[left] & keys[right]),
                "pair_id_intersection": len(ids[left] & ids[right]),
                "document_answer_intersection": len(signatures[left] & signatures[right]),
            })
    return {"comparisons": comparisons, "ok": all(not any(row[key] for key in ("document_key_intersection", "pair_id_intersection", "document_answer_intersection")) for row in comparisons)}
