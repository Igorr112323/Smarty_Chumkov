"""CI-only exact off-by-one signatures; diagnostic only, no source repair/admission."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.auxiliary_adapters_v6 import AdapterError, fact_list
from tools.auxiliary_census_v6 import deny_protected_opens, document_pair, records
from tools.auxiliary_qc_v6 import blocked, index
from tools.protocol_common import provenance, sha256, write_json
from tools.span_coordinates import CoordinateError, EXCLUSIVE, INCLUSIVE, length_summary, to_inclusive


def signatures(answer, span):
    result = Counter()
    text, start, end = span.get("text"), span.get("start"), span.get("end")
    if not isinstance(text, str):
        result["independent_source_span_text_missing"] += 1
        return result
    result["source_text_present"] += 1
    if type(start) is not int or type(end) is not int:
        result["noninteger_coordinates"] += 1
        return result
    inclusive = 0 <= start <= end < len(answer) and answer[start:end + 1] == text
    exclusive = 0 <= start < end <= len(answer) and answer[start:end] == text
    result["inclusive_slice_exact"] += inclusive
    result["exclusive_slice_exact"] += exclusive
    result["neither_convention_matches_source_text"] += not inclusive and not exclusive
    result["end_equals_start_plus_annotation_len"] += end == start + len(text)
    result["one_character_off_by_one_confirmed"] += len(text) == 1 and exclusive and not inclusive
    result["declared_inclusive_but_exclusive_exact_confirmed"] += exclusive and not inclusive
    return result


def fact_field_diagnostic(value, text):
    """Count each source field independently; invalid other fields cannot hide it.

    This is not a looser adapter. Non-JSON fact strings remain undecodable and
    no diagnostic result is returned as training/evaluation labels.
    """
    counts, lengths = Counter(), []
    counts["input_type_" + type(value).__name__] += 1
    try:
        facts = fact_list(value)
    except AdapterError:
        counts["unparseable_fact_field"] += 1
        return counts, lengths
    counts["decoded_raw_units"] += len(facts)
    for fact in facts:
        if (not isinstance(fact, dict) or not isinstance(fact.get("range"), (list, tuple))
                or len(fact["range"]) != 2 or not isinstance(fact.get("span"), str)):
            counts["malformed_unit"] += 1
            continue
        start, end = fact["range"]
        if type(start) is int and type(end) is int:
            lengths.append(end - start)
        try:
            to_inclusive(text, start, end, source_convention=EXCLUSIVE, annotated_text=fact["span"])
            counts["coordinate_and_independent_text_valid_units"] += 1
        except CoordinateError:
            counts["coordinate_or_independent_text_invalid_units"] += 1
    return counts, lengths


def audit_rufacts(spec, keys, ids):
    counts, fields, lengths = Counter(), {}, {}
    for n, row in enumerate(records(ROOT / spec["path"])):
        counts["raw_records"] += 1
        pair, _, _ = document_pair(row, n, spec["path"])
        if blocked(pair, keys, ids)[0]:
            counts["protected_annotation_records_not_parsed"] += 1
            continue
        for field, text in (("claim_facts", pair["model_output"]), ("evidence_facts", pair["document_text"])):
            part, size = fact_field_diagnostic(row.get(field), text)
            fields.setdefault(field, Counter()).update(part)
            lengths.setdefault(field, []).extend(size)
    return {"path": spec["path"], "counts": dict(counts),
            "fields": {k: {"counts": dict(v), "raw_end_minus_start_characters": length_summary(lengths[k])}
                       for k, v in fields.items()},
            "scope": "all decoded source units, before whole-pair/duplicate rejection; weak candidate/classification only, NEVER boundary gold. Non-JSON strings remain unknown, not assumed empty."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", default="out/data")
    p.add_argument("--qc-report", required=True)
    p.add_argument("--out", default="out/v6-auxiliary-experiment")
    args = p.parse_args(argv)
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("SPANVER_ACCEPTANCE"):
        raise ValueError("corpus coordinate signature audit is CI-only, no protected context")
    deny_protected_opens()
    _, _, _, keys, ids, _ = index(args.registry)
    qc = json.loads(Path(args.qc_report).read_text())
    expected = {s["path"]: s.get("sha256") for s in qc["sources"]}
    specs = json.loads((ROOT / "data/auxiliary_sources_v6.json").read_text())["sources"]
    reports, rufacts = [], []
    for spec in specs:
        if spec["admission"] == "protected_metadata_only_no_open":
            continue
        is_rufacts = "/RuFacts/" in spec["path"]
        if spec["coordinate_convention"] != INCLUSIVE and not is_rufacts:
            continue
        path = ROOT / spec["path"]
        if sha256(path) != expected[spec["path"]]:
            raise ValueError("source changed after coordinate QC")
        if is_rufacts:
            rufacts.append(audit_rufacts(spec, keys, ids))
            continue
        count = Counter()
        for n, row in enumerate(records(path)):
            pair, _, _ = document_pair(row, n, spec["path"])
            if blocked(pair, keys, ids)[0]:
                count["protected_annotation_records_not_parsed"] += 1
                continue
            for span in row.get("spans", []):
                count.update(signatures(pair["model_output"], span))
        reports.append({"path": spec["path"], "sha256": expected[spec["path"]],
                        "declared_convention": INCLUSIVE, "signatures": dict(count)})
    write_json(ROOT / args.out / "auxiliary-coordinate-signatures.json", {
        "schema": "auxiliary-coordinate-signatures-v6-v1", "provenance": provenance(), "sources": reports,
        "RuFacts_weak_unit_audit": rufacts,
        "note": "diagnostic only; neither an automatic end-convention guess nor a repair. Confirmed off-by-one requires independently supplied text to match the exclusive slice, not just end=start+len arithmetic.",
        "protected_files_opened": [], "source_labels_modified": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
