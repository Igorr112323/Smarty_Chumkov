"""CI-only auxiliary census and opaque overlap discovery; no model fitting.

Protected gold/gold1200/held files are denied before even a SHA pass. Raw
auxiliary document bytes can match protected fingerprints; that is necessary
for exclusion and is NOT a new held evaluation. Their labels are not used.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.data_quality import document_keys, normalized, text_hash
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import _regular_file, load_approved_freeze, load_registry

PROTECTED_NAMES = {"gold.jsonl", "gold1200.jsonl", "gold1200_v2.jsonl", "gold1200_v3.jsonl", "held351_v4.jsonl"}
DOCUMENT_FIELDS = ("document_text", "joined_reference", "references", "evidence", "context", "source_info", "ru_abstract", "abstract", "text")
ANSWER_FIELDS = ("model_output", "generated_text", "claim", "response", "ruscifact", "answer")


def deny_protected_opens():
    """Defense in depth, not an OS sandbox. No opt-out acceptance flag."""
    def audit(event, args):
        if event != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        p = Path(os.fsdecode(args[0]))
        if p.name.lower() in PROTECTED_NAMES or (p.suffix == ".jsonl" and "held" in p.name.lower()):
            raise PermissionError("V6 supplement must not open protected dataset files, including hashing")
    sys.addaudithook(audit)


def lfs_pointer(path):
    with _regular_file(path).open("rb") as handle:
        head = handle.read(256)
    if not head.startswith(b"version https://git-lfs.github.com/spec/v1"):
        return None
    fields = dict(line.split(" ", 1) for line in head.decode().strip().splitlines())
    return {"oid": fields.get("oid"), "target_bytes": int(fields["size"]),
            "available_content": False}


def records(path):
    """Format dispatch is explicit; a JSONL .json file is not a JSON array."""
    path = _regular_file(path)
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            yield from csv.DictReader(handle)
    elif path.suffix == ".parquet":
        import pyarrow.parquet as pq
        file = pq.ParquetFile(path)
        for batch in file.iter_batches(batch_size=2048):
            yield from batch.to_pylist()
    else:
        with path.open(encoding="utf-8-sig") as handle:
            prefix = handle.read(1024).lstrip()
            handle.seek(0)
            if prefix.startswith("["):
                yield from json.load(handle)
            else:
                for line in handle:
                    if line.strip():
                        yield json.loads(line)


def text_value(value):
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return ""


def first_text(row, fields):
    for field in fields:
        value = text_value(row.get(field))
        if value:
            return value, field
    return "", None


def document_pair(row, index, source_path):
    document, doc_field = first_text(row, DOCUMENT_FIELDS)
    answer, answer_field = first_text(row, ANSWER_FIELDS)
    if "mFAVA_ru" in source_path:
        ident = f"mfava{index:06d}"
    elif source_path.endswith("sberquad-rag.csv"):
        ident = f"sber{index:06d}"
    elif source_path.endswith("ruscibench-rag.csv"):
        ident = f"rusci{index:06d}"
    else:
        ident = str(row.get("pair_id", row.get("idx", row.get("id", index))))
    ids = row.get("doc_ids") or []
    if not isinstance(ids, list):
        ids = [ids]
    if "mFAVA_ru" in source_path:
        ids = [f"mfava-doc-{index}"]
    if row.get("doc_id") is not None:
        ids = ids + [str(row["doc_id"])]
    return {"pair_id": ident, "document_text": document, "model_output": answer,
            "doc_ids": ids}, doc_field, answer_field


def overlap(pair, role_keys, role_ids):
    if not pair["document_text"]:
        return {}, {}
    keys = document_keys(pair)
    hits, matches = {}, {}
    for role in role_keys:
        shared = keys & role_keys[role]
        by_id = pair["pair_id"] in role_ids.get(role, set())
        donor = pair.get("donor_document_sha256")
        donor_hit = bool(donor and "raw:" + donor in role_keys[role])
        hits[role] = bool(shared or by_id or donor_hit)
        matches[role] = {"document": bool(shared), "pair_id": by_id,
                         "donor": donor_hit, "key_kinds": sorted({k.split(":", 1)[0] for k in shared})}
    return hits, matches


def census_source(spec, role_keys, role_ids, *, root=ROOT):
    path = root / spec["path"]
    result = {"path": spec["path"], "bytes": path.stat().st_size if path.exists() else None,
              "coordinate_convention": spec["coordinate_convention"], "schema": {}, "counts": {},
              "annotation_qc": "not performed in schema census; no admission or quality measurement"}
    if spec["admission"] == "protected_metadata_only_no_open":
        result.update(status="protected_metadata_only_no_open", sha256=None,
                      protected_file_opened=False, record_count=None)
        return result, []
    if not path.exists():
        result.update(status="missing", record_count=None)
        return result, []
    pointer = lfs_pointer(path)
    result["sha256"] = sha256(path)
    if pointer:
        result.update(status="git_lfs_pointer", lfs=pointer, record_count=None)
        return result, []
    counts, languages, labels = Counter(), Counter(), Counter()
    schema, fields, unique_docs = defaultdict(Counter), Counter(), set()
    overlaps = {role: Counter() for role in role_keys}
    overlap_docs = {role: set() for role in role_keys}
    mappings = []
    for index, row in enumerate(records(path)):
        counts["records"] += 1
        if not isinstance(row, dict):
            counts["non_object_record"] += 1
            continue
        for key, value in row.items():
            schema[key][type(value).__name__] += 1
        if "language" in row:
            languages[str(row["language"])] += 1
        if "label" in row and isinstance(row["label"], (str, int, bool)):
            labels[str(row["label"])] += 1
        if "mFAVA_ru" in spec["path"] and row.get("language") != "russian":
            counts["outside_russian_subset"] += 1
            continue
        pair, doc_field, answer_field = document_pair(row, index, spec["path"])
        if doc_field:
            fields["document:" + doc_field] += 1
        if answer_field:
            fields["answer:" + answer_field] += 1
        if not pair["document_text"]:
            counts["unmapped_document"] += 1
            continue
        counts["document_mapped"] += 1
        counts["answer_mapped"] += bool(pair["model_output"])
        digest = text_hash(normalized(pair["document_text"]))
        unique_docs.add(digest)
        pair["donor_document_sha256"] = row.get("donor_document_sha256")
        hits, matches = overlap(pair, role_keys, role_ids)
        for role, hit in hits.items():
            if hit:
                overlaps[role]["pairs"] += 1
                overlap_docs[role].add(digest)
                for key in ("document", "pair_id", "donor"):
                    overlaps[role][key] += matches[role][key]
                for key in matches[role]["key_kinds"]:
                    overlaps[role]["key_kind:" + key] += 1
        if "mFAVA_ru" in spec["path"] or spec["path"].endswith("ru_clause_gen_v19.jsonl"):
            mappings.append({"pair_id": pair["pair_id"], "document_fingerprint": digest,
                             "roles": {r: bool(v) for r, v in hits.items()},
                             "matched_by": {r: v for r, v in matches.items() if hits[r]}})
    result.update(status="census_complete_not_admitted", record_count=counts["records"],
                  counts=dict(counts), schema={k: dict(v) for k, v in schema.items()},
                  languages=dict(languages), label_distribution=dict(labels), mapped_fields=dict(fields),
                  unique_normalized_documents=len(unique_docs),
                  overlap={r: {**dict(v), "documents": len(overlap_docs[r])} for r, v in overlaps.items()})
    return result, mappings


def run(args):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("SPANVER_ACCEPTANCE"):
        raise ValueError("real auxiliary census is CI-only with no acceptance/held context")
    deny_protected_opens()
    _, approval = load_approved_freeze()
    train, _val = load_registry(args.registry)
    frozen = json.loads((ROOT / "data/frozen_manifest.json").read_text())
    fingerprint_path = ROOT / "data/protected_fingerprints.json"
    if sha256(fingerprint_path) != frozen["protected_fingerprints_sha256"]:
        raise ValueError("protected metadata differs from approved freeze")
    protected = json.loads(fingerprint_path.read_text())
    role_keys = {k: set(v["document_keys"]) for k, v in protected["roles"].items()}
    role_ids = {k: set(v["pair_ids"]) for k, v in protected["roles"].items()}
    role_keys["approved_train"] = set().union(*(document_keys(p) for p in train))
    role_ids["approved_train"] = {p["pair_id"] for p in train}
    # Training-only copies supply membership/exposure identities, not held data.
    for name in ("mfava_train_extra", "mfava_train_v2", "mfava_train_v3"):
        rows = list(records(ROOT / "artifacts" / (name + ".jsonl")))
        role_keys[name] = set().union(*(document_keys(p) for p in rows)) if rows else set()
        role_ids[name] = {p["pair_id"] for p in rows}
    source_manifest = ROOT / args.sources
    specs = json.loads(source_manifest.read_text())["sources"]
    results, maps = [], {}
    for spec in specs:
        result, mapping = census_source(spec, role_keys, role_ids)
        results.append(result)
        if mapping:
            maps[spec["path"]] = mapping
        print(spec["path"], result["status"], result.get("record_count"), flush=True)
    out = ROOT / args.out
    report = {"schema": "auxiliary-census-v6-v1", "provenance": provenance(), **approval,
              "sources_manifest_sha256": sha256(source_manifest), "protected_fingerprints_sha256": sha256(fingerprint_path),
              "normalization": "NFC + casefold + whitespace collapse; full/component text + doc IDs",
              "near_duplicate_scope": "normalized-equality only; no semantic or arbitrary fuzzy paraphrase coverage claimed",
              "sources": results, "protected_files_opened": [],
              "auxiliary_texts_matching_protected_fingerprints_scanned_for_exclusion": True,
              "inference_performed": False, "fitting_performed": False, "admission_performed": False}
    write_json(out / "census.json", report)
    write_json(out / "source-mapping.json", maps)
    write_json(out / "run-receipt.json", {"provenance": provenance(), "census_sha256": sha256(out / "census.json"),
                                          "mapping_sha256": sha256(out / "source-mapping.json"),
                                          "protected_files_opened": [], "model_metrics_measured": False})
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="out/data")
    parser.add_argument("--sources", default="data/auxiliary_sources_v6.json")
    parser.add_argument("--out", default="out/v6-auxiliary-census")
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
