"""Validate the public access journal, without opening any dataset named in it."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json

DIGEST = re.compile(r"[0-9a-f]{64}\Z")
IDENTITY = ("schema", "access_id", "operation", "reason", "created_utc", "run_id", "run_url", "sha", "actor", "event")


def validate(records, *, expected=None, expected_datasets=()):
    errors, operations, pending = [], [], {}
    seen = set()
    for line, record in enumerate(records, 1):
        if not isinstance(record, dict) or record.get("schema") != "protected-access-v2":
            errors.append(f"line {line}: unsupported journal schema")
            continue
        ident, phase = record.get("access_id"), record.get("phase")
        if not isinstance(ident, str) or not ident or phase not in {"intent", "authorized", "failed"}:
            errors.append(f"line {line}: missing access_id or invalid phase")
            continue
        if any(not isinstance(record.get(key), str) or not record[key].strip() for key in IDENTITY):
            errors.append(f"line {line}: incomplete operation/CI identity")
            continue
        if expected and any(record.get(key) != expected.get(key) for key in ("run_id", "sha", "run_url", "event")):
            errors.append(f"line {line}: CI identity does not match this verification run")
        datasets = record.get("datasets")
        if (not isinstance(datasets, list) or not datasets
                or any(not isinstance(row, dict) or not isinstance(row.get("path"), str) or not row["path"] for row in datasets)):
            errors.append(f"line {line}: invalid dataset path list")
            continue
        paths = [row["path"] for row in datasets]
        if len(set(paths)) != len(paths):
            errors.append(f"line {line}: duplicate dataset paths")
        if phase == "intent":
            if ident in seen:
                errors.append(f"line {line}: reused access_id")
                continue
            seen.add(ident)
            if any(set(row) != {"path"} for row in datasets) or "source_sha256" in record:
                errors.append(f"line {line}: intent must precede hashing")
            pending[ident] = record
            continue
        intent = pending.pop(ident, None)
        if intent is None:
            errors.append(f"line {line}: terminal record without preceding intent")
            continue
        if any(record.get(key) != intent.get(key) for key in IDENTITY) or paths != [row["path"] for row in intent["datasets"]]:
            errors.append(f"line {line}: intent/terminal identity or paths mismatch")
        pinned = intent.get("expected_datasets_sha256")
        if pinned is not None:
            if (not isinstance(pinned, dict) or set(pinned) != set(paths)
                    or any(not isinstance(value, str) or not DIGEST.fullmatch(value) for value in pinned.values())
                    or record.get("expected_datasets_sha256") != pinned
                    or (phase == "authorized" and any(row.get("sha256") != pinned.get(row["path"]) for row in datasets))):
                errors.append(f"line {line}: expected protected dataset SHA-256 mismatch")
        elif "expected_datasets_sha256" in record:
            errors.append(f"line {line}: expected protected SHA appeared after intent")
        if phase == "failed":
            errors.append(f"line {line}: protected operation failed")
        else:
            sources = record.get("source_sha256")
            if (any(not DIGEST.fullmatch(str(row.get("sha256", ""))) for row in datasets)
                    or not isinstance(sources, dict) or not sources
                    or any(not DIGEST.fullmatch(str(value)) for value in sources.values())):
                errors.append(f"line {line}: invalid or missing dataset/source SHA-256")
        # Whitelist metadata; never copy arbitrary journal fields into public JSON.
        operation = {key: record[key] for key in IDENTITY}
        operation.update(phase=phase, datasets=[{key: row[key] for key in ("path", "sha256") if key in row} for row in datasets])
        if isinstance(record.get("source_sha256"), dict):
            operation["source_manifest_sha256"] = hashlib.sha256(json.dumps(record["source_sha256"], sort_keys=True).encode()).hexdigest()
        operations.append(operation)
    if not records:
        errors.append("access journal is empty")
    if pending:
        errors.append(f"unterminated protected operations: {len(pending)}")
    authorized = [row for row in operations if row["phase"] == "authorized"]
    paths = {row["path"] for operation in authorized for row in operation["datasets"]}
    if not set(expected_datasets) <= paths:
        errors.append("not every expected dataset has an authorized operation")
    return {
        "all_pass": not errors,
        "errors": errors,
        "intent_count": len(seen),
        "authorized_count": len(authorized),
        "operations": operations,
        "scope": "Journal consistency only, not evaluation completion or OS-level access interception. Pre-hash flush/fsync ordering has separate synthetic regression tests.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--journal", default="out/acceptance/access.jsonl")
    parser.add_argument("--output", default="out/acceptance/access-audit.json")
    parser.add_argument("--expect-dataset", action="append", default=[])
    args = parser.parse_args(argv)
    identity = provenance()
    try:
        with Path(args.journal).open(encoding="utf-8") as handle:
            records = [json.loads(line) for line in handle if line.strip()]
        expected = [str(Path(name).resolve()) for name in args.expect_dataset]
        report = validate(records, expected=identity, expected_datasets=expected)
        report["journal_sha256"] = sha256(args.journal)
    except (OSError, ValueError) as error:
        report = {"all_pass": False, "errors": ["cannot read valid journal: " + type(error).__name__]}
    report["provenance"] = identity
    write_json(args.output, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
